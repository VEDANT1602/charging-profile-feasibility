"""Solve the archived offers with COIN-OR CBC and check each returned schedule."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import pulp


ROOT = Path(__file__).resolve().parent


def records(filename):
    with (ROOT / filename).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def decide(jobs, target, budget, solver):
    model = pulp.LpProblem('charging_feasibility', pulp.LpMinimize)
    slot_terms = [[] for _ in target]
    choices = []
    for j, (release, duration, count, power) in enumerate(jobs):
        allowed = range(release, release + count)
        starts = {s: pulp.LpVariable(f'x_{j}_{s}', cat='Binary') for s in allowed}
        model += pulp.lpSum(starts.values()) == 1
        for s, variable in starts.items():
            for t in range(s, s + duration):
                slot_terms[t].append(power * variable)
        choices.append(starts)

    extra = [pulp.LpVariable(f'excess_{t}', cat='Binary') for t in range(len(target))]
    missing = [pulp.LpVariable(f'short_{t}', cat='Binary') for t in range(len(target))]
    for t, terms in enumerate(slot_terms):
        model += pulp.lpSum(terms) == target[t] + extra[t] - missing[t]
    model += pulp.lpSum(extra) <= budget
    model += pulp.lpSum(missing) <= budget
    status = model.solve(solver)
    if status == pulp.LpStatusInfeasible:
        return 'infeasible', []
    if status != pulp.LpStatusOptimal or model.sol_status != pulp.LpSolutionOptimal:
        raise RuntimeError(f'Unresolved CBC status {pulp.LpStatus[status]} / {model.sol_status}')

    schedule = []
    delivered = [0] * len(target)
    for starts, (release, duration, count, power) in zip(choices, jobs):
        values = [x.value() for x in starts.values()]
        assert all(v is not None and min(abs(v), abs(1-v)) < 1e-6 for v in values)
        start, = [s for s, x in starts.items() if x.value() > 0.5]
        assert release <= start < release + count
        schedule.append(start)
        for t in range(start, start + duration):
            delivered[t] += power
    assert sum(delivered) == sum(target)
    assert sum(abs(a-b) for a, b in zip(delivered, target)) <= 2 * budget
    return 'feasible', schedule


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='write decisions and individual witness starts to CSV')
    args = parser.parse_args()
    fleets = {r['fleet']: json.loads(r['jobs']) for r in records('solver_fleets.csv')}
    baseline = {(r['query'], int(r['tolerance'])): r['status'] for r in records('solver_runs.csv')
                if r['method'] == 'direct' and r['repeat'] == '0'}
    # CBC runs serially by default. An explicit threads=1 enables its parallel driver.
    solver = pulp.PULP_CBC_CMD(msg=False, timeLimit=60)
    if not solver.available():
        raise RuntimeError('Bundled CBC is unavailable; see the pinned PuLP version in README.md.')
    decisions = []
    for ix, row in enumerate(records('solver_queries.csv')):
        if ix % 16 == 0:
            print('Checking fleet', row['fleet'], flush=True)
        jobs = fleets[row['fleet']]
        target = list(map(int, row['target'].split()))
        for budget in (0, 1):
            status, starts = decide(jobs, target, budget, solver)
            assert status == baseline[row['query'], budget], (row['query'], budget, status)
            decisions.append({'query': row['query'], 'budget': budget, 'status': status,
                              'starts_in_roster_order': ' '.join(map(str, starts))})
    counts = Counter((r['budget'], r['status']) for r in decisions)
    assert len(decisions) == len(baseline) == 384
    assert counts == {(0, 'feasible'): 133, (0, 'infeasible'): 59,
                      (1, 'feasible'): 148, (1, 'infeasible'): 44}
    if args.output:
        with args.output.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=decisions[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(decisions)
    print('CBC agreed on all 384 decisions: 103 infeasible and 281 independently checked schedules.')


if __name__ == '__main__':
    main()
