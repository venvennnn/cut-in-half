# Crash-test method

This file is written before the crash test is run. The test asks one question:

Do more pedestrian crashes happen on stretches of NH-2 where people's nearest everyday places are across the road, compared with stretches that have a similar population?

The test uses NH-2 (now partly NH-19) from Barwa-Adda, km 398.24, to Panagarh, km 521.12. It does not use today's mapped crossings or U-turns. The road was being widened to six lanes in 2015–2017, so present-day crossings are not the crossings of those years.

## Crash file

Source: Khanum, Garg and Faheem, Zenodo DOI 10.5281/zenodo.7773156. Local copy: `data/raw/nhai_two_highways.csv`, read as latin-1.

- Keep rows whose parsed km mark is between 398 and 522.
- Drop exact duplicate rows, ignoring `Sl No` and `Accident_Index`.
- Km marks may look like `491.3`, `491+300` or `491300`. `478+00` is read as 478.000.
- `Date` is an Excel serial. The NH-2 rows used here fall in 2015–2017.
- Pedestrian crash: vehicle code 9 in `Vehicle_Type_Involved_J_V1..V4`, or nature code `7b` in `Nature_of_Accident_B1..B3`.
- Two-wheeler crash: vehicle code 6. This arm is exploratory.
- Contrast arm: crashes with no pedestrian.
- `Intersection_Type_G` is empty for every NH-2 row in this file. Junctions come from the present-day map and are labelled as present-day.

## Placing crashes

Build a centre line from the two OpenStreetMap carriageways tagged NH19 (the current number of this NH-2 stretch). Clip the line to the OpenStreetMap place nodes for Barwadda (86.42897, 23.83717) and Panagarh (87.45827, 23.44315).

The published project length is 122.88 km. Report the length of our line and the difference. Do not stretch the line to force a match.

Place a crash at the chainage
`(km - 398.24) / 122.88 * our_length`
unless published intermediate km marks show a better fit. If three published intermediate marks cannot be found, say so and widen the location error used later.

`Accident_Location_A` (1 urban, 2 rural) is a check only: urban-coded crashes should land nearer towns. It is not used to move the line.

Panagarh bypass: the 2014 concession notice says the entrusted stretch is km 398.240 to 521.120 including a bypass of 8.12 km, and that the physical beginning and end stayed the same when chainage was revised. If OpenStreetMap shows both a town route and a bypass tagged NH19, keep the route that the follower actually walked and say which one it is. Do not invent a chainage for the bypass.

## Segments and measures

Split the line into 500 m segments. For each segment record:

- pedestrian crash count
- main measure: share of people within 1 km whose nearest place, for at least one of high school, college, health, market or bus stop, is within 3 km and across the road
- WorldPop 2020 constrained 100 m people in 0–250 m, 250–500 m and 500–1,000 m
- number of present-day junctions
- number of places within 500 m
- town or rural, from whether a WorldPop or OSM town is nearby

If WorldPop cannot be read, use the PMGSY settlement file and limit the test to rural segments.

People here means residents, not observed walking trips.

## Models

1. Negative binomial model of pedestrian crashes per segment, with and without the main measure. Report the rate ratio and 95% interval. Population bands, junctions, nearby places and town/rural enter as controls.
2. Neighbouring segments are alike, so the p-value comes from sliding the crash pattern along the road (circular shift, every possible shift), not from the model alone.
3. Repeat without km 490–500. Repeat with rural segments only. Repeat with 1 km segments.
4. Move each crash at random within a stated rounding error, and move the whole line by up to 1 km either way. Report how often the direction holds.
5. Run the same test on crashes with no pedestrian.
6. Two-wheelers: same model, labelled exploratory.

## How the result will be read

- Supported: interval above 1, circular-shift p below 0.05, and the direction holds without km 490–500.
- Not supported: interval includes 1, or the direction flips. Then the text will say we could not show a link, and will give the range of effects the data can rule out.

Either way this is an association on one highway outside Odisha. It does not show that a crossing prevents crashes. The method will not be changed after the result is seen.

# Crossing-demand model

This section was written after the crash test above had already been run. That earlier test is recorded in `outputs/crash_test.json`: not supported. The work below is **done after seeing an earlier result**. It does not change the earlier method or that reading.

