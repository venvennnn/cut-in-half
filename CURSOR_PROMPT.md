# Build "Cut in Half"

You are building a complete hackathon entry in this folder. Read this whole file and `design/DESIGN.md` before writing code. Work through the stages in order, run every check, and show me real output at each stop point.

**This is version 2 of the prompt.** It replaces any earlier `CURSOR_PROMPT.md`. If you have already built something from the old one, keep whatever still fits, list what has to change, and carry on from there. The biggest changes are the crossing planner (section 10) and the website (section 11).

## 1. What we are building

**One line:** When a highway splits a village, people walk across it to reach school. We find where that affects the most people, and which few crossings would reconnect them.

- **Event:** Road Safety Hackathon 2027 (PanIIT Alumni India, Government of Odisha, CoERS IIT Madras).
- **Theme 2:** Protecting Two-Wheeler Riders and Pedestrians.
- **Who uses it:** the highway engineer (NHAI project office or Odisha Works Department) deciding where the next few crossings go, and the district road safety committee checking that list.
- **Deadline:** 26 December 2026, midnight IST. Aim to submit by 22:00. Section 13 says what to cut if time runs short.
- **Scoring:** impact 25, proof of concept 20, novelty 10, soundness 10, evidence 10, feasibility 10, demo 10, scalability 5.

**What is new.** Other tools rank dangerous spots, or list places near fast roads with no crossing. We ask which side of the highway people live on and which side their school is on, then choose the few crossings that give the most people a short way across. I found no mention of community severance in the 360 competing READMEs I collected. Say it that way; do not write "first ever".

## 2. Rules that override everything else

1. **No invented data.** No simulated, sample or placeholder numbers in results, the site, the README, the video or the deck. Made-up inputs are allowed only inside `tests/`.
2. **Missing means missing.** Show it as "not mapped" or "not checked". Never fill it with a guess.
3. **Say "no mapped crossing", never "no crossing"**, unless a person has checked that spot.
4. **No blended risk score.** Report people and kilometres.
5. **No claims about** lives saved, crashes prevented, costs, or how many people actually make a trip. We know who lives there, not who walks.
6. **No claim about wrong-way riding rates.** The crash file has only 6 records coded wrong-side on NH-2.
7. **High schools, not "schools".** The government file has thousands of high schools and almost no primary schools.
8. **Say children or students only as an example trip.** Population counts are all residents.
9. **Publish the crash-test result whichever way it goes.** Do not change the method after seeing the result.
10. **Original code.** Do not copy code from other entries. Credit every dataset, library, paper and AI tool.
11. If a download, field name or assumption here turns out to be wrong, stop and tell me. Do not work around it silently.
12. Every number shown anywhere must come from a file in `outputs/` that one command can rebuild.
13. **Drawn things must never look like data.** On the website the road, village and school positions are real. Fields, houses, trees and traffic are illustration, and the page says so.

## 3. What is already in this folder

| Path | What it is |
|---|---|
| `fetch_roads.py` | Downloads roads, crossings and places from OpenStreetMap for NH-16 and NH-2. No installs. Tested on a dummy server only, **never on the live one** |
| `data/raw/pmgsy_habitation_{Odisha,Jharkhand,West_Bengal}.zip` | Settlements with population |
| `data/raw/pmgsy_facilities_{Odisha,Jharkhand,West_Bengal}.zip` | Schools, clinics, markets, bus stops |
| `data/raw/pmgsy_MasterData.xls` | State, district and block names |
| `data/raw/nhai_two_highways.csv` | 3,253 crash records from NH-2 and NH-9 |
| `data/raw/odisha_blackspots_nh16.csv`, `morth_2019_blackspots.csv` | Official and news-listed black spots, names only |
| `reference/nh16_line_from_foresight.geojson` | One NH-16 road line, 107.7 km, from another entry. Cross-check or emergency fallback only |
| `design/` | The finished website design: three screens, the shared drawing code (`scene.js`) and `DESIGN.md` |
| `checks/nh16_first_count.py`, `checks/nh2_crash_counts.py` | Two small scripts I already ran. Your pipeline must explain any difference from them |

