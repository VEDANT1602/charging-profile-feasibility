# When screening charging commitments costs more than solving them

**Vedant Thaker**  
Preprint · 30 November 2026

## Abstract

Should a dispatcher screen a batch of charging offers or go straight to the integer solver? I compared those choices on 192 constructed offers across twelve workplace-derived rosters of 20 to 100 sessions. Direct scheduling took 7.37 ms per exact offer. A parity-conditioned screen caught 30 of 59 infeasible offers, yet the screened pipeline took 8.17 ms. The paired increase was 0.79 ms per offer (95% bootstrap interval 0.66 to 1.02 ms, resampling the four source-date anchors). Adding a continuous relaxation caught 55 of 59 and took 9.30 ms. An independent solver agreed on all 384 decisions under the exact and one-transfer contracts. At an eight-hour horizon and sixteen offers per roster, direct dispatch was the faster choice on average.

## The missing start time

Two schedules in Figure 1 offer the same total energy. They differ only in the last two slots, where one delivers two then four units and the other delivers four then two. Their average offers three in both. Every entry of that average is an integer, and the power profile lies in the fleet's continuous relaxation. All 192 joint choices of device starts miss it. A customer who could move one energy quantum from slot 1 to slot 5 could accept the repair in the bottom row. A customer who needs the power in slot 1 could not.

![Two deliverable profiles, their undeliverable mean, and a nearest repair](figure.png)

Figure 1. Four devices can deliver either profile A or B. The offered profile is their slotwise mean. The final row is a closest deliverable profile in energy moved. Slots are indexed from zero and each cell gives power in quanta.

I chose the commitment as the unit of analysis because scheduling cost can change very little when the delivered profile changes by a slot. Chen and Qin [1] and Davoudi, Chen and Qin [2] show how to recover a low-cost, implementable schedule after relaxing non-preemptive starts. A customer who has already agreed to a particular profile asks for a different guarantee. The schedule needs to match the agreed profile within the buyer's tolerance.

An operator could test the bid cheaply, then ask for starts only if the test passes. The four-device example lets us count exactly where such a screen fails. The workplace rosters put a price on using it: the test must save more solver time than it takes to build its table and check all sixteen offers.

## Feasible averages and deliverable offers

Divide the day into T equal slots. A device draws rated power p for d consecutive slots after one of its admissible starts. Its starts form a contiguous window. Write F for the set of aggregate profiles obtained by choosing one start per device. The continuous relaxation divides each device's unit start weight among its allowed times. The resulting aggregate region is the convex hull of F. Multiplying the per-device mixing weights gives a distribution on complete schedules with that mean. Taking the marginals of any distribution on complete schedules gives valid mixing weights in the other direction.

Which description of flexibility works depends on the device. Barot and Taylor approximate sums of polytopic load sets [3]. Mukhi, Loho and Abate give an exact description for resources with generalized polymatroid structure [4]. Taheri and colleagues label aggregate schedules under nonconvex device models and fit a compact operating region [5]. Here a device's alternative traces are known. For any subset of time slots, the sum of the individual minimum energies is a sharp lower bound for that subset, and the sum of their maxima is a sharp upper bound. The choices attaining the bounds for different subsets may be incompatible.

One special case has an exact continuous test. Suppose every device draws one unit and has exactly two consecutive starts. Delaying a start from s to s+1 removes one unit at s and adds one at s+d. Make this change a directed edge from s to s+d. Relative to choosing all the early starts, fractional commitments correspond to node balances of flows with unit edge capacities. The directed incidence matrix is totally unimodular, so integer balances that admit a fractional flow also admit an integral flow [6]. Each edge flow then selects an early or a late start. This gives a positive control for any fleet size.

## Tightening interval bounds with parity

