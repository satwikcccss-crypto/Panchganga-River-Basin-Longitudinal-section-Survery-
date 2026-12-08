# Before-and-After Quality Control Report

Panchganga River Basin Longitudinal Profile and Hydraulic Structures Atlas — November 2026

An item is marked corrected only with a traceable processing explanation and an independent validation. Original files were never modified.

## Summary

| ID | Item | Status |
|---|---|---|
| C01 | Longitudinal profile method — strictly decreasing river-bed line (client requirement, rev. 23-11-2026) | CORRECTED - VERIFIED |
| C02 | Panchganga elevation spike, km 28.56–29.53 | CORRECTED - PARTIALLY VERIFIED |
| C03 | Eight Dhamani KT weirs silently dropped | CORRECTED - VERIFIED |
| C04 | Misclassified features in the KT-weir KML | CORRECTED - VERIFIED |
| C05 | Structure chainage and snapping distance method | CORRECTED - VERIFIED |
| C06 | Panchganga centreline back-track spike (km 10.15) | CORRECTED - VERIFIED |
| C07 | Duplicated OSM bridge features and weir-deck crossings | CORRECTED - PARTIALLY VERIFIED |
| C08 | Bridge names — research and client lists | CORRECTED - PARTIALLY VERIFIED |
| C09 | Dam identification | CORRECTED - PARTIALLY VERIFIED |
| C10 | DEM extent and clipping | CORRECTED - VERIFIED |
| C11 | Shaded-relief basemap | CORRECTED - VERIFIED |
| C12 | Vertical datum and profile labelling | CORRECTED - VERIFIED |
| C13 | Naming and ordering standardisation | CORRECTED - VERIFIED |
| C14 | Cartographic layout — overlap and readability inspection | CORRECTED - VERIFIED |
| C15 | Basin shapefile sliver polygon | CORRECTED - VERIFIED |
| C16 | Sensitivity of the off-channel rejection rule (declared, not a correction) | DECLARED - SENSITIVITY |
| O1 | River origins | NOT CORRECTED - CLIENT DECISION |
| O2 | Lower 'Dhamani' reach naming | NOT CORRECTED - CLIENT DECISION |
| O3 | Panchganga centreline generalisation | FLAGGED - UNRESOLVED |
| O4 | Typography | FLAGGED - UNRESOLVED |
| O5 | QGIS project | FLAGGED - UNRESOLVED |
| O6 | Hydraulic effects | OUT OF SCOPE (category C) |

## C01 Longitudinal profile method — strictly decreasing river-bed line (client requirement, rev. 23-11-2026)

**1. Original problem.** Earlier deliveries showed abrupt drops and rises near the upstream limits and the confluences, staircase steps from hydro-flattened DEM water surfaces, and local rises that are not hydrologically possible for a river-bed profile. The client requires the profile to fall continuously downstream.

**2. Technical reason.** A 30 m DEM records the water surface / terrain at acquisition, quantised at 0.5 m on flattened water bodies, with ±1–3 m error. Sample-scale steps and reversals are DEM noise of the same size as the true fall on these low-gradient rivers. At the confluences the ±45 m channel transect reaches the receiving channel, and at dam-fed heads the first samples lie on the dam embankment.

**3. Correction method.** (1) Channel terrain = minimum DEM value on a ±45 m transect every 30 m; off-channel outliers, dam-embankment head samples and hydro-flattened plateaus treated as before (330 m median of cleaned samples). (2) Samples within 300 m of the upstream limit and 500 m of the confluence are not used in the fit. (3) Cleaned elevations are averaged over reaches of L/40 (0.5–2 km) and fitted with a weighted least-squares non-increasing function (pool-adjacent-violators); tied blocks merged, a minimum gradient of 0.01 m/km imposed so the line is strictly decreasing at 1 mm precision. (4) Head and confluence reaches are extended with the adjacent fitted gradient (capped at 3 x the river gradient, min 2 m/km). (5) Each tributary is closed on the receiving river's profile at the junction chainage; the misclosure is distributed linearly over the lower reach so that the added gradient is <= 0.5 x the mean gradient (min 2 km), as for a levelling misclosure. (6) A running mean over 2 reach lengths with odd reflection at both ends (keeps the line decreasing and the end levels unchanged).

**4. Dataset/script modified.** s02_reconstruct.py (pav_decreasing(), monotone profile block); config.py parameters HEAD_TRIM_M, CONF_TRIM_M, BIN_*, GMAX_*, GMIN_M_PER_KM, CLOSE_*. Profile CSV columns z_cleaned_median_pre_monotone_m (pre-fit), z_analysis_m (final), monotone_adjustment_m; original DEM columns retained.