### Numbers already checked

**NH-16, Chhatrapur to Khordha, 107.7 km.** Straight-line distances, government place data only, near-duplicate villages removed:

- 140 settlements within 1 km of the highway, 137,563 people.
- 118 have a mapped high school within 3 km. For **31 of those 118 (26%), the nearest one is across the highway**: 27,474 people.
- For **63 of the 140**, at least one of five everyday places is within 3 km and its nearest one is across the highway: 63,857 people.
- Moving every settlement point by about 100 m at random keeps the 31 between 28 and 35.
- **Three of the 31 are too close to call.** Belapada (km 21), Haripur Burudi and Langeleswar, or their schools, sit within 50 m of the road line, so we cannot tell which side they are on. Without them it is **28 villages and 23,167 people**. Use the 28 as the headline unless someone checks those three by eye.
- Before removing duplicates the population was 149,993. Example: "Kesapur" and "Keshapur" both have 5,938 people.

**Best places for new crossings on that stretch.** People given a short way to their nearest high school (at most 500 m longer than a straight line), assuming no safe crossing exists today:

| New crossings | 1 | 3 | 5 | 10 | 13 | 16 |
|---|---|---|---|---|---|---|
| All 31 villages (27,474 people) | 4,175 | 9,237 | 13,699 | 21,841 | 25,587 | 27,474 |
| Without the 3 unclear ones (23,167 people) | 4,175 | 9,237 | 13,699 | 21,280 | 23,167 | 23,167 |

With all 31 villages and 10 crossings, putting one at each of the biggest cut-off villages reaches 17,901, and even spacing reaches 5,326.

**NH-2, Barwa-Adda to Panagarh, km 398.24 to 521.12, 2015 to 2017.** After exact duplicates are removed, 1,848 crashes:

| | Crashes | Deaths | 500 m segments with one or more | Rural |
|---|---|---|---|---|
| Pedestrian | 250 | 38 | 103 | 159 |
| Two-wheeler | 592 | 73 | 173 | 378 |

### Four problems these checks exposed

1. **OpenStreetMap has almost no crossings here.** The ForeSight entry found 0 mapped crossings on this NH-16 stretch. If we treated that as "no crossings exist", the results would be nonsense. Stage 3 deals with this.
2. **The crashes are bunched.** 107 of the 250 pedestrian crashes fall between km 490 and 500. One town could create a false pattern.
3. **NH-2 was being widened to six lanes.** The project was called "Six-Laning of Barwa-Adda-Panagarh Section". Today's crossings and U-turns are not those of 2015 to 2017, so **do not use today's crossings in the crash test**.
4. **The government place data leaves out towns.** Use OpenStreetMap places and WorldPop population as well.

## 4. Sources

### Data

| Source | Use | Licence | Limits |
|---|---|---|---|
| OpenStreetMap, via Overpass (`fetch_roads.py`) | Roads, junctions, bridges, bus stops, town places | ODbL, credit "© OpenStreetMap contributors" | Crossings mostly unmapped |
| Fallback: `https://download.openstreetmap.fr/extracts/asia/india/` (`odisha`, `jharkhand`, `west_bengal` `-latest.osm.pbf`) or `https://download.geofabrik.de/asia/india/eastern-zone.html` | Same data if Overpass fails | ODbL | Read with `pyosmium` |
| PMGSY GeoSadak, `https://geosadak-pmgsy.nic.in/opendata/`; our copies came from `https://github.com/justinelliotmeyers/India_Official_Data_2022` | Settlements, population, rural places | Government Open Data License India; confirm on the site | Rural only, messy text, near-duplicates, population year not stated in the file |
| WorldPop India 2020, 100 m, constrained, DOI `10.5258/SOTON/WP00684`, `https://hub.worldpop.org/geodata/summary?id=49804` | Population control in the crash test | Confirm on the page | Modelled, not counted |
| Khanum, Garg and Faheem, Zenodo `10.5281/zenodo.7773156` | Crash test | CC BY 4.0 | Location is a km mark, not coordinates |
| Paper for that data: F1000Research 12:494, DOI `10.12688/f1000research.133594.2` | Code meanings, road section limits | Open access | It gives inconsistent year ranges; use the dates in the file |
| MoRTH Road Accidents in India 2024, `https://morth.gov.in/backend/documents/uploaded/Road%20Accidents%20in%20India%20-%202024.pdf` | National context | Government publication | Open it and copy figures with page numbers |

