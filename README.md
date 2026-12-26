# Cut in Half

**Finding villages split from their school by a highway, and the few crossings that help the most people.**

Team **venvenn** · Road Safety Hackathon 2027 · Theme 2, pedestrians and two-wheeler riders

[Live site](https://agile-silver-r17r1u0.tmp.now) · [Demo video](submission/cut-in-half-demo-video.mp4) · [Pitch deck](submission/cut-in-half-pitch-deck.pdf) · [Idea deck](submission/cut-in-half-idea-deck.pdf)

![The opening page of the site: Jankia is 293 m from its high school, with NH-16 in between](docs/see.jpg)

**Check our main result in seconds.** No downloads, no packages, only Python 3:

```
git clone https://github.com/venvennnn/cut-in-half
cd cut-in-half
python3 -m pipeline.quick_plan
```

Contents: [1. Theme and problem](#1-theme-and-problem) · [2. Solution overview](#2-solution-overview) · [3. How it works](#3-how-it-works) · [4. Setup and run](#4-setup-and-run) · [5. Data](#5-data) · [6. Results](#6-results) · [7. Demo and pitch links](#7-demo-and-pitch-links) · [8. Team](#8-team)

## 1. Theme and problem

**Theme 2:** protecting pedestrians and two-wheeler riders. We focus on people crossing a highway on foot.

**The problem.** When a highway is widened and divided, it can leave a village on one side and its nearest high school on the other. People then either cross fast traffic on foot or make a much longer trip.

**An example.** Jankia, in Odisha, has 1,266 people. Its nearest high school is 293 m away, across NH-16. The nearest one on its own side is 3.6 km away.

**How big it is.** On 107.6 km of NH-16, from Chhatrapur to Khordha, 118 villages have a high school within 3 km. For 22 of them, home to 19,437 people, the nearest one is across the highway.

## 2. Solution overview

**What it does.** Give the tool a divided highway and a number of new crossings. It finds the villages that are cut off, removes those that already have an underpass, and returns the sites that give the most people a short way to high school. "Short" means at most 500 m longer than a straight line.

**Who uses it.** The highway engineer choosing the next few crossings, and the district road safety committee checking that list. The tool suggests where to look. The engineer visits, then decides between an underpass, a bridge and a signal crossing.

**The website has four pages.**

| Page | What you can do |
|---|---|
| See | Look at the villages that are cut off, starting with Jankia |
| Decide | Choose how many crossings to build and see who they help |
| Check | Open the Street View link for a site and record what is there. The plan updates |
| How sure | Read what our tests did and did not show |

## 3. How it works

```mermaid
flowchart LR
  A[OpenStreetMap roads<br>and places] --> C[1. Clean data and<br>build one road line]
  B[PMGSY GeoSadak villages<br>and schools] --> C
  C --> D[2. Which side is<br>each place on?]
  D --> E[3. Where would a crossing<br>keep the walk short?]
  F[Street View check:<br>4 underpasses] --> G[4. Remove villages<br>already served]
  E --> G
  G --> H[5. Choose the<br>best sites]
  H --> I[Website]
```

1. **Clean the data.** Join the road into one centre line, remove duplicate villages, and leave out parts of the road that are not divided. `pipeline/clean_places.py`, `pipeline/road_model.py`
2. **Find the side.** Draw a straight line from each village to its nearest high school. If it crosses the highway an odd number of times, the school is on the other side. `pipeline/across.py`
3. **Find where a crossing would work.** For each village, mark the part of the highway where a crossing keeps the walk short.
4. **Remove villages already served.** A village leaves the list if an underpass in `review/underpasses_seen.csv` lies inside its part of the road.
5. **Choose the sites.** Dynamic programming finds the best set for any number of crossings. Integer programming (PuLP) checks it. `pipeline/planner.py`

A separate study in `crashtest/` asks whether these places have more crashes, using real crash records from NH-2.

| Folder | What is in it |
|---|---|
| `pipeline/` | Data cleaning, side-of-road test, planner, stress tests |
| `crashtest/` | Crash models on NH-2 |
| `data/raw/` | Village, facility and crash files |
| `outputs/` | Every table behind our numbers |
| `review/` | The four underpasses, and sites still to check |
| `web/` | The website |
| `tests/` | Automated tests |
| `submission/` | Demo video and both decks |

The method was written down before the crash test was run. See [METHOD.md](METHOD.md).

## 4. Setup and run

You need Python 3.11 or newer. The website also needs Node.js 20 or newer.

**A. Check the plan.** Nothing to install.

```
python3 -m pipeline.quick_plan         # best plans for 1 to 7 crossings
python3 -m pipeline.quick_plan --k 3   # one plan, with the villages it helps
```

This tries every possible set of sites, so it also checks the planner in a third way.

**B. Run the website.** The data it needs is already in the repository.

```
cd web
npm install
npm run dev
```

Open the address it prints, usually http://localhost:5173.

**C. Run the tests.**

```
python3 -m venv .venv
source .venv/bin/activate              # on Windows: .venv\Scripts\activate
python3 -m pip install -r requirements.txt
make test
```

**D. Rebuild everything from the raw data.** This downloads about 205 MB of OpenStreetMap files, plus the WorldPop population grid, and also fits the crash models.

```
make all
```

OpenStreetMap changes over time, so a fresh download can give slightly different counts.

## 5. Data

**This is a software project with no hardware.** All data and tools are free. There is no licence cost.

| Dataset | What we use it for | Licence | In this repository |
|---|---|---|---|
| [OpenStreetMap](https://download.openstreetmap.fr/extracts/asia/india/) | Roads, schools, other places, mapped crossings | ODbL, © OpenStreetMap contributors | Results only. `make all` downloads the rest |
| PMGSY GeoSadak | Villages, population, schools and other facilities | Government Open Data License India | Yes, `data/raw/` |
| [WorldPop India 2020](https://doi.org/10.5258/SOTON/WP00684) | People per 100 m, for the crash models | CC BY 4.0 | Downloaded by `make all` |
| [NH-2 crash records](https://doi.org/10.5281/zenodo.7773156), Khanum, Garg and Faheem | Crash test | CC BY 4.0 | Yes, `data/raw/nhai_two_highways.csv` |
| Google Street View | Looked at by eye for underpasses | View only | Links only, no images copied |

**Sample data:** `outputs/planner_village_stretches.csv` has the 22 villages, and `review/underpasses_seen.csv` has the four underpasses. Those two files are enough to rebuild the plan.

**Models:** there are no trained model files to download. The crash models are fitted by the scripts in `crashtest/`, and their results are in `outputs/crash_test.json` and `outputs/demand_model.json`.

Full list: [SOURCES.md](SOURCES.md).

## 6. Results

### Where to build

Conditions: 107.6 km of NH-16, with villages within 1 km of the road and a high school within 3 km.

![Map of the road with the six new sites and the four existing underpasses, and a chart of people helped by number of crossings](docs/plan.png)

- **22 villages** (19,437 people) have their nearest high school across the highway.
- **9 villages** (9,120 people) already have an underpass nearby. We saw four underpasses on Street View. Our map data had only one of them.
- **13 villages** (10,317 people) are still cut off, as far as we could find.

| New crossings | Our plan | Same number at the biggest villages | Evenly spaced, on average |
|---|---|---|---|
| 3 | **6,784 people** | 5,085 | 362 |
| 6 | **9,839 people** | 7,865 | 725 |
| 7 | **10,317 people** (everyone left) | 8,888 | 847 |

The best six sites are at km 44.0, 50.4, 54.6, 70.7, 90.4 and 107.5, measured along our map line, not from the highway's km stones. Even spacing is averaged over 400 starting points. With six crossings it ranges from 0 to 3,983. The video and decks show 723 instead of 725, from an earlier run of the same average.

**All of NH-16 in Odisha:** on 475.0 km, 138 of 571 villages have their nearest high school across the road, with 98,835 people. These 138 have not been checked for underpasses.

### Tests

| Question | Answer | What we found |
|---|---|---|
| Do different methods agree on the plan? | Yes | Dynamic programming, integer programming and trying every plan give the same totals for 1 to 7 crossings |
| Was the map right about underpasses? | No | It had one of the four. Without the photo check, four of our first ten sites were not needed |
| Do cut-off places have more crashes? | Not shown | 1,848 NH-2 crashes, 250 with pedestrians. Rate ratio 0.54 (95% interval 0.32 to 0.93), but shifting the crashes along the road gives p = 0.56, and the direction flips when one 10 km section is left out |
| Can crossing demand predict crashes? | Not shown | A plain average did best on hidden 10 km sections |

**So we do not claim that these crossings will reduce crashes.** We can show where a crossing gives the most people a short way to school. A pilot would have to measure safety before and after.

### Where it fails

- **Nobody has visited the sites.** The four underpasses were seen on Street View photos from October 2023 and April 2026, and have not been confirmed on the ground.
- **Two of the six sites need a closer look.** At Gourachandrapur an underpass may be under construction. Near Baradihi there is a structure about 250 m away that could be an underpass or a drain.
- **The exact sites can move.** We changed the data at random for our earlier ten-site plan. Only 2 of the 10 sites stayed in the top ten in at least 80% of runs. If we keep the ten sites fixed, they still reach a middle value of 84% of the best possible when one in five schools is removed. That falls to 44% if "short" means 300 m instead of 500 m.
- **We know who lives there, not who walks.** The counts are all residents, not students or trips.
- **Distances are straight lines,** not walks along real paths.
- **The crash test is from another highway.** We have no crash locations for NH-16.
- **The crash data has weak spots.** Our NH-2 line is 119.2 km, 3.7 km short of the published length, and one 10 km section holds 106 of the 250 pedestrian crashes.

Every test, with all its numbers: [docs/detailed_results.md](docs/detailed_results.md).

## 7. Demo and pitch links

- **Live site:** https://agile-silver-r17r1u0.tmp.now
- **Demo video,** 1 min 48 s, with sound: [submission/cut-in-half-demo-video.mp4](submission/cut-in-half-demo-video.mp4). If GitHub does not play it, choose "View raw" to download it. The scenes are drawn. The numbers and map positions are real.
- **Pitch deck,** 10 slides: [submission/cut-in-half-pitch-deck.pdf](submission/cut-in-half-pitch-deck.pdf)
- **Idea submission deck,** 11 slides: [submission/cut-in-half-idea-deck.pdf](submission/cut-in-half-idea-deck.pdf)

## 8. Team

**Team venvenn**

| Who | What they built |
|---|---|
| Venmani A D, senior data scientist | Data, models, testing and website |

**AI tools we used:** Cursor with Grok to write code. Claude for the design, the Street View check, reviewing the work, the decks and the video. ElevenLabs for the voice in the video.

**Credits:** road and place data © OpenStreetMap contributors. Villages and facilities: PMGSY GeoSadak. Crash records: Khanum, Garg and Faheem. Population: WorldPop. Code licence: [MIT](LICENSE).
