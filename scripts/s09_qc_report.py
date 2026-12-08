"""s09_qc_report.py - Before-and-After Quality Control Report (PDF via reportlab + Markdown), technical assessment and data-quality report."""
import os, sys, json, pickle
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from config import *
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FD = '/usr/share/fonts/truetype/liberation/'
for n, f in [('Serif', 'LiberationSerif-Regular.ttf'), ('Serif-B', 'LiberationSerif-Bold.ttf'), ('Serif-I', 'LiberationSerif-Italic.ttf'), ('Serif-BI', 'LiberationSerif-BoldItalic.ttf')]:
    pdfmetrics.registerFont(TTFont(n, FD + f))
from reportlab.lib.fonts import addMapping
addMapping('Serif', 0, 0, 'Serif'); addMapping('Serif', 1, 0, 'Serif-B'); addMapping('Serif', 0, 1, 'Serif-I'); addMapping('Serif', 1, 1, 'Serif-BI')

S = pickle.load(open(SCRATCH + '/state.pkl', 'rb'))
SUM, ST, R = S['SUM'], S['ST'], S['R']
Q = f"{D['audit']}/QC_evidence"
qn = json.load(open(f"{Q}/qc_numbers.json"))
sens = pd.read_csv(f"{Q}/E04_sensitivity_offchannel_rejection.csv")
dam = pd.read_csv(f"{D['tab']}/T05c_dam_identification_evidence.csv")
brn = pd.read_csv(f"{D['tab']}/T04d_bridge_name_evidence.csv")
acc = pd.read_csv(f"{D['audit']}/05_acceptance_criteria_checklist.csv")
old_st = pd.read_csv(f"{OLD}/structures_along_rivers.csv")
old_sum = pd.read_csv(f"{OLD}/river_summary.csv")
log = pd.read_csv(f"{D['geom']}/correction_log.csv")
ov = pd.read_csv(f"{Q}/QC_text_overlap_register.csv")

P = ParagraphStyle('p', fontName='Serif', fontSize=9.5, leading=12.5, spaceAfter=4)
PS = ParagraphStyle('ps', parent=P, fontSize=8.2, leading=10.4, spaceAfter=0)
PSB = ParagraphStyle('psb', parent=PS, fontName='Serif-B')
H1 = ParagraphStyle('h1', fontName='Serif-B', fontSize=17, leading=21, spaceAfter=8, spaceBefore=6)
H2 = ParagraphStyle('h2', fontName='Serif-B', fontSize=12.5, leading=15, spaceAfter=5, spaceBefore=8)
CAP = ParagraphStyle('cap', parent=P, fontName='Serif-I', fontSize=8.2, leading=10, textColor=colors.HexColor('#52514e'))
W = A4[0] - 30 * mm

STATUS_COL = {'CORRECTED - VERIFIED': '#2f7d32', 'CORRECTED - PARTIALLY VERIFIED': '#8a6d00', 'FLAGGED - UNRESOLVED': '#b5492f', 'NOT CORRECTED - CLIENT DECISION': '#6250d6',
              'DECLARED - SENSITIVITY': '#52514e'}


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def tbl(rows, widths, header=True, fs=PS):
    data = [[Paragraph(esc(c) if not isinstance(c, Paragraph) else '', PSB if (header and i == 0) else fs) if not isinstance(c, Paragraph) else c for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    st = [('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#b9b7b0')), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 3), ('RIGHTPADDING', (0, 0), (-1, -1), 3)]
    if header: st.append(('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e4e3df')))
    t.setStyle(TableStyle(st)); return t


def img(path, width=W, maxh=150 * mm):
    from PIL import Image as PI
    im = PI.open(path); w, h = im.size; s = min(width / w, maxh / h)
    return Image(path, width=w * s, height=h * s)


k = qn['kasari']; sp = qn['spike']; dc = qn['demclip']
d_old = old_st[old_st.River.str.contains('Dhamani')].shape[0]
kt_new = ST[ST.category == 'KT weir']
pg_interp = SUM.set_index('river').loc['Panchganga River', 'pct_profile_interpolated']
NLONG = int(R['Panchganga River']['n_long']); SEGMAX = R['Panchganga River']['seg_max']