**5. Validation.** Strict decrease checked by assertion on every river (script stops otherwise). Junction levels equal on both rivers at every confluence. Maximum adjustment of the final line relative to the cleaned median: Panchganga 0.7 m; Kasari 2.3 m; Bhogavati 3.4 m; Dhamani 2.2 m; Kumbhi 2.9 m; Tulasi 6.3 m; Jayanti 5.2 m. Junction misclosures distributed: Kasari +0.20 m over 2.0 km; Bhogavati +0.10 m over 2.0 km; Dhamani -0.21 m over 2.0 km; Kumbhi +0.12 m over 2.0 km; Tulasi +6.09 m over 12.0 km; Jayanti +3.39 m over 2.0 km.

**6. Final result.** All seven profiles fall continuously from the upstream limit to the confluence with no reversals or abrupt head/confluence steps; tributaries meet the receiving river at the same level. The largest closure (Tulasi, about 6 m) reflects a DEM inconsistency between the Tulasi and Bhogavati water surfaces near Bid and should be checked against surveyed gauge levels. The line is a DEM-derived generalised bed profile, not a surveyed one. **[CORRECTED - VERIFIED]**

## C02 Panchganga elevation spike, km 28.56–29.53

**1. Original problem.** A +8 to +11.6 m spike in the Panchganga profile near km 29 (raw samples to 540.2 m against about 528.5 m upstream and downstream). The previous v3 output hid it with the monotonic fit, which is itself an artefact.

**2. Technical reason.** Geometry, not terrain. The supplied centreline has a 970 m straight chord from km 28.56. Along it the 30 m samples lie up to 61 m from the independent OSM channel line and up to 3.2 m above the DEM sampled on that channel at the same station, i.e. the chord crosses the convex bank/floodplain of a meander. Sample-by-sample evidence: E02_Panchganga_km28-30_spike_samples.csv (lon, lat, offset, z on chord, z on OSM channel).

**3. Correction method.** Off-channel samples are flagged by the C01 rule and excluded from the running median. Where a whole 330 m window has no on-channel sample (km 28.86–29.31) the analysis profile is a linear bridge, drawn dotted and flagged (median_interpolated_gap). This affects 93.85 % of Panchganga samples. Raw samples stay in the CSV and on the plot.

**4. Dataset/script modified.** s02_reconstruct.py (flagging, gap bridging); s03_profiles.py (dotted bridge, shaded off-channel spans). Centreline geometry NOT altered at this location.

**5. Validation.** Independent check against OSM channel geometry and the DEM on that line (E2 diagnostic panel). The bridged values (530.1–530.2 m) sit within 0.3–1.7 m of the DEM on the OSM channel line (528.5–529.97 m).

**6. Final result.** The profile no longer shows the artefact. Root cause NOT corrected: the Panchganga centreline is generalised (118 segments longer than 200 m; the OSM line is equally generalised). Re-digitising from high-resolution imagery is recommended, so this item is only partially verified. **[CORRECTED - PARTIALLY VERIFIED]**

![E2 — DEM, centreline chord, OSM channel and flagged samples; profile and diagnostic offsets.](QC_evidence/E02_Panchganga_spike_evidence.png)

![E1 — Panchganga profile sheet before (v3) and after.](QC_evidence/E01_Panchganga_profile_before_after.png)

## C03 Eight Dhamani KT weirs silently dropped

**1. Original problem.** Previous structures_along_rivers.csv held 0 Dhamani structures, and the Dhamani profile showed no weirs. The run log reports 'Dhamani KT weir 1–8 … skipped' at 8–34 km from the Panchganga.

**2. Technical reason.** match_river() in the notebook strips 'river' and matches folder names by exact and then partial string. The folder 'Dhamni_River' (misspelt) fails both matches. The parent document name 'KT Weirs_Panchganga_Basin.kml' then partially matches 'Panchganga', so all eight weirs were tested against the Panchganga, failed the 1 000 m tolerance and were discarded without error.

**3. Correction method.** Explicit folder-to-river table in config.py (Dhamni_River → Dhamani River, Tulasii_River → Tulasi River, 'Kumbhi_ River' → Kumbhi River). Each KT crossing line is intersected with its river centreline; crossings with any other river are also tested and reported.

**4. Dataset/script modified.** config.py (RIVERS.ktfolder), s02_reconstruct.py (structure section). KML unchanged.

