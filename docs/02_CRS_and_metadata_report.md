# CRS and Metadata Report

| Dataset | Horizontal CRS | Vertical reference | Resolution / precision | Notes |
|---|---|---|---|---|
| Panchganga_Basin_Rivers.kml | EPSG:4326 (lon/lat) | none (2D) | vertex spacing: Panchganga ~10-970 m (median 10.6 m, many 200-500 m chords); others ~1.5-3 m | Projected to EPSG:32643 for all lengths/chainage |
| KT Weirs_Panchganga_Basin.kml | EPSG:4326 | none | 2-vertex crossing lines | |
| Panchganga_River_Basin.shp | EPSG:32643 (.prj ESRI WKT, WGS_1984_UTM_Zone_43N) | - | raster-derived edges | sliver record excluded |
| DEM.tif | EPSG:4326, PixelIsArea | EGM2008 geoid (inherited from Copernicus GLO-30 / FABDEM) | 1 arc-second = 0.970 arc-sec; ~28.8 m x 30.9 m | No GDAL_NODATA tag; NaN outside basin buffer |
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