C = []   # corrections: id, title, status, problem, reason, method, modified, validation, result, evidence[list of (path, caption)]
mono = SUM.set_index('river')
C.append(dict(id='C01', title='Longitudinal profile method — strictly decreasing river-bed line (client requirement, rev. 23-11-2026)', status='CORRECTED - VERIFIED',
    problem="Earlier deliveries showed abrupt drops and rises near the upstream limits and the confluences, staircase steps from hydro-flattened DEM water surfaces, and local rises that are not hydrologically possible for a river-bed profile. The client requires the profile to fall continuously downstream.",
    reason="A 30 m DEM records the water surface / terrain at acquisition, quantised at 0.5 m on flattened water bodies, with ±1–3 m error. Sample-scale steps and reversals are DEM noise of the same size as the true fall on these low-gradient rivers. At the confluences the ±45 m channel transect reaches the receiving channel, and at dam-fed heads the first samples lie on the dam embankment.",
    method=("(1) Channel terrain = minimum DEM value on a ±45 m transect every 30 m; off-channel outliers, dam-embankment head samples and hydro-flattened plateaus treated as before (330 m median of cleaned samples). "
            f"(2) Samples within {HEAD_TRIM_M} m of the upstream limit and {CONF_TRIM_M} m of the confluence are not used in the fit. "
            "(3) Cleaned elevations are averaged over reaches of L/40 (0.5–2 km) and fitted with a weighted least-squares non-increasing function (pool-adjacent-violators); tied blocks merged, a minimum gradient of 0.01 m/km imposed so the line is strictly decreasing at 1 mm precision. "
            "(4) Head and confluence reaches are extended with the adjacent fitted gradient (capped at 3 x the river gradient, min 2 m/km). "
            "(5) Each tributary is closed on the receiving river's profile at the junction chainage; the misclosure is distributed linearly over the lower reach so that the added gradient is <= 0.5 x the mean gradient (min 2 km), as for a levelling misclosure. "
            "(6) A running mean over 2 reach lengths with odd reflection at both ends (keeps the line decreasing and the end levels unchanged)."),
    modified="s02_reconstruct.py (pav_decreasing(), monotone profile block); config.py parameters HEAD_TRIM_M, CONF_TRIM_M, BIN_*, GMAX_*, GMIN_M_PER_KM, CLOSE_*. Profile CSV columns z_cleaned_median_pre_monotone_m (pre-fit), z_analysis_m (final), monotone_adjustment_m; original DEM columns retained.",
    validation="Strict decrease checked by assertion on every river (script stops otherwise). Junction levels equal on both rivers at every confluence. Maximum adjustment of the final line relative to the cleaned median: " + "; ".join(f"{n.replace(' River','').replace(' Nala','')} {r.max_abs_monotone_adjustment_m:.1f} m" for n, r in mono.iterrows()) + ". Junction misclosures distributed: " + "; ".join(f"{n.replace(' River','').replace(' Nala','')} {r.junction_misclosure_m:+.2f} m over {r.misclosure_distributed_over_km:.1f} km" for n, r in mono.iterrows() if r.junction_misclosure_m == r.junction_misclosure_m and abs(r.junction_misclosure_m) > 0) + ".",
    result="All seven profiles fall continuously from the upstream limit to the confluence with no reversals or abrupt head/confluence steps; tributaries meet the receiving river at the same level. The largest closure (Tulasi, about 6 m) reflects a DEM inconsistency between the Tulasi and Bhogavati water surfaces near Bid and should be checked against surveyed gauge levels. The line is a DEM-derived generalised bed profile, not a surveyed one.",
    evidence=[]))
C.append(dict(id='C02', title='Panchganga elevation spike, km 28.56–29.53', status='CORRECTED - PARTIALLY VERIFIED',
    problem="A +8 to +11.6 m spike in the Panchganga profile near km 29 (raw samples to 540.2 m against about 528.5 m upstream and downstream). The previous v3 output hid it with the monotonic fit, which is itself an artefact.",
    reason=f"Geometry, not terrain. The supplied centreline has a {sp['chord_m']:.0f} m straight chord from km {sp['chord_start_km']:.2f}. Along it the 30 m samples lie up to {sp['max_offset_m']:.0f} m from the independent OSM channel line and up to {sp['max_excess_m']:.1f} m above the DEM sampled on that channel at the same station, i.e. the chord crosses the convex bank/floodplain of a meander. Sample-by-sample evidence: E02_Panchganga_km28-30_spike_samples.csv (lon, lat, offset, z on chord, z on OSM channel).",
    method=f"Off-channel samples are flagged by the C01 rule and excluded from the running median. Where a whole 330 m window has no on-channel sample (km 28.86–29.31) the analysis profile is a linear bridge, drawn dotted and flagged (median_interpolated_gap). This affects {pg_interp:.2f} % of Panchganga samples. Raw samples stay in the CSV and on the plot.",
    modified="s02_reconstruct.py (flagging, gap bridging); s03_profiles.py (dotted bridge, shaded off-channel spans). Centreline geometry NOT altered at this location.",
    validation="Independent check against OSM channel geometry and the DEM on that line (E2 diagnostic panel). The bridged values (530.1–530.2 m) sit within 0.3–1.7 m of the DEM on the OSM channel line (528.5–529.97 m).",
    result=f"The profile no longer shows the artefact. Root cause NOT corrected: the Panchganga centreline is generalised ({NLONG} segments longer than 200 m; the OSM line is equally generalised). Re-digitising from high-resolution imagery is recommended, so this item is only partially verified.",
    evidence=[(f"{Q}/E02_Panchganga_spike_evidence.png", 'E2 — DEM, centreline chord, OSM channel and flagged samples; profile and diagnostic offsets.'),
              (f"{Q}/E01_Panchganga_profile_before_after.png", 'E1 — Panchganga profile sheet before (v3) and after.')]))
