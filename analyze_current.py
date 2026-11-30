"""Verify the current runs, reconstruct timings, and project fixed-mix break-even batches."""

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from statistics import mean, median

from verify_benchmark import METHODS, check_witness


ROOT = Path(__file__).resolve().parent


def read(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def crossing(setup, saving):
    if saving <= 0:
        return '', ''
    threshold = math.ceil(setup / saving)
    return threshold, 16 * math.ceil(threshold / 16)


def anchor_sensitivity(summary):
    rows = []
    for anchor, budget, method in product(sorted({r['anchor'] for r in summary}), (0,1), METHODS[1:]):
        keep = [r for r in summary if r['anchor'] != anchor and r['budget'] == budget and r['method'] == method]
        assert len(keep) == 9
        setup = mean(r['extra_setup_ms'] for r in keep)
        saving = mean(r['net_saving_ms'] for r in keep)
        count, cycle = crossing(setup, saving)
        rows.append(dict(omitted_anchor=anchor, budget=budget, method=method, rosters=len(keep),
                         setup_ms=setup, online_saving_ms=saving, delta_at_16_ms=setup/16-saving,
                         break_even_mean_mix=count, break_even_full_cycles=cycle))
    return rows


def summarize(folder):
    meta = json.loads((folder / 'solver_environment.json').read_bytes())
    assert meta['highs'] == '1.16.0' and meta['solver_presolve'] and meta['timing_repeats'] == 5
    assert meta['solver_options']['threads'] == 1 and meta['solver_options']['parallel'] == 'off'
    fleets = {r['fleet']: r for r in read(folder / 'solver_fleets.csv')}
    old = {r['fleet']: r for r in read(ROOT / 'solver_fleets.csv')}
    assert fleets.keys() == old.keys() and len(fleets) == 12
    for fleet, row in fleets.items():
        for field in ('n', 'first', 'last', 'types', 'jobs'):
            assert row[field] == old[fleet][field]
    assert (folder / 'solver_queries.csv').read_bytes() == (ROOT / 'solver_queries.csv').read_bytes()
    queries = {r['query']: r for r in read(folder / 'solver_queries.csv')}
    cbc = {(r['query'], int(r['budget'])): r['status'] for r in read(ROOT / 'cbc_decisions.csv')}
    witnesses = json.loads((folder / 'solver_witnesses.json').read_bytes())
    times = defaultdict(lambda: defaultdict(list))
    positions = defaultdict(set)
    reasons = Counter()
    keys = set()
    for r in read(folder / 'solver_runs.csv'):
        q, budget, rep, method = r['query'], int(r['tolerance']), int(r['repeat']), r['method']
        key = q, budget, rep, method
        assert key not in keys and method in METHODS and rep in range(5)
        keys.add(key)
        assert cbc[q, budget] == r['status'] and queries[q]['fleet'] == r['fleet']
        assert r['status'] in ('feasible', 'infeasible') and r['family'] == queries[q]['family']
        if r['reject'] != 'none':
            assert r['status'] == 'infeasible' and method != 'direct'
        positions[q, budget, rep].add(int(r['position']))
        t = float(r['ms'])
        assert t > 0 and math.isfinite(t)
        times[r['fleet'], budget, method][q].append(t)
        if rep == 0:
            reasons[budget, method, r['reject']] += 1
    assert len(keys) == 7680 and len(cbc) == 384 and len(queries) == 192
    assert all(value == set(range(4)) for value in positions.values())
    for budget, expected in [(0,(12,30,25)),(1,(10,11,33))]:
        ordinary, conditioned, lp = expected
        assert reasons[budget,'interval','screen'] == ordinary
        assert reasons[budget,'conditional','screen'] == reasons[budget,'conditional_lp','screen'] == conditioned
        assert reasons[budget,'conditional_lp','lp'] == lp
    assert len(witnesses) == 281
    for (q, budget), status in cbc.items():
        key = f'{q}/{budget}'
        assert (key in witnesses) == (status == 'feasible')
        if key in witnesses:
            jobs = json.loads(fleets[queries[q]['fleet']]['jobs'])
            check_witness(jobs, witnesses[key], list(map(int, queries[q]['target'].split())), budget)

    summary = []
    for fleet, budget, method in product(fleets, (0, 1), METHODS[1:]):
        row = fleets[fleet]
        direct = times[fleet, budget, 'direct']
        screened = times[fleet, budget, method]
        assert direct.keys() == screened.keys() and len(direct) == 16
        assert all(len(v) == 5 for arm in (direct, screened) for v in arm.values())
        direct_online = mean(median(v) for v in direct.values())
        screen_online = mean(median(v) for v in screened.values())
        common = float(row['common_ms'])
        extra = float(row['interval_ms' if method == 'interval' else 'conditional_ms'])
        saving = direct_online - screen_online
        count, cycle = crossing(extra, saving)
        summary.append(dict(fleet=fleet, anchor=row['first'], n=int(row['n']), budget=budget, method=method,
                            common_ms=common, extra_setup_ms=extra, direct_online_ms=direct_online,
                            screened_online_ms=screen_online, net_saving_ms=saving,
                            direct_at_16_ms=direct_online+common/16, screened_at_16_ms=screen_online+(common+extra)/16,
                            paired_delta_at_16_ms=extra/16-saving, break_even_mean_mix=count, break_even_full_cycles=cycle))
    pooled = []
    for budget, method in product((0, 1), METHODS[1:]):
        selected = [r for r in summary if r['budget']==budget and r['method']==method]
        extra, saving = (mean(r[k] for r in selected) for k in ('extra_setup_ms','net_saving_ms'))
        count, cycle = crossing(extra, saving)
        pooled.append(dict(budget=budget, method=method, extra_setup_ms=extra, net_saving_ms=saving,
                           direct_at_16_ms=mean(r['direct_at_16_ms'] for r in selected),
                           screened_at_16_ms=mean(r['screened_at_16_ms'] for r in selected),
                           paired_delta_at_16_ms=extra/16-saving, break_even_mean_mix=count, break_even_full_cycles=cycle,
                           slower_at_16=sum(r['paired_delta_at_16_ms']>0 for r in selected),
                           finite_rosters=sum(r['net_saving_ms']>0 for r in selected)))
    print('Verified 7,680 measurements, 384 CBC decisions, and 281 current schedules.')
    print('Before integer dispatch, conditioned alone rejected', reasons[0,'conditional','screen'],
          'exact bids. With LP it rejected', sum(reasons[0,'conditional_lp',phase] for phase in ('lp','screen')), '.')
    return summary, pooled


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='directory containing a full current release timing run')
    parser.add_argument('--write', action='store_true', help='write the two derived CSV tables alongside raw timings')
    args = parser.parse_args()
    summary, pooled = summarize(args.folder)
    for filename, rows in [('roster_costs.csv', summary), ('pooled_costs.csv', pooled),
                           ('leave_one_anchor_out.csv', anchor_sensitivity(summary))]:
        path = args.folder / filename
        if args.write:
            write(path, rows)
        if path.exists():
            assert read(path) == [{k: str(v) for k, v in row.items()} for row in rows], filename
    for row in pooled:
        print(f"budget {row['budget']}, {row['method']}: delta {row['paired_delta_at_16_ms']:+.3f} ms, "
              f"mean-mix break-even {row['break_even_mean_mix'] or 'none'}, "
              f"full-cycle break-even {row['break_even_full_cycles'] or 'none'}")


if __name__ == '__main__':
    main()