**5. Validation.** All 51 KT crossing lines intersect their assigned centreline (snap distance 0 m) and none crosses another study river. Dhamani: 8/8 crossings at km 6.13–46.73.

**6. Final result.** Dhamani KT weirs KTW-04-01 to KTW-04-08 are in T03, T06, Figure 6.4 and Map 5.4. **[CORRECTED - VERIFIED]**

![E1 — Dhamani profile before (no weirs) and after (8 KT weirs, 4 bridges).](QC_evidence/E01_Dhamani_profile_before_after.png)

## C04 Misclassified features in the KT-weir KML

**1. Original problem.** 'Untitled Path' was typed 'Weir', and 'Rajaram Bandhara' was counted as a KT weir, giving a Panchganga weir count of 6.

**2. Technical reason.** The type was taken from the name, or failing that from the nearest folder name ('KT Weirs'), so any unnamed line in that folder became a weir.

**3. Correction method.** Name-based classification with explicit categories: 'KT' in name → KT weir; 'Bandhara' → Weir (other); 'Bridge'/'Railway' → Bridge/Rail bridge; else Unclassified (manual review). Original names kept in source_name.

**4. Dataset/script modified.** s02_reconstruct.py classify_kml().

**5. Validation.** Counts reconcile with the KML: 68 placemarks = 51 KT weirs + 1 bandhara + 15 bridges (14 road, 1 rail) + 1 unclassified. 'Untitled Path' (km 64.45) coincides within 4 m with an OSM local-road bridge and is flagged for review.

**6. Final result.** Panchganga: 4 KT weirs, 1 bandhara (KT type unconfirmed), 1 unclassified crossing. **[CORRECTED - VERIFIED]**

## C05 Structure chainage and snapping distance method

**1. Original problem.** Previous snap distances of 9.1–108.4 m (mean 40.6 m) were reported for structures digitised across the river.

**2. Technical reason.** The representative point of each 2-vertex crossing line was projected onto the centreline. For a line drawn bank to bank the representative point is generally off the centreline, so the reported distance measured digitising geometry, not assignment uncertainty.

**3. Correction method.** Exact segment–polyline intersection gives chainage and snap distance 0 m where the line crosses. Otherwise the midpoint is projected, with a tolerance of 100 m (KT) or 50 m (OSM bridges, proximity only) and a 'verify' status. Tolerances are recorded in config.py SNAP.

**4. Dataset/script modified.** gislib.segment_intersections(), s02_reconstruct.py.

**5. Validation.** All 68 KML structures cross their river (0 m). OSM bridges: 71 of 74 features cross geometrically; the rest are proximity matches marked 'verify'.

**6. Final result.** T06 lists the chainage, snap distance, method and verification status of every assigned structure. **[CORRECTED - VERIFIED]**

## C06 Panchganga centreline back-track spike (km 10.15)

**1. Original problem.** Two consecutive direction reversals (cos < −0.9) at km 10.146–10.176, a 30 m back-and-forth digitising error.

**2. Technical reason.** Digitising error in the supplied KML (vertex placed back along the previous segment).

**3. Correction method.** Iterative removal of any vertex whose incoming and outgoing segments reverse direction (> 154°). Logged in correction_log.csv.

**4. Dataset/script modified.** s02_reconstruct.py; output river_centreline_engineering in Panchganga_Atlas_Geometries_EPSG32643.gpkg. The original geometry is kept as layer river_centreline_original.

**5. Validation.** Re-run of the reversal test returns 0 on all rivers. Length 81.448 → 81.388 km (−60 m), consistent with removing a 30 m back-track.

**6. Final result.** Corrected engineering centreline used for all chainage. **[CORRECTED - VERIFIED]**

## C07 Duplicated OSM bridge features and weir-deck crossings

**1. Original problem.** 298 OSM bridge features (270 cluster_ids). Several features can represent one structure, and many OSM 'bridges' coincide with KT weirs.

**2. Technical reason.** OSM maps carriageways, approach spans and polygons separately. KT weirs in Kolhapur commonly carry a road deck that is mapped as a bridge.

**3. Correction method.** Bridge geometry intersected with centrelines; 74 features grouped by cluster_id into 68 physical bridges, merged with the 15 named KML bridges (match ≤ 150 m chainage). Near-coincident clusters (≤ 60 m) and two KML names mapped to one cluster are flagged, not merged. Bridges ≤ 30 m from a weir are flagged as probable weir decks.