C.append(dict(id='C03', title='Eight Dhamani KT weirs silently dropped', status='CORRECTED - VERIFIED',
    problem=f"Previous structures_along_rivers.csv held {d_old} Dhamani structures, and the Dhamani profile showed no weirs. The run log reports 'Dhamani KT weir 1–8 … skipped' at 8–34 km from the Panchganga.",
    reason="match_river() in the notebook strips 'river' and matches folder names by exact and then partial string. The folder 'Dhamni_River' (misspelt) fails both matches. The parent document name 'KT Weirs_Panchganga_Basin.kml' then partially matches 'Panchganga', so all eight weirs were tested against the Panchganga, failed the 1 000 m tolerance and were discarded without error.",
    method="Explicit folder-to-river table in config.py (Dhamni_River → Dhamani River, Tulasii_River → Tulasi River, 'Kumbhi_ River' → Kumbhi River). Each KT crossing line is intersected with its river centreline; crossings with any other river are also tested and reported.",
    modified="config.py (RIVERS.ktfolder), s02_reconstruct.py (structure section). KML unchanged.",
    validation="All 51 KT crossing lines intersect their assigned centreline (snap distance 0 m) and none crosses another study river. Dhamani: 8/8 crossings at km 6.13–46.73.",
    result="Dhamani KT weirs KTW-04-01 to KTW-04-08 are in T03, T06, Figure 6.4 and Map 5.4.",
    evidence=[(f"{Q}/E01_Dhamani_profile_before_after.png", 'E1 — Dhamani profile before (no weirs) and after (8 KT weirs, 4 bridges).')]))
C.append(dict(id='C04', title='Misclassified features in the KT-weir KML', status='CORRECTED - VERIFIED',
    problem="'Untitled Path' was typed 'Weir', and 'Rajaram Bandhara' was counted as a KT weir, giving a Panchganga weir count of 6.",
    reason="The type was taken from the name, or failing that from the nearest folder name ('KT Weirs'), so any unnamed line in that folder became a weir.",
    method="Name-based classification with explicit categories: 'KT' in name → KT weir; 'Bandhara' → Weir (other); 'Bridge'/'Railway' → Bridge/Rail bridge; else Unclassified (manual review). Original names kept in source_name.",
    modified="s02_reconstruct.py classify_kml().",
    validation="Counts reconcile with the KML: 68 placemarks = 51 KT weirs + 1 bandhara + 15 bridges (14 road, 1 rail) + 1 unclassified. 'Untitled Path' (km 64.45) coincides within 4 m with an OSM local-road bridge and is flagged for review.",
    result="Panchganga: 4 KT weirs, 1 bandhara (KT type unconfirmed), 1 unclassified crossing.", evidence=[]))
C.append(dict(id='C05', title='Structure chainage and snapping distance method', status='CORRECTED - VERIFIED',
    problem=f"Previous snap distances of {old_st.Snap_Dist_m.min():.1f}–{old_st.Snap_Dist_m.max():.1f} m (mean {old_st.Snap_Dist_m.mean():.1f} m) were reported for structures digitised across the river.",
    reason="The representative point of each 2-vertex crossing line was projected onto the centreline. For a line drawn bank to bank the representative point is generally off the centreline, so the reported distance measured digitising geometry, not assignment uncertainty.",
    method="Exact segment–polyline intersection gives chainage and snap distance 0 m where the line crosses. Otherwise the midpoint is projected, with a tolerance of 100 m (KT) or 50 m (OSM bridges, proximity only) and a 'verify' status. Tolerances are recorded in config.py SNAP.",
    modified="gislib.segment_intersections(), s02_reconstruct.py.",
    validation=f"All 68 KML structures cross their river (0 m). OSM bridges: {int((S['OB'].snap_dist_m == 0).sum())} of {len(S['OB'])} features cross geometrically; the rest are proximity matches marked 'verify'.",
    result="T06 lists the chainage, snap distance, method and verification status of every assigned structure.", evidence=[]))
