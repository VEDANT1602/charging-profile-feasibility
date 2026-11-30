"""Paired timing differences, with the source-date anchor as the resampling unit."""

import argparse
import csv
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import mean, median, quantiles


ROOT = Path(__file__).resolve().parent
METHODS = ('direct', 'interval', 'conditional', 'conditional_lp')


def records(name):
    with (ROOT / name).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='write the roster means and interval tables to this directory')
    args = parser.parse_args()
    fleets = records('solver_fleets.csv')
    runs = defaultdict(lambda: defaultdict(list))
    for r in records('solver_runs.csv'):
        runs[r['fleet'], int(r['tolerance']), r['method']][r['query']].append(float(r['ms']))
    roster = []
    for fleet in fleets:
        for budget in (0, 1):
            costs = {}
            for method in METHODS:
                samples = runs[fleet['fleet'], budget, method]
                assert len(samples) == 16 and all(len(v) == 5 for v in samples.values())
                setup = float(fleet['common_ms'])
                if method != 'direct':
                    setup += float(fleet['interval_ms' if method == 'interval' else 'conditional_ms'])
                costs[method] = mean(median(v) for v in samples.values()) + setup / 16
            for method in METHODS[1:]:
                roster.append({'anchor': fleet['first'], 'fleet': fleet['fleet'], 'budget': budget,
                               'method': method, 'direct_ms': costs['direct'], 'method_ms': costs[method],
                               'difference_ms': costs[method] - costs['direct']})
    intervals = []
    for budget, method in product((0, 1), METHODS[1:]):
        by_anchor = defaultdict(list)
        for r in roster:
            if r['budget'] == budget and r['method'] == method:
                by_anchor[r['anchor']].append(r['difference_ms'])
        assert len(by_anchor) == 4 and all(len(v) == 3 for v in by_anchor.values())
        differences = [mean(v) for v in by_anchor.values()]
        # Enumerate the whole bootstrap distribution of four equally weighted clusters.
        bootstrap = [mean(sample) for sample in product(differences, repeat=4)]
        percentiles = quantiles(bootstrap, n=40, method='inclusive')
        row = {'budget': budget, 'method': method, 'mean_delta_ms': mean(differences),
               'p025_ms': percentiles[0], 'p975_ms': percentiles[-1]}
        intervals.append(row)
        print(f"budget {budget} {method}: {row['mean_delta_ms']:+.2f} ms "
              f"[{row['p025_ms']:+.2f}, {row['p975_ms']:+.2f}]")
    if args.output:
        write(args.output / 'timing_by_roster.csv', roster)
        write(args.output / 'timing_intervals.csv', intervals)


if __name__ == '__main__':
    main()
