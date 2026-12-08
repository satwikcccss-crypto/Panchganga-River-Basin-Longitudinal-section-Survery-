# Data Quality Report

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
| Panchganga River | 0.7 | 93.85 | 0.35 | 0 |
| Kasari River | 8.6 | 29.14 | 0.88 | 0 |
| Bhogavati River | 12.6 | 19.22 | 0.84 | 0 |
| Dhamani River | 8.6 | 8.61 | 0.77 | 0 |
| Kumbhi River | 8.3 | 10.13 | 0.75 | 0 |
| Tulasi River | 5.0 | 2.58 | 2.3 | 0 |
| Jayanti Nala | 0.0 | 1.21 | 1.22 | 0 |