# Website design for Cut in Half (version 2)

This is the approved look. Section 11 of CURSOR_PROMPT.md says how to build it, and all the rules in that file apply.

- `Main.dc.html` is See, `Decide.dc.html` is Decide, `Check.dc.html` is Check.
- `scene.js` holds the shared data, the planner and all the drawing. It is plain JavaScript with no libraries: move it into `web/` and reuse it nearly as is.
- The `.dc.html` files are design files (markup with `{{holes}}` plus a script). Rebuild them as React components. Do not ship them as they are.
- Typeface: Bricolage Grotesque from Google Fonts, for everything.

## Keep

- The headline cut in two by the road. `hero()` in Main turns the map, then shrinks the words, until the road misses the headline.
- The aerial scene with moving traffic, and the 31 tiles that open each village.
- The straightened highway on Decide, redrawn as the slider moves.
- The still version for people who have Reduce Motion switched on.
- The note that fields, houses and traffic are drawn while the road, village and school positions are real. Never let the drawn parts look like data.

## Change

- **Replace the numbers.** `LINE`, `CUT`, `RNG`, `OTHER`, `BIG` and `EVEN` in `scene.js` are a first count for 107.7 km of NH-16, using straight lines and government place data. Load the pipeline's JSON instead. Fixed text such as "Thirty-one villages", "118", "27,474" and "107.7 km" must come from it too.
- `BIG` and `EVEN` are the two comparison rules for 0 to 16 crossings. Recalculate them with the new data.

## How the slider plans

- A village counts as reached when a crossing makes the walk to its nearest high school at most 500 m longer than a straight line.
- For each village, that gives one stretch of road where a crossing works. `plan()` then finds the best k points exactly. It matched the integer solver for every k from 0 to 16.
- This holds only if each village's stretch has no gaps. Check that on new data; if it fails, use the solver's saved results.
- It does not need today's crossings, which are unmapped. Section 10 has the full method.
- "Already there" removes the villages served by that crossing and plans again.

## Still to build

- On Check: save answers on the phone and download them as CSV. The design shows the questions but does not save anything.
- The printable site sheet and the "How sure are we?" page.
- Three villages sit within 50 m of the road or have a school that does (Belapada at km 21, Haripur Burudi, Langeleswar). Their side needs checking by eye. The pipeline rule leaves such cases out of the headline, so the 31 may drop to 28.