### Research to cite

Open each source before quoting it. I read only the abstract or a search extract for items marked *.

- **Aman, Tiwari and Rao 2026**, Transportation Research Record, DOI `10.1177/03611981261431736` *. Fatal pedestrian crashes on rural Indian highways: risk was higher where the road ran through settlements and at median gaps. So a gap in the median is not automatically a safe crossing.
- **Bisht and Tiwari**, matched case-control study of a six-lane rural highway in India, ResearchGate 372883022 *.
- **Bradbury 2014**, community severance review for AFCAP, `https://assets.publishing.service.gov.uk/media/57a089c440f0b64974000262/Severance-LitReview-AFCAPgen127j-v140729.pdf`. Includes TRL's 2004 case of Nuvem, a Goa village split by NH-17, with 143 casualties in 2000 to 2002.
- **Anciaes and Jones 2020**, Transportation Research Part A *, on measuring the barrier effect of roads.
- **FHWA Proven Safety Countermeasures**: medians and refuge areas at marked crosswalks, 46% fewer pedestrian crashes. US evidence, mainly urban. Never apply this percentage to our sites.
- **IRC:103-2012**, Indian pedestrian facility guidelines. Quote a clause only after reading it.
- **Draft Odisha pedestrian safety rules, 2026**. I have read news reports, not the text. Call them "draft" and do not quote a duty or a number until someone has read the document.

### Other entries to credit for context

| Entry | What it does | How ours differs |
|---|---|---|
| SafeCross (`Aryan9891/SafeCross`) | Places near fast roads with no mapped crossing within 100 m | Does not ask which side people and places are on |
| ShortcutMap (`AryanMashalkar/shortcutmap`) | Long legal U-turn detours in Odisha | Riders, not village access or a choice of crossings |
| ForeSight (`akshaythombarework/foresight`) | Ranks NH-16 stretches | It reports honestly that a plain building count did as well as its score |
| SpeedSpot (`Rohan-270607/SpeedSpot`) | Ranks places near Chennai highways | Its top 10 matched none of 15 reported crashes |
| Amber Spot (`Ishaan-Gpt/roadSafety`) | Uses the same NH-2 crash file for warning lights | Uses past crashes, not village layout |

The lesson from ForeSight: population explains a lot by itself. **Our crash test must beat population, or we say it did not.**

## 5. Repo layout

```
README.md  LICENSE  requirements.txt  Makefile  METHOD.md  SOURCES.md
pipeline/   download.py clean_places.py road_model.py across.py
            crossings.py planner.py stress.py export_site.py
crashtest/  chainage.py exposure.py test.py
review/     sites_to_check.csv reviewed.csv corrections.csv
outputs/    every table and figure used anywhere
design/     the approved design, for reference only
web/        the site (static)
tests/      unit tests, the only place made-up inputs are allowed
docs/       idea.md video_script.md deck_outline.md
```

Python 3.11 with geopandas, shapely, pyproj, pandas, numpy, scipy, statsmodels, networkx, pulp, rasterio, pyshp and pytest. Pin `pulp<3`: my scripts failed on the newer release. Use EPSG:32645 for distances. `make all` must rebuild everything from raw files.

## 6. Stage 1: get and clean the data

