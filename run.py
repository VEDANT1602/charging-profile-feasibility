"""Enumerate finite flexibility offers. All times are zero-indexed half-open slots."""

import csv
import itertools
import json
import random
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull, cKDTree

ROOT = Path(__file__).resolve().parent
HORIZON = 6
FLEETS = 24
BASE_SEED = 20261130
METHODS = ("slot", "interval", "interval_parity", "subset", "hull", "hull_parity",
           "conditional", "hull_conditional", "exact")


def fleet(power_group, window_group, seed):
    generator = random.Random(seed)
    jobs = []
    for j in range(4):
        duration = generator.randint(1, 3)
        # Use the same durations, windows and device order in both power groups.
        starts = 2 if window_group == "two" else generator.randint(3, min(4, HORIZON - duration + 1))
        release = generator.randrange(HORIZON - duration - starts + 2)
        power = 1 if power_group == "unit" or j < 2 else 2
        jobs.append((release, duration, starts, power))
    return jobs


def transfer_fleet(seed):
    generator = random.Random(seed)
    jobs = []
    for power in (1, 1, 2, 2, 2):
        duration = generator.randint(1, 4)
        starts = generator.randint(2, 3)
        release = generator.randrange(7 - duration - starts + 2)
        jobs.append((release, duration, starts, power))
    return jobs


def alternatives(jobs, horizon):
    out = []
    for release, duration, starts, power in jobs:
        rows = np.zeros((starts, horizon), dtype=int)
        for offset in range(starts):
            rows[offset, release + offset:release + offset + duration] = power
        out.append(rows)
    return out


def realizations(options):
    traces = np.zeros((1, options[0].shape[1]), dtype=int)
    for rows in options:
        traces = np.unique((traces[:, None, :] + rows[None, :, :]).reshape(-1, rows.shape[1]), axis=0)
    return traces


def candidates(lower, upper, energy):
    """Integer traces within each slot bound and with exactly the requested energy."""
    def expand(prefix, t, remaining):
        if t == len(lower) - 1:
            if lower[t] <= remaining <= upper[t]:
                yield prefix + (remaining,)
            return
        smallest = max(lower[t], remaining - suffix_hi[t + 1])
        largest = min(upper[t], remaining - suffix_lo[t + 1])
        for value in range(smallest, largest + 1):
            yield from expand(prefix + (value,), t + 1, remaining - value)

    suffix_lo = np.cumsum(lower[::-1])[::-1]
    suffix_hi = np.cumsum(upper[::-1])[::-1]
    return np.asarray(list(expand((), 0, energy)), dtype=int)


def supports(cand, options, directions):
    # Extremize independently per device, without using the enumerated oracle.
    bounds = [row @ directions.T for row in options]
    lo = sum(x.min(axis=0) for x in bounds)
    hi = sum(x.max(axis=0) for x in bounds)
    values = cand @ directions.T
    return ((lo <= values) & (values <= hi)).all(axis=1)


def conditional_supports(cand, options, directions):
    """Propagate exact minimum/maximum directional energy per parity signature."""
    horizon = cand.shape[1]
    bits = 2 ** np.arange(horizon)
    zero = np.zeros(len(directions), dtype=int)
    bounds = {0: (zero, zero)}
    for choices in options:
        next_bounds = {}
        for row in choices:
            contribution = directions @ row
            row_key = int((row % 2) @ bits)
            for key, (lo, hi) in bounds.items():
                new_key = key ^ row_key
                low, high = lo + contribution, hi + contribution
                if new_key in next_bounds:
                    old_low, old_high = next_bounds[new_key]
                    low, high = np.minimum(low, old_low), np.maximum(high, old_high)
                next_bounds[new_key] = low, high
        bounds = next_bounds
    keys = (cand % 2) @ bits
    valid = np.zeros(len(cand), dtype=bool)
    for key, (lo, hi) in bounds.items():
        selected = keys == key
        values = cand[selected] @ directions.T
        valid[selected] = ((lo <= values) & (values <= hi)).all(axis=1)
    return valid


def components(jobs, horizon, unit_only):
    neighbours = [set() for _ in range(horizon)]
    for release, duration, starts, power in jobs:
        if unit_only and power != 1:
            continue
        for s in range(release, release + starts - 1):
            neighbours[s].add(s + duration)
            neighbours[s + duration].add(s)
    unseen = set(range(horizon))
    groups = []
    while unseen:
        stack = [min(unseen)]
        visited = set()
        while stack:
            node = stack.pop()
            if node not in visited:
                visited.add(node)
                stack.extend(neighbours[node] - visited)
        groups.append(sorted(visited))
        unseen.difference_update(visited)
    return groups


def parity_check(cand, jobs, first):
    delta = cand - first
    valid = np.ones(len(cand), dtype=bool)
    for part in components(jobs, len(first), unit_only=True):
        valid &= delta[:, part].sum(axis=1) % 2 == 0
    return valid