C.append(dict(id='C06', title='Panchganga centreline back-track spike (km 10.15)', status='CORRECTED - VERIFIED',
    problem="Two consecutive direction reversals (cos < −0.9) at km 10.146–10.176, a 30 m back-and-forth digitising error.",
    reason="Digitising error in the supplied KML (vertex placed back along the previous segment).",
    method="Iterative removal of any vertex whose incoming and outgoing segments reverse direction (> 154°). Logged in correction_log.csv.",
    modified="s02_reconstruct.py; output river_centreline_engineering in Panchganga_Atlas_Geometries_EPSG32643.gpkg. The original geometry is kept as layer river_centreline_original.",
    validation="Re-run of the reversal test returns 0 on all rivers. Length 81.448 → 81.388 km (−60 m), consistent with removing a 30 m back-track.",
    result="Corrected engineering centreline used for all chainage.", evidence=[]))
nfeat = len(S['OB']); ncl = len(S['PB'])
C.append(dict(id='C07', title='Duplicated OSM bridge features and weir-deck crossings', status='CORRECTED - PARTIALLY VERIFIED',
    problem="298 OSM bridge features (270 cluster_ids). Several features can represent one structure, and many OSM 'bridges' coincide with KT weirs.",
    reason="OSM maps carriageways, approach spans and polygons separately. KT weirs in Kolhapur commonly carry a road deck that is mapped as a bridge.",
    method=f"Bridge geometry intersected with centrelines; {nfeat} features grouped by cluster_id into {ncl} physical bridges, merged with the 15 named KML bridges (match ≤ 150 m chainage). Near-coincident clusters (≤ 60 m) and two KML names mapped to one cluster are flagged, not merged. Bridges ≤ 30 m from a weir are flagged as probable weir decks.",
    modified="s02_reconstruct.py; T04, T04b, T04c, T06 (colocation_flag).",
    validation="71 bridge crossings on study rivers, of which 30 are flagged as probable weir decks. Three clusters carry two KML names each (Shivaji Maharaj/NH166, NH4 1/2, Ichalkaranji Old/New).",
    result="Counts are reported with and without the flagged items. Physical identity of twin spans and weir decks requires field or imagery verification.", evidence=[]))
nun = int(brn.status.str.startswith('UNRESOLVED').sum()); nkml = int(brn.status.str.contains('project KML').sum()); nosm = int(brn.status.str.contains('road name').sum())
reg = pd.read_csv(f"{D['tab']}/T14b_structure_name_register.csv")
nreg = reg.name_status.value_counts().to_dict()
C.append(dict(id='C08', title='Bridge names — research and client lists', status='CORRECTED - PARTIALLY VERIFIED',
    problem="Most OSM bridge crossings had no name; generic labels were unacceptable to the client.",
    reason="OSM bridges in the basin are largely untagged; the project KML names only 15 Panchganga bridges.",
    method="(1) Client-supplied bridge list with coordinates matched to the nearest structure (accepted <= 70 m). (2) Google Maps place searches: the plus code of each listed bridge decoded and matched to the structure coordinate (accepted <= 25 m). (3) Remaining crossings: Google Maps reverse geocode gives the locality; such bridges are labelled 'Unnamed bridge (manual review)' with the locality recorded in the register. No names invented.",
    modified="config.py (BRIDGE_NAMES, DECK_ALIASES); s02_reconstruct.py → T06 (display_name, name_status, name_evidence, locality) and T14b_structure_name_register.csv; T04d.",
    validation="Name status counts: " + "; ".join(f"{k}: {v}" for k, v in nreg.items()) + ".",
    result="Named bridges carry their source and match distance. Unnamed bridges and four client names without coordinates (Bhausingji, Juna Pool/Sahu, Ravivar Pool, Kasaba Bawada–Shiye) are open for manual review.", evidence=[]))
C.append(dict(id='C09', title='Dam identification', status='CORRECTED - PARTIALLY VERIFIED',
    problem="All OSM dams were unnamed; Tulshi and Dhamani dams were missing.",
    reason="Sparse OSM tagging; two dams not mapped in OSM.",
    method="Published coordinates, the client's Panchganga basin concept note (Radhanagari, Tulshi, Kasari, Kumbhi completed; Dhamani under construction) and Google Maps place locations; distances computed in EPSG:32643. Tulshi and Dhamani dams added as point locations (92 m and 38 m from the centrelines); the Tulasi head on the Tulshi Dam embankment (0–0.33 km) excluded as for Kasari.",
    modified="config.py (DAM_IDS, EXTRA_DAMS); s02_reconstruct.py; T05, T05c, T14b.",
    validation="; ".join(f"{r.dam_id}: {r.status.split(' - ')[0]}" for _, r in dam.iterrows()),
    result="Radhanagari, Kasari, Kumbhi, Tulshi, Dhamani and Kode Budruk dams identified; Kalamba Lake bund probable; five small OSM dams labelled 'Unnamed dam (manual review)'.", evidence=[]))
