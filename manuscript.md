# Which aggregate charging profiles can a fleet deliver?

**Vedant Thaker**  
Working paper · 30 November 2026

## Abstract

A device that can start at several times may still need uninterrupted power once it starts. Mixing its possible starts in a linear program can produce a slot-by-slot commitment that the fleet cannot deliver. The devices in this experiment draw either one or two units of power. A dynamic program groups attainable profiles by the slots in which demand is odd and computes the minimum and maximum energy for each interval within each group. Across 24 synthetic four-device fleets with mixed ratings and three or four possible starts per device, the continuous relaxation admitted 6,073 integer profiles, of which 3,360 were infeasible. Intersecting the relaxation with these parity-conditioned bounds ruled out 3,213 and retained every feasible profile. In a separate five-device evaluation, 18 of 2,086 false accepts survived the combined screen. Most failures were close to feasible. On the mixed four-device fleets with wide start windows, moving one energy quantum between slots would repair 3,231 of the 3,360 infeasible profiles. These counts cover every candidate on the finite grid and assume an exact delivery commitment. A contract that permits small deviations changes which offers the fleet can honor.

## 1. A commitment before dispatch

Suppose an aggregator offers one unit of demand in each of two slots. Its only appliance draws two units for one slot and can start in either. Giving each schedule half the weight produces the promised profile. The meter, however, will read zero then two or two then zero. The promise satisfies the total energy requirement, both slot limits and every interval limit. The appliance still has no start time that will deliver it.

Chen and Qin [1] and Davoudi, Chen and Qin [2] study loads with flexible starts and fixed operating profiles. They optimize a fleet objective and recover implementable schedules with guarantees on cost. For a customer who has already agreed to a particular aggregate profile, a nearby schedule with a similar cost can still breach the agreement. Each device needs a start time that implements the promise. Given only the proposed profile and the device specifications, which promises can an aggregator rule out before dispatch? I compare several screens on a finite set of offers, including a dynamic program that tightens interval bounds using odd and even slot loads. Exhaustive enumeration provides a schedule-level check on every profile the screens accept.

Flexible grid connections pose a related question. Gu, Chen and Qin study how occasional shifts or curtailments affect the hosting capacity of distribution feeders [3]. A request to shift consumption raises a question on the customer's side of the connection. Can the load deliver the requested profile? I examine that question at the customer boundary, leaving feeder behavior, annual intervention budgets and data-center workloads outside the model.

## 2. What the relaxation retains

Divide the horizon into T equal slots. For each device, specify its release slot, consecutive admissible starting slots, duration in slots and integer power rating. Once it starts, it draws its rated power for the entire duration. A joint schedule selects one start per device. Summing their power traces slot by slot gives the aggregate profile. Let F denote the finite set of distinct profiles. Several schedules can yield the same member of F.

The continuous relaxation lets each device divide a unit of weight among its admissible starts. Its aggregate feasible region is the convex hull of F. For any choice of mixing weights, multiplying the weights for the devices' selected starts gives a distribution on complete schedules whose mean is the required aggregate. Conversely, any mixture of complete schedules yields valid per-device mixing weights through its marginals. An integer point in the hull can thus be the average of several schedules, even if no one schedule produces it.

Previous descriptions of aggregate flexibility depend on what each device can do. Barot and Taylor give an outer description of the sum of polytopic load sets [4]. Mukhi, Loho and Abate derive exact aggregate descriptions for devices with a particular energy-storage structure [5]. Taheri and colleagues start with schedules labeled feasible or infeasible under nonconvex device models and approximate the fleet's flexibility [6]. Here each device supplies a list of admissible starts. Every screen tests a necessary condition for membership in F. Failing any one of them rules out the exact commitment.

There is one case in which the continuous test settles the question. Suppose every device draws one unit and has exactly two consecutive possible starts. Delaying a device of duration d from slot s to s+1 removes one unit at s and adds one at s+d. Represent that change by a directed edge from s to s+d. Take the all-early schedule as the starting point. A fractional commitment then gives the node balances of a flow with unit edge capacities. The directed incidence matrix is totally unimodular [7]. With integer node balances and capacities, any balances that admit a fractional flow therefore also admit an integral one. Each edge then selects either the early or the late start. The two-start, unit-power group thus serves as a positive control with an analytical answer for every fleet size.

## 3. Interval bounds conditional on slot parity

The slot screen checks daily energy and the minimum and maximum load attainable in each slot. The interval screen also checks the energy over every consecutive interval. The all-subset screen extends those energy bounds to every subset of slots. For any single subset, adding the per-device minima and maxima gives exact bounds. Start choices that attain a bound on one subset can be incompatible with choices required on another. The hull screen tests the full continuous relaxation. The benchmark code builds the hull from enumerated schedules. A separate linear program in device starts checks hull membership directly for every tested profile.