def hull_check(cand, feasible):
    """Halfspaces in the affine span; equivalent to fractional start feasibility."""
    origin = feasible[0]
    diffs = feasible - origin
    _, singular, directions = np.linalg.svd(diffs, full_matrices=False)
    rank = (singular > 1e-9).sum()
    basis = directions[:rank].T
    projected = (cand - origin) @ basis
    valid = (np.abs(cand - origin - projected @ basis.T) <= 1e-7).all(axis=1)
    if rank == 0:
        return valid
    reduced = diffs @ basis
    if rank == 1:
        return valid & (projected[:, 0] >= reduced.min() - 1e-7) & (projected[:, 0] <= reduced.max() + 1e-7)
    # Qhull triangulates faces. Deduplicating normalized equations saves memory.
    equations = np.unique(ConvexHull(reduced).equations.round(10), axis=0)
    for start in range(0, len(equations), 40):
        block = equations[start:start + 40]
        valid &= ((projected @ block[:, :-1].T + block[:, -1]) <= 1e-7).all(axis=1)
    return valid


def evaluate(jobs, horizon=HORIZON):
    options = alternatives(jobs, horizon)
    feasible = realizations(options)
    lower = sum(rows.min(axis=0) for rows in options)
    upper = sum(rows.max(axis=0) for rows in options)
    cand = candidates(lower, upper, feasible[0].sum())
    axes = np.arange(horizon)
    intervals = np.asarray([(i <= axes) & (axes < j) for i in range(horizon) for j in range(i + 1, horizon + 1)], dtype=int)
    # Complements are equivalent given the fixed energy. Use subsets containing slot 0.
    subsets = np.asarray([(1,) + bits for bits in itertools.product((0, 1), repeat=horizon - 1)])
    exact_set = set(map(tuple, feasible.tolist()))
    exact = np.array([tuple(row) in exact_set for row in cand.tolist()])
    interval = supports(cand, options, intervals)
    parity = parity_check(cand, jobs, sum(rows[0] for rows in options))
    hull = hull_check(cand, feasible)
    conditional = conditional_supports(cand, options, intervals)
    masks = dict(slot=np.ones(len(cand), dtype=bool), interval=interval,
                 interval_parity=interval & parity, subset=supports(cand, options, subsets),
                 hull=hull, hull_parity=hull & parity, conditional=conditional,
                 hull_conditional=hull & conditional, exact=exact)
    assert all(mask[exact].all() for mask in masks.values())
    assert np.all(~hull | masks["subset"]) and np.all(~masks["subset"] | interval)
    assert np.all(~conditional | masks["interval_parity"])
    return cand, masks


def row_metrics(candidates_array, masks):
    metrics = {m: int(masks[m].sum()) for m in METHODS}
    tree = cKDTree(candidates_array[masks["exact"]])
    for name in ("hull", "hull_conditional"):
        false = candidates_array[masks[name] & ~masks["exact"]]
        distances = tree.query(false, p=1)[0].astype(int) // 2 if len(false) else np.zeros(0, dtype=int)
        metrics[name + "_one_move"] = int((distances == 1).sum())
        metrics[name + "_max_moves"] = int(distances.max(initial=0))
    return metrics


def main():
    rows, witnesses = [], {}
    for windows in ("two", "wide"):
        for i in range(FLEETS):
            seed = BASE_SEED + i + (1000 if windows == "wide" else 0)
            for power in ("unit", "mixed"):
                jobs = fleet(power, windows, seed)
                cand, masks = evaluate(jobs)
                record = {"power": power, "windows": windows, "seed": seed,
                          "jobs": json.dumps(jobs, separators=(",", ":"))}
                record.update(row_metrics(cand, masks))
                rows.append(record)
                for key, false in (("caught_by_parity", masks["hull"] & ~masks["hull_parity"]),
                                   ("passes_parity", masks["hull_parity"] & ~masks["exact"]),
                                   ("passes_conditional", masks["hull_conditional"] & ~masks["exact"])):
                    if key not in witnesses and false.any():
                        profile = cand[np.flatnonzero(false)[0]]
                        feasible = cand[masks["exact"]]
                        distance = abs(feasible - profile).sum(axis=1)
                        closest = int(np.argmin(distance))
                        witnesses[key] = dict(power=power, windows=windows, seed=seed, jobs=jobs,
                                              profile=profile.tolist(), nearest=feasible[closest].tolist(),
                                              moved_quanta=int(distance[closest] // 2))
    for i in range(12):
        seed = BASE_SEED + 2000 + i
        jobs = transfer_fleet(seed)
        cand, masks = evaluate(jobs, horizon=7)
        record = {"power": "three_double", "windows": "transfer", "seed": seed,
                  "jobs": json.dumps(jobs, separators=(",", ":"))}
        record.update(row_metrics(cand, masks))
        rows.append(record)
    with (ROOT / "results.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (ROOT / "witnesses.json").write_text(json.dumps(witnesses, indent=2) + "\n", encoding="utf-8")
    for windows in ("two", "wide"):
        for power in ("unit", "mixed"):
            group = [r for r in rows if r["windows"] == windows and r["power"] == power]
            print(windows, power, {m: sum(r[m] for r in group) for m in METHODS})
    transfer = [r for r in rows if r["windows"] == "transfer"]
    print("transfer", {m: sum(r[m] for r in transfer) for m in METHODS})


if __name__ == "__main__":
    main()