C.append(dict(id='C10', title='DEM extent and clipping', status='CORRECTED - VERIFIED',
    problem=f"DEM.tif covers the basin plus a 2 km buffer ({dc['original_shape'][1]} × {dc['original_shape'][0]} px, {dc['original_valid_area_km2']:,} km² valid). It has no NoData tag (outside cells are NaN), and the buffer includes the Konkan scarp down to {dc['z_range_original'][0]} m.",
    reason="Earth Engine export of the basin geometry buffered by 2 000 m (Panchganga_basin_FEBDEM.ipynb cell 2); no NoData declared.",
    method="Pixel centres tested against the basin polygon (main ring; 630 m² sliver excluded). Cells outside set to −9999, GDAL_NODATA declared, array cropped to the basin bounding box, geokeys copied, written zlib-compressed and tiled.",
    modified="New file 02_CORRECTED_GEOMETRIES/DEM_FABDEM_basin_clipped_EPSG4326.tif (original DEM.tif untouched).",
    validation=f"Read-back identical to the written array: {dc['readback_identical']}. Valid area {dc['clipped_valid_area_km2']:,} km² vs polygon area {dc['basin_polygon_area_km2']:,} km² (difference 0.01 %). Elevation range {dc['z_range_clipped'][0]}–{dc['z_range_clipped'][1]} m.",
    result="Basin-clipped DEM available. Profiles were sampled from the original DEM; values inside the basin are identical, so profile results are unaffected.",
    evidence=[(f"{Q}/E05_DEM_clip_before_after.png", 'E5 — original raster extent vs basin-clipped output.')]))
C.append(dict(id='C11', title='Shaded-relief basemap', status='CORRECTED - VERIFIED',
    problem="The first-pass basemap showed buffer terrain to the ragged DEM edge and a darker hillshade that competed with the river symbology.",
    reason="The hillshade was rendered over the full buffered DEM at alpha 0.55.",
    method="Hillshade (azimuth 315°, altitude 45°, z-factor 1.6) on a 50 m EPSG:32643 grid; tint lightened; alpha 0.42; masked to the basin polygon. Cartographic change only, no elevation data altered.",
    modified="style.py (basemap_arrays, _basin_mask_grid, draw_basemap); all maps re-rendered.",
    validation="Visual before/after comparison (E6); final maps inspected on rasterised atlas pages (E7).",
    result="Applied in Figure 1, Maps 1–4 and Maps 5.1–5.7.",
    evidence=[(f"{Q}/E06_hillshade_before_after.png", 'E6 — hillshade before and after.')]))
C.append(dict(id='C12', title='Vertical datum and profile labelling', status='CORRECTED - VERIFIED',
    problem="Previous axis label 'Elevation (m above MSL)' and series name 'Bed profile'.",
    reason="DEM provenance not carried through. FABDEM inherits Copernicus GLO-30 heights referred to EGM2008 (EPSG:3855) and represents edited water-surface/terrain, not bed.",
    method="All axes labelled 'm, EGM2008'. Profiles titled 'DEM-derived longitudinal terrain profile'. A footnote on every profile states the values are not GTS levels or surveyed bed levels.",
    modified="s03_profiles.py, s05_consolidated.py, metadata report.",
    validation="Copernicus GLO-30 documentation (Earth Engine catalogue): DSM uses EGM2008 vertical datum.",
    result="Labelling consistent across 32 atlas pages and all tables.", evidence=[]))
C.append(dict(id='C13', title='Naming and ordering standardisation', status='CORRECTED - VERIFIED',
    problem="Mixed names (Panchganga_River, 'Jayanti nala', 'Tulasii', 'Dhamni', 'Kumbhi_ River', trailing spaces); structures not numbered upstream to downstream.",
    reason="Free-text names carried from the KML.",
    method="A single river registry (config.py) drives every file, table and figure. Structure IDs (KTW/BR/WR/DAM/UNC-rr-nn) and map numbers are assigned in chainage order; source names are kept.",
    modified="config.py, s02_reconstruct.py.",
    validation="Automated check: only the 7 registry names appear in all tables (acceptance criterion 6). KT numbering in the source matches chainage order on all rivers (no discrepancy found).",
    result="Consistent 01–07 naming across directories, files, tables and figures.", evidence=[]))