1. Run `fetch_roads.py`. If tiles still fail after a second run, use the fallback extracts. Record the download time.
2. Load settlements: `HAB_ID, STATE_ID, DISTRICT_I, BLOCK_ID, HAB_NAME, TOT_POPULA`. The West Bengal shapefile is named `Habitation2`.
3. **Remove near-duplicates:** same population, within 1.5 km, and name similarity of at least 0.7. Keep one, and log every removal to `outputs/duplicates_removed.csv` so I can read it.
4. Load facilities: `FAC_DESC` is messy text and `FAC_CATEGO` is one of Education, Medical, Agro, Transport/Admin. Sort into five types: **high school, college, health, market, bus stop**. Leave out primary schools, petrol pumps, banks and panchayat offices. Write unmatched text to `outputs/unclassified_facilities.csv` with counts.
5. Add OpenStreetMap places of the same types. Merge a pair when they are the same type and within 150 m. OpenStreetMap often does not say whether a school is a high school: count it only when its name or tags say so, and otherwise list it as "school, level unknown" and leave it out of the high-school numbers.

**Check:** print counts by type and source, before and after cleaning.

## 7. Stage 2: which side is everything on?

1. Build one centre line per highway from its two carriageways. Keep only **divided** sections, where two one-way carriageways run in parallel. List the excluded kilometres.
2. For each settlement within 1 km and each place within 6 km, work out the side of the road using the local direction of the centre line. Mark a settlement as "side uncertain" when it, or its nearest place, is within 50 m of the centre line. Leave these out of the headline, list them in `outputs/side_uncertain.csv`, and put them at the top of the human check.
3. A straight line between home and place can cross the highway twice on a bend. Confirm "across" by counting crossings of the centre line: an odd number means across.
4. For each settlement and type, record the nearest place overall, the nearest on the same side, the distances, and whether the nearest is across.
5. Report settlements and people at 2, 3 and 5 km. Always give the denominator, for example "31 of 118 villages with a high school within 3 km".

**Check:** on the 107.7 km reference stretch, compare with the numbers in section 3. A difference is fine if you can explain it. Then run all of NH-16 in Odisha.

**STOP 1.** Show me the table, the ten largest villages affected, and a plain map. Wait for my OK.

## 8. Stage 3: where can people cross legally today?

Because crossings are poorly mapped, build a list of **possible crossing points** and record how sure we are of each:

- **Under or over:** a road or path that passes the highway on a bridge or in a tunnel, with no shared node.
- **At-grade junction:** a side road that joins both carriageways, or a mapped link through the median.
- **Mapped crossing:** tagged crossing or signal.

Give each a status: `confirmed`, `mapped, not checked`, or `rejected`.

Calculate the walk twice, and always show both:

- **Generous:** every mapped point counts as usable.
- **Strict:** only confirmed points count.

**Walking distance.** Start with a simple model: home to crossing point plus crossing point to destination, in straight lines, multiplied by 1.3 for path bends. State the 1.3 as an assumption and test 1.1 to 1.6. If time allows, replace it with routes on the OpenStreetMap path network and compare.

**Extra walk** = walk through the nearest usable crossing point, minus the walk if people could cross directly. If there is no usable point within 5 km, write "none mapped within 5 km" and cap the extra distance at a stated value in the planner. Show how many results hit the cap.

### Human check
Run the planner in section 10 first, because this list needs its sites.

Make `review/sites_to_check.csv` with every "side uncertain" village, the 20 planned crossing sites, 10 more affected villages, and 30 chosen at random (fixed seed), each with coordinates and a satellite map link. Columns for me to fill: `crossing_seen (yes/no/unclear)`, `type`, `which_side_is_the_village`, `which_side_is_the_place`, `median_gap_seen`, `settlement_really_there`, `place_really_there`, `imagery_date`, `notes`. Do not fill any of these yourself, and do not guess from imagery.

When I return it as `reviewed.csv`, compute the error rate with 95% intervals, write `corrections.csv`, and re-run everything. **Until then, the site must carry the label "Not yet checked against satellite images".**

