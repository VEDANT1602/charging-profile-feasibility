"""Replay the two versioned presolve cases on the archived SciPy and modern HiGHS."""

import argparse
import csv
import json
import warnings
from pathlib import Path
from unittest.mock import patch

import numpy as np
import scipy
from scipy.optimize import milp

import solver_benchmark
import verify_benchmark


HERE = Path(__file__).resolve().parent


def capture_model(case):
    # Reuse the precise row and column order passed to the historical solver.
    jobs = [tuple(j) for j in case['jobs_sorted']]
    offer = np.asarray(case['proposed'], dtype=int)
    budget = case['tolerance']
    class Captured(Exception):
        pass
    def capture(cost, **data):
        raise Captured(cost, data)
    try:
        if case['earlier_rejecting_formulation_with_presolve'].startswith('individual'):
            with patch.object(verify_benchmark, 'milp', capture):
                verify_benchmark.alternate_model(jobs, offer, budget)
        else:
            with patch.object(solver_benchmark, 'milp', capture):
                solver_benchmark.Dispatch(jobs).solve(offer, budget, True)
    except Captured as result:
        return result.args
    raise RuntimeError('Solver call was not captured')


def modern(model, presolve, export):
    import highspy
    cost, data = model
    bounds, rows = data['bounds'], data['constraints']
    matrix = rows.A.tocsc()
    lp = highspy.HighsLp()
    lp.num_row_, lp.num_col_ = matrix.shape
    lp.col_cost_, lp.col_lower_, lp.col_upper_ = cost, bounds.lb, bounds.ub
    lp.row_lower_, lp.row_upper_ = rows.lb, rows.ub
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = matrix.indptr, matrix.indices, matrix.data
    lp.integrality_ = [highspy.HighsVarType.kInteger if v else highspy.HighsVarType.kContinuous
                       for v in data['integrality']]
    solver = highspy.Highs()
    solver.setOptionValue('output_flag', False)
    solver.setOptionValue('threads', 1)
    solver.setOptionValue('presolve', 'on' if presolve else 'off')
    assert solver.passModel(lp) == highspy.HighsStatus.kOk
    if export:
        assert solver.writeModel(str(export)) != highspy.HighsStatus.kError
    assert solver.run() == highspy.HighsStatus.kOk
    return solver.version(), solver.modelStatusToString(solver.getModelStatus())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--modern', action='store_true', help='also replay using highspy')
    parser.add_argument('--export', type=Path, help='export the two models as MPS when using --modern')
    parser.add_argument('--all-grouped', action='store_true', help='compare current presolve-enabled HiGHS with all archived direct decisions')
    args = parser.parse_args()
    cases = json.loads((HERE / 'solver_regression.json').read_bytes())
    for case in cases:
        cost, data = capture_model(case)
        for presolve in (True, False):
            options = dict(data['options'], presolve=presolve, time_limit=60)
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', message='Unrecognized options detected.*', category=RuntimeWarning)
                result = milp(cost, **dict(data, options=options))
            print(f"{case['query']} presolve={presolve} scipy={scipy.__version__} status={result.status} {result.message}")
            if args.modern:
                path = args.export / (case['query'] + '.mps') if args.export and presolve else None
                version, status = modern((cost, data), presolve, path)
                print(f"{case['query']} presolve={presolve} highspy={version} status={status}")
    if args.all_grouped:
        def rows(name):
            with (HERE / name).open(encoding='utf-8', newline='') as stream:
                return list(csv.DictReader(stream))
        fleets = {r['fleet']: json.loads(r['jobs']) for r in rows('solver_fleets.csv')}
        direct = {(r['query'], int(r['tolerance'])): r['status'] for r in rows('solver_runs.csv')
                  if r['method'] == 'direct' and r['repeat'] == '0'}
        checked = 0
        for query in rows('solver_queries.csv'):
            for budget in (0, 1):
                case = {'jobs_sorted': fleets[query['fleet']], 'proposed': list(map(int, query['target'].split())),
                        'tolerance': budget, 'earlier_rejecting_formulation_with_presolve': 'grouped'}
                version, status = modern(capture_model(case), True, None)
                expected = {'feasible': 'Optimal', 'infeasible': 'Infeasible'}[direct[query['query'], budget]]
                assert status == expected, (query['query'], budget, status, expected)
                checked += 1
        assert checked == len(direct) == 384
        print(f'HiGHS {version} with presolve enabled agreed with all 384 archived decisions.')


if __name__ == '__main__':
    main()