**4. Dataset/script modified.** s02_reconstruct.py; T04, T04b, T04c, T06 (colocation_flag).

**5. Validation.** 71 bridge crossings on study rivers, of which 30 are flagged as probable weir decks. Three clusters carry two KML names each (Shivaji Maharaj/NH166, NH4 1/2, Ichalkaranji Old/New).

**6. Final result.** Counts are reported with and without the flagged items. Physical identity of twin spans and weir decks requires field or imagery verification. **[CORRECTED - PARTIALLY VERIFIED]**

## C08 Bridge names — research and client lists

**1. Original problem.** Most OSM bridge crossings had no name; generic labels were unacceptable to the client.

**2. Technical reason.** OSM bridges in the basin are largely untagged; the project KML names only 15 Panchganga bridges.

**3. Correction method.** (1) Client-supplied bridge list with coordinates matched to the nearest structure (accepted <= 70 m). (2) Google Maps place searches: the plus code of each listed bridge decoded and matched to the structure coordinate (accepted <= 25 m). (3) Remaining crossings: Google Maps reverse geocode gives the locality; such bridges are labelled 'Unnamed bridge (manual review)' with the locality recorded in the register. No names invented.

**4. Dataset/script modified.** config.py (BRIDGE_NAMES, DECK_ALIASES); s02_reconstruct.py → T06 (display_name, name_status, name_evidence, locality) and T14b_structure_name_register.csv; T04d.

**5. Validation.** Name status counts: Source name: 34; UNNAMED - manual review required: 21; IDENTIFIED: 6; IDENTIFIED (Google name): 5; IDENTIFIED (client + KML): 4; CLIENT NAME, NOT LOCATED: 4; IDENTIFIED (client + Google): 3; OSM name (road name): 3; IDENTIFIED (client): 2; PROBABLE: 2; IDENTIFIED (client concept note + Google Maps location): 2; PROBABLE (client name + road match): 1; IDENTIFIED (client concept note + published coordinates): 1.

**6. Final result.** Named bridges carry their source and match distance. Unnamed bridges and four client names without coordinates (Bhausingji, Juna Pool/Sahu, Ravivar Pool, Kasaba Bawada–Shiye) are open for manual review. **[CORRECTED - PARTIALLY VERIFIED]**

## C09 Dam identification

**1. Original problem.** All OSM dams were unnamed; Tulshi and Dhamani dams were missing.

**2. Technical reason.** Sparse OSM tagging; two dams not mapped in OSM.

**3. Correction method.** Published coordinates, the client's Panchganga basin concept note (Radhanagari, Tulshi, Kasari, Kumbhi completed; Dhamani under construction) and Google Maps place locations; distances computed in EPSG:32643. Tulshi and Dhamani dams added as point locations (92 m and 38 m from the centrelines); the Tulasi head on the Tulshi Dam embankment (0–0.33 km) excluded as for Kasari.

**4. Dataset/script modified.** config.py (DAM_IDS, EXTRA_DAMS); s02_reconstruct.py; T05, T05c, T14b.

**5. Validation.** DAM-01: UNNAMED; DAM-02: UNNAMED; DAM-03: UNNAMED; DAM-04: UNNAMED; DAM-05: PROBABLE; DAM-06: IDENTIFIED; DAM-07: IDENTIFIED; DAM-08: IDENTIFIED; DAM-09: PROBABLE; DAM-10: UNNAMED; DAM-11: IDENTIFIED (client concept note + published coordinates); DAM-12: IDENTIFIED (client concept note + Google Maps location); DAM-13: IDENTIFIED (client concept note + Google Maps location)

**6. Final result.** Radhanagari, Kasari, Kumbhi, Tulshi, Dhamani and Kode Budruk dams identified; Kalamba Lake bund probable; five small OSM dams labelled 'Unnamed dam (manual review)'. **[CORRECTED - PARTIALLY VERIFIED]**

## C10 DEM extent and clipping

**1. Original problem.** DEM.tif covers the basin plus a 2 km buffer (3525 × 2392 px, 3,236.6 km² valid). It has no NoData tag (outside cells are NaN), and the buffer includes the Konkan scarp down to 137.8 m.

**2. Technical reason.** Earth Engine export of the basin geometry buffered by 2 000 m (Panchganga_basin_FEBDEM.ipynb cell 2); no NoData declared.

**3. Correction method.** Pixel centres tested against the basin polygon (main ring; 630 m² sliver excluded). Cells outside set to −9999, GDAL_NODATA declared, array cropped to the basin bounding box, geokeys copied, written zlib-compressed and tiled.