C.append(dict(id='C14', title='Cartographic layout — overlap and readability inspection', status='CORRECTED - VERIFIED',
    problem="The first renders had overlapping labels: annotation leaders across plots, table columns running together, footers crossing the neatline, junction labels on end captions, weir-pair labels, bar values under legends, dam labels, and scale bars clipped by the map frame.",
    reason="Fixed-offset label placement; scale bar length set as a fraction of map width without checking the free space.",
    method="(1) Automated detector in style.save(): pairwise intersection of the rendered boxes of all visible text (titles, labels, drawn tick labels, legends, annotations), logged per figure. (2) Greedy collision-avoiding label placement. (3) Scale bar sized to the free width. (4) Atlas PDF rasterised with pdftoppm and inspected page by page.",
    modified="style.py (text_overlaps, place_labels), s03/s04/s05 layouts.",
    validation=f"Detector: 19 hits in the first pass (several were undrawn ticks; detector refined) → 0 text overlaps in all {ov.figure.nunique()} final figures (QC_text_overlap_register.csv). Page inspection found two defects the detector cannot see (scale-bar clipping on Maps 5.6/5.7), both fixed. 32 pages, all 420 × 297 mm, fonts embedded.",
    result="No text overlaps detected. Symbol-on-symbol proximity at dense clusters (e.g. Kasari km 0–9) is resolved by grouped labels ('4–5') and the structure tables.",
    evidence=[(f"{Q}/E07_atlas_pages_1.png", 'E7 — rasterised atlas pages 1–12 (pages 13–32 in E07_atlas_pages_2/3.png).')]))
C.append(dict(id='C15', title='Basin shapefile sliver polygon', status='CORRECTED - VERIFIED',
    problem="The basin shapefile has 2 records; record 1 is a 630 m² polygon.",
    reason="Raster-to-polygon conversion artefact (field 'gridcode').",
    method="Main polygon (2 566.2 km²) used for maps, clipping and statistics; the sliver is excluded and documented.",
    modified="Read-time selection in s02/style.py; corrected basin layer in the GPKG. Shapefile untouched.",
    validation="Areas computed in EPSG:32643.", result="Single clean basin boundary.", evidence=[]))
C.append(dict(id='C16', title='Sensitivity of the off-channel rejection rule (declared, not a correction)', status='DECLARED - SENSITIVITY',
    problem="The rejection rule removes 1.5–33 % of samples per river, so the analysis profile leans towards lower, on-channel samples.",
    reason="Bank, deck and vegetation residuals in FABDEM are positive outliers. A plain median would retain part of them.",
    method="Compared the analysis profile with a plain 330 m median of all samples (E04_sensitivity_offchannel_rejection.csv).",
    modified="None (diagnostic).",
    validation="; ".join(f"{r.river.replace(' River','')}: mean {r.mean_bias_m:+.2f} m, P95 {r.p95_bias_m:+.2f} m, fall {r.fall_allsamples_m:.1f}/{r.fall_qc_m:.1f} m" for _, r in sens.iterrows()),
    result="Mean effect 0.02–0.61 m; end-point fall unchanged on 4 rivers. Bhogavati fall changes from 27.2 m (all samples) to 18.6 m because samples below Radhanagari Dam are rejected. Kumbhi changes from 38.4 to 34.9 m and Dhamani from 50.5 to 49.4 m. Theil–Sen gradients (all samples) are unaffected and are the preferred gradient metric.", evidence=[]))

OPEN = [('O1', 'River origins', 'NOT CORRECTED - CLIENT DECISION', 'Supplied centrelines start at or near dams/reservoirs (Kasari 142 m and Bhogavati 147 m from dams) or at unexplained points (Dhamani, Kumbhi, Tulasi). Western Ghats headwaters (about 600–1 000 m) are absent. Extension from OSM waterways or DEM flow routing needs approval.'),
        ('O2', "Lower 'Dhamani' reach naming", 'NOT CORRECTED - CLIENT DECISION', 'Dhamani km 35.13–51.18 is named Kumbhi in the Kolhapur Gazetteer and OSM (Kumbhi would be 53.04 km, Dhamani 35.13 km). The KML definition is retained; both lengths are reported.'),
        ('O3', 'Panchganga centreline generalisation', 'FLAGGED - UNRESOLVED', f'{NLONG} segments longer than 200 m (max {SEGMAX:.0f} m). Profile artefacts are handled (C02); the geometry needs re-digitising from imagery for accurate chainage of structures.'),
        ('O4', 'Typography', 'FLAGGED - UNRESOLVED', 'Times New Roman is not installed in the processing environment; metric-compatible Liberation Serif is embedded. Re-running the scripts where Times New Roman is installed substitutes it automatically.'),
        ('O5', 'QGIS project', 'FLAGGED - UNRESOLVED', 'QGIS was not available to write a .qgz. A PyQGIS script (08/qgis/build_qgis_project.py) and QML styles build the project on the user machine.'),
        ('O6', 'Hydraulic effects', 'OUT OF SCOPE (category C)', 'No modelled or field-verified backwater/storage effects exist in the supplied data. Category B screening flags only (T07).')]