**STOP 2.** Give me the CSV and tell me how to fill it in. Carry on with Stage 4 while I do it.

A gap in the median does not count as a safe crossing. Record it, but leave the site on the list.

## 9. Stage 4: the crash test

The question: **do more pedestrian crashes happen on stretches where people's nearest everyday places are across the road, compared with stretches with a similar population?**

### Write the method first
Write `METHOD.md` with everything below and **commit it before running the test**. The README links to that commit.

### Placing crashes on the map
- The file gives a km mark. Build the NH-2 centre line (now partly NH-19) from Barwa-Adda (km 398.24) to Panagarh (km 521.12). The line should be about 122.9 km long. Report the difference.
- Find at least three in-between points with a **published** km mark, cite each, and report the error at each. If you cannot find them, say so and widen the location test below. Do not invent any.
- `Accident_Location_A` says urban (1) or rural (2). Check that crashes marked urban land near towns. Use this only as a check, never to adjust the line.
- Watch for the Panagarh bypass: decide which route the km marks follow and explain why.

### File details
- Km marks look like `491.3`, `491+300` or `491300`. `checks/nh2_crash_counts.py` parses all three.
- `Date` is an Excel serial number. Read the file as latin-1.
- Pedestrian crash: `Vehicle_Type_Involved_J_V1..V4` contains 9, or `Nature_of_Accident_B1..B3` contains `7b`. Two-wheeler: vehicle code 6. Severity: 1 fatal, 2 grievous, 3 minor, 4 none.
- `Intersection_Type_G` is empty for every NH-2 row, so take junctions from the map and say they are present-day.

### Measures for each 500 m segment
- **Main measure:** share of people within 1 km whose nearest place, for at least one of the five types and within 3 km, is across the road.
- **Population control:** WorldPop people within 0 to 250, 250 to 500 and 500 to 1,000 m. If WorldPop fails to download, use the settlement file and limit the test to rural segments.
- **Other controls:** number of junctions, number of places within 500 m, and town or rural.
- **Do not use today's crossings or U-turns.**

### Test
1. Negative binomial model of pedestrian crashes per segment, with and without the main measure. Report the rate ratio and 95% interval.
2. Because neighbouring segments are alike, get the p-value by sliding the crash pattern along the road (circular shift, every possible shift), not from the model alone.
3. Repeat without km 490 to 500. Repeat with rural segments only. Repeat with 1 km segments.
4. Move each crash at random within its rounding error, and move the whole line by up to 1 km either way. Report how often the direction holds.
5. As a contrast, run the same test on crashes with no pedestrian. If those show the same effect, the measure is probably just picking up busy places.
6. Two-wheelers: run the same model as an extra, labelled exploratory.

### How to read the result
- **Supported:** interval above 1, circular-shift p below 0.05, and the direction holds without km 490 to 500.
- **Not supported:** interval includes 1, or the direction flips. Say "we could not show a link", and give the range of effects the data can rule out.
- Either way it is an association on one highway outside Odisha. It does not show that a crossing prevents crashes.

**STOP 3.** Show me the result in five plain sentences plus the table, before writing any text that depends on it.

**If it is not supported,** the project still stands as an access planner. Lead with how many villages are cut off from their nearest high school (the updated figure), cite the published studies for the safety link, and put our result under "Where it fails".

## 10. Stage 5: choosing the crossings

**The question:** with k new crossings, where should they go so that the most people get a short way to their nearest high school?

This is the headline plan because it does not depend on knowing today's crossings, which are mostly unmapped.

1. For each affected village, find the stretch of road where a crossing would work: home to crossing plus crossing to school is at most 500 m longer than the straight line. Test points every 100 m.
2. Choose the k points that reach the most people. When every village's stretch is unbroken, an exact answer comes from a small dynamic programme. `plan()` in `design/scene.js` does this and runs instantly in the browser.
3. Solve the same problem with PuLP for k = 0 to 20 and record solver status. **The two answers must match for every k.** If a village's stretch has gaps, use the PuLP answers instead and tell me.
4. Assume no safe crossing exists today, and say so. When a reviewed file confirms a safe crossing, remove the villages it already serves and plan again.

