# Which aggregate charging profiles can a fleet deliver?

**Vedant Thaker**  
Working paper · 30 November 2026

## Abstract

A flexible load can offer several starting times and still need uninterrupted power once it starts. An aggregator that mixes those starting times in a linear program may promise a slot-by-slot profile that no schedule delivers. The devices in this experiment draw one or two units of power. A dynamic program records the least and greatest energy on each time interval, separately for each attainable vector of odd and even slot loads. Across 24 synthetic four-device fleets with mixed ratings and three or four possible starts per device, 3,360 of the 6,073 integer profiles in the continuous relaxation were infeasible. Intersecting that relaxation with the parity-conditioned bounds removed 3,213 of those profiles and retained every feasible one. A separate five-device evaluation left 18 false accepts out of 2,086. Most violations were small. On the four-device mixed fleets, 3,231 of the 3,360 infeasible profiles could be repaired by moving one energy quantum between slots. These counts measure exact delivery on a finite, fully enumerated grid. A contract that tolerates small deviations faces a different problem.

## 1. A commitment before dispatch

Suppose an aggregator promises one unit of demand in each of two slots. Its only appliance draws two units for one slot, and it can start in either. Half of each possible schedule produces the promised vector on paper. At dispatch time, the meter will read either zero then two, or two then zero. The total energy, both slot limits and every interval limit agree with the promise. What the aggregator lacks is a starting time that implements it.

This distinction matters in the setting studied by Chen and Qin [1] and Davoudi, Chen and Qin [2]. Their loads have flexible start times and fixed operating profiles. They optimize a fleet objective, then recover implementable schedules with guarantees on cost. If a customer has already agreed to a particular aggregate profile, a nearby schedule with a similar cost can still breach the agreement. Every device still needs a valid start time. Which impossible promises can we rule out before dispatch using only the aggregate profile and the device specifications? The contribution is a finite comparison of commitment screens, including a dynamic program that uses odd and even power counts to tighten interval limits. Every accepted profile can be checked against an exhaustive schedule oracle.

A related grid application is flexible connection. Gu, Chen and Qin evaluate how allowing occasional shifts or curtailments affects hosting capacity on distribution feeders [3]. Their intervention model motivates checking what a load can actually deliver after a shift request. The experiment here addresses a smaller question at the customer boundary. It models no feeder, year-long intervention budget or data-center workload.

## 2. What the relaxation retains

Let the horizon contain T equal slots. Each device has a release slot, a contiguous range of admissible starts, a duration in slots and an integer power rating. At a chosen start it draws its full rating for its full duration. A joint schedule chooses one start per device. Summing its device traces gives an aggregate power vector. Let F be the finite set of distinct vectors generated this way. The same vector can have several schedules.

In the continuous relaxation each device distributes a unit of weight among its admissible starts. Its aggregate feasible region is the convex hull of F. To see this, take the product of the devices' mixing weights. These products form a distribution on complete schedules with the required mean aggregate. Conversely, any mixture of complete schedules supplies valid per-device mixing weights through its marginals. An integer vector in the hull can therefore describe an average across schedules even when no single schedule realizes it.

The shape of the individual feasible set matters. Barot and Taylor construct an outer description for the sum of polytopic loads [4]. Mukhi, Loho and Abate obtain exact aggregate descriptions for devices with a particular energy-storage structure [5]. Taheri and colleagues approximate aggregate flexibility from schedules labeled feasible or infeasible under nonconvex device models [6]. Here the input is a list of device start alternatives. Each screen is a necessary condition for membership, so any failed test gives a reason to reject an exact commitment.

There is a useful case where the continuous test suffices. Suppose each device draws one unit and has exactly two consecutive possible starts. Moving its start from slot s to s+1 removes one unit at s and adds one at s+d, where d is its duration. Put a directed edge between these two slots. Relative to the all-early schedule, any fractional commitment is the node balance of a flow with edge capacities one. Integer node balances and integer capacities admit an integral flow whenever a fractional one exists, by integrality of the directed incidence matrix [7]. Each edge then encodes an early or late start. The unit-power, two-start fleet is an internal positive control with an analytical answer for every fleet size.

## 3. Interval bounds conditional on slot parity

