# Phase 1 Technical Assessment of the Existing Work

**Verdict.** The existing outputs are not suitable as engineering deliverables. The river geometry and KT-weir data are usable, with documented defects. The processing method altered the DEM observations, lost structures, and mislabelled the vertical reference.

## Critical
1. **Profile values do not represent the data.** Isotonic (monotonic) fitting, a 3-pass moving average with shrinking edge windows and an imposed 0.02 m/km fall replaced the DEM samples. Kasari start: 621.7 m raw → 581.7 m plotted (−40 m). Previous departures reached −40 to +4 m.
2. **8 Dhamani KT weirs were silently dropped** by a partial string match that sent them to the Panchganga ('Dhamni' folder + document name containing 'Panchganga').

## Major
3. **No river starts at its source.** All seven upstream limits are at or near dams/reservoirs or unexplained points (566–621 m). The work does not yet cover "origin to confluence".
4. **Panchganga centreline is generalised** (chords up to 970 m), producing a +11.6 m spurious spike at km 29 and approximate structure chainages.
5. **Hydrographic naming conflict.** The lower 16 km of the KML 'Dhamani' is the Kumbhi in the Gazetteer/OSM.
6. **Vertical reference mislabelled** as MSL and the series labelled 'bed profile'. FABDEM is EGM2008 terrain/water surface.

## Moderate / minor
7. Snap distances measured from crossing-line midpoints (9–108 m) rather than intersections.
8. 'Untitled Path' counted as a weir; Rajaram Bandhara counted as a KT weir.
9. OSM bridges, dams and weirs unused; duplicate features and weir-deck bridges unrecognised.
10. Duplicated files (nested zip byte-identical; shapefile and CSV copies of the GPKG); stale 'Length' attribute (51.75 km vs 81.45 km); basin sliver polygon; no NoData tag on the DEM.

## What was corrected
See 06_QC_Before_After_Report (PDF/MD) for the six-field record of every correction, its validation and status.

| River | Previous length km | QC length km | Previous start/end m | QC start/end m | Previous KT/other weirs | QC KT weirs |
|---|---|---|---|---|---|---|
| Panchganga River | 81.45 | 81.39 | 534.3/526.8 | 535.3/526.1 | 6 | 4 |
| Kasari River | 74.29 | 74.29 | 581.7/535.4 | 584.3/535.3 | 16 | 16 |
| Bhogavati River | 77.67 | 77.67 | 560.1/535.4 | 559.4/535.3 | 6 | 6 |
| Dhamani River | 51.18 | 51.18 | 578.2/536.0 | 582.4/536.4 | 0 | 8 |
| Kumbhi River | 36.98 | 36.98 | 573.2/543.1 | 574.5/543.1 | 8 | 8 |
| Tulasi River | 31.39 | 31.39 | 572.3/544.9 | 575.1/537.6 | 9 | 9 |
| Jayanti Nala | 9.85 | 9.85 | 573.4/540.1 | 588.6/532.0 | 0 | 0 |