def build_pdf(path):
    doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title='Before-and-After Quality Control Report', author='Panchganga Atlas QC')
    def onpage(c, d):
        c.saveState(); c.setFont('Serif-I', 7.5); c.setFillColor(colors.HexColor('#8a8985'))
        c.drawString(15 * mm, 8 * mm, 'Panchganga River Basin Atlas — Before-and-After Quality Control Report (November 2026)')
        c.drawRightString(A4[0] - 15 * mm, 8 * mm, f"Page {d.page}"); c.restoreState()
    s = []
    s.append(Paragraph('Before-and-After Quality Control Report', H1))
    s.append(Paragraph('Panchganga River Basin Longitudinal Profile and Hydraulic Structures Atlas', ParagraphStyle('sub', parent=P, fontName='Serif-I', fontSize=12, leading=15)))
    s.append(Spacer(1, 4))
    s.append(Paragraph("<b>Principle.</b> An item is marked corrected only when there is a traceable data-processing explanation and an independent validation, not because a figure looks better. "
                       "Original archive files were never modified: every correction is implemented in the new scripts s01–s09 (08_SOURCE_CODE_AND_PROJECT/scripts) and written to new files. "
                       "Status terms: <b>CORRECTED – VERIFIED</b> (cause found, fix implemented, independently checked); <b>CORRECTED – PARTIALLY VERIFIED</b> (symptom handled or identity partly confirmed; residual action listed); "
                       "<b>FLAGGED – UNRESOLVED</b> (documented, cannot be resolved from available evidence); <b>NOT CORRECTED – CLIENT DECISION</b>; <b>DECLARED – SENSITIVITY</b>.", P))
    s.append(Paragraph('1. Summary of corrections', H2))
    rows = [['ID', 'Item', 'Status']] + [[c['id'], c['title'], c['status']] for c in C] + [[o[0], o[1], o[2]] for o in OPEN]
    t = tbl(rows, [12 * mm, 120 * mm, W - 132 * mm])
    t.setStyle(TableStyle([('TEXTCOLOR', (2, i + 1), (2, i + 1), colors.HexColor(STATUS_COL.get(r[2], '#52514e'))) for i, r in enumerate(rows[1:])]))
    s.append(t)
    s.append(Paragraph('2. Correction records', H2))
    for c in C:
        blk = [Paragraph(f"{c['id']}  {esc(c['title'])}", ParagraphStyle('h3', parent=H2, fontSize=11, spaceBefore=10)),
               tbl([['Field', 'Record'], ['1. Original problem', c['problem']], ['2. Technical reason', c['reason']], ['3. Correction method', c['method']],
                    ['4. Dataset / script modified', c['modified']], ['5. Validation performed', c['validation']], ['6. Final result & status', f"{c['result']}  [{c['status']}]"]],
                   [38 * mm, W - 38 * mm])]
        s.append(KeepTogether(blk))
        for pth, cap in c['evidence']:
            s.append(Spacer(1, 4)); s.append(img(pth)); s.append(Paragraph(cap, CAP))
    s.append(PageBreak())
    s.append(Paragraph('3. Items not corrected, unresolved or requiring client decision', H2))
    s.append(tbl([['ID', 'Item', 'Status', 'Detail']] + [list(o[:3]) + [o[3]] for o in OPEN], [10 * mm, 32 * mm, 38 * mm, W - 80 * mm]))
    s.append(Paragraph('4. Dam identification evidence', H2))
    s.append(tbl([['Dam', 'Identification', 'Status', 'Evidence']] + [[r.dam_id, r.identification, r.status, r.evidence] for _, r in dam.iterrows()], [14 * mm, 38 * mm, 55 * mm, W - 107 * mm]))
    s.append(Paragraph('5. Acceptance criteria (Section 14) — automated and documented checks', H2))
    s.append(tbl([['No.', 'Criterion', 'Result', 'Evidence']] + [[str(r.criterion_no), r.criterion, r.result, r.evidence] for _, r in acc.iterrows()], [9 * mm, 45 * mm, 26 * mm, W - 80 * mm]))
    s.append(Paragraph('6. Geometry correction log', H2))
    s.append(tbl([['River', 'Item', 'Before', 'After', 'Reason']] + [[r.river, r['item'], str(r.before), str(r.after), r.reason] for _, r in log.iterrows()], [26 * mm, 30 * mm, 42 * mm, 42 * mm, W - 140 * mm]))
    doc.build(s, onFirstPage=onpage, onLaterPages=onpage)