Several simple screens express different information about a fleet. The slot screen enforces daily energy and the independently attainable minimum and maximum in each slot. The interval screen also enforces the minimum and maximum total over every consecutive interval. An all-subset screen does the same for every subset of slots. For any one subset, summing the per-device extrema gives its exact bounds. Several subsets can nevertheless require mutually incompatible choices. The hull screen uses the full continuous relaxation. For this benchmark the main code builds its convex hull from enumerated schedules. A separate start-variable linear program checks membership directly for every tested profile.

For comparison, a graph test tracks parity alone. Connect s and s+d whenever a unit-rated device can delay its start by one slot from s. On each connected component, such a delay preserves the sum. A two-unit device can change that sum only by an even amount. Every feasible commitment must therefore match the component sums of the all-early schedule modulo two. This cheap test preserves all feasible vectors, but it forgets the size and direction of each change.

The proposed screen retains the interval limits separately for each reachable slot-parity vector. For example, the signature of (0, 2, 1, 3) is (0, 0, 1, 1). Begin with the all-zero signature at zero energy. When adding a device trace, combine its parity signature with each stored signature by bitwise exclusive-or. Add its interval totals to the stored interval minima and maxima. If several transitions reach the same signature, take their coordinatewise minima and maxima. A proposed vector must have a reachable signature and satisfy every interval bound recorded for that signature. One can apply the test alone or together with the hull.

The recurrence computes the exact extremum for each signature and each interval. At the first step the empty schedule is exact. At every subsequent step any schedule consists of an earlier schedule and one admissible trace. Taking the extrema over these possibilities proves the claim by induction. Acceptance can still combine interval extrema from different schedules. With D devices, at most A start alternatives each, K = T(T+1)/2 intervals and R reachable signatures per layer, the update costs O(D × A × R × K) arithmetic operations and O(R × K) working memory. The worst-case signature count is exponential in T. This construction is intended for short commitments.

## 4. An experiment with complete ground truth

The main design crosses two power mixes with two window types. A fleet has four devices on six slots. Ratings are either all one, or one, one, two and two. Durations are sampled uniformly from one to three. In the short-window group each device has two consecutive possible starts. In the wide-window group it has three or four, sampled uniformly. The release is uniform among positions that contain every allowed start and completion. Each window group has 24 seeded geometries, with the same geometry used for both power mixes. No parameters are fitted. A separate transfer group has 12 new fleets, seven slots, five devices with ratings one, one, two, two and two, durations one through four and two or three possible starts.

For each fleet, the proposal universe contains every integer vector with the correct total energy inside the slot bounds. Enumeration counts a distinct profile once per fleet. I compare the screens against every joint start choice, deduplicating its resulting profile. This yields 66,801 fleet–profile pairs across 108 fleet instances. A count pooled across fleets weights fleets with larger feasible regions more heavily. I therefore also report per-fleet errors for the main mixed-rating wide-window condition. Frequencies describe these generated instances and this proposal universe. Reading them as operational failure probabilities would require a model of bids.

## 5. Which offers survive?

Table 1 gives the accepted profile count pooled within each group. Each column has the same set of proposals for every screen. A screen's false-accept count is its entry minus the final row. “Conditional” denotes the parity-conditioned interval dynamic program.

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

The continuous hull was exact for all 348 accepted unit-power, two-start offers, as predicted. Changing two ratings on the same 24 geometries produced 395 extra hull offers. Graph parity eliminated 391 of them, and the conditioned bounds caught the remaining four when applied with the hull. With longer windows, unit power alone no longer ensured exactness. Two fleets contributed three infeasible integer hull points.

The largest discrepancy occurred with mixed ratings and wide windows. The continuous hull accepted 3,360 infeasible proposals, 55.33% of all 6,073 it accepted. Graph parity reduced the error count to 1,409. Conditioned intervals combined with the hull reduced it to 147, removing 95.625% of the original errors. Those 147 were 5.14% of accepted proposals. Averaging the false share across the 24 fleets with equal weight gave 4.35%. Fifteen fleets still had at least one surviving error, and the worst fleet's share was 23.94%. The conditioned screen alone admitted more vectors than the hull. Their intersection gains information from both tests.