**Compare with** three simple rules, using the same number of crossings:
- one at each of the biggest cut-off villages (the hardest one to beat);
- evenly spaced;
- at listed black spots, only if they can be located from a cited source. Otherwise drop this one and say why.

Always show the strongest rule, even when it comes close to ours.

**Second measure:** possible walking saved, in people × km for one one-way trip per resident, using the generous and strict walks from Stage 3. Report how much the chosen sites change if you optimise for this instead.

**Then repeat** for the other four place types, and for one combined run where a village counts if any of its five is across the road. High school stays the headline.

**Output per site:** road, km along our line, coordinates, villages, people reached, extra walk, and confidence. Km along our line is not the number on the highway's km stones: say so wherever it appears.

**Do not pick the type of crossing.** Print the facts an engineer needs and link to IRC:103. An unprotected gap in the median is not what we recommend.

### Stress tests, in `outputs/stress.csv`
- Remove 20% of places at random, 200 times. Report how often each top-10 site stays in the top 10.
- Remove 20% of possible crossing points, 200 times.
- "Short" meaning 300, 500 and 800 m extra. Distance limits of 2, 3 and 5 km. Bend factor 1.1 to 1.6 for the walking measure.
- With and without the "side uncertain" villages.
- Move settlement points by 100 m.

Label a site "steady" only if it stays in the top 10 in at least 80% of runs.

## 11. Stage 6: the website

**The design is done and approved. Build it, do not redesign it.** Open the three files in `design/` and follow `design/DESIGN.md`. An earlier flat, plain version was rejected, so do not simplify the look.

Static site, no backend: Vite, React and TypeScript. Everything loads from JSON made by `export_site.py`.

| Screen | Design file | What must work |
|---|---|---|
| See | `Main.dc.html` | Aerial scene with moving traffic. The headline is split by the road: "895 m to school." above it, "One highway in the way." below it. A tile for every affected village, and tapping one opens it in the scene |
| Decide | `Decide.dc.html` | A huge number of people that changes with the zebra-crossing slider. The whole highway drawn straight, with villages lighting up. Comparison with the simple rules. "Already there" removes a site and plans again |
| Check | `Check.dc.html` | One question, three big buttons, then what was found and how the plan changed |

### How to build it
- Move `design/scene.js` into `web/src/` as a module, add types, and keep the drawing code. It uses plain canvas and no libraries.
- Swap its built-in data (`LINE`, `CUT`, `RNG`, `OTHER`, `BIG`, `EVEN`) for the pipeline's JSON.
- Rebuild the markup as React components. Do not ship the `.dc.html` files or their `support.js`.
- Typeface: Bricolage Grotesque, bundled with the site so it works offline.
- **No number may be typed into the page.** "Thirty-one villages", "118", "27,474", "107.7 km" and the slider's end point all come from the JSON. If the pipeline says 28, the headline says "Twenty-eight villages".
- Keep the code that turns the map and shrinks the words until the road misses the headline. Test it on every village at 390, 768, 1024, 1440 and 1920 px.
- Keep the still version for people with Reduce Motion on. Pause the animation when the tab is hidden or the scene is off screen.
- When all of NH-16 is loaded, let people choose a stretch of about 100 km so the straight-road picture stays readable.

### Still to design and build, in the same style
1. **Saving checks.** Let people open Check for any site, not only Chandeswar. Save answers in the browser, show them again on return, and download them as CSV in the `reviewed.csv` format. Say plainly that nothing is sent anywhere. Until saving works, do not say that anything is saved.
2. **How sure are we?** One page with the crash-test result, satellite error rate, stress tests and limits, in short sentences.
3. **Printable sheet per site:** one A4 page with a small map, the facts, what is not known, and boxes for the engineer to sign.
4. **Real map view:** a button on See that shows the same village on a normal map (MapLibre with OpenStreetMap data), north up, so a judge can confirm the drawing matches the real place. The site must still work if map tiles fail.

