# When screening charging commitments costs more than solving them

**Vedant Thaker · Independent preprint · 30 November 2026**

Would a dispatcher with sixteen offers on the same eight-hour roster save time by screening each one before calling the integer solver? On these twelve rosters of 20 to 100 sessions, direct dispatch was faster on average. [Read the preprint](manuscript.pdf) · [Read the manuscript source](manuscript.md)

![Two deliverable profiles, an undeliverable average, and a feasible repair](figure.png)

## Results

- **Small fleets.** Exhaustive enumeration supplies the exact feasible sets for 108 fleets and 66,801 fleet–profile pairs. In the mixed-rating, wide-window group, adding parity-conditioned interval bounds to the continuous relaxation cut false accepts from 3,360 to 147. [Counts](results.csv) · [Counterexamples](witnesses.json)
- **Workplace-derived fleets.** Twelve rosters of 20, 50 or 100 charging sessions supplied 192 offers. With exact delivery, 59 were infeasible. Allowing one 3.3-kWh energy transfer reduced that count to 44. The largest rosters combine sessions observed on different dates. [Roster construction](prepare_sessions.py) · [Source counts](session_provenance.json) · [Offers](solver_queries.csv)
- **Solver time.** The conditioned screen caught 30 of 59 impossible exact offers. Adding the continuous relaxation caught 55 of 59. Direct dispatch averaged 7.37 ms per exact offer, compared with 8.17 ms with the conditioned screen. The paired difference was +0.79 ms per offer, calculated before rounding. Resampling the four selected date anchors gave a 95% percentile interval of +0.66 to +1.02 ms. The three rosters at each anchor draw on overlapping source pools. [Timing records](solver_runs.csv) · [Roster differences](timing_by_roster.csv) · [Intervals](timing_intervals.csv)
- **Midpoint construction.** Among the thirteen midpoint offers that failed exact delivery, twelve already had a generating schedule one transfer away. The thirteenth needed a different schedule for its one-transfer repair. [Generator replay](check_midpoints.py)
- **Decision check.** Under the two contracts, COIN-OR CBC agreed with the archived solver on all 103 infeasible decisions and returned valid schedules for the other 281. [CBC decisions and individual start times](cbc_decisions.csv) · [Independent model](check_cbc.py)

## Reproduce the study

The archived benchmark used Python 3.11.9, NumPy 1.26.0 and SciPy 1.11.2 with one solver thread. Install Matplotlib to rebuild the figure. From the repository root, run the following commands in a compatible Python environment.

```sh
python -m pip install numpy==1.26.0 scipy==1.11.2 matplotlib pulp==3.3.0 highspy==1.16.0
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

Write a fresh timing run into a separate directory, then validate its decisions. The benchmark times four pipelines, with five repetitions per offer and contract. It records 7,680 pipeline runs.

```sh
python solver_benchmark.py --output fresh-timings
python verify_benchmark.py --input fresh-timings --independent
```

## Where the sessions came from

Christopher Neuman, Andrew Meintz and Myungsoo Jun released the NREL workplace charging data under CC BY 4.0. This repository distributes derived counts by date and modeled load characteristics. From 40,972 source rows, 7,950 sessions met the availability, power and hourly-grid conditions. The 100-session rosters superpose observations from two or three dates onto one artificial workday. The manuscript describes the sampling, energy rounding and limits of this construction. [Original data and license](https://data.openei.org/submissions/8237) · [Oak Ridge mirror](https://ornl.opendatasoft.com/explore/assets/workplace-charging-data/) · [Derived counts](session_counts.csv)

To reconstruct the derived counts from the Oak Ridge CSV export, run `python prepare_sessions.py --source path/to/export.csv`. The archive records the input SHA-256 in the provenance file.

## Intended venue

IEEE Transactions on Smart Grid covers demand response and electric-vehicle integration. The paper addresses the customer-side feasibility of an hourly charging commitment. [Publisher's scope](https://ieee-pes.org/publications/transactions-on-smart-grid/)

[Download the latest preprint](https://github.com/VEDANT1602/charging-profile-feasibility/releases/latest)