A slot test enforces fixed total energy and each slot's individual lower and upper bounds. An interval test also checks every consecutive interval. A stronger continuous test checks the entire convex hull. A graph offers a cheap discrete test when ratings are one or two. Connect slots s and s+d whenever a unit-rated device could delay its start one step from s. That move preserves the total on its connected component. Any move by a two-unit device changes a component total by an even amount. A deliverable profile must therefore match the parity of each component's total in the all-early schedule.

The conditioned test keeps more detail. A signature records the parity of every slot, so (0, 2, 1, 3) has signature (0, 0, 1, 1). Start with the all-zero signature and zero energy. For each trace of the next device, take the bitwise exclusive-or of its signature with each stored signature and add its interval energies to the stored extrema. When several transitions arrive at a signature, keep the smallest and largest energy on each interval. A proposed profile must have an attainable signature and respect all the bounds stored for it.

The empty schedule initializes the table. Every subsequent schedule extends a shorter one by one admissible trace, so the stored extrema are exact for each signature and interval. Different intervals can reach their extrema on different schedules. A profile can therefore survive every interval check and still be undeliverable. With D devices, at most A starts per device, K = T(T+1)/2 intervals and at most R reachable signatures per layer, a sparse update takes O(D × A × R × K) operations and O(R × K) memory. The tested code allocates all 2^T signatures. Eight slots require 256 rows. Moving to sixteen would require 65,536 rows before accounting for the extra intervals. These experiments give no timing evidence for a finer grid.

## Exact counts on small fleets

The first experiment used four devices on six slots. I paired the same 24 seeded window and duration draws across unit ratings and mixed ratings (one, one, two and two) for each of two window types. A device had either exactly two starts or three to four starts. Durations ranged from one to three slots, and release was uniform among positions fitting all starts and completions. A separate group of 12 five-device fleets used seven slots, ratings one, one, two, two and two, durations one to four, and two or three possible starts. Across all 108 fleets I tested every integer profile within the slot bounds at the required total energy. The 66,801 fleet–profile pairs were checked against exhaustive start choices and against an independent start-variable linear program for continuous feasibility.

Table 1. Accepted profiles, pooled within each group. Subtract the last row to obtain false accepts. Each column uses the same offers for every test.

| Screen | Two starts, unit | Two starts, mixed | Wide, unit | Wide, mixed | Five devices |
|---|---:|---:|---:|---:|---:|
| Slot and energy | 582 | 1,517 | 9,287 | 41,670 | 13,745 |
| Intervals | 488 | 1,203 | 7,520 | 33,184 | 11,542 |
| Intervals + graph parity | 408 | 444 | 7,520 | 20,701 | 3,494 |
| All slot subsets | 348 | 755 | 2,140 | 7,715 | 3,353 |
| Continuous hull | 348 | 755 | 1,747 | 6,073 | 3,088 |
| Hull + graph parity | 348 | 364 | 1,747 | 4,122 | 1,157 |
| Conditioned intervals | 348 | 406 | 3,149 | 8,494 | 2,378 |
| Hull + conditioned intervals | 348 | 360 | 1,744 | 2,860 | 1,020 |
| Deliverable | 348 | 360 | 1,744 | 2,713 | 1,002 |

The flow argument predicts the first column. Raising two device ratings on those same windows created 395 infeasible integer points in the hull. In the wide mixed group, the conditioned test and the hull together removed 3,213 of 3,360 such points. Of the 147 that survived both screens, 134 could be repaired by moving one unit of energy between slots and 13 required two. Figure 1 is one of the 134. In the five-device group the two tests together left 18 false accepts out of 2,086, all one unit from a deliverable profile. No necessary-condition screen can reject a feasible offer under its own model. The quantity of interest is how many infeasible offers it catches.

## Workplace sessions as dispatch requests

The second experiment starts from the National Renewable Energy Laboratory's Workplace Charging Data, distributed by the Open Energy Data Initiative [7]. Its data dictionary distinguishes when the vehicle connected and disconnected from when power actually flowed. It also records delivered energy and the maximum charging power, with nominal 3.3 and 6.6 kW levels [8]. These observations anchor the availability windows and approximate ratings. Non-preemptive rectangular charging is a scheduling assumption.

