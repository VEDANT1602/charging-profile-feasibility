"""Recompute reported tables and check schedules; optional ungrouped MILP audit."""

import argparse
import csv
import hashlib
import itertools
import json
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

ROOT = Path(__file__).resolve().parent
METHODS = ("direct", "interval", "conditional", "conditional_lp")


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def expand(job):
    r, d, m, p = job
    return [tuple(p if start <= t < start + d else 0 for t in range(8))
            for start in range(r, r + m)]


def check_witness(jobs, counts, target, tolerance):
    counts = iter(counts)
    actual = np.zeros(len(target), dtype=int)
    for job, multiplicity in sorted(Counter(tuple(j) for j in jobs).items()):
        used = 0
        for row in expand(job):
            n = next(counts)
            assert type(n) is int and n >= 0
            used += n
            actual += np.asarray(row) * n
        assert used == multiplicity
    assert next(counts, None) is None
    assert sum(actual) == sum(target)
    assert sum(abs(actual - target)) <= 2 * tolerance


def alternate_model(jobs, target, tolerance):
    # One binary variable per start of each individual session. Absolute-value
    # inequalities differ from the benchmark's grouped one-sided excess budget.
    options = [expand(job) for job in jobs]
    block = np.zeros((len(jobs), sum(map(len,options))))
    offset = 0
    for j, opts in enumerate(options):
        block[j,offset:offset+len(opts)] = 1
        offset += len(opts)
    profile = np.asarray(list(itertools.chain.from_iterable(options))).T
    n = block.shape[1]
    matrix = np.block([[block,np.zeros((len(jobs),8))],[profile,-np.eye(8)],
                       [-profile,-np.eye(8)],[np.zeros((1,n)),np.ones((1,8))]])
    rhs = np.r_[np.ones(len(jobs)),target,-target,2*tolerance]
    lo = np.r_[np.ones(len(jobs)),np.full(17,-np.inf)]
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*", category=RuntimeWarning)
        result = milp(np.zeros(n+8),integrality=np.r_[np.ones(n),np.zeros(8)],
                      bounds=Bounds(np.zeros(n+8),np.r_[np.ones(n),np.full(8,2*tolerance)]),
                      constraints=LinearConstraint(csc_matrix(matrix),lo,rhs),
                      options={"threads":1,"time_limit":5,"presolve":False})
    if result.status == 2:
        return "infeasible"
    if result.x is not None:
        x = np.rint(result.x[:n]).astype(int)
        assert np.all((x >= 0) & (x <= 1)) and np.all(block @ x == 1)
        assert sum(abs(profile @ x - target)) <= 2*tolerance
        return "feasible"
    raise RuntimeError(result.message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=ROOT,help="full solver benchmark output directory")
    parser.add_argument("--independent",action="store_true",help="check every decision with individual binary start variables")
    args = parser.parse_args()
    dest = args.input
    fleets = {r["fleet"]: r for r in read(dest/"solver_fleets.csv")}
    offers = {r["query"]:r for r in read(dest/"solver_queries.csv")}
    rows = read(dest/"solver_runs.csv")
    witnesses = json.loads((dest/"solver_witnesses.json").read_text(encoding="utf-8"))
    meta = json.loads((dest/"solver_environment.json").read_text(encoding="utf-8"))
    assert meta["input_sha256"]==hashlib.sha256((ROOT/"session_counts.csv").read_bytes()).hexdigest()
    days=Counter()
    for row in read(ROOT/"session_counts.csv"):
        days[row["day"]]+=int(row["count"])
    assert (sum(days.values()),len(days),max(days.values()),sum(n>=50 for n in days.values()))==(7950,615,64,33)
    assert len(fleets)==12 and len(offers)==192 and len(rows)==7680
    fixtures=json.loads((ROOT/"solver_regression.json").read_text(encoding="utf-8"))
    for case in fixtures:
        jobs=case["jobs_sorted"]
        starts=case["individual_starts_for_sorted_jobs"]
        reconstructed=np.zeros(8,dtype=int)
        assert len(jobs)==len(starts)
        for (release,duration,count,power), start in zip(jobs,starts):
            assert release <= start < release+count
            reconstructed[start:start+duration]+=power
        assert reconstructed.tolist()==case["achieved"]
        assert abs(reconstructed-case["proposed"]).sum()==2*case["tolerance"]
        archived=offers[case["query"]]
        assert case["proposed"]==list(map(int,archived["target"].split()))
        assert jobs==json.loads(fleets[archived["fleet"]]["jobs"])
    tuples = {(r["query"],r["tolerance"],r["repeat"],r["method"]) for r in rows}
    assert len(tuples)==len(rows)
    groups=defaultdict(list)
    for r in rows:
        assert r["method"] in METHODS and r["status"] in ("feasible","infeasible","limit")
        assert r["query"] in offers and r["fleet"] in fleets and float(r["ms"])>=0
        groups[(r["query"],int(r["tolerance"]))].append(r)
    assert len(groups)==384
    family_results=Counter()
    for (qid,tol), samples in groups.items():
        assert len(samples)==20
        truth=set(r["status"] for r in samples if r["status"]!="limit")
        assert len(truth)==1 and all(r["status"]!="limit" for r in samples)
        label=truth.pop()
        bid=offers[qid]
        jobs=json.loads(fleets[bid["fleet"]]["jobs"])
        assert len(jobs)==int(fleets[bid["fleet"]]["n"])
        target=np.array([int(x) for x in bid["target"].split()])
        if label=="feasible":
            check_witness(jobs,witnesses[f"{qid}/{tol}"],target,tol)
        else:
            assert f"{qid}/{tol}" not in witnesses
        if args.independent:
            status=alternate_model(jobs,target,tol)
            assert status==label,(qid,tol,label,status)
        family_results[(tol,bid["family"],label)]+=1
    assert len(witnesses)==281
    for tol,expected in [(0,[0,2,11,46]),(1,[0,0,0,44])]:
        assert [family_results[tol,family,"infeasible"] for family in
                ("scheduled","interior_midpoint","boundary_midpoint","slot_box")]==expected
    starters=Counter(r["method"] for r in rows if r["tolerance"]=="0" and r["repeat"]=="0" and r["reject"]!="none")
    assert [starters[m] for m in METHODS]==[0,12,30,55]
    for tol in (0,1):
        for n in (20,50,100,"all"):
            included={name:r for name,r in fleets.items() if n=="all" or int(r["n"])==n}
            numbers=[]
            for method in METHODS:
                times=defaultdict(list)
                for r in rows:
                    if r["method"]==method and r["tolerance"]==str(tol) and r["fleet"] in included:
                        times[r["query"]].append(float(r["ms"]))
                assert all(len(v)==5 for v in times.values())
                setup=sum(float(f["common_ms"]) for f in included.values())
                if method!="direct":
                    field="interval_ms" if method=="interval" else "conditional_ms"
                    setup+=sum(float(f[field]) for f in included.values())
                numbers.append(mean(median(v) for v in times.values())+setup/len(times))
            print("repair",tol,"sessions",n,"mean ms including setup:",*(f"{x:.2f}" for x in numbers))
    print(f"Verified {len(rows)} pipeline records, {len(groups)} contract decisions and {len(witnesses)} schedules.")
    if args.independent:
        print("All 384 individual-session binary models agreed.")


if __name__=="__main__":
    main()
