# Which aggregate charging profiles can a fleet deliver?

Research and artifact maintainer: Vedant Thaker.

If several devices can move their start times but must run to completion, a feasible average power profile may be impossible to deliver in a particular dispatch. This study tests exact delivery, one proposed integer profile at a time. It pairs a continuous start-time relaxation with a dynamic program that keeps separate interval bounds for different patterns of odd and even slot loads. [Read the paper (PDF)](manuscript.pdf) · [Download for Purdue University](https://github.com/VEDANT1602/charging-profile-feasibility/releases/download/working-paper-v1.1/Purdue_University_Junjie_Qin_Charging_Profile_Feasibility_Vedant_Thaker.pdf) · [Manuscript text](manuscript.md)

![Four-device example comparing two feasible power profiles, their mean and one repair](figure.png)

## Findings

On 24 mixed-rating, wide-window four-device fleets, the continuous relaxation accepted 6,073 profiles. Exhaustive schedules delivered 2,713. The combined screen rejected 3,213 of the 3,360 extra profiles and kept all 2,713 deliverable offers. Of the 147 remaining errors, 134 could be repaired by moving one energy quantum between slots. On 12 separate five-device fleets, the combined screen left 18 of 2,086 errors.

The result concerns exact commitments on short simulated horizons with known device parameters and quantized ratings. The 66,801 evaluated fleet–profile pairs exhaust the integer proposals inside each fleet's slot bounds at its required total energy. An actual bidding process would put different probabilities on those profiles. The study measures neither grid hosting capacity nor runtime savings against a production solver.

## Relation to prior work

The device model follows Chen and Qin's non-preemptive scheduling work and its extension by Davoudi, Chen and Qin. Their cost-based relaxation and rounding results motivate a question about the deliverability of a *specified* profile. Gu, Chen and Qin's flexible-connection study provides the interconnection application. Telemetry, data-center operations and feeder constraints remain outside this experiment. [Scheduling model](https://engineering.purdue.edu/people/junjie.qin.1/ECC22Extended.pdf) · [Extended scheduling study](https://arxiv.org/abs/2503.04909) · [Flexible connection](https://arxiv.org/abs/2510.11476)

The intended venue is the **ACM International Conference on Future and Sustainable Energy Systems (e-Energy 2027), Control and energy systems track**. Short-horizon flexibility modeling and commitment verification are the relevant topics. The broader research connection is Junjie Qin's work at Purdue on power and energy systems, including flexible integration of large loads. [Conference](https://energy.acm.org/conferences/eenergy/2027/) · [Purdue research](https://engineering.purdue.edu/people/junjie.qin.1/research.html) · [Recruiting post](https://www.linkedin.com/posts/junjie-qin-aa6b0048_as-ai-agents-are-quickly-redefining-how-we-share-7531755695977795585-GRJ6/)

## Reproduce

From the artifact directory, use Python 3.11 or a compatible version. The recorded run used Python 3.11.9, NumPy 1.26.0, SciPy 1.11.2 and Matplotlib 3.7.3. All inputs are generated locally from the fixed seeds. No private or external dataset is required.

~~~sh
python -m pip install -r requirements.txt
python run.py
python verify.py
~~~

The standard check enumerates every joint start by Cartesian product, compares the dynamic program against the direct per-signature bounds on every candidate, and checks nearest-profile repair distances. It also solves a separate start-weight linear program for representatives of every observed screen classification in each fleet (718 solves). To repeat the independent continuous check for all 66,801 proposals, run the following command.

~~~sh
python verify.py --all-lp
~~~

Rebuild Figure 1 with the optional plotting dependency.

~~~sh
python -m pip install -r requirements-plot.txt
python make_figure.py
~~~

## Files and measures

| File | Contents |
|---|---|
| [run.py](run.py) | Generates the paired fleets and transfer study, evaluates all screens and writes the results. |
| [results.csv](results.csv) | One row per fleet, with seed, exact device parameters, counts by screen and one-quantum repair statistics. |
| [witnesses.json](witnesses.json) | Three integer profiles accepted by the continuous relaxation, with exact fleet and nearest deliverable repair. |
| [verify.py](verify.py) | Independent Cartesian-product schedules, interval extrema, repair distances and fractional-start LP checks. |
| [make_figure.py](make_figure.py) | Reconstructs the illustrated counterexample from the witness and chooses a pair of attainable profiles with the promised midpoint. |

The device tuple gives release, duration, number of consecutive allowed starts and rated power. Slots are zero-based. The end of a device's run is exclusive. The CSV columns `slot`, `interval`, `interval_parity`, `subset`, `hull`, `hull_parity`, `conditional`, `hull_conditional` and `exact` count **accepted** profiles. Subtract `exact` from any screen count to recover its false accepts. The `one_move` and `max_moves` columns use half the minimum sum of absolute slot differences to an attainable profile, evaluated only over the screen's false accepts. A zero maximum means there were no false accepts.