The Oak Ridge mirror contained 40,972 records. Of these, 30,276 (73.9%) lacked a required, parseable field. I retained positive delivered energy and measured peak power within 0.5 kW of 3.3 or 6.6 kW, excluded overnight or reversed intervals, and intersected each plug window with 08:00–16:00 on the reported local clock. I divided delivered kWh by nominal kW and rounded to the nearest hour, with ties rounded up. Only positive durations that fitted whole hours in the plug window remained. The 7,950 retained sessions (19.4% of the source records) span 615 dates. Modeled energy differed from measured energy by 1.26 kWh on average in absolute value. Each 3.3-kW quantum supplies 3.3 kWh in an hour.

Thirty-three dates contained at least 50 retained sessions. Four anchor dates at equally spaced mid-quantiles of this list supplied the rosters. On each anchor date I sampled same-day fleets of 20 and 50 without replacement. No date contained 100 retained sessions; the maximum was 64. For 100, I pooled dates with eligible sessions starting at the anchor. Each such pool drew on two or three dates spanning two to five calendar days. I then sampled 100 and superposed their clock hours on one artificial workday. The four anchors fell between October 2019 and January 2020. Sizes from the same anchor can reuse sessions. The largest fleets are a load-size stress test, not observations of 100 simultaneous customers.

For each of the 12 rosters I generated four offers from each of four families. The first draws a legal start uniformly for every session. The second averages two schedules that differ in the start of one two-unit device, producing an integer midpoint. The third begins at a minimum-cost schedule under random slot rankings before mixing with an alternative start of a two-unit device. The fourth allocates the correct total energy in random slot order within slot bounds. In each slot it draws uniformly from values that leave enough remaining capacity. The last procedure and the midpoint constructions define deliberate stress cases. They give no estimate of how often customers submit such bids.

## Timing an exact dispatch decision

The direct mixed-integer linear program (MILP) groups sessions with identical release, duration, rating and start window. Its integer variables count the sessions in each group assigned to each start. For a group with multiplicity g, its start counts sum to g. Their weighted rectangular traces must reproduce the proposed total power in every hour. This grouping removes unnecessary distinctions between identical sessions and gives the direct solver the same physical constraints as individual binary starts.

I considered two contracts. The first requires equality in every hour. The second preserves total energy and permits total positive excess above the proposed profile of at most one power quantum summed over the hours. With integer powers and one-hour slots, the second contract permits moving one 3.3-kWh quantum from any one hour to another, irrespective of separation. Equivalently, half the sum of absolute slot deviations may be at most one. The MILP uses a nonnegative excess variable for each slot and a bound on their sum. For a tolerated offer, an interval screen examines the proposed profile and every nonnegative profile one transfer away. Rejection requires every one to fail. The optional LP then tests the continuous tolerance region once. Passing both tests means the MILP still has to find an implementable schedule.

Four pipelines use the same integer backend. The four variants are direct MILP, ordinary intervals before MILP, conditioned intervals before MILP, and conditioned intervals followed by a continuous start-variable LP before MILP. In the last pipeline, the LP and interval tests can admit different repairs under tolerance, making their combined rejection a sufficient test of impossibility only. The workplace-roster LP uses start weights directly. It never enumerates a fleet's hull.

I used the HiGHS backend in SciPy 1.11.2 on a Windows Intel CPU, with one solver thread, a warm-up solve and a one-second limit per solver invocation [9]. Any valid integral incumbent counts as a feasible schedule after checking its group counts, starts and aggregate power. A limit without a witness or proof counts as unresolved. For each query, budget and fleet I timed five repetitions in shuffled pipeline order. I took the median wall time per query, then averaged over queries. For each fleet I also timed three independent constructions of the common grouped model and of each screen from its individual device traces. Each pipeline pays the median of its required setup costs once per batch of 16 offers at a given budget. Offer generation, writing output and independent verification are outside the clock. The LP-plus-MILP pipeline can spend a solver limit at each stage.

