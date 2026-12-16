# Research log

Transparent record of what was searched, what was found vs. could not be obtained, and decisions.
Chronological. Date: 2026-12-16.

## Setup
- Branched `research/slalom-optimization` from `main` (not from `carve-app`; the deploy on the server
  is left untouched). Working only in the local repo.
- Read the existing pipeline to reuse it: `src/analyzer/{keypoints,angles,metrics,cli,pose,render}.py`
  (present on `main`) and the ski layer `app/worker/ski_metrics.py` + `app/worker/analysis.py`
  (present on the `carve-app` branch, **not** on `main`).
- Key discovery: `ski_metrics` is a `carve-app` artefact and is **absent** on this `main`-based
  branch. The analyzer package and its `_count_reps` turn detector *are* on `main`. Decision: the
  methodology references `ski_metrics` by its carve-app path; the runnable instrument-check script
  imports the real on-branch `analyzer` and reproduces the small edge-angle formula inline, with the
  provenance documented in the script header.

## Literature search (web)
Searched and verified (DOIs/URLs checked to resolve on 2026-12-16). Full citations in
`literature.md`.
- Supej line of work on energy dissipation / mechanical parameters (2008 JAB; 2011 Scand J Med Sci
  Sports slalom predictors; 2019 Frontiers review). The 2011 DOI
  (10.1111/j.1600-0838.2010.01159.x) 302-redirects to Wiley — confirmed real.
- Reid et al. 2020 (Frontiers Sports & Active Living 2:25): slalom edge angles ~65–71°, min radius
  ~4–5 m. Noted an internal abstract-vs-results discrepancy (71.0° vs 70.2°) and reported both.
- Delhaye et al. 2020 (Frontiers 2:589257): GS line-strategy study, Z vs S, n=17, 185 turns — no
  single best line; faster skiers dissipate less energy regardless of strategy. (It is GS, not
  slalom, and it did not test body type — both noted.)
- Federolf 2012 (J Sports Sci 30:1063–1068): instantaneous performance variable.
- Gilgien et al. 2013 (Sensors) external forces / GRF via dGNSS; 2015 (J Sports Sci) CoM kinematics
  via dGNSS validated to ~9 cm. Corrected author list (Geiger is not an author; Chardonnens, Kröll,
  Limpach are).
- Meyer & Borrani 2018 (Frontiers Physiol 9:1541): pelvis is the best CoM proxy — justifies using the
  hip-centre in 2D.
- Vermeulen et al. 2017 (Advances in Anthropology 7(2):94–106): mass/BMI benefit speed events, not
  technical events; open access CC-BY.
- Haaland et al. 2016 (BJSM 50(1):32–36): injury rate down ~26% after 2012/13 ski-geometry rules.
- Carving physics: Jentschura & Fahrbach 2003/2004 (arXiv:physics/0310086) ideal-carving equation;
  Komissarov 2018 (arXiv:1812.02539) carving-turn dynamics. Verified both arXiv titles/authors
  directly (my first draft had mis-attributed authorship; corrected).

### Dead ends / could not obtain
- PubMed and PMC article pages returned bot/cookie walls to the fetcher — worked around by using the
  journal/Frontiers/DOI-resolver pages and reference lists instead.
- No single World Cup dataset of GNSS turn-radius/GRF values was retrievable in full text; cited the
  method papers and their reported magnitudes instead.

## Anthropometric data (pilot)
- Goal: real height/weight for named current World Cup slalom racers, with citable sources.
- FIS athlete-biography URL guesses 404'd and the pages are JS-rendered; the fetcher could not read
  them. Olympedia athlete-search landing page returned no profiles to the fetcher.
- Used English Wikipedia infoboxes, which reliably list **height** and cite federation data. Fetched
  11 athletes (6 M, 5 F). All heights captured; **weight was not listed for a single one of them.**
- Decision: record height only; leave weight and BMI blank (NOT estimated). This is logged as the
  headline data gap. The honest finding: within-sex stature among elite specialists already spans
  ~12–16 cm, enough to motivate testing a body-type-conditioned optimum.
- Stats computed by `scripts/anthro_summary.py` (real output pasted into README §8.1).

## Instrument verification
- Wrote `scripts/instrument_check.py`: synthetic poses with known lean -> edge-angle proxy recovers
  the lean exactly; occlusion -> NaN; 4 built oscillations -> `_count_reps` returns 4. Real output in
  README §8.2. Labelled clearly as instrument check (n = 0 athletes), not a skiing result.

## Not done (and why) — no fabrication
- **Pose-on-slalom pilot: not run.** No openly-licensed slalom clip was obtained; broadcast footage is
  copyrighted (analyse-privately-only, never redistribute/commit), and the repo has no slalom video
  (only deadlift/golf/squat/lunge demos). Running the pipeline on non-slalom video would produce a
  meaningless "result", so it was deferred rather than faked.
- **No weights invented, no citations invented, no racer stats invented.** Where data was missing it
  was left missing and flagged.

## Hygiene
- Committed only text/docs/small scripts + the anthropometrics CSV. No media, weights, venv or large
  binaries (respected `.gitignore`).
