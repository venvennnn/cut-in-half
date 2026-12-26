# Detailed results

This is the long version of the results, with every test and its limits. Start with the main [README](../README.md).

The stress tests below were run on the earlier plan of ten sites, before the four underpasses were found.

## Results

On the NH-16 reference stretch, our line is 107.6 km between the ForeSight endpoints.

- 138 settlements within 1 km, 137,184 people.
- 118 of those villages have a high school within 3 km.
- For 22 of those 118, the nearest high school is across the highway and neither the village nor the school is within 50 m of the line: 19,437 people.
- The earlier PMGSY-only count on this stretch was 31 of 118, or 28 after leaving out three side-uncertain villages. On our OpenStreetMap line, PMGSY alone still gives 31 and 28. Adding OpenStreetMap places changes the combined headline because Balugaon High School is nearer, and on the same side, for several villages. See `outputs/first_count_comparison.json`.

Jankia: 1,266 people, nearest high school Bhagabatdev Govt high school Jankia, 293 m away. On the same side, the nearest high school is 3,577 m away.

Before the Street View check, the plan assumed no safe crossing. Ten new crossings then gave 18,959 of the 19,437 people a short way to high school. Those earlier results are in `outputs/planner_summary_before_check.json`.

Street View shows four underpasses, listed in `review/underpasses_seen.csv`. A village is already served when an underpass lies inside its working stretch, allowing 60 m because the stretches are stored to 0.1 km. That covers 9 villages and 9,120 people. The other 13 villages, 10,317 people, still need a crossing. `confirmed_by_person` is left blank for a person to fill after opening each Street View link.

With 6 new crossings, 9,839 of those 10,317 people get a short way to high school. The sites are km 44.0, 50.4, 54.6, 70.7, 90.4 and 107.5. One crossing at each of the biggest remaining villages reaches 7,865. Even spacing, averaged over 400 starting points, reaches 725 people, from 0 to 3,983. Seven crossings reach all 10,317. Three crossings reach 6,784. Km on the site is counted along our map line, not from the highway km stones.

On all of NH-16 in Odisha, the line is 475.0 km. 607 settlements within 1 km, 554,027 people. 138 of 571 villages with a high school within 3 km have that nearest high school across the road, after leaving out side-uncertain cases: 98,835 people. Those 138 villages have not been checked for underpasses.

Mapped points on the reference stretch: 250, all “mapped, not checked” when they were counted. Of these, 238 are at-grade junctions, recorded as possible median gaps and not treated as safe. 5 are mapped crossings and 7 are under or over. Generous walks, using only those 12 points, find no usable mapped point within 5 km for 11 of the 22 headline villages. Strict walks have no confirmed point.

## Crash test

The method was written in `METHOD.md` and committed before the test was run, in commit [b11e518](https://github.com/venvennnn/cut-in-half/commit/b11e518). That commit is on `cursor/cut-in-half-pipeline-4544`. `main` was squashed, so the commit is not on `main`.

NH-2 line length is 119.2 km, 3.7 km short of the published 122.88 km. Gobindpur and Nirsa town points fall inside the published flyover ranges. Beliyad and Banskopa settlement points sit 1.3 km and 2.3 km from the scaled toll-plaza chainage. Those points are not the plazas. No surveyed km stones were found. The map does not say whether the line follows the Panagarh bypass or the town road.

After duplicates, 1,848 NH-2 crashes, 250 pedestrian and 592 two-wheeler.

Pedestrian model, 500 m segments: rate ratio 0.54, 95% interval 0.32 to 0.93. Circular-shift p = 0.556. Without km 490 to 500 the rate ratio is 1.14 and the interval includes 1. The direction flips. Result: not supported. We could not show a link.

The km 490 to 500 bunch has 106 of the 250 pedestrian crashes, and those segments have no PMGSY settlement within 1 km, so the main measure is 0 there. Urban-coded crashes did not land nearer OSM towns than rural-coded crashes. That check failed, and the line was not moved.

This is one highway outside Odisha. It does not show that a crossing prevents crashes. The project stands as an access planner.

## What we modelled

Crossing demand shares WorldPop homes among nearby high schools, colleges, health places, markets and bus stops. Closer places get more of the share. The result is relative: one 100 m can have twice the demand of another. It is not a count of people or trips. See `outputs/demand_nh16.csv` and `outputs/demand_nh2.csv`.

The crash model hid each 10 km of NH-2 and asked whether crossing demand predicted the hidden pedestrian crashes better than population and same-side activity. The rule was fixed first. Demand beat the simpler model on the hidden blocks, but the 90% range included zero. Result: crossing demand did not predict crashes better than population and activity alone. The average-only model had the best hidden score. The smooth pattern along the road was too slow to fit. This work was done after the earlier crash test, which was also not supported. See `outputs/demand_model.json`.

The next review file is `review/sites_to_check.csv`. A person still has to answer it. No visit ranking is shown until those answers come back.

Free images were checked before any image model. Mapillary was not checked because no token was in `.env`. Cyclone Fani images are not in the current Maxar catalog. OpenAerialMap returned no images on this stretch. Tried, not enough free images.

| What we claim | Evidence | What would prove us wrong |
|---|---|---|
| Some 100 m stretches have higher crossing demand than others | `outputs/demand_nh16_reference.csv` | Shares that do not add to 1, or a side swap that does not swap demand |
| Crossing demand did not beat population and activity on hidden NH-2 blocks | `outputs/demand_model.json` | A repeat of the fixed hidden-block test with the 90% range above zero, and the same direction without km 490 to 500 |
| We do not yet know which visit is worth most | `review/sites_to_check.csv` has blank answers | Returned answers that change the plan |

## Where it fails

- The four underpasses were seen on Street View and have not been confirmed by a person on the ground. The site says “Checked on satellite and Street View photos from 2022 to 2026. Not yet checked on the ground.”
- The second planner view, which spreads people across several schools, is not built yet. The headline still uses the nearest high school.
- Mapillary coverage still needs a token.
- Crossings are mostly unmapped. After the Street View check, 13 villages still have no safe way across found yet.
- Most planned sites are not steady. A site is called steady only if it stays in the top 10 in at least 80% of runs. After removing 20% of high schools, 2 of the 10 sites meet that rule. After moving villages 100 m, 2 of the 10 meet it. The top 10 stayed exactly the same in 3% of the school runs and 2% of the village-move runs. See `outputs/stress_sites.csv`.
- Keeping our 10 sites fixed is a different check. After leaving out one in five high schools, those sites still reach a middle share of 84% of the people the best 10 would reach for that changed data, with a 10% to 90% range from 64% to 97%. After moving villages 100 m, the middle share is 86%, from 68% to 98%. If short means 300 m, the fixed sites reach 44%. If the high-school limit is 5 km, they reach 95%. If villages whose side is uncertain are included, they reach 94%.
- We know who lives there, not who walks.
- Black spots were dropped: the lists have names and old km marks, not coordinates on our line.

## How it scales

The same open files cover other states. Another highway needs its road line and a new check of crossings. A second Odisha highway was not run.

## Nearest other entries

SafeCross lists places near fast roads with no mapped crossing. ShortcutMap looks at U-turn detours. ForeSight ranks NH-16 stretches and reported that a plain building count did as well as its score. SpeedSpot ranks places near Chennai highways. Amber Spot uses the same NH-2 crash file for warning lights. This project asks which side people and places are on, then chooses crossings.

## Credits

Road geometry © OpenStreetMap contributors. Settlements and places: PMGSY open data. Crash file: Khanum, Garg and Faheem. Population control: WorldPop. AI tools used: Cursor, and Grok, to write code from the brief.