Two offers exposed a problem in the archived SciPy 1.11.2 build, which identifies its HiGHS backend as 1.2.0. With presolve on, individual binary starts rejected one exact 100-session offer, and grouped starts rejected one 50-session offer under tolerance. Each has an explicit schedule. Turning presolve off recovered both. A six-session reduction of the second case permits just 432 start combinations, five of which meet the contract. The old presolver rejects it. HiGHS 1.16.0 solves both original cases with presolve on and off. With presolve on it also agrees on all 384 grouped decisions. The archived timing measurements use the old build with presolve disabled in every arm.

## Solver time and contract tolerance

The 192 offers yielded 59 rejections under exact delivery and 44 under the one-transfer contract. Ordinary intervals caught 12 and 10 before integer dispatch. Conditioned intervals caught 30 and 11. Adding the continuous LP raised those counts to 55 and 44. I checked the complete decisions with a second solver, COIN-OR CBC 2.10.3 [10]. Its model assigns binary start choices to individual sessions and uses separate per-hour surplus and deficit indicators. CBC agreed on all 103 infeasible decisions and returned schedules for the other 281. Each returned schedule was reconstructed from its starts and checked against the contract. No final decision timed out.

Direct dispatch took 7.37 ms per exact offer (Table 2). Ordinary intervals added 0.04 ms on average, conditioned intervals added 0.79 ms, and adding the LP to the conditioned test cost 1.93 ms over direct dispatch. Those differences use the unrounded timings. The twenty-session group did favor the conditioned screen on the exact contract, at 5.08 ms versus 5.47 ms. The larger fleets reversed that result. With one transfer allowed, the four means were 7.76, 8.25, 9.23 and 10.29 ms per offer.

Table 2. Mean milliseconds per offer, including setup spread across 16 offers per fleet. Each size and budget covers 64 offers on four rosters. The last column tests conditioned intervals and the LP before invoking the MILP.

| Sessions | Repair budget | Direct MILP | Intervals + MILP | Conditioned + MILP | Conditioned + LP + MILP |
|---:|---:|---:|---:|---:|---:|
| 20 | 0 | 5.47 | 5.58 | 5.08 | 5.69 |
| 50 | 0 | 9.97 | 9.76 | 10.91 | 12.10 |
| 100 | 0 | 6.68 | 6.89 | 8.51 | 10.12 |
| 20 | 1 | 5.66 | 6.03 | 6.31 | 7.48 |
| 50 | 1 | 9.04 | 9.39 | 10.45 | 11.36 |
| 100 | 1 | 8.60 | 9.32 | 10.94 | 12.02 |

I paired the pipelines on each of the twelve rosters. For uncertainty I resampled the four source-date anchors, keeping the three rosters drawn from each anchor’s overlapping source pools together with their offers and repetitions. The 256 ordered draws give a 95% percentile bootstrap interval of 0.66 to 1.02 ms for the conditioned screen’s added cost per exact bid. For ordinary intervals it spans −0.10 to 0.19 ms. With one transfer, the conditioned screen added 1.47 ms (1.24 to 1.64). The four anchors were selected from busy dates. These intervals describe sensitivity to their composition on this machine, and give little information about a new site.

Of 48 random-start midpoints, two failed exact delivery. Of 48 midpoints seeded from low-cost schedules, eleven failed. One transfer repaired all thirteen. These bids were averages made by shifting only one two-unit device. In 65 of the 96 midpoint offers, a generating schedule was exactly one transfer away. That accounted for twelve of the thirteen failed exact bids. For the thirteenth, either parent was two transfers away, so the one-transfer repair had to use a different schedule. The slot-box offers were less forgiving: 46 of 48 failed exact delivery and 44 still failed with a transfer. Every one of the 48 offers made from legal starts passed both contracts.

