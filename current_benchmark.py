"""Run the existing four-arm timing protocol using native HiGHS 1.16.0 with presolve."""

import argparse
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import highspy
import numpy as np

from solver_benchmark import Dispatch, LIMIT, T, perform


OPTIONS = {'output_flag': False, 'presolve': 'on', 'threads': 1, 'parallel': 'off',
           'random_seed': 0, 'time_limit': LIMIT}
OK = highspy.HighsStatus.kOk


class NativeDispatch(Dispatch):
    def __init__(self, jobs):
        super().__init__(jobs)
        self.options = highspy.HighsOptions()
        for key, value in OPTIONS.items():
            setattr(self.options, key, value)
        self.layouts = []
        for matrix in (self.exact, self.tolerant):
            rows, cols = matrix.shape
            slack = cols - len(self.cap)
            # Both delivery contracts allow at most one quantum of per-slot slack here.
            upper = np.r_[self.cap, np.ones(slack)].astype(float)
            integer = np.r_[np.ones(len(self.cap)), np.zeros(slack)].astype(np.int32)
            self.layouts.append((cols, rows, matrix.nnz, np.zeros(cols), upper, matrix.indptr,
                                 matrix.indices, matrix.data.astype(float), integer, np.zeros(cols, np.int32)))

    def solve(self, target, tolerance, integral):
        if tolerance not in (0, 1):
            raise ValueError('The archived contracts have budgets zero and one.')
        cols, rows, nnz, zeros, upper, starts, indexes, values, integer, real = self.layouts[tolerance]
        if tolerance:
            lower_rows = np.r_[self.multiplicity, np.full(T + 1, -np.inf)]
            upper_rows = np.r_[self.multiplicity, target, tolerance]
        else:
            lower_rows = upper_rows = np.r_[self.multiplicity, target]
        solver = highspy.Highs()
        assert solver.passOptions(self.options) == OK
        status = solver.passModel(cols, rows, nnz, int(highspy.MatrixFormat.kColwise),
                                  int(highspy.ObjSense.kMinimize), 0.0, zeros, zeros, upper,
                                  lower_rows, upper_rows, starts, indexes, values, integer if integral else real)
        if status != OK:
            raise RuntimeError(f'HiGHS rejected the input model: {status}')
        result = solver.run()
        status = solver.getModelStatus()
        if status == highspy.HighsModelStatus.kInfeasible:
            return 'infeasible', None
        if integral:
            sol = solver.getSolution()
            if sol.value_valid:
                x = np.asarray(sol.col_value[:len(self.cap)])
                witness = np.rint(x).astype(int)
                if (max(abs(x-witness)) < 1e-6 and np.all((witness >= 0) & (witness <= self.cap))
                        and np.array_equal(self.assign @ witness, self.multiplicity)
                        and abs(self.power @ witness - target).sum() <= 2*tolerance):
                    return 'feasible', witness.tolist()
        elif status == highspy.HighsModelStatus.kOptimal:
            return 'feasible', None
        if status == highspy.HighsModelStatus.kTimeLimit:
            return 'limit', None
        raise RuntimeError(f'Unexpected HiGHS result: {result}, {status}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--smoke', action='store_true', help='exercise four offers on the first 20-session roster')
    parser.add_argument('--output', type=Path, help='write a new, empty result directory')
    args = parser.parse_args()
    if not args.smoke and not args.output:
        parser.error('Supply a new or empty --output directory for a full run.')
    if args.output and args.output.exists() and any(args.output.iterdir()):
        parser.error('The output directory contains files. Choose a new directory.')
    probe = highspy.Highs()
    if probe.version() != '1.16.0':
        raise RuntimeError(f'This edition uses HiGHS 1.16.0; found {probe.version()}.')
    options = NativeDispatch([(0, 1, 2, 1)]).options
    assert probe.passOptions(options) == OK
    assert all(probe.getOptionValue(k) == (OK, v) for k, v in OPTIONS.items())
    settings = {'backend': 'highspy', 'highs': probe.version(), 'highs_build': probe.githash(),
                'solver_presolve': True, 'solver_options': OPTIONS, 'order_seed': 491,
                'started_utc': datetime.now(timezone.utc).isoformat(), 'logical_processors': os.cpu_count(),
                'math_threads': {key: os.environ.get(key) for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')},
                'clock': 'time.perf_counter_ns; elapsed milliseconds',
                'solver_reuse': 'grouped matrices reused per roster; fresh HiGHS instance per solve; no warm start'}
    if args.output:
        perform(args.output, args.smoke, NativeDispatch, settings)
    else:
        with tempfile.TemporaryDirectory() as temp:
            perform(Path(temp), True, NativeDispatch, settings)


if __name__ == '__main__':
    main()