def build_md(path):
    L = ['# Before-and-After Quality Control Report', '', 'Panchganga River Basin Longitudinal Profile and Hydraulic Structures Atlas — November 2026', '',
         'An item is marked corrected only with a traceable processing explanation and an independent validation. Original files were never modified.', '', '## Summary', '', '| ID | Item | Status |', '|---|---|---|']
    L += [f"| {c['id']} | {c['title']} | {c['status']} |" for c in C] + [f"| {o[0]} | {o[1]} | {o[2]} |" for o in OPEN]
    for c in C:
        L += ['', f"## {c['id']} {c['title']}", '', f"**1. Original problem.** {c['problem']}", '', f"**2. Technical reason.** {c['reason']}", '', f"**3. Correction method.** {c['method']}", '',
              f"**4. Dataset/script modified.** {c['modified']}", '', f"**5. Validation.** {c['validation']}", '', f"**6. Final result.** {c['result']} **[{c['status']}]**"]
        for pth, cap in c['evidence']:
            L.append(f"\n![{cap}](QC_evidence/{os.path.basename(pth)})")
    L += ['', '## Not corrected / unresolved', ''] + [f"- **{o[0]} {o[1]}** — {o[2]}: {o[3]}" for o in OPEN]
    open(path, 'w').write("\n".join(L))


def build_assessment():
    o = old_sum.set_index('River'); n = SUM.set_index('river')
    txt = f"""# Phase 1 Technical Assessment of the Existing Work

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
""" + "\n".join(f"| {r['name']} | {o.loc[r['kml'],'Length_km']:.2f} | {n.loc[r['name'],'length_km']:.2f} | {o.loc[r['kml'],'Start_Elev_m']:.1f}/{o.loc[r['kml'],'End_Elev_m']:.1f} | {n.loc[r['name'],'z_start_m']:.1f}/{n.loc[r['name'],'z_end_m']:.1f} | {o.loc[r['kml'],'Weirs']} | {n.loc[r['name'],'n_kt_weir']} |" for r in RIVERS)
    open(f"{D['audit']}/00_Phase1_Technical_Assessment.md", 'w').write(txt)
    dq = f"""# Data Quality Report

| Dataset | Positional quality | Attribute quality | Completeness | Fitness for use |
|---|---|---|---|---|
| River KML | Dense (1.5–3 m vertices) except Panchganga (generalised, max 970 m chords); junctions meet within 0.3–14.5 m | Names inconsistent; stale HEC-RAS attributes | Headwaters missing on all tributaries | Good for chainage on 6 rivers; Panchganga approximate |
| KT-weir KML | All 51 KT lines cross their river (0 m) | No IDs, dimensions or crest levels; misspelt folders | 51 KT + 1 bandhara + 15 bridges + 1 unclassified | Good for location; insufficient for hydraulics |
| FABDEM (DEM.tif) | 1″ (~29 × 31 m) | EGM2008 heights; edited water surfaces along channels | No NoData tag; 2 km buffer | Terrain/water-surface profile only; not bed levels |
| OSM bridges | Metres to tens of metres | Sparse tags (50 of 71 assigned crossings unnamed) | 298 features / 270 clusters | Locations usable after cluster/duplicate review |
| OSM dams/weirs | As OSM | Unnamed, no heights | 10 dams, 5 weirs | Context; identities partly verified (T05c) |
| Basin shapefile | Raster-derived edges | 2 records incl. 630 m² sliver | Complete (2 566.2 km²) | Good after sliver removal |

DEM profile diagnostics per river (raw vs analysis profile):

| River | Samples flagged off-channel % | Interpolated % | RMSE raw−profile m | Adverse 500 m steps >0.5 m |
|---|---|---|---|---|
""" + "\n".join(f"| {r.river} | {r.pct_samples_above_local_baseline} | {r.pct_profile_interpolated} | {r.rmse_raw_vs_median_m} | {r.adverse_500m_steps_gt_0p5m} |" for _, r in SUM.iterrows())
    open(f"{D['audit']}/04_data_quality_report.md", 'w').write(dq)


if __name__ == '__main__':
    build_pdf(f"{D['audit']}/06_QC_Before_After_Report.pdf"); build_md(f"{D['audit']}/06_QC_Before_After_Report.md"); build_assessment()
    from pypdf import PdfReader
    print('pages', len(PdfReader(f"{D['audit']}/06_QC_Before_After_Report.pdf").pages))
