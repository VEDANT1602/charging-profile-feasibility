# Screening versus direct dispatch for sixteen offers on eight-hour charging rosters

**Vedant Thaker · Independent preprint · 30 November 2026**

On twelve eight-hour charging rosters, direct integer dispatch with HiGHS 1.16.0 averaged 23.16 ms per exact offer. A parity-conditioned screen followed by the same solver averaged 24.57 ms. Each roster received sixteen offers. [Read the preprint](manuscript.pdf) · [Read the manuscript source](manuscript.md)

![Two deliverable profiles, an undeliverable average, and a feasible repair](figure.png)

## Results

- **Small fleets.** Exhaustive enumeration supplies the exact feasible sets for 108 fleets and 66,801 fleet–profile pairs. In the mixed-rating, wide-window group, adding parity-conditioned interval bounds to the continuous relaxation cut false accepts from 3,360 to 147. [Counts](results.csv) · [Counterexamples](witnesses.json)
- **Workplace-derived fleets.** Twelve rosters of 20, 50 or 100 charging sessions supplied 192 offers. With exact delivery, 59 were infeasible. Allowing one 3.3-kWh energy transfer reduced that count to 44. The largest rosters combine sessions observed on different dates. [Roster construction](prepare_sessions.py) · [Source counts](session_provenance.json) · [Offers](solver_queries.csv)
- **Current solver time.** With presolve enabled, the conditioned screen was slower at sixteen exact offers on 8 of 12 rosters in the primary run and 9 in a second process. Under the primary fixed-mix projection, pooled break-even occurred at an estimated 45 offers per roster. [First-run clocks](highs_1_16/solver_runs.csv) · [Repeat clocks](highs_1_16_repeat/solver_runs.csv) · [All roster differences and crossings](highs_1_16/roster_costs.csv) · [Pooled estimates](highs_1_16/pooled_costs.csv)
- **Midpoint construction.** Among the thirteen midpoint offers that failed exact delivery, twelve already had a generating schedule one transfer away. The thirteenth needed a different schedule for its one-transfer repair. [Generator replay](check_midpoints.py)
- **Decision check.** Under the two contracts, COIN-OR CBC agreed with the archived solver on all 103 infeasible decisions and returned valid schedules for the other 281. [CBC decisions and individual start times](cbc_decisions.csv) · [Independent model](check_cbc.py)

## Reproduce the study

The current benchmark uses Python 3.11, native highspy 1.16.0 with presolve on, and one HiGHS thread. Both archived runs used `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1`. Set these environment variables to `1` before running a fresh timing process. The original comparison used SciPy 1.11.2 with bundled HiGHS 1.2.0 and presolve off.

```sh
python -m pip install numpy==1.26.0 scipy==1.11.2 matplotlib pulp==3.3.0 highspy==1.16.0
python current_benchmark.py --smoke
python analyze_current.py highs_1_16
python analyze_current.py highs_1_16_repeat
python run.py
python verify.py --all-lp
python make_figure.py
python verify_benchmark.py --independent
python check_cbc.py
python check_timing.py
python check_midpoints.py
python six_session_presolve.py
python check_presolve.py --modern --all-grouped
python solver_benchmark.py --smoke
```

The HiGHS audit reconstructs each archived schedule and checks the formulation with individual binary starts. The separate CBC audit builds its model from the rosters and offers, reconstructs the starts in each feasible solution, and compares the statuses with archived direct dispatch. It uses the CBC executable distributed with PuLP 3.3.0 (CBC 2.10.3 in the Windows run). `check_cbc.py --output PATH` writes a fresh decision table. Alternate legal start choices can reproduce the same commitment. `check_timing.py --output DIRECTORY` writes fresh per-roster differences and the six percentile intervals. [Archived HiGHS starts](solver_witnesses.json)

## Two historical presolve discrepancies

In the archived SciPy 1.11.2 build (solver banner HiGHS 1.2.0), presolve returned infeasible for two offers with checkable legal starts. Disabling presolve recovered both. The latest tested release, HiGHS 1.16.0, accepted both original cases with presolve on and off. With presolve enabled it also agreed on all 384 grouped decisions. A similar symptom was reported previously for another input in SciPy. These observations do not identify which change corrected the charging cases. [Full cases and witnesses](solver_regression.json) · [Version replay](check_presolve.py) · [Earlier SciPy report](https://github.com/scipy/scipy/issues/18907)

The smaller standalone example reduces the 50-session input to six sessions and needs only NumPy and SciPy. It exhaustively enumerates 432 schedules, finds five meeting the offer, and prints the old solver's status with presolve on and off. [Six-session example](six_session_presolve.py)

For a fresh current timing run, choose a new output directory. The two published current runs used the same offers, rosters, four randomized pipelines and five repetitions per contract. The analyzer checks every current decision against CBC and reconstructs every feasible schedule. `--write` adds per-roster and pooled CSVs. A blank break-even count denotes nonpositive online saving. The full-cycle count rounds up to whole repetitions of the sixteen-offer mix.

```sh
python current_benchmark.py --output fresh-current
python analyze_current.py fresh-current --write
```

The earlier SciPy-based timings are preserved in the repository root. `python solver_benchmark.py --output fresh-legacy` reruns that comparison. [Legacy timing archive](solver_runs.csv) · [Legacy roster differences](timing_by_roster.csv)

## Where the sessions came from

Christopher Neuman, Andrew Meintz and Myungsoo Jun released the NREL workplace charging data under CC BY 4.0. This repository distributes derived counts by date and modeled load characteristics. From 40,972 source rows, 7,950 sessions met the availability, power and hourly-grid conditions. The 100-session rosters superpose observations from two or three dates onto one artificial workday. The manuscript describes the sampling, energy rounding and limits of this construction. [Original data and license](https://data.openei.org/submissions/8237) · [Oak Ridge mirror](https://ornl.opendatasoft.com/explore/assets/workplace-charging-data/) · [Derived counts](session_counts.csv)

To reconstruct the derived counts from the Oak Ridge CSV export, run `python prepare_sessions.py --source path/to/export.csv`. The archive records the input SHA-256 in the provenance file.

## Intended venue

IEEE Transactions on Smart Grid covers demand response and electric-vehicle integration. The paper addresses the customer-side feasibility of an hourly charging commitment. [Publisher's scope](https://ieee-pes.org/publications/transactions-on-smart-grid/)

[Download the latest preprint](https://github.com/VEDANT1602/charging-profile-feasibility/releases/latest)
