"""Compare identical integer dispatch models with and without offer screening."""

import argparse
import csv
import hashlib
import json
import platform
import random
import tempfile
import time
import warnings
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix, eye, hstack, vstack

from run import alternatives

ROOT = Path(__file__).resolve().parent
T = 8
LIMIT = 1.0
REPEATS = 5
METHODS = ("direct", "interval", "conditional", "conditional_lp")
CASES = ("scheduled", "interior_midpoint", "boundary_midpoint", "slot_box")
AXES = np.arange(T)
DIRECTIONS = np.asarray([(i <= AXES) & (AXES < j) for i in range(T) for j in range(i + 1, T + 1)], dtype=int)
BITS = 2 ** AXES


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def cohorts():
    by_date = defaultdict(list)
    with (ROOT / "session_counts.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            group = tuple(int(r[k]) for k in ("release", "duration", "starts", "power"))
            by_date[r["day"]].extend([group] * int(r["count"]))
    dates = sorted(by_date)
    anchor_dates = [d for d in dates if len(by_date[d]) >= 50]
    for block in range(4):
        first = anchor_dates[((2 * block + 1) * len(anchor_dates)) // 8]
        for size in (20, 50, 100):
            pool = []
            for day in dates[dates.index(first):]:
                pool.extend(by_date[day])
                if len(pool) >= size:
                    break
            if len(pool) < size:
                raise ValueError("Insufficient sessions after anchor")
            jobs = sorted(random.Random(1709 + block * 1000 + size).sample(pool, size))
            yield block, size, first, day, jobs


def screen_tables(choices, conditioned):
    if not conditioned:
        totals = [row @ DIRECTIONS.T for row in choices]
        return sum(z.min(axis=0) for z in totals), sum(z.max(axis=0) for z in totals)
    # Arrays hold extrema on reachable states. Sentinel rows are removed before updates.
    states = np.array([0])
    low = high = np.zeros((1, len(DIRECTIONS)), dtype=int)
    limit = 10**8
    for opts in choices:
        new_low = np.full((2**T, len(DIRECTIONS)), limit, dtype=int)
        new_high = np.full_like(new_low, -limit)
        for option in opts:
            indices = states ^ int((option % 2) @ BITS)
            contribution = DIRECTIONS @ option
            new_low[indices] = np.minimum(new_low[indices], low + contribution)
            new_high[indices] = np.maximum(new_high[indices], high + contribution)
        states = np.flatnonzero(new_low[:, 0] != limit)
        low, high = new_low[states], new_high[states]
    return new_low, new_high


def neighbours(target, tolerance):
    if tolerance == 0:
        return target[None, :]
    # Fixed total energy and integer slot powers: L1 distance at most two.
    offsets = np.eye(T, dtype=int)
    other = np.asarray([target + offsets[i] - offsets[j] for i in range(T) for j in range(T)
                        if i != j and target[j] > 0])
    return np.vstack([target, other])


def passes_screen(target, tolerance, table, conditioned):
    proposals = neighbours(target, tolerance)
    lo, hi = table
    if conditioned:
        signatures = (proposals % 2) @ BITS
        lo, hi = lo[signatures], hi[signatures]
    energy = proposals @ DIRECTIONS.T
    return bool(np.any(np.all((lo <= energy) & (energy <= hi), axis=1)))


def make_targets(choices, seed, draws, include_parent=False):
    rng = random.Random(seed)
    lower = sum(c.min(axis=0) for c in choices)
    upper = sum(c.max(axis=0) for c in choices)
    total = sum(c[0].sum() for c in choices)
    doubles = [i for i, c in enumerate(choices) if len(c) > 1 and c.max() == 2]
    assert doubles
    for family in CASES:
        for ix in range(draws):
            parent = None
            if family == "slot_box":
                order = rng.sample(range(T), T)
                proposal = lower.copy()
                remaining = int(total - lower.sum())
                for k, t in enumerate(order):
                    cap = upper - lower
                    min_here = max(0, remaining - int(cap[order[k + 1:]].sum()))
                    value = rng.randint(min_here, min(int(cap[t]), remaining))
                    proposal[t] += value
                    remaining -= value
            else:
                weights = np.asarray(rng.sample(range(T), T))
                if family == "boundary_midpoint":
                    costs = [c @ weights for c in choices]
                    ids = [rng.choice(np.flatnonzero(v == v.min()).tolist()) for v in costs]
                else:
                    ids = [rng.randrange(len(c)) for c in choices]
                proposal = sum(c[i] for c, i in zip(choices, ids))
                if family != "scheduled":
                    parent = proposal
                    j = rng.choice(doubles)
                    moves = [a for a in range(len(choices[j])) if a != ids[j]]
                    if family == "boundary_midpoint":
                        best = min(costs[j][a] for a in moves)
                        moves = [a for a in moves if costs[j][a] == best]
                    alt = rng.choice(moves)
                    proposal = proposal + (choices[j][alt] - choices[j][ids[j]]) // 2
            offer = family, ix, np.asarray(proposal, dtype=int)
            yield (*offer, parent) if include_parent else offer


class Dispatch:
    def __init__(self, jobs):
        counts = Counter(jobs)
        groups = sorted(counts)
        choices = alternatives(groups, T)
        self.multiplicity = np.array([counts[g] for g in groups])
        self.cap = np.repeat(self.multiplicity, [len(c) for c in choices])
        group_idx = np.repeat(np.arange(len(groups)), [len(c) for c in choices])
        self.assign = np.equal.outer(np.arange(len(groups)), group_idx).astype(int)
        self.power = np.concatenate(choices).T
        base = csc_matrix(np.vstack((self.assign, self.power)))
        self.exact = base
        empty = csc_matrix((len(groups), T))
        relax_slack = vstack([empty, -eye(T, format="csc")], format="csc")
        last = csc_matrix(np.r_[np.zeros(len(self.cap)), np.ones(T)][None, :])
        self.tolerant = vstack([hstack([base, relax_slack]), last], format="csc")

    def solve(self, target, tolerance, integral):
        n = len(self.cap)
        if tolerance == 0:
            matrix = self.exact
            lo = hi = np.r_[self.multiplicity, target]
            upper = self.cap
        else:
            matrix = self.tolerant
            lo = np.r_[self.multiplicity, np.full(T + 1, -np.inf)]
            hi = np.r_[self.multiplicity, target, tolerance]
            upper = np.r_[self.cap, np.full(T, tolerance)]
        integer = np.r_[np.full(n, int(integral)), np.zeros(len(upper) - n)]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", message="Unrecognized options detected.*", category=RuntimeWarning)
            res = milp(np.zeros(len(upper)), integrality=integer,
                       bounds=Bounds(np.zeros(len(upper)), upper),
                       constraints=LinearConstraint(matrix, lo, hi),
                       options={"time_limit": LIMIT, "threads": 1, "random_seed": 0, "presolve": False})
        if res.x is not None and integral:
            witness = np.rint(res.x[:n]).astype(int)
            if (np.max(abs(res.x[:n] - witness)) < 1e-6 and np.all((witness >= 0) & (witness <= self.cap))
                    and np.array_equal(self.assign @ witness, self.multiplicity)
                    and abs(self.power @ witness - target).sum() <= 2 * tolerance):
                return "feasible", witness.tolist()
        if res.status == 2:
            return "infeasible", None
        if res.status == 1:
            return "limit", None
        if res.status == 0 and not integral:
            return "feasible", None
        raise RuntimeError(f"Unexpected solver outcome {res.status}: {res.message}")


def measure(func, repeats=3):
    measurements = []
    for _ in range(repeats):
        tic = time.perf_counter_ns()
        table = func()
        measurements.append((time.perf_counter_ns() - tic) / 1e6)
    return table, median(measurements)


def perform(out, smoke, dispatch_class=Dispatch, environment=None):
    entries, setups, offers, witnesses = [], [], [], {}
    order_rng = random.Random(491)
    # Warm up HiGHS before measuring any configuration.
    warm = dispatch_class([(0, 1, 2, 1)])
    warm.solve(np.r_[1, np.zeros(T - 1, dtype=int)], 0, True)
    for block, size, first, last, jobs in cohorts():
        if smoke and (block != 0 or size != 20):
            continue
        opts = alternatives(jobs, T)
        common, common_ms = measure(lambda: dispatch_class(jobs))
        plain, plain_ms = measure(lambda: screen_tables(alternatives(jobs,T), False))
        custom, custom_ms = measure(lambda: screen_tables(alternatives(jobs,T), True))
        key = f"{block}-{size}"
        setups.append(dict(fleet=key, n=size, first=first, last=last, types=len(set(jobs)),
                           common_ms=f"{common_ms:.6f}", interval_ms=f"{plain_ms:.6f}",
                           conditional_ms=f"{custom_ms:.6f}", jobs=json.dumps(jobs,separators=(",", ":"))))
        for family, index, target in make_targets(opts, 3887 + block * 1000 + size, 1 if smoke else 4):
            qid = f"{key}-{family}-{index}"
            offers.append(dict(query=qid,fleet=key,family=family,target=" ".join(map(str,target))))
            for tolerance in (0, 1):
                statuses = set()
                for repeat in range(1 if smoke else REPEATS):
                    methods = list(METHODS)
                    order_rng.shuffle(methods)
                    for position, method in enumerate(methods):
                        tic = time.perf_counter_ns()
                        rejection = "none"
                        if method != "direct":
                            b = plain if method == "interval" else custom
                            if not passes_screen(target,tolerance,b,method != "interval"):
                                rejection = "screen"
                        if rejection == "none" and method == "conditional_lp":
                            lp_status, _ = common.solve(target,tolerance,False)
                            if lp_status == "infeasible":
                                rejection = "lp"
                        if rejection == "none":
                            status, solution = common.solve(target,tolerance,True)
                        else:
                            status, solution = "infeasible", None
                        elapsed = (time.perf_counter_ns() - tic) / 1e6
                        if solution is not None and method == "direct" and repeat == 0:
                            witnesses[f"{qid}/{tolerance}"] = solution
                        if status != "limit":
                            statuses.add(status)
                        entries.append(dict(query=qid,fleet=key,family=family,tolerance=tolerance,repeat=repeat,
                                            method=method,status=status,reject=rejection,ms=f"{elapsed:.6f}"))
                        if environment is not None:
                            entries[-1]['position'] = position
                if len(statuses) > 1 or family=="scheduled" and "infeasible" in statuses:
                    raise AssertionError((qid,tolerance,statuses))
        print(f"Completed {key}, {first} through {last}", flush=True)
    out.mkdir(parents=True, exist_ok=True)
    save_csv(out / "solver_fleets.csv", setups)
    save_csv(out / "solver_queries.csv", offers)
    save_csv(out / "solver_runs.csv", entries)
    (out / "solver_witnesses.json").write_bytes((json.dumps(witnesses, sort_keys=True,separators=(",", ":"))+"\n").encode())
    meta = {"python":platform.python_version(),"platform":platform.platform(),"processor":platform.processor(),
            "numpy":np.__version__,"scipy":scipy.__version__,"per_solver_limit_s": LIMIT,"solver_threads":1,
            "solver_presolve":False,"timing_repeats":1 if smoke else REPEATS,
            "input_sha256":hashlib.sha256((ROOT/"session_counts.csv").read_bytes()).hexdigest()}
    if environment is not None:
        meta.update(environment)
    (out / "solver_environment.json").write_bytes((json.dumps(meta,indent=2)+"\n").encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke",action="store_true",help="one small cohort, four targets, temporary outputs")
    parser.add_argument("--output",type=Path,help="directory for measurements (defaults to this artifact)")
    args = parser.parse_args()
    if args.smoke and args.output is None:
        with tempfile.TemporaryDirectory() as temp:
            perform(Path(temp),True)
    else:
        perform(args.output or ROOT,args.smoke)
