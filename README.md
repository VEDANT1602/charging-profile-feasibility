# Verifying aggregate charging commitments before dispatch

**Vedant Thaker · Independent preprint · 30 November 2026**

A fleet sometimes offers a charging profile that is the average of two legal schedules, even though no set of device starts can produce it. This study compares exact integer dispatch with tests that screen a proposed profile before dispatch. [Read the preprint](manuscript.pdf) · [Read the manuscript source](manuscript.md)

![Two deliverable profiles, an undeliverable average, and a feasible repair](figure.png)

## Results

- **Small fleets.** Exhaustive enumeration supplies the exact feasible sets for 108 fleets and 66,801 fleet–profile pairs. In the mixed-rating, wide-window group, adding parity-conditioned interval bounds to the continuous relaxation cut false accepts from 3,360 to 147. [Counts](results.csv) · [Counterexamples](witnesses.json)
- **Workplace-derived fleets.** Twelve rosters of 20, 50 or 100 charging sessions supplied 192 offers. With exact delivery, 59 were infeasible. Allowing one 3.3-kWh energy transfer reduced that count to 44. The largest rosters combine sessions observed on different dates. [Roster construction](prepare_sessions.py) · [Source counts](session_provenance.json) · [Offers](solver_queries.csv)
- **Solver time.** The conditioned screen rejected 30 of the 59 impossible exact offers before solving the integer model. Direct dispatch still averaged 7.37 ms per exact offer, compared with 8.17 ms with the screen. These archived means include setup spread across 16 offers per fleet under each contract. Timing varies by machine and workload. [Timing records](solver_runs.csv) · [Solver environment](solver_environment.json)

## Reproduce the study

The archived benchmark used Python 3.11.9, NumPy 1.26.0 and SciPy 1.11.2 with one solver thread. Install Matplotlib to rebuild the figure. From the repository root, run the following commands in a compatible Python environment.

```sh
python -m pip install numpy==1.26.0 scipy==1.11.2 matplotlib
python run.py
python verify.py --all-lp
python make_figure.py
python verify_benchmark.py --independent
python solver_benchmark.py --smoke
```

The independent audit reconstructs all 281 feasible schedules and checks all 384 offer–contract decisions with an individual-session binary formulation. Both formulations use HiGHS. Two saved cases contain valid starts for proposals that an earlier presolve-enabled configuration rejected. The final comparison disables presolve in each arm. [Regression cases](solver_regression.json) · [Feasible schedules](solver_witnesses.json)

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
