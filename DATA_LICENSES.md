# Third-party data and licences

The products in this repository combine the author's own work with third-party data. The author's own work is licensed under MIT (code) and CC BY 4.0 (documents, figures, maps, tables). The third-party terms below continue to apply to the parts derived from those data.

| Data | Used for | Licence and required credit |
|---|---|---|
| **FABDEM V1-2** (Hawker et al., 2022), University of Bristol / Fathom | All elevation values: longitudinal profiles, elevation columns in the tables, hillshade and relief on the maps, and the clipped DEM in the release | **CC BY-NC-SA 4.0**. Derived elevation data may be used for non-commercial purposes and must be shared under the same licence. Credit: Hawker, L., Uhe, P., Paulo, L., Sosa, J., Savage, J., Sampson, C. and Neal, J. (2022) A 30 m global map of elevation with forests and buildings removed. *Environmental Research Letters*, 17, 024016. https://doi.org/10.1088/1748-9326/ac4d4f |
| **Copernicus DEM GLO-30** (source of FABDEM) | As above | © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved |
| **OpenStreetMap** | Bridges, dams, generic weirs and background waterways (extract retrieved 2026-10-01) | **ODbL 1.0**. © OpenStreetMap contributors. https://www.openstreetmap.org/copyright |
| **Project KML/KMZ** (river centrelines, KT weirs, bandharas) | Centrelines and KT-weir inventory | Produced by the project team; released here under CC BY 4.0, © Satwik K Udupi |
| **Google Maps** | Checking structure names only (place names and plus codes recorded as evidence) | No Google map imagery or data layers are redistributed. Names are given with their source in `data/tables/T14b_structure_name_register.csv` |
| **Panchganga basin concept note** | Dam list and confluence localities | Cited as a source in the name register |

## What this means in practice

- **Figures, maps, reports and the atlas:** you may reuse them with credit to Satwik K Udupi. Because the relief shading and elevation values come from FABDEM, commercial reuse of the elevation content needs permission from the FABDEM licensors.
- **Profile and elevation tables (`data/profiles`, elevation columns in `data/tables`) and the clipped DEM:** CC BY-NC-SA 4.0. Credit Satwik K Udupi and FABDEM, use them non-commercially, and share derivatives under the same licence.
- **Structure geometries from OSM:** ODbL 1.0. Credit OpenStreetMap contributors, and share derived databases under ODbL.

This summary is for convenience and is not legal advice. The licence texts govern.