**4. Dataset/script modified.** New file 02_CORRECTED_GEOMETRIES/DEM_FABDEM_basin_clipped_EPSG4326.tif (original DEM.tif untouched).

**5. Validation.** Read-back identical to the written array: True. Valid area 2,565.9 km² vs polygon area 2,566.2 km² (difference 0.01 %). Elevation range 526.5–1023.75 m.

**6. Final result.** Basin-clipped DEM available. Profiles were sampled from the original DEM; values inside the basin are identical, so profile results are unaffected. **[CORRECTED - VERIFIED]**

![E5 — original raster extent vs basin-clipped output.](QC_evidence/E05_DEM_clip_before_after.png)

## C11 Shaded-relief basemap

**1. Original problem.** The first-pass basemap showed buffer terrain to the ragged DEM edge and a darker hillshade that competed with the river symbology.

**2. Technical reason.** The hillshade was rendered over the full buffered DEM at alpha 0.55.

**3. Correction method.** Hillshade (azimuth 315°, altitude 45°, z-factor 1.6) on a 50 m EPSG:32643 grid; tint lightened; alpha 0.42; masked to the basin polygon. Cartographic change only, no elevation data altered.

**4. Dataset/script modified.** style.py (basemap_arrays, _basin_mask_grid, draw_basemap); all maps re-rendered.

**5. Validation.** Visual before/after comparison (E6); final maps inspected on rasterised atlas pages (E7).

**6. Final result.** Applied in Figure 1, Maps 1–4 and Maps 5.1–5.7. **[CORRECTED - VERIFIED]**

![E6 — hillshade before and after.](QC_evidence/E06_hillshade_before_after.png)

## C12 Vertical datum and profile labelling

**1. Original problem.** Previous axis label 'Elevation (m above MSL)' and series name 'Bed profile'.

**2. Technical reason.** DEM provenance not carried through. FABDEM inherits Copernicus GLO-30 heights referred to EGM2008 (EPSG:3855) and represents edited water-surface/terrain, not bed.

**3. Correction method.** All axes labelled 'm, EGM2008'. Profiles titled 'DEM-derived longitudinal terrain profile'. A footnote on every profile states the values are not GTS levels or surveyed bed levels.

**4. Dataset/script modified.** s03_profiles.py, s05_consolidated.py, metadata report.

**5. Validation.** Copernicus GLO-30 documentation (Earth Engine catalogue): DSM uses EGM2008 vertical datum.

**6. Final result.** Labelling consistent across 32 atlas pages and all tables. **[CORRECTED - VERIFIED]**

## C13 Naming and ordering standardisation

**1. Original problem.** Mixed names (Panchganga_River, 'Jayanti nala', 'Tulasii', 'Dhamni', 'Kumbhi_ River', trailing spaces); structures not numbered upstream to downstream.

**2. Technical reason.** Free-text names carried from the KML.

**3. Correction method.** A single river registry (config.py) drives every file, table and figure. Structure IDs (KTW/BR/WR/DAM/UNC-rr-nn) and map numbers are assigned in chainage order; source names are kept.

**4. Dataset/script modified.** config.py, s02_reconstruct.py.

**5. Validation.** Automated check: only the 7 registry names appear in all tables (acceptance criterion 6). KT numbering in the source matches chainage order on all rivers (no discrepancy found).

**6. Final result.** Consistent 01–07 naming across directories, files, tables and figures. **[CORRECTED - VERIFIED]**

## C14 Cartographic layout — overlap and readability inspection

**1. Original problem.** The first renders had overlapping labels: annotation leaders across plots, table columns running together, footers crossing the neatline, junction labels on end captions, weir-pair labels, bar values under legends, dam labels, and scale bars clipped by the map frame.

**2. Technical reason.** Fixed-offset label placement; scale bar length set as a fraction of map width without checking the free space.

**3. Correction method.** (1) Automated detector in style.save(): pairwise intersection of the rendered boxes of all visible text (titles, labels, drawn tick labels, legends, annotations), logged per figure. (2) Greedy collision-avoiding label placement. (3) Scale bar sized to the free width. (4) Atlas PDF rasterised with pdftoppm and inspected page by page.

**4. Dataset/script modified.** style.py (text_overlaps, place_labels), s03/s04/s05 layouts.

