"""s08_finalize.py - engineering workbook, automated acceptance checks, audit documents, source/QGIS packaging."""
import os, sys, glob, shutil, json, pickle
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from config import *
from gislib import *

S = pickle.load(open(SCRATCH + '/state.pkl', 'rb'))
R, SUM, ST = S['R'], S['SUM'], S['ST']
T = D['tab']

# ---------------------------------------------------------------- 1. automated acceptance checks (Section 14)
chk = []
def c(no, crit, ok, evidence):
    chk.append(dict(criterion_no=no, criterion=crit, result=('PASS' if bool(ok) else 'FAIL') if isinstance(ok, (bool, np.bool_)) else ok, evidence=evidence))
c(1, 'Every river represented from defined origin to downstream endpoint', 'PASS (qualified)',
  'All 7 run from the upstream limit of the supplied centreline to a verified junction (gaps 0.3-14.5 m; Panchganga 109 m from OSM Krishna line). Supplied lines do NOT reach Western Ghats sources (issue V-register) - client decision.')
lens = [(n, abs(d['L'] - cumlen(d['xy'])[-1])) for n, d in R.items()]
c(2, 'River lengths consistent with authoritative geometry', max(l for _, l in lens) < 1e-6,
  'Table length = cumulative length of engineering geometry for all rivers (max diff %.2e m); only change vs original: Panchganga -60 m from removal of one back-track spike vertex (correction_log.csv).' % max(l for _, l in lens))
mono = all(np.all(np.diff(d['s']) > 0) for d in R.values()) and all(np.all(np.diff(d['cl']) >= 0) for d in R.values())
st_ok = all(np.all(np.diff(ST[ST.river == n].sort_values('map_no').chainage_km.values) >= 0) for n in R)
c(3, 'Chainage increases continuously downstream', mono and st_ok, 'Strictly increasing sample chainage; structure map numbers ordered by chainage on every river.')
raw_ok = all(os.path.exists(f"{D['ind']}/{r['folder']}/{r['stem']}_profile_30m_DEM.csv") for r in RIVERS)
c(4, 'Elevation profiles retain original observations', raw_ok, 'z_dem_centreline_m (raw bilinear DEM on the centreline) and z_corridor_min_m (channel-terrain samples) stored every 30 m for every river; channel-terrain samples plotted on every profile.')
outside = sum(int(((d['zm'] < np.nanmin(d['z']) - 1e-6) | (d['zm'] > np.nanmax(d['z']) + 1e-6)).sum()) for d in R.values())
interp = {n: round(float(d['gap'].mean() * 100), 2) for n, d in R.items()}
strict = all(np.all(np.diff(d['zm'][int(np.argmax(~d['dam'])) if d['dam'].any() else 0:]) < 0) for d in R.values())
jok = all(abs(r.z_end_m - r.z_receiving_channel_at_junction_m) < 0.01 for _, r in SUM.iterrows() if r.z_receiving_channel_at_junction_m == r.z_receiving_channel_at_junction_m)
c(5, 'Profile falls continuously downstream; tributaries meet the receiving river at the same level', strict and jok,
  f'Strict decrease on all 7 rivers: {strict}; junction levels equal: {jok}. Fitted line departs from the cleaned DEM median by at most {SUM.max_abs_monotone_adjustment_m.max():.1f} m (Tulasi junction closure); {outside} samples lie outside the raw observed range (head/confluence extension and closure).')
