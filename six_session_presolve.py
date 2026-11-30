"""Self-contained charging example for the presolver in SciPy 1.11.2. Python 3.11."""

from itertools import product
import warnings

import numpy as np
import scipy
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix


# release hour, duration, number of possible starts, charging power
JOBS = [(0, 2, 3, 1), (2, 1, 6, 2), (3, 2, 2, 1),
        (3, 2, 3, 2), (5, 2, 2, 1), (6, 1, 2, 2)]
TARGET = np.array([0, 1, 1, 4, 4, 1, 3, 0])


def delivered(starts):
    loads = np.zeros(8, dtype=int)
    for start, (release, duration, count, power) in zip(starts, JOBS):
        assert release <= start < release + count
        loads[start:start + duration] += power
    return loads


def main():
    options = [range(r, r+n) for r, _, n, _ in JOBS]
    feasible = [s for s in product(*options) if abs(delivered(s) - TARGET).sum() <= 2]
    assert (2, 4, 3, 3, 5, 6) in feasible
    print('Legal schedules within one energy transfer:', len(feasible))

    columns = []
    for j, (release, duration, count, power) in enumerate(JOBS):
        for s in range(release, release + count):
            col = np.zeros(len(JOBS) + 9)
            col[j] = 1
            col[len(JOBS) + s:len(JOBS) + s + duration] = power
            columns.append(col)
    n = len(columns)
    for hour in range(8):
        slack = np.zeros(len(JOBS) + 9)
        slack[len(JOBS) + hour] = -1
        slack[-1] = 1
        columns.append(slack)
    matrix = csc_matrix(np.column_stack(columns))
    rows = LinearConstraint(matrix, np.r_[np.ones(len(JOBS)), np.full(9, -np.inf)],
                            np.r_[np.ones(len(JOBS)), TARGET, 1])
    for presolve in (True, False):
        with warnings.catch_warnings():
            warnings.filterwarnings('ignore', message='Unrecognized options detected.*', category=RuntimeWarning)
            answer = milp(np.zeros(n + 8), integrality=np.r_[np.ones(n), np.zeros(8)],
                          bounds=Bounds(np.zeros(n + 8), np.ones(n + 8)), constraints=rows,
                          options={'threads': 1, 'presolve': presolve, 'random_seed': 0})
        print(f'SciPy {scipy.__version__}, presolve={presolve}, status={answer.status}: {answer.message}')


if __name__ == '__main__':
    main()