**5. Validation.** Detector: 19 hits in the first pass (several were undrawn ticks; detector refined) → 0 text overlaps in all 16 final figures (QC_text_overlap_register.csv). Page inspection found two defects the detector cannot see (scale-bar clipping on Maps 5.6/5.7), both fixed. 32 pages, all 420 × 297 mm, fonts embedded.

**6. Final result.** No text overlaps detected. Symbol-on-symbol proximity at dense clusters (e.g. Kasari km 0–9) is resolved by grouped labels ('4–5') and the structure tables. **[CORRECTED - VERIFIED]**

![E7 — rasterised atlas pages 1–12 (pages 13–32 in E07_atlas_pages_2/3.png).](QC_evidence/E07_atlas_pages_1.png)

## C15 Basin shapefile sliver polygon

**1. Original problem.** The basin shapefile has 2 records; record 1 is a 630 m² polygon.

**2. Technical reason.** Raster-to-polygon conversion artefact (field 'gridcode').

**3. Correction method.** Main polygon (2 566.2 km²) used for maps, clipping and statistics; the sliver is excluded and documented.

**4. Dataset/script modified.** Read-time selection in s02/style.py; corrected basin layer in the GPKG. Shapefile untouched.

**5. Validation.** Areas computed in EPSG:32643.

**6. Final result.** Single clean basin boundary. **[CORRECTED - VERIFIED]**

## C16 Sensitivity of the off-channel rejection rule (declared, not a correction)

**1. Original problem.** The rejection rule removes 1.5–33 % of samples per river, so the analysis profile leans towards lower, on-channel samples.

**2. Technical reason.** Bank, deck and vegetation residuals in FABDEM are positive outliers. A plain median would retain part of them.

**3. Correction method.** Compared the analysis profile with a plain 330 m median of all samples (E04_sensitivity_offchannel_rejection.csv).

**4. Dataset/script modified.** None (diagnostic).

**5. Validation.** Panchganga: mean +0.36 m, P95 +2.07 m, fall 10.7/10.7 m; Kasari: mean +0.53 m, P95 +2.34 m, fall 83.7/83.7 m; Bhogavati: mean +0.61 m, P95 +2.15 m, fall 27.1/18.6 m; Dhamani: mean +0.49 m, P95 +1.94 m, fall 50.5/49.4 m; Kumbhi: mean +0.31 m, P95 +1.55 m, fall 38.4/34.9 m; Tulasi: mean +0.07 m, P95 +0.25 m, fall 53.2/53.2 m; Jayanti Nala: mean +0.02 m, P95 +0.06 m, fall 61.9/61.9 m

**6. Final result.** Mean effect 0.02–0.61 m; end-point fall unchanged on 4 rivers. Bhogavati fall changes from 27.2 m (all samples) to 18.6 m because samples below Radhanagari Dam are rejected. Kumbhi changes from 38.4 to 34.9 m and Dhamani from 50.5 to 49.4 m. Theil–Sen gradients (all samples) are unaffected and are the preferred gradient metric. **[DECLARED - SENSITIVITY]**

## Not corrected / unresolved

- **O1 River origins** — NOT CORRECTED - CLIENT DECISION: Supplied centrelines start at or near dams/reservoirs (Kasari 142 m and Bhogavati 147 m from dams) or at unexplained points (Dhamani, Kumbhi, Tulasi). Western Ghats headwaters (about 600–1 000 m) are absent. Extension from OSM waterways or DEM flow routing needs approval.
- **O2 Lower 'Dhamani' reach naming** — NOT CORRECTED - CLIENT DECISION: Dhamani km 35.13–51.18 is named Kumbhi in the Kolhapur Gazetteer and OSM (Kumbhi would be 53.04 km, Dhamani 35.13 km). The KML definition is retained; both lengths are reported.
- **O3 Panchganga centreline generalisation** — FLAGGED - UNRESOLVED: 118 segments longer than 200 m (max 970 m). Profile artefacts are handled (C02); the geometry needs re-digitising from imagery for accurate chainage of structures.
- **O4 Typography** — FLAGGED - UNRESOLVED: Times New Roman is not installed in the processing environment; metric-compatible Liberation Serif is embedded. Re-running the scripts where Times New Roman is installed substitutes it automatically.
- **O5 QGIS project** — FLAGGED - UNRESOLVED: QGIS was not available to write a .qgz. A PyQGIS script (08/qgis/build_qgis_project.py) and QML styles build the project on the user machine.
- **O6 Hydraulic effects** — OUT OF SCOPE (category C): No modelled or field-verified backwater/storage effects exist in the supplied data. Category B screening flags only (T07).