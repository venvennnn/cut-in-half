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