The new question is narrower: does crossing demand predict pedestrian crashes on hidden stretches of NH-2 better than population and same-side activity alone?

## Part A. Demand

Homes are WorldPop 2020 constrained 100 m cells within 5 km of the road, grouped to 250 m. WorldPop and the settlement file are not added together.

Places are the five cleaned types: high school, college, health, market, bus stop. For each home and type, people are shared among places within 5 km. The chance of a place is `exp(-distance / L)`, scaled to add to 1. One `L` is used for all types. The grid is 0.3, 0.5, 0.75, 1, 1.5, 2, 3 and 5 km. The main run gives the five types equal weight. Each type alone is a side result.

If the straight line from home to place crosses the centre line an odd number of times, that share is crossing demand. If there is more than one crossing, the share is split equally among the crossing points, so the share is counted once. If the line does not cross an odd number of times, the share is same-side activity at the nearest point of the road.

Demand is added in 100 m steps and smoothed with a Gaussian spread of 250 m. The result is relative: one 100 m can have twice the demand of another. It is not a count of people or trips. Today's crossings are not used.

## Part B. Crash model

Reuse the existing NH-2 line and the existing crash placement. Pedestrian, two-wheeler and contrast definitions stay as above. Segments stay 500 m. Today's crossings are not used.

Models, each a Bayesian negative binomial:

- M0: average only
- M1: people within 250, 500 and 1,000 m
- M2: M1, plus same-side activity, junctions, and town or rural
- M3: M2, plus the simple share of people whose nearest place is across
- M4: M2, plus crossing demand
- M5: M4, plus a Matern 3/2 Gaussian process along the road

Counts and demand are logged, then standardised with training data only. Priors: Normal(0, 0.5) for effects, Normal(0, 1.5) for the log-scale average. The Gaussian-process length prior puts most of its weight between 1 and 15 km. `L` has a log-normal prior centred on 1 km and is estimated on the Part A grid. One extra M2 run leaves junctions out.

Validation: hide each 10 km block, fit on the rest, and score held-out log predictive density. Also report the share of hidden crashes in the top 20% of road length. Compare M4 with M2 block by block, with a 90% interval from resampling blocks. Repeat without km 490 to 500, with rural segments only, and with 1 km segments.

Decision, fixed before this fit:

- Demand adds something: M4 beats M2 on hidden blocks, the 90% interval is above zero, and the direction holds without km 490 to 500.
- Not shown: anything else. The text will say crossing demand did not predict crashes better than population and activity alone.

Also report the demand effect from M4 and M5, a circular-shift p-value, the same models on crashes with no pedestrian, and two-wheelers as exploratory. Sampler health must show R-hat below 1.01, effective sample size above 400, and no divergences. If that fails, the model is fixed or not reported. A posterior predictive check must look at the zeros and the few high segments.

If the test is passed, NH-16 demand uses the `L` learned on NH-2 and says it was learned on another highway. If it is not passed, NH-16 demand is drawn for `L` = 0.5, 1 and 2 km, labelled "what if", with no link to crashes. A second planner view may spread people across several schools. The headline stays with the nearest school.

Never show predicted crashes, deaths or a risk score for NH-16.

## Underpasses seen on Street View

`review/underpasses_seen.csv` lists four underpasses seen on Street View. `looked_at_by` and `confirmed_by_person` stay separate. This project does not fill `confirmed_by_person`.

A village is already served when an underpass lies inside its working stretch, allowing 60 m because the stretches are stored to 0.1 km. Served villages leave the plan. `plan_dp` and the PuLP check then run on the remaining villages, for every k. The biggest-village rule and even spacing, averaged over 400 starting points, use those same remaining villages.

The earlier planner files stay in `outputs/` with the suffix `_before_check`.

## Part C and Part D

Part C estimates whether a safe crossing may already exist, and which visit could change the plan most. Answers are filled in by a person. This file does not fill them. With no returned answers, the site leaves out "Check this place first".

Part D checks free image coverage before any model. If fewer than 20% of slots are covered, it stops and is reported as tried, not enough free images. A computer never marks a crossing as confirmed.

If PyMC cannot be installed or is too slow, M0 to M4 will be fit with statsmodels, intervals will come from resampling blocks, M5 will be skipped, and that change will be stated.
