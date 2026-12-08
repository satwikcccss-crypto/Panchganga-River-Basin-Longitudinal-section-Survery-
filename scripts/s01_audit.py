"""s01_audit.py - Phase 1/2: complete archive inventory, CRS/metadata report and validation issues register."""
import os, sys, json, glob, hashlib, zipfile
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from config import *
from gislib import *

rows = []
def add(**k): rows.append(k)

def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()

def bbox_ll(xy, utm=True):
    if utm:
        lo, la = utm_to_ll(xy[:, 0], xy[:, 1])
    else:
        lo, la = xy[:, 0], xy[:, 1]
    return f"{lo.min():.4f}-{lo.max():.4f}E, {la.min():.4f}-{la.max():.4f}N"

# ---- KML rivers
kr = read_kml(F_RIVERS)
allc = np.vstack([k['coords'] for k in kr])
add(file="Input/Panchganga_Basin_Rivers.kml", dataset_type="Vector (KML 2.2)", geometry="LineString", crs="EPSG:4326 (KML default)",
    fields="name; ExtendedData only on Panchganga (FID, Count, Length, River, Reach, US/DS fields - HEC-RAS style)",
    records=len(kr), coverage=bbox_ll(allc, False), source="User-digitised river centrelines (origin of digitising undocumented)",
    limitations="Lines start at dam/reservoir sites, not at Western Ghats sources; Panchganga vertices ~500 m apart (generalised); Panchganga 'Length' attribute (51 750 m) stale vs geometry (81 448 m); names inconsistent (trailing spaces, 'Jayanti nala'); lower 'Dhamani' reach named Kumbhi in Gazetteer/OSM",
    application="Authoritative engineering centreline for chainage and structure assignment")
kt = read_kml(F_KTW)
allk = np.vstack([k['coords'] for k in kt])
add(file="Input/KT Weirs_Panchganga_Basin.kml", dataset_type="Vector (KML 2.2)", geometry="LineString (2-vertex crossing lines)", crs="EPSG:4326",
    fields="name, folder (river) only; no dimensions, crest levels or IDs", records=len(kt), coverage=bbox_ll(allk, False),
    source="User-digitised structure crossings", limitations="Mixes KT weirs (51), one bandhara, 15 bridges and 1 'Untitled Path'; folder names misspelt ('Dhamni', 'Tulasii', 'Kumbhi_ River'); no crest/sill levels",
    application="Dedicated KT-weir inventory; named bridges on Panchganga")
b = read_shp(F_BASIN)
add(file="Input/Panchganga_River_Basin.shp (+dbf, shx, prj, sbn, sbx, cpg, shp.xml)", dataset_type="Vector (ESRI Shapefile)", geometry="Polygon",
    crs="WGS 84 / UTM 43N (EPSG:32643, from .prj)", fields="Id, gridcode", records=len(b['geoms']),
    coverage=bbox_ll(np.vstack(b['geoms'][1][1])), source="Raster-to-polygon watershed (gridcode field indicates conversion from a raster)",
    limitations=f"Record 1 is a {polygon_area(b['geoms'][0][1][0]):.0f} m2 sliver polygon (conversion artefact); main polygon {polygon_area(b['geoms'][1][1][0])/1e6:.1f} km2; stair-stepped raster edges",
    application="Basin boundary for maps (sliver excluded)")
dem = DEM(F_DEM)
fin = np.isfinite(dem.a)
add(file="Output/DEM.tif", dataset_type="Raster (GeoTIFF, float32, LZW, tiled 256)", geometry="Grid 3525 x 2392",
    crs="EPSG:4326, PixelIsArea; 1 arc-second (~28.8 m E-W x 30.9 m N-S at 16.6N)", fields="Band 1 elevation (m)",
    records=int(fin.sum()), coverage=f"{dem.extent[0]:.4f}-{dem.extent[1]:.4f}E, {dem.extent[2]:.4f}-{dem.extent[3]:.4f}N",
    source="FABDEM via GEE 'projects/sat-io/open-datasets/FABDEM' (Panchganga_basin_FEBDEM.ipynb), basin + 2 km buffer",
    limitations=f"No NoData tag (outside-buffer cells are NaN: {int((~fin).sum()):,}); vertical reference EGM2008 geoid (not GTS/SoI levels); river surfaces reflect water level at TanDEM-X acquisition, not bed; range {np.nanmin(dem.a):.1f}-{np.nanmax(dem.a):.1f} m",
    application="DEM-derived longitudinal terrain profiles, hillshade basemap")