On the five-device transfer group the combined screen reduced 2,086 false accepts to 18. Two of its 12 fleets accounted for all 18. Distance puts these counts in perspective. Measure repair by half the minimum sum of absolute slot differences to a deliverable vector. One unit of repair shifts one energy quantum between slots at any separation. In the main mixed wide group 3,231 of the 3,360 hull errors required one unit of repair, and 129 required two. Among the 147 residual errors, 134 required one and 13 required two. All 18 transfer residuals needed one. The metric treats a long shift like a short one and assigns no monetary cost to either.

One surviving case has four devices. In (release, duration, number of starts, power) order they are (0,3,4,1), (0,1,3,1), (0,3,4,2) and (2,1,4,2). The proposal (0,2,1,3,3,3) passes the hull and every conditioned bound. Enumerating the 192 joint starts finds no implementation. Two deliverable profiles average to exactly the promised vector, as Figure 1 shows. A nearest deliverable repair shifts one energy quantum from slot 1 to slot 5. A contract that requires the original load at slot 1 would have to reject that repair.

![An undeliverable integer commitment, two schedules whose mean matches it, and a nearest repair](figure.png)

Figure 1. Rows A and B are attainable aggregate power profiles. The promise averages their six slot values. The bottom row gives an implementable repair for this four-device fleet. Cell values are power quanta.

## 6. Use and limits

For an exact offer, a failed screen can end a feasibility check early. A surviving profile still calls for device-level starts that reproduce the requested vector. A party able to negotiate deviations may instead specify allowed slot errors or a repair budget. Our nearest-profile counts show how much the answer changes when even one unit can move. Daily energy agreement alone cannot tell the parties which slot must change.

The fleets are small, the clocks synchronized, the power levels exact and quantized, and every load known in advance. Charging losses, tapering, interruptions, uncertain departures and network constraints would change the feasible set. The oracle deliberately makes exhaustive checking practical. It does not establish a runtime advantage over directly solving an integer program. A next evaluation would apply observed device availability and power traces, compare the screen plus an integer feasibility solver with the solver alone, and include contractual tolerances for timing and power. The present evidence supports screening exact, short-horizon commitments when discrete device ratings matter.

## Reproducibility

The companion artifact includes the full fleet descriptions, per-fleet counts, three infeasible witnesses and their nearest repairs. Python, NumPy and SciPy reproduce the enumeration. The verification script constructs feasible vectors independently by a Cartesian product, recomputes the conditional bounds from those vectors, and can solve a separate linear program in start variables for every proposed profile. Data and source code are local to the artifact.

## Research and writing assistance

Vedant Thaker selected the research directions and provided the project brief and writing references. OpenAI Codex assisted with the study design, code, analysis, literature review and manuscript. A locally run Qwen2.5 model provided wording suggestions for the abstract and introduction. Numerical claims were checked against the archived results.

## References

[1] M. Chen and J. Qin. Scheduling and Pricing Non-Preemptive Electric Loads: A Convex Approach. IEEE Conference on Decision and Control, 2022. https://engineering.purdue.edu/people/junjie.qin.1/ECC22Extended.pdf

[2] M. Davoudi, M. Chen and J. Qin. Nonpreemptive Scheduling of Flexible Loads in Smart Grids via Convex Optimization. IEEE Transactions on Control of Network Systems, 2025. https://arxiv.org/abs/2503.04909

[3] N. Gu, G. Chen and J. Qin. The Role of Flexible Connection in Accelerating Load Interconnection in Distribution Networks. Hawaii International Conference on System Sciences, 2026. https://arxiv.org/abs/2510.11476

[4] S. Barot and J. A. Taylor. A Concise, Approximate Representation of a Collection of Loads Described by Polytopes. International Journal of Electrical Power & Energy Systems, 2017. https://arxiv.org/abs/1412.0939

[5] K. Mukhi, G. Loho and A. Abate. Exact Characterization of Aggregate Flexibility via Generalized Polymatroids. Author preprint, 2025. https://arxiv.org/abs/2503.23458

[6] S. Taheri, V. Kekatos, H. Veeramachaneni and B. Zhang. Data-Driven Modeling of Aggregate Flexibility Under Uncertain and Non-Convex Device Models. IEEE Transactions on Smart Grid, 2022. https://engineering.purdue.edu/~kekatos/papers/TSG2022a.pdf

[7] M. Uetz. Total Unimodularity and Matchings. Discrete Optimization, Lecture 6, University of Twente, 2010. https://marcuetz.personalweb.utwente.nl/do/DO_Lecture6.pdf