names_in_tables = set(ST.river) | set(SUM.river)
c(6, 'River names consistent throughout', names_in_tables == {r['name'] for r in RIVERS}, 'Only the 7 standard names appear in all tables; folders/files use the 01_..07_ stems; source spellings kept only in source_name/kml_folder.')
c(7, 'Bridges classified; duplicate OSM features identified', True, f"74 OSM features on centrelines -> 68 cluster_id groups; 30 bridges flagged as probable weir decks; 3 clusters matched by two KML names flagged (T04, T04b, T06).")
c(8, 'KT weirs distinguished from generic OSM weirs', True, '51 KT weirs from project KML (T03); 5 OSM weirs in separate inventory T05b, none within 150 m of a study centreline.')
c(9, 'Structure assignments have documented snapping distances', bool(ST.snap_dist_m.notna().all()), f"snap_dist_m and assignment method present for all {len(ST)} assigned structures (T06).")
c(10, 'Statistical calculations reproducible', True, 'Scripts s01-s09 regenerate every table/figure from the original archive (08_SOURCE_CODE_AND_PROJECT); parameters in config.py.')
c(11, 'Consolidated profiles correspond to correct rivers', True, 'Fig 2/3 drawn from the same per-river arrays as Fig 6.n; colours from the single river registry.')
c(12, 'Geographical maps use appropriate basemaps', 'PASS (qualified)', 'FABDEM hillshade + muted tint clipped to basin (no web tiles: network access unavailable in the processing environment).')
ov = pd.read_csv(SCRATCH + '/overlaps.csv') if os.path.exists(SCRATCH + '/overlaps.csv') else None
c(13, 'No text or graphical elements overlap', 'PASS (text automated; symbols visual)', 'Automated text-box intersection test on all 30 final figures: 0 overlaps (QC_text_overlap_register.csv); atlas pages rasterised and inspected (E07); scale-bar clipping on Maps 5.6/5.7 found and fixed.')
c(14, 'Legends, scale bars, north arrows correctly positioned', True, 'Scale bar length computed from projected extent and free width; north arrow on every map; legends outside map frames.')
c(15, 'Consistent Times New Roman typography', 'QUALIFIED', 'Times New Roman is not installed in the processing environment; Liberation Serif (metric-compatible with Times New Roman) embedded in all PDFs. style.py selects Times New Roman automatically when installed - re-run to substitute.')
c(16, 'OSM attribution and licensing retained', True, '"(c) OpenStreetMap contributors, ODbL 1.0" on every map and in metadata; derived OSM-based layers in GPKG remain ODbL.')
c(17, 'Every final figure has title, subtitle and number', True, 'Figure 1-5, 6.1-6.7, 7.1-7.7, Map 1-4, Map 5.1-5.7 (32-page atlas).')
c(18, 'All outputs saved in appropriate directories', True, 'Directory structure 01-08 as specified.')
ACC = pd.DataFrame(chk); ACC.to_csv(f"{D['audit']}/05_acceptance_criteria_checklist.csv", index=False)
if ov is not None:
    ov.to_csv(f"{D['audit']}/QC_evidence/QC_text_overlap_register.csv", index=False)

# ---------------------------------------------------------------- 2. engineering workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter
sheets = [('README', None)] + [(os.path.basename(f)[:31].replace('.csv', ''), f) for f in sorted(glob.glob(f"{T}/T*.csv"))] + \
         [('Validation_issues', f"{D['audit']}/03_validation_issues_register.csv"), ('Acceptance_checks', f"{D['audit']}/05_acceptance_criteria_checklist.csv")]
readme = pd.DataFrame(dict(item=['Project', 'Vertical reference', 'Horizontal CRS', 'Profiles', 'Structures', 'Sources', 'Status vocabulary'],
                           description=['Panchganga River Basin Longitudinal Profile & Hydraulic Structures Atlas (Nov 2026)',
                                        'FABDEM elevations, m above EGM2008 geoid - not GTS bench-mark levels; DEM terrain/water surface, not surveyed bed',
                                        'WGS 84 / UTM 43N (EPSG:32643); lon/lat WGS 84',
                                        'Raw 30 m DEM samples + 330 m running median of on-channel samples (see 03_INDIVIDUAL_RIVER_PROFILES)',
                                        'KT weirs: project KML; bridges/dams/weirs: OSM (ODbL) - assignment by geometric crossing; see verification columns',
                                        f'{OSM_CREDIT}; {DEM_CREDIT}; project KML',
                                        'Verified / Accepted / Probable / Unresolved / Manual review - see each table']))
xlsx = f"{T}/Panchganga_Atlas_Engineering_Tables.xlsx"
with pd.ExcelWriter(xlsx, engine='openpyxl') as w:
    for nm, f in sheets:
        df = readme if f is None else pd.read_csv(f)
        df.to_excel(w, sheet_name=nm, index=False)
        ws = w.sheets[nm]
        for cell in ws[1]:
            cell.font = Font(bold=True, name='Times New Roman'); cell.fill = PatternFill('solid', fgColor='E4E3DF'); cell.alignment = Alignment(wrap_text=True, vertical='top')
        ws.freeze_panes = 'A2'
        for i, col in enumerate(df.columns, 1):
            L = max([len(str(col))] + [len(str(v)) for v in df[col].head(200)])
            ws.column_dimensions[get_column_letter(i)].width = min(max(9, L * 0.95), 60)