## Choosing the acceptance rule

For the workload in Table 2, I would send an exact hourly offer directly to the integer solver. Building the conditioned table took a median 3.53 ms for twenty sessions and 29.18 ms for a hundred. Sixteen offers were too few to recover the cost on average. The screen did reject offers that the continuous relaxation admitted, as the enumeration shows. Whether that pruning pays at longer horizons or on harder integer models remains unmeasured.

The workplace replay uses one campus dataset, a restricted set of busy dates, complete cases and an hourly approximation to charging. Tapering, controlled charging, losses and charger-sharing constraints would alter the feasible set. A bid with a penalty for delay needs a distance-sensitive tolerance. A plausible next deployment test would keep the original power traces at finer resolution and use a real sequence of bids with its contractual tolerance and fleet turnover. The reported timing results describe this eight-hour dispatch problem and this solver configuration.

## Replication materials and authorship

The artifact includes every timed run, each roster and offer, and the archived and CBC witness schedules. The timing script rebuilds the paired roster differences and their bootstrap intervals. The presolve script replays the two full cases, and the six-session example can run independently of the dataset. Derived session counts retain the source’s CC BY 4.0 attribution.

I am the sole author. I designed the study and interpreted the results. I used OpenAI Codex to help develop the methods, write and run the analysis code, and draft the manuscript. A local Qwen2.5 model suggested line edits to an earlier draft.

## References

[1] M. Chen and J. Qin. Scheduling and Pricing Non-Preemptive Electric Loads: A Convex Approach. IEEE Conference on Decision and Control, 2022. https://engineering.purdue.edu/people/junjie.qin.1/ECC22Extended.pdf

[2] M. Davoudi, M. Chen and J. Qin. Nonpreemptive Scheduling of Flexible Loads in Smart Grids via Convex Optimization. IEEE Transactions on Control of Network Systems, 2025. https://arxiv.org/abs/2503.04909

[3] S. Barot and J. A. Taylor. A Concise, Approximate Representation of a Collection of Loads Described by Polytopes. International Journal of Electrical Power & Energy Systems, 2017. https://arxiv.org/abs/1412.0939

[4] K. Mukhi, G. Loho and A. Abate. Exact Characterization of Aggregate Flexibility via Generalized Polymatroids. Author preprint, 2025. https://arxiv.org/abs/2503.23458

[5] S. Taheri, V. Kekatos, H. Veeramachaneni and B. Zhang. Data-Driven Modeling of Aggregate Flexibility Under Uncertain and Non-Convex Device Models. IEEE Transactions on Smart Grid, 2022. https://engineering.purdue.edu/~kekatos/papers/TSG2022a.pdf

[6] M. Uetz. Total Unimodularity and Matchings. Discrete Optimization, Lecture 6, University of Twente, 2010. https://marcuetz.personalweb.utwente.nl/do/DO_Lecture6.pdf

[7] C. Neuman, A. Meintz and M. Jun. Workplace Charging Data. National Renewable Energy Laboratory, Open Energy Data Initiative, 2022. https://data.openei.org/submissions/8237

[8] C. Neuman, A. Meintz and M. Jun. Workplace Charging Data Collection and Behavior. NREL/TP-5400-77515, 2021. https://www.govinfo.gov/content/pkg/GOVPUB-E9-PURL-gpo184523/pdf/GOVPUB-E9-PURL-gpo184523.pdf

[9] SciPy developers. scipy.optimize.milp. SciPy 1.11.2 API reference, 2023. https://docs.scipy.org/doc/scipy-1.11.2/reference/generated/scipy.optimize.milp.html

[10] COIN-OR Cbc developers. COIN-OR Branch-and-Cut solver. The independent audit used CBC 2.10.3 distributed with PuLP 3.3.0. https://github.com/coin-or/Cbc