### Accuracy on the page
- Show "Not yet checked against satellite images" until `reviewed.csv` exists.
- Keep the footer line saying what is real and what is drawn.
- Credit OpenStreetMap and PMGSY on every screen.
- Mark "side uncertain" villages on their own tile and in the scene.

### Before you call it done
Click every button and move every slider in a real browser at 390 px and 1440 px. Check keyboard use and WCAG AA contrast. Fix console errors, overlaps and cut-off text. Keep the first load under 2 MB and the traffic smooth on a mid-range phone. Then deploy to Vercel and open the live link in a private window.

**STOP 4.** Give me the live link and screenshots of all three screens at both sizes.

## 12. Stage 7: submission pack

**README.md**, in this order: one-line pitch and a screenshot; live demo, video and deck links; theme and problem; solution overview; how it works, with one diagram; setup and run; data and components, with licences; results; where it fails; how it scales; nearest other entries; team; credits, including AI tools used. The results section shows real numbers with denominators.

**docs/idea.md**, eight short points: theme, problem, road users and place, solution, what is new, safety impact, evidence, feasibility.

**docs/video_script.md**, at most 1 minute 50 seconds:

| Time | On screen | Say |
|---|---|---|
| 0:00 | See, on Chandeswar, traffic moving | "895 metres to school. One highway in the way." On its own side, the nearest is 6.3 km |
| 0:20 | Scroll through the village tiles | How many villages this happens to, and how many people live there |
| 0:40 | Crash-test chart | What we found, whichever way it went |
| 1:00 | Decide, slider from 0 to 10 | Ten crossings, how many people get a short way across, against the simple rules |
| 1:25 | Check screen | Someone finds a crossing and the plan changes |
| 1:38 | Limits | What we do not know, and who can use this next |

Everything shown must come from the running site.

**docs/deck_outline.md**, 10 slides: the village; the problem in numbers; what is new; how it works; NH-16 results; crash test; which crossings; live demo; where it fails; who uses it and what comes next. One message per slide.

**Scaling claim you may make:** the same open files cover other states, so another highway needs its road reference and a new check of crossings. Prove it by running one more divided highway in Odisha, if time allows.

**Impact claim you may make:** people whose nearest everyday place is across a divided highway, and how much shorter the walk could be with a few well-placed crossings.

## 13. If time runs short

Keep these, in this order:

1. Stage 2 result on NH-16, with real data.
2. Stage 5 planner with the two simple rules.
3. See and Decide, matching the design, deployed with the "not yet checked" label.
4. README, video and deck.
5. Check, with saving and CSV download.
6. Crash test. If it is not finished, write "not finished" and make no claim from our own data.
7. Stage 3 generous and strict walks.
8. "How sure are we?" page, stress tests, real map view and printable sheets.

Cut from the bottom. Never cut honesty labels, credits or `make all`.

By **18:00** the site should be live in some form. By **20:00** stop adding features. By **22:00** submit.

## 14. Tests

- Side of road: known left and right points, a bend, a road drawn in the reverse direction, and a point on the line.
- Km marks: `491.3`, `491+300`, `491300`, blank and junk text.
- Duplicates: the Kesapur and Keshapur pair becomes one; two different villages with the same population far apart stay two.
- Planner: a tiny case with an answer you can work out by hand; adding a crossing never makes the total worse; the browser planner and PuLP agree for every k; and on the first-count data it reproduces the table in section 3.
- Website: no village, people or km figure is written directly in the page code.
- Crash counts match the table in section 3.
- Every number in the README matches a file in `outputs/`.

## 15. How to work with me

- Start by listing the files you found and anything here that looks wrong. Then begin Stage 1 without waiting.
- At each STOP, give me a short plain summary: what worked, what failed, what you need from me.
- Commit after each stage with a clear message.
- If a result looks surprisingly good, look for the bug first.
- Tell me about bad news straight away.