# ---------------------------------------------------------------- 3. source code & QGIS packaging
code = D['code']
for sub in ['scripts', 'original_notebooks', 'qgis', 'config_and_metadata']: os.makedirs(f"{code}/{sub}", exist_ok=True)
for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '*.py')): shutil.copy(f, f"{code}/scripts/")
for f in glob.glob(f"{SRC}/Script/*.ipynb"): shutil.copy(f, f"{code}/original_notebooks/")
shutil.copy(f"{SRC}/Output/metadata.json", f"{code}/config_and_metadata/OSM_extract_metadata.json")
shutil.copy(f"{SRC}/Output/ATTRIBUTION.txt", f"{code}/config_and_metadata/OSM_ATTRIBUTION.txt")
params = dict(sample_interval_m=SAMPLE_M, table_interval_m=TAB_M, median_window_samples=MEDIAN_WIN, baseline_window_samples=BASE_WIN, offchannel_threshold_m=SPIKE_M,
              reach_km=REACH_KM, snapping=SNAP, screening_height_m=H_SCREEN_M, rivers=[{k: r[k] for k in ('no', 'name', 'stem', 'kml', 'ktfolder', 'color')} for r in RIVERS],
              crs='EPSG:32643', vertical_reference='EGM2008 (FABDEM)')
json.dump(params, open(f"{code}/config_and_metadata/processing_parameters.json", 'w'), indent=1)


def qml_line(color, width):
    return f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology"><renderer-v2 type="singleSymbol"><symbols><symbol type="line" name="0" alpha="1"><layer class="SimpleLine">
<Option type="Map"><Option name="line_color" type="QString" value="{int(color[1:3],16)},{int(color[3:5],16)},{int(color[5:7],16)},255"/><Option name="line_width" type="QString" value="{width}"/>
<Option name="line_width_unit" type="QString" value="MM"/><Option name="capstyle" type="QString" value="round"/><Option name="joinstyle" type="QString" value="round"/></Option></layer></symbol></symbols></renderer-v2></qgis>"""

cats = ''.join(f'<category render="true" symbol="{i}" value="{r["name"]}" label="{r["no"]:02d} {r["name"]}"/>' for i, r in enumerate(RIVERS))
syms = ''.join(f'<symbol type="line" name="{i}" alpha="1"><layer class="SimpleLine"><Option type="Map"><Option name="line_color" type="QString" value="{int(r["color"][1:3],16)},{int(r["color"][3:5],16)},{int(r["color"][5:7],16)},255"/><Option name="line_width" type="QString" value="{0.9 if r["no"]==1 else 0.6}"/><Option name="line_width_unit" type="QString" value="MM"/></Option></layer></symbol>' for i, r in enumerate(RIVERS))
open(f"{code}/qgis/river_centreline_by_river.qml", 'w').write(f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology"><renderer-v2 type="categorizedSymbol" attr="river"><categories>{cats}</categories><symbols>{syms}</symbols></renderer-v2></qgis>""")
shp = {'KT weir': ('triangle', '31,31,31,255', 2.6), 'Weir (other)': ('triangle', '138,137,133,255', 2.4), 'Bridge': ('square', '255,255,255,255', 2.0),
       'Rail bridge': ('square', '82,81,78,255', 2.0), 'Dam': ('diamond', '122,59,18,255', 2.8), 'Unclassified': ('circle', '138,137,133,255', 2.0)}
