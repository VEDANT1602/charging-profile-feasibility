"""How often was one-transfer repair guaranteed by a generating endpoint?"""

import csv
from collections import Counter

from solver_benchmark import ROOT, T, alternatives, cohorts, make_targets


def main():
    with (ROOT / 'solver_queries.csv').open(encoding='utf-8', newline='') as f:
        archived = {r['query']: list(map(int, r['target'].split())) for r in csv.DictReader(f)}
    with (ROOT / 'solver_runs.csv').open(encoding='utf-8', newline='') as f:
        exact = {r['query']: r['status'] for r in csv.DictReader(f)
                 if r['repeat'] == '0' and r['tolerance'] == '0' and r['method'] == 'direct'}
    all_midpoints, exact_failures = Counter(), Counter()
    queries = set()
    for block, size, _, _, jobs in cohorts():
        seed = 3887 + block * 1000 + size
        for family, index, target, parent in make_targets(alternatives(jobs, T), seed, 4, include_parent=True):
            qid = f'{block}-{size}-{family}-{index}'
            assert target.tolist() == archived[qid]
            queries.add(qid)
            if parent is not None:
                distance, remainder = divmod(int(abs(target - parent).sum()), 2)
                assert remainder == 0 and distance >= 1
                all_midpoints[distance] += 1
                if exact[qid] == 'infeasible':
                    exact_failures[distance] += 1
    assert queries == set(archived)
    assert sum(all_midpoints.values()) == 96 and sum(exact_failures.values()) == 13
    print('Transfers to generating endpoint, all 96 midpoints:', sorted(all_midpoints.items()))
    print('Transfers to generating endpoint, 13 exact failures:', sorted(exact_failures.items()))


if __name__ == '__main__':
    main()