con_layers = gpkg_layers(F_GPKG)
for t, dt, srs, gt in con_layers:
    recs = read_gpkg(F_GPKG, t)
    xy = np.vstack([geom_coords(r['geometry']) for r in recs])
    lim = {"bridges": "One physical bridge may be several ways (270 cluster_ids for 298 features); most unnamed; type tags sparse",
           "bridges_points": "Representative points duplicating 'bridges'",
           "weirs": "5 generic OSM weirs, unnamed, none on the 7 study centrelines (see assignment)",
           "weirs_points": "Duplicate of 'weirs' as points", "dams": "10 dams, all unnamed in OSM; no height/crest data",
           "dams_points": "Duplicate of 'dams' as points", "waterways": "36 OSM river/canal ways; names differ from KML in places (Bhogawati, Tulsi, Dhamni)"}.get(t, "")
    add(file=f"Output/Panchganga_OSM.gpkg :: {t}", dataset_type="Vector (OGC GeoPackage)", geometry=gt, crs=f"EPSG:{srs}",
        fields=", ".join([k for k in recs[0] if k not in ('geometry', 'all_tags')][:40]) + ", all_tags(JSON)",
        records=len(recs), coverage=bbox_ll(xy), source=f"OpenStreetMap via Overpass, retrieved 2026-10-01 (DB 2026-05-06); {OSM_CREDIT}",
        limitations=lim, application="Bridge/dam/weir candidates; waterway names for verification")
add(file="Output/metadata.json; Output/ATTRIBUTION.txt", dataset_type="Metadata (JSON/text)", geometry="-", crs="declares EPSG:32643",
    fields="title, retrieval, bbox, layer counts, licence", records="-", coverage="bbox 73.721-74.643E, 16.308-16.926N", source="OSM extraction script",
    limitations="ATTRIBUTION lists roads, railway and POI layers that are NOT present in the GeoPackage", application="Licensing/attribution")
for sub in ["shapefiles", "csv"]:
    for f in sorted(glob.glob(f"{SRC}/Output/{sub}/*")):
        if sub == "shapefiles" and not f.endswith(".shp"):
            continue
        n = os.path.basename(f)
        if sub == "csv":
            d = pd.read_csv(f); rec = len(d)
        else:
            rec = len(read_shp(f[:-4])['geoms'])
        add(file=f"Output/{sub}/{n}", dataset_type="Vector (Shapefile)" if sub == "shapefiles" else "Table (CSV, lon/lat WGS84)",
            geometry="see GPKG layer of same name", crs="EPSG:32643" if sub == "shapefiles" else "EPSG:4326 (lon/lat columns)",
            fields="as GPKG (field names truncated to 10 chars in .dbf)" if sub == "shapefiles" else "as GPKG incl. all_tags",
            records=rec, coverage="as GPKG", source="Duplicate export of Panchganga_OSM.gpkg",
            limitations="DUPLICATE of GPKG layer - not used separately", application="Interchange copy")
add(file="Output/river_profile_outputs (2).zip", dataset_type="Archive", geometry="-", crs="-", fields="-", records=31, coverage="-",
    source="Previous Colab run", limitations="Byte-identical duplicate of the extracted folder 'river_profile_outputs (2)/'", application="None (duplicate)")
for f in sorted(glob.glob(f"{OLD}/*")):
    n = os.path.basename(f); ext = n.split('.')[-1]
    typ = {"csv": "Table (CSV)", "png": "Figure (PNG)", "html": "Interactive figure (Plotly HTML)", "xlsx": "Workbook (Excel)"}[ext]
    rec = len(pd.read_csv(f)) if ext == "csv" else "-"
    lim = "Superseded: monotonic isotonic fit + forced 0.02 m/km fall + edge-biased moving average distort DEM observations (see issues)"
    if "structures" in n:
        lim = "Superseded: 8 Dhamani KT weirs dropped, 'Untitled Path' counted as weir, snap distance measured from line midpoint, elevations from smoothed profile"
    add(file=f"Output/river_profile_outputs (2)/{n}", dataset_type=typ, geometry="-", crs="chainage in EPSG:32643", fields="-", records=rec,
        coverage="-", source="MTC_LC_Panchganaga_Basin.ipynb (v3)", limitations=lim, application="Reference for comparison only")