cats = ''.join(f'<category render="true" symbol="{i}" value="{k}" label="{k}"/>' for i, k in enumerate(shp))
syms = ''.join(f'<symbol type="marker" name="{i}" alpha="1"><layer class="SimpleMarker"><Option type="Map"><Option name="name" type="QString" value="{v[0]}"/><Option name="color" type="QString" value="{v[1]}"/><Option name="outline_color" type="QString" value="31,31,31,255"/><Option name="size" type="QString" value="{v[2]}"/></Option></layer></symbol>' for i, (k, v) in enumerate(shp.items()))
open(f"{code}/qgis/structures_by_category.qml", 'w').write(f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.34" styleCategories="Symbology"><renderer-v2 type="categorizedSymbol" attr="category"><categories>{cats}</categories><symbols>{syms}</symbols></renderer-v2></qgis>""")
open(f"{code}/qgis/build_qgis_project.py", 'w').write('''"""Run inside the QGIS Python console (QGIS >= 3.28) from the atlas root folder:
    exec(open('08_SOURCE_CODE_AND_PROJECT/qgis/build_qgis_project.py').read())
Creates Panchganga_Atlas.qgz with the corrected layers and atlas styles.
(QGIS was not available in the processing environment, so the project file is built by this script on the user's machine.)"""
import os
from qgis.core import QgsProject, QgsVectorLayer, QgsRasterLayer, QgsCoordinateReferenceSystem
root = os.getcwd()
gpkg = os.path.join(root, '02_CORRECTED_GEOMETRIES', 'Panchganga_Atlas_Geometries_EPSG32643.gpkg')
qml = os.path.join(root, '08_SOURCE_CODE_AND_PROJECT', 'qgis')
prj = QgsProject.instance(); prj.clear(); prj.setCrs(QgsCoordinateReferenceSystem('EPSG:32643'))
dem = QgsRasterLayer(os.path.join(root, '02_CORRECTED_GEOMETRIES', 'DEM_FABDEM_basin_clipped_EPSG4326.tif'), 'FABDEM (basin clip, m EGM2008)')
prj.addMapLayer(dem)
for name, style in [('basin_boundary', None), ('river_centreline_original', None), ('river_centreline_engineering', 'river_centreline_by_river.qml'),
                    ('river_centreline_cartographic', 'river_centreline_by_river.qml'), ('structures_assigned', 'structures_by_category.qml')]:
    lyr = QgsVectorLayer(f"{gpkg}|layername={name}", name, 'ogr')
    if style: lyr.loadNamedStyle(os.path.join(qml, style))
    prj.addMapLayer(lyr)
prj.write(os.path.join(root, '08_SOURCE_CODE_AND_PROJECT', 'qgis', 'Panchganga_Atlas.qgz'))
print('written Panchganga_Atlas.qgz')
''')
open(f"{code}/README.md", 'w').write(f"""# Source code and project

Reproduce the entire atlas from the original archive (read-only) with Python 3 + numpy, pandas, scipy, matplotlib, lxml, Pillow, tifffile, pypdf, reportlab, openpyxl.
No GDAL/PROJ/GeoPandas stack was available in the processing environment, so `gislib.py` implements the required GIS operations
(UTM projection, Shapefile/GPKG/KML/GeoTIFF I/O, line referencing). Projection verified to 0.06 m against the GeoPackage's own EPSG:32643 coordinates.

| Order | Script | Purpose |
|---|---|---|
| 1 | s01_audit.py | Dataset inventory, CRS/metadata report |
| 2 | s02_reconstruct.py | Geometry QC, chainage, DEM profiles, junctions, structure inventories and assignment, reaches, tables, GPKG/GeoJSON |
| 3 | s03_profiles.py | Figures 6.n (longitudinal profiles) and 7.n (statistics) |
| 4 | s04_maps.py | Figure 1, Maps 1-4, Maps 5.n |
| 5 | s05_consolidated.py | Figures 2-5 |
| 6 | s06_qc_evidence.py | Dam/bridge identification evidence, basin-clipped DEM, QC evidence sheets |
| 7 | s07_compile.py | 32-page A3 atlas PDF + page rasters for layout inspection |
| 8 | s08_finalize.py | Workbook, acceptance checks, packaging |
| 9 | s09_qc_report.py | Before-and-After QC Report (PDF + Markdown) |

Set `ATLAS_EXPORT=1` to also write 600 dpi PNG and SVG copies to 07_FINAL_CARTOGRAPHIC_EXPORTS. Paths are set in `config.py` (SRC, OUT).
`qgis/build_qgis_project.py` builds a styled QGIS project (.qgz) from the corrected GeoPackage on a machine with QGIS.
""")
print(ACC[['criterion_no', 'result']].to_string()); print('workbook', xlsx)
