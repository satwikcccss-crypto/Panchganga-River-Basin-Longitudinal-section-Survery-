# Source code and project

Author: Satwik K Udupi · Licence: MIT

Reproduce the entire atlas from the original archive (read-only) with Python 3 + numpy, pandas, scipy, matplotlib, lxml, Pillow, tifffile, pypdf, reportlab, openpyxl, scikit-image (`pip install -r ../requirements.txt`).
The pipeline does not need GDAL/PROJ/GeoPandas: `gislib.py` implements the required GIS operations
(UTM projection, Shapefile/GPKG/KML/GeoTIFF I/O, line referencing). Projection verified to 0.06 m against the GeoPackage's own EPSG:32643 coordinates.

| Order | Script | Purpose |
|---|---|---|
| 1 | s01_audit.py | Dataset inventory, CRS/metadata report |
| 2 | s02_reconstruct.py | Geometry QC, chainage, DEM profiles, junctions, structure inventories and assignment, reaches, tables, GPKG/GeoJSON |
| 3 | s03_profiles.py | Longitudinal profile and statistical sheets for each river |
| 4 | s04_maps.py | Basin index map, KT-weir/bridge/dam/integrated maps, per-river structure maps |
| 5 | s05_consolidated.py | Consolidated comparison figures |
| 6 | s06_qc_evidence.py | Dam/bridge identification evidence, basin-clipped DEM, QC evidence sheets |
| 7 | s07_compile.py | 32-page A3 atlas PDF + page rasters for layout inspection |
| 8 | s08_finalize.py | Workbook, acceptance checks, packaging |
| 9 | s09_qc_report.py | Before-and-After QC Report (PDF + Markdown) |

Set `ATLAS_EXPORT=1` to also write 600 dpi PNG and SVG copies to 07_FINAL_CARTOGRAPHIC_EXPORTS. Paths: environment variables `ATLAS_SRC` (original archive), `ATLAS_OUT` (output folder) and `ATLAS_SCRATCH` (working files), with defaults in `config.py`.
`make_readme_svgs.py` rebuilds the animated SVGs in `assets/` (run from the repository root). `olc.py` encodes/decodes plus codes used to match Google Maps names.
`qgis/build_qgis_project.py` builds a styled QGIS project (.qgz) from the corrected GeoPackage on a machine with QGIS.