A simpler graph test keeps only parity information. Connect slots s and s+d whenever a unit-rated device of duration d can delay its start one slot from s. Such a delay preserves the total on each connected component. A two-unit device can change a component total only by an even amount. For every feasible profile, the total on each component must therefore agree modulo two with the corresponding total in the all-early schedule. This inexpensive check keeps all feasible vectors while discarding the size and direction of individual changes.

The proposed screen keeps a separate set of interval limits for each attainable pattern of odd and even slot loads. For instance, (0, 2, 1, 3) has signature (0, 0, 1, 1). Start with zero energy and the all-zero signature. For each possible trace of the next device, combine its parity signature with each stored signature using bitwise exclusive-or. Add the trace's interval totals to the stored interval minima and maxima. When several transitions lead to the same signature, keep the smallest minimum and largest maximum for each interval. To pass, a proposed profile must have a reachable signature and fall within all the interval bounds for that signature. The screen can run alone or alongside the hull test.

For a fixed signature, the recurrence finds the exact extrema on each interval. This holds for the empty schedule. At the next step, every schedule extends an earlier one by one admissible trace, and taking extrema over all those extensions proves the induction step. A profile can still pass by meeting bounds drawn from different schedules. Let D be the device count, A the maximum number of starts per device, K = T(T+1)/2 the number of intervals and R an upper bound on the reachable signatures in any layer. The calculation takes O(D × A × R × K) arithmetic operations and O(R × K) working memory. Because the worst-case signature count grows exponentially in T, the intended use is a short commitment.

## 4. An experiment with complete ground truth

The main experiment pairs two mixes of power ratings with two kinds of start window. Each fleet has four devices and six slots. Either all four ratings are one or the ratings are one, one, two and two. I sampled durations uniformly from one to three slots. In a short window each device has two consecutive possible starts. In a wide window, the device has three or four possible starts, sampled uniformly. Each release is drawn uniformly from the positions that leave room for every allowed start and completion. For each window type, 24 seeded draws of durations and windows are shared by both power mixes. The experiment fits no parameters. A separate transfer group contains 12 new five-device fleets on seven slots. Their ratings are one, one, two, two and two, their durations range from one to four, and each device has two or three possible starts.

For each fleet I consider every integer profile that has the required total energy and lies within the slot bounds. To check deliverability I enumerate every joint choice of starts and count each resulting profile once. The full comparison includes 66,801 fleet–profile pairs across 108 fleet instances. Pooling counts gives more weight to fleets with larger feasible regions, so I also report per-fleet errors for the main mixed-rating, wide-window group. These frequencies describe the generated fleets and their possible proposals. Estimating operational failure probabilities would require a model of which profiles customers bid.

## 5. Which offers survive?

Table 1 gives the total number of accepted profiles for each group. Within a column, every screen sees the same proposals. Subtracting the last row from a screen's count gives its false accepts. “Conditional” refers to the dynamic program with parity-conditioned interval bounds.

| Screen | Two starts, unit | Two starts, mixed | Wide, unit | Wide, mixed | Transfer |
|---|---:|---:|---:|---:|---:|
| Slot and energy | 582 | 1,517 | 9,287 | 41,670 | 13,745 |
| Intervals | 488 | 1,203 | 7,520 | 33,184 | 11,542 |
| Intervals + graph parity | 408 | 444 | 7,520 | 20,701 | 3,494 |
| All subsets | 348 | 755 | 2,140 | 7,715 | 3,353 |
| Continuous hull | 348 | 755 | 1,747 | 6,073 | 3,088 |
| Hull + graph parity | 348 | 364 | 1,747 | 4,122 | 1,157 |
| Conditional | 348 | 406 | 3,149 | 8,494 | 2,378 |
| Hull + conditional | 348 | 360 | 1,744 | 2,860 | 1,020 |
| Deliverable | 348 | 360 | 1,744 | 2,713 | 1,002 |

As the flow argument predicts, all 348 profiles admitted by the hull in the unit-power, two-start group were deliverable. Raising two device ratings on the same 24 sets of windows and durations left 395 infeasible profiles in the hull. Graph parity ruled out 391. Combining the hull with the conditioned bounds removed the remaining four. With longer start windows, even unit-power fleets could have infeasible integer points in the hull. Two fleets accounted for three such points.

Mixed ratings with wide windows produced the largest gap. The hull accepted 3,360 infeasible proposals, or 55.33% of the 6,073 it admitted. Graph parity reduced the false accepts to 1,409. Adding the conditioned intervals to the hull left 147, eliminating 95.625% of the original errors. The 147 made up 5.14% of all proposals the combined screen accepted. Giving each of the 24 fleets equal weight lowered the mean false share to 4.35%. Fifteen fleets had at least one error left, and the highest false share for an individual fleet was 23.94%. On its own the conditioned screen admitted more profiles than the hull. Combining the two let each rule out profiles that the other admitted.

In the five-device transfer group the combined screen cut the false accepts from 2,086 to 18. Two of the 12 fleets accounted for all 18. To measure the size of an error, I take half the minimum sum of absolute slot differences between the proposed profile and a deliverable one. One unit of repair moves one energy quantum between two slots, however far apart. In the mixed-rating, wide-window group, one unit sufficed for 3,231 of the 3,360 hull errors. The other 129 required two units. Among the 147 errors that survived the combined screen, 134 required one unit and 13 required two. All 18 residual errors in the transfer group took one. The metric gives short and long shifts equal weight and assigns neither a monetary cost.

Consider one of the four-device fleets for which an error survived. In (release, duration, number of starts, power) order its devices are (0,3,4,1), (0,1,3,1), (0,3,4,2) and (2,1,4,2). The proposal (0,2,1,3,3,3) lies in the hull and satisfies every conditioned bound. None of the 192 joint choices of starts implements it. Figure 1 shows two deliverable profiles whose average is the exact promise. A nearest repair moves one energy quantum from slot 1 to slot 5. If the contract fixes the load at slot 1, the customer must reject that repair.

![An undeliverable integer commitment, two schedules whose mean matches it, and a nearest repair](figure.png)

Figure 1. Rows A and B show two deliverable aggregate profiles. Their average in each of the six slots gives the promised profile. The bottom row shows one repair the four devices can deliver. Cell values are power quanta.

## 6. Use and limits

For an exact commitment, a failed screen is enough to stop the feasibility check. For any profile that passes, the aggregator still needs device starts that reproduce it. If deviations are negotiable, the parties can agree on slot tolerances or a repair budget. The nearest-profile counts show how much difference one movable unit makes. Agreement on daily energy alone leaves open which slot would have to change.

The experiment assumes small fleets, synchronized clocks, exact quantized power levels and advance knowledge of every load. Charging losses, tapering, interruptions, uncertain departures and network constraints would change what the fleet can deliver. Keeping the fleets small makes exhaustive verification practical. Whether screening saves time over solving an integer program directly remains open. A further test would use observed device availability and power traces, compare an integer feasibility solver with and without screening, and vary contractual tolerances for timing and power. The evidence here supports screening exact, short-horizon commitments for fleets where discrete device ratings matter.

## Reproducibility

The companion artifact contains every fleet description, the per-fleet counts and three infeasible profiles with their nearest repairs. Python, NumPy and SciPy reproduce the enumeration. An independent check takes the Cartesian product of the device choices and recomputes the conditional bounds from the resulting feasible vectors. The verification script can also solve a separate start-variable linear program for every proposed profile. The artifact contains both the data and the source code.

## Author contributions and writing assistance

Vedant Thaker designed the study and analyzed the results. He selected the research directions and supplied the brief and writing references. OpenAI Codex assisted with the methods, code, literature review and drafting. A local Qwen2.5 model suggested language edits throughout the manuscript.

## References

[1] M. Chen and J. Qin. Scheduling and Pricing Non-Preemptive Electric Loads: A Convex Approach. IEEE Conference on Decision and Control, 2022. https://engineering.purdue.edu/people/junjie.qin.1/ECC22Extended.pdf

[2] M. Davoudi, M. Chen and J. Qin. Nonpreemptive Scheduling of Flexible Loads in Smart Grids via Convex Optimization. IEEE Transactions on Control of Network Systems, 2025. https://arxiv.org/abs/2503.04909

[3] N. Gu, G. Chen and J. Qin. The Role of Flexible Connection in Accelerating Load Interconnection in Distribution Networks. Hawaii International Conference on System Sciences, 2026. https://arxiv.org/abs/2510.11476

[4] S. Barot and J. A. Taylor. A Concise, Approximate Representation of a Collection of Loads Described by Polytopes. International Journal of Electrical Power & Energy Systems, 2017. https://arxiv.org/abs/1412.0939

[5] K. Mukhi, G. Loho and A. Abate. Exact Characterization of Aggregate Flexibility via Generalized Polymatroids. Author preprint, 2025. https://arxiv.org/abs/2503.23458

[6] S. Taheri, V. Kekatos, H. Veeramachaneni and B. Zhang. Data-Driven Modeling of Aggregate Flexibility Under Uncertain and Non-Convex Device Models. IEEE Transactions on Smart Grid, 2022. https://engineering.purdue.edu/~kekatos/papers/TSG2022a.pdf

[7] M. Uetz. Total Unimodularity and Matchings. Discrete Optimization, Lecture 6, University of Twente, 2010. https://marcuetz.personalweb.utwente.nl/do/DO_Lecture6.pdf
