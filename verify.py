"""Check the archive by direct schedules, parity grouping and a separate LP."""

import argparse
import csv
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from run import METHODS, evaluate

ROOT = Path(__file__).resolve().parent


def alternative_matrix(jobs, horizon):
    blocks, assignments = [], []
    for j, (release, duration, starts, power) in enumerate(jobs):
        choices = []
        for s in range(release, release + starts):
            choices.append(tuple(power * int(s <= t < s + duration) for t in range(horizon)))
            assignments.append(j)
        blocks.append(choices)
    cols = np.asarray([option for choices in blocks for option in choices]).T
    unit_rows = np.equal.outer(np.arange(len(jobs)), assignments).astype(int)
    matrix = np.vstack([unit_rows, cols])
    return blocks, matrix


def independent_conditional(candidates, feasible):
    horizon = feasible.shape[1]
    directions = np.array([[int(i <= t < j) for t in range(horizon)]
                           for i in range(horizon) for j in range(i + 1, horizon + 1)])
    powers = 2 ** np.arange(horizon)
    keys = (candidates % 2) @ powers
    exact_keys = (feasible % 2) @ powers
    accepted = np.zeros(len(candidates), dtype=bool)
    for key in np.unique(exact_keys):
        direct = feasible[exact_keys == key] @ directions.T
        selected = keys == key
        proposals = candidates[selected] @ directions.T
        accepted[selected] = ((proposals >= direct.min(axis=0)) & (proposals <= direct.max(axis=0))).all(axis=1)
    return accepted


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all-lp", action="store_true", help="solve a start-variable LP for all 66,801 offers")
    args = parser.parse_args()
    witnesses = json.loads((ROOT / "witnesses.json").read_text(encoding="utf-8"))
    records = list(csv.DictReader((ROOT / "results.csv").read_text(encoding="utf-8").splitlines()))
    assert len(records) == 108
    checked_witnesses = set()
    lp_count = 0
    candidate_count = 0
    for record in records:
        jobs = json.loads(record["jobs"])
        horizon = 7 if record["windows"] == "transfer" else 6
        candidates, masks = evaluate(jobs, horizon)
        candidate_count += len(candidates)
        assert all(int(masks[name].sum()) == int(record[name]) for name in METHODS)
        choices, matrix = alternative_matrix(jobs, horizon)
        unique = {tuple(map(sum, zip(*schedule))) for schedule in itertools.product(*choices)}
        feasible = np.asarray(sorted(unique))
        exact = np.array([tuple(row) in unique for row in candidates])
        assert np.array_equal(exact, masks["exact"])
        assert np.array_equal(independent_conditional(candidates, feasible), masks["conditional"])
        for name in ("hull", "hull_conditional"):
            false = candidates[masks[name] & ~exact]
            moves = [int(abs(feasible - row).sum(axis=1).min() // 2) for row in false]
            assert moves.count(1) == int(record[name + "_one_move"])
            assert max(moves, default=0) == int(record[name + "_max_moves"])
        if record["power"] == "unit" and record["windows"] == "two":
            assert np.array_equal(exact, masks["hull"])
        for label, w in witnesses.items():
            if jobs != w["jobs"] or int(record["seed"]) != w["seed"] or record["power"] != w["power"]:
                continue
            target = np.asarray(w["profile"])
            assert tuple(w["nearest"]) in unique
            assert abs(feasible - target).sum(axis=1).min() == 2 * w["moved_quanta"]
            assert abs(np.asarray(w["nearest"]) - target).sum() == 2 * w["moved_quanta"]
            idx = np.flatnonzero((candidates == target).all(axis=1)).item()
            assert masks["hull"][idx] and not exact[idx]
            if label == "caught_by_parity":
                assert not masks["hull_parity"][idx]
            elif label == "passes_parity":
                assert masks["hull_parity"][idx]
            elif label == "passes_conditional":
                assert masks["hull_conditional"][idx]
            else:
                raise AssertionError(f"Unknown witness {label}")
            checked_witnesses.add(label)
        if args.all_lp:
            checks = range(len(candidates))
        else:
            # Probe both sides of every distinct joint classification observed.
            categories = np.stack([masks[name] for name in METHODS], axis=1)
            _, first = np.unique(categories, axis=0, return_index=True)
            checks = sorted(set(first) | {len(candidates) - 1})
        for idx in checks:
            rhs = np.r_[np.ones(len(jobs)), candidates[idx]]
            solution = linprog(np.zeros(matrix.shape[1]), A_eq=matrix, b_eq=rhs,
                               bounds=(0, 1), method="highs")
            assert solution.status in (0, 2), solution.message
            assert solution.success == masks["hull"][idx], (record["seed"], candidates[idx])
            lp_count += 1
    assert candidate_count == 66801
    assert checked_witnesses == {"caught_by_parity", "passes_parity", "passes_conditional"}
    print(f"Verified {len(records)} fleets, {candidate_count} offers, {lp_count} independent LPs and {len(witnesses)} witnesses.")


if __name__ == "__main__":
    main()