for f in sorted(glob.glob(f"{SRC}/Script/*.ipynb")):
    add(file=f"Script/{os.path.basename(f)}", dataset_type="Jupyter notebook (Colab)", geometry="-", crs="-", fields="-",
        records=len(json.load(open(f))['cells']), coverage="-", source="Project team",
        limitations="Colab-specific upload/download; see methodology review" if "MTC" in f else "Earth Engine export (FABDEM, EPSG:4326, 30 m)",
        application="Original processing")
inv = pd.DataFrame(rows)
inv.insert(0, "seq", range(1, len(inv) + 1))
inv.to_csv(f"{D['audit']}/01_dataset_inventory.csv", index=False)
print(f"inventory rows: {len(inv)}")

# ---------------------------------------------------------- duplicates check
z = zipfile.ZipFile(f"{OLD}.zip")
dup_same = sum(md5(os.path.join(OLD, n)) == hashlib.md5(z.read(n)).hexdigest() for n in z.namelist() if os.path.exists(os.path.join(OLD, n)))

# ---------------------------------------------------------- CRS & metadata report
crs_md = f"""# CRS and Metadata Report

| Dataset | Horizontal CRS | Vertical reference | Resolution / precision | Notes |
|---|---|---|---|---|
| Panchganga_Basin_Rivers.kml | EPSG:4326 (lon/lat) | none (2D) | vertex spacing: Panchganga ~10-970 m (median 10.6 m, many 200-500 m chords); others ~1.5-3 m | Projected to EPSG:32643 for all lengths/chainage |
| KT Weirs_Panchganga_Basin.kml | EPSG:4326 | none | 2-vertex crossing lines | |
| Panchganga_River_Basin.shp | EPSG:32643 (.prj ESRI WKT, WGS_1984_UTM_Zone_43N) | - | raster-derived edges | sliver record excluded |
| DEM.tif | EPSG:4326, PixelIsArea | EGM2008 geoid (inherited from Copernicus GLO-30 / FABDEM) | 1 arc-second = {dem.dx*3600:.3f} arc-sec; ~28.8 m x 30.9 m | No GDAL_NODATA tag; NaN outside basin buffer |
| Panchganga_OSM.gpkg | EPSG:32643 | - | OSM positional accuracy typically metres-tens of metres | lon/lat attribute columns rounded to 1e-6 deg (~0.1 m) |
| shapefiles/*.shp | EPSG:32643 | - | as GPKG | duplicate of GPKG |

**Working CRS adopted:** WGS 84 / UTM Zone 43N (EPSG:32643). The study area (73.71-74.66 E) lies 0.3-1.3 deg west of the
zone central meridian (75 E); UTM scale factor ranges 0.99960-0.99986, so grid distances differ from ellipsoidal distances by
at most -0.04 % (about -30 m on an 80 km river). This is reported, not corrected, and is well inside the
generalisation uncertainty of the centrelines.

**Projection implementation:** Transverse Mercator, Krueger 6th-order series (Karney 2011) implemented in `gislib.py`
(no PROJ available). Check against the GeoPackage's own EPSG:32643 coordinates for 298 bridge points: max difference
0.056 m, attributable to the 1e-6 deg rounding of the lon/lat columns.

**Vertical datum.** FABDEM inherits the Copernicus DEM vertical reference, EGM2008 (EPSG:3855). Values are therefore
heights above the EGM2008 geoid, *not* reduced levels referred to Survey of India GTS bench marks, which CWC practice uses
for gauge zeros and river surveys. The geoid-to-GTS offset in this region is not known from the supplied data; all
elevations in this atlas are labelled "m (EGM2008)". Absolute levels must not be compared directly with surveyed RLs,
HFLs or gauge readings without a local datum tie.

**DEM content over rivers.** Copernicus GLO-30 water bodies were hydro-flattened/edited in production (WorldDEM editing),
so along the channel the DEM records an edited water surface or bank-top terrain at acquisition time (2010-2015), not
the river bed. All profiles are therefore *DEM-derived longitudinal terrain/water-surface profiles*.

**Temporal metadata.** OSM extract retrieved 2026-10-01 (database timestamp 2026-05-06). DEM acquisition 2010-2015
(TanDEM-X), FABDEM release 2022. River and KT-weir KML: dates not recorded (file timestamps 2026-09-29 and 2026-10-07).
"""
open(f"{D['audit']}/02_CRS_and_metadata_report.md", "w").write(crs_md)
json.dump(dict(dup_zip_identical_members=dup_same), open(f"{D['audit']}/_audit_facts.json", "w"))
print("audit done; zip identical members:", dup_same)
