<div align="center">

# Panchganga River Basin: Longitudinal Profiles and Hydraulic Structures Atlas

**Engineering-grade longitudinal (L-section) profiles, hydraulic-structure inventories and publication-quality maps for the Panchganga River and six tributaries, Kolhapur district, Maharashtra, India**

*Outputs of the DST–SERB project "IoT and Geoinformatics Based Flood Monitoring and Prediction System"*

[![Code licence: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)
[![Docs & maps: CC BY 4.0](https://img.shields.io/badge/docs%20%26%20maps-CC%20BY%204.0-lightgrey.svg)](LICENSE-DOCS.md)
[![Elevation data: CC BY-NC-SA 4.0](https://img.shields.io/badge/elevation%20data-CC%20BY--NC--SA%204.0-orange.svg)](DATA_LICENSES.md)
[![Cite this work](https://img.shields.io/badge/cite-CITATION.cff-green.svg)](CITATION.cff)
[![Release](https://img.shields.io/github/v/release/satwikcccss-crypto/Panchganga-River-Basin-?label=release)](https://github.com/satwikcccss-crypto/Panchganga-River-Basin-/releases)

**Author: Satwik K Udupi**

</div>

<p align="center">
  <img src="assets/animated_basin_flow.svg" alt="Animated map of the Panchganga River system showing flow from the Sahyadri dams to the Krishna confluence" width="100%">
</p>

---

## Contents

- [About the project](#about-the-project)
- [Key results](#key-results)
- [Workflow](#workflow)
- [How the longitudinal profiles are built](#how-the-longitudinal-profiles-are-built)
- [River network](#river-network)
- [Repository layout](#repository-layout)
- [Downloads (release)](#downloads-release)
- [Reproducing the results](#reproducing-the-results)
- [Structure names](#structure-names)
- [Limitations](#limitations)
- [Licence and citation](#licence-and-citation)
- [Acknowledgement](#acknowledgement)

---

## About the project

This repository holds the processed data, scripts, reports and cartographic products for the longitudinal mapping of the **Panchganga River Basin**. The work was carried out under the DST–SERB project *"IoT and Geoinformatics Based Flood Monitoring and Prediction System"*.

Each river is traced from its upstream limit, through its villages, bridges, KT weirs and tributary junctions, to its confluence:

| Rivers mapped | Structures inventoried | Products |
|---|---|---|
| Panchganga, Kasari, Bhogavati, Dhamani, Kumbhi, Tulasi, Jayanti Nala | 51 KT weirs, 71 bridges, 13 dams, 1 bandhara, 1 unclassified crossing | Longitudinal profiles, statistical sheets, structure maps, a 32-page A3 atlas, a QC report and engineering tables |

<p align="center">
  <img src="assets/animated_longitudinal_profiles.svg" alt="Animated longitudinal profiles of the seven study rivers" width="100%">
</p>

## Key results

Elevations are in metres above the EGM2008 geoid and are derived from the FABDEM 30 m DEM, not surveyed bed levels.

| River | Length (km) | Upstream (m) | Confluence (m) | Fall (m) | Mean gradient (m/km) | KT weirs | Bridges | Joins |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Panchganga River | 81.4 | 535.3 | 526.1 | 9.2 | 0.113 | 4 | 20 | Krishna River (Narsinhwadi) |
| Kasari River | 74.3 | 584.3 | 535.3 | 49.0 | 0.659 | 16 | 12 | Panchganga (Prayag Chikhali) |
| Bhogavati River | 77.7 | 559.4 | 535.3 | 24.1 | 0.311 | 6 | 12 | Panchganga (Prayag Chikhali) |
| Dhamani River | 51.2 | 582.4 | 536.4 | 46.0 | 0.899 | 8 | 4 | Bhogavati (near Bahireshwar) |
| Kumbhi River | 37.0 | 574.5 | 543.1 | 31.4 | 0.849 | 8 | 3 | Dhamani (near Bahireshwar) |
| Tulasi River | 31.4 | 575.1 | 537.6 | 37.5 | 1.195 | 9 | 8 | Bhogavati (near Bid) |
| Jayanti Nala | 9.8 | 588.6 | 532.0 | 56.6 | 5.753 | 0 | 12 | Panchganga (Kolhapur) |

The full tables are in [`data/tables`](data/tables): river summary (T01), structure inventories (T04–T06), junctions (T09) and the structure name register (T14b).

## Workflow

```mermaid
flowchart LR
    subgraph IN["Input data"]
        A1["River centrelines<br/>(project KML)"]
        A2["KT weirs<br/>(project KML)"]
        A3["Bridges, dams, waterways<br/>(OpenStreetMap)"]
        A4["FABDEM 30 m DEM<br/>(EGM2008)"]
    end
    subgraph P["Processing (scripts/)"]
        S1["s01 Audit<br/>inventory, CRS, metadata"]
        S2["s02 Reconstruct<br/>geometry QC, chainage,<br/>profiles, structures"]
        S3["s03 Profiles<br/>L-sections and statistics"]
        S4["s04 Maps<br/>basin and structure maps"]
        S5["s05 Consolidated<br/>comparison figures"]
        S6["s06 QC evidence<br/>name and dam evidence"]
    end
    subgraph OUT["Outputs"]
        O1["Engineering tables<br/>CSV / XLSX"]
        O2["GIS layers<br/>GPKG / GeoJSON"]
        O3["A3 figures<br/>PDF / PNG 600 dpi / SVG"]
        O4["Atlas PDF and<br/>QC report"]
    end
    A1 & A2 & A3 & A4 --> S1 --> S2
    S2 --> S3 & S4 & S5 & S6
    S2 --> O1 & O2
    S3 & S4 & S5 --> O3
    S6 --> S7["s07–s09<br/>compile atlas, acceptance<br/>checks, QC report"] --> O4
```

## How the longitudinal profiles are built

Each profile is made to fall continuously downstream, and every tributary meets the river it joins at the same level.

```mermaid
flowchart TD
    A["River centreline<br/>(engineering geometry, chainage every 30 m)"] --> B["Channel terrain:<br/>lowest DEM value on a ±45 m cross-channel transect"]
    B --> C{"Clean the samples"}
    C -->|"remove"| C1["Off-channel spikes<br/>(> 1.5 m above local baseline)"]
    C -->|"remove"| C2["Dam embankment at the head<br/>(Kasari, Tulasi)"]
    C -->|"grade"| C3["Hydro-flattened DEM plateaus<br/>(0.5 m steps)"]
    C1 & C2 & C3 --> D["330 m running median"]
    D --> E["Exclude the first 300 m and last 500 m<br/>(dam toe and receiving-channel influence)"]
    E --> F["Reach averages over L/40 (0.5–2 km)"]
    F --> G["Weighted least-squares non-increasing fit<br/>(pool-adjacent-violators)"]
    G --> H["Minimum gradient 0.01 m/km:<br/>strictly decreasing at 1 mm precision"]
    H --> I["Junction closure: tributary tied to the receiving river,<br/>misclosure spread over the lower reach"]
    I --> J["Monotone-preserving smoothing<br/>(odd reflection keeps end levels)"]
    J --> K(["Final L-section<br/>checked by assertion: strictly decreasing"])
```

## River network

```mermaid
flowchart LR
    RD["Radhanagari Dam"] -.-> BH["Bhogavati River<br/>77.7 km"]
    TD["Tulshi Dam"] -.-> TU["Tulasi River<br/>31.4 km"]
    KD["Kumbhi Dam"] -.-> KU["Kumbhi River<br/>37.0 km"]
    DD["Dhamani Dam<br/>(under construction)"] -.-> DH["Dhamani River<br/>51.2 km"]
    KSD["Kasari Dam"] -.-> KA["Kasari River<br/>74.3 km"]
    TU -->|"near Bid"| BH
    KU -->|"near Bahireshwar"| DH
    DH -->|"near Bahireshwar"| BH
    BH -->|"Prayag Chikhali"| PG["Panchganga River<br/>81.4 km"]
    KA -->|"Prayag Chikhali"| PG
    JN["Jayanti Nala<br/>9.8 km"] -->|"Kolhapur"| PG
    PG -->|"Narsinhwadi"| KR(["Krishna River"])
    classDef dam fill:#f3e6dc,stroke:#7a3b10,color:#3a1c06;
    classDef river fill:#e8f1fb,stroke:#2a78d6,color:#0d2a4d;
    classDef sink fill:#ececec,stroke:#555,color:#222;
    class RD,TD,KD,DD,KSD dam;
    class BH,TU,KU,DH,KA,PG,JN river;
    class KR sink;
```

## Repository layout

```
├── assets/                  Animated SVGs used in this README
├── data/
│   ├── gis/                 Corrected centrelines and structures (GeoPackage, GeoJSON) + correction log
│   ├── profiles/            30 m longitudinal profile tables for each river (raw, cleaned and final columns)
│   └── tables/              Engineering tables T01–T14b (CSV) and workbook (XLSX)
├── docs/                    Technical assessment, data-quality report, QC before/after report, checklists
├── figures/
│   ├── profiles/            Longitudinal profile sheets (web previews; full A3 files in the release)
│   ├── analysis/            Statistical sheets and consolidated comparison figures
│   └── maps/                Basin, KT-weir, bridge, dam and per-river structure maps
├── scripts/                 Processing pipeline s01–s10, GIS helpers, QGIS project builder, original notebooks
├── CITATION.cff             How to cite this work
├── LICENSE                  MIT licence (code)
├── LICENSE-DOCS.md          CC BY 4.0 (documents, figures, maps, tables)
└── DATA_LICENSES.md         Third-party data terms (FABDEM, OpenStreetMap, Copernicus)
```

### Figure gallery

| Longitudinal profile | Structure map | Basin overview |
|---|---|---|
| <img src="figures/profiles/01_Panchganga_River_longitudinal_profile.png" width="300"> | <img src="figures/maps/01_Panchganga_River_structure_map.png" width="300"> | <img src="figures/maps/Basin_river_index_map.png" width="300"> |
| <img src="figures/profiles/02_Kasari_River_longitudinal_profile.png" width="300"> | <img src="figures/maps/Integrated_hydraulic_structures_map.png" width="300"> | <img src="figures/analysis/All_river_profiles_aligned_panels.png" width="300"> |

## Downloads (release)

The large products are attached to the [latest release](https://github.com/satwikcccss-crypto/Panchganga-River-Basin-/releases/latest):

| File | Contents |
|---|---|
| `Panchganga_River_Basin_Atlas_A3.pdf` | 32-page A3 atlas: basin map, all profiles, statistics and structure maps |
| `QC_Before_After_Report.pdf` | Quality-control report: every correction, its cause, method and verification |
| `Panchganga_Atlas_Outputs.zip` | Complete output folder (tables, GIS, A3 PDFs/PNGs, QC evidence) |
| `Panchganga_Atlas_600dpi_PNG_and_SVG.zip` | Print-ready 600 dpi PNG and editable SVG of every figure |
| `DEM_FABDEM_basin_clipped.zip` | FABDEM clipped to the basin (CC BY-NC-SA 4.0) |
| `Input_data.zip` | Original project inputs used by the scripts |

## Reproducing the results

```bash
git clone https://github.com/satwikcccss-crypto/Panchganga-River-Basin-.git
cd Panchganga-River-Basin-
pip install -r requirements.txt

# unzip Input_data.zip from the release into ./input_data, then:
export ATLAS_SRC="input_data/L Sections Panchganaga RB"     # optional: default location
export ATLAS_OUT="PANCHGANGA_RIVER_BASIN_ATLAS"              # optional: default location
cd scripts
python s01_audit.py && python s02_reconstruct.py && python s03_profiles.py && \
python s04_maps.py && python s05_consolidated.py && python s06_qc_evidence.py && \
python s07_compile.py && python s08_finalize.py && python s09_qc_report.py
```

Set `ATLAS_EXPORT=1` to also write 600 dpi PNG and SVG copies. The pipeline is pure Python and does not need GDAL. Projection: WGS 84 / UTM Zone 43N (EPSG:32643).

## Structure names

Names are never invented. Every name in the register [`T14b_structure_name_register.csv`](data/tables/T14b_structure_name_register.csv) records its source, its status and the evidence for it:

| Status | Meaning |
|---|---|
| `IDENTIFIED (client …)` | Name and coordinates supplied by the project team, matched to the structure within 70 m |
| `IDENTIFIED (Google name)` | Google Maps place matched to the structure by plus code within 25 m |
| `Source name` | Name from the project KML |
| `OSM name (road name)` | The road the bridge carries (marked † on figures) |
| `PROBABLE` | Strong but indirect evidence (for example a road-name match) |
| `UNNAMED - manual review required` | No name found; the locality is given for field checking |

## Limitations

- **Not surveyed levels.** Profiles come from a 30 m satellite DEM (FABDEM, ±1–3 m) and show a generalised bed and water-surface line. Use surveyed cross-sections or gauge levels for design.
- **Fitted lines.** The final profiles are least-squares fits that fall continuously. The raw DEM samples and the cleaned median are kept in every profile CSV, so the fit can be audited.
- **Junction closure.** The largest closure is on the Tulasi, about 6 m over the last 12 km. It comes from a DEM inconsistency between the Tulasi and Bhogavati water surfaces near Bid and should be checked against gauge levels.
- **Names under review.** 16 bridges and 5 small dams are unnamed and need field verification. See the [issues](https://github.com/satwikcccss-crypto/Panchganga-River-Basin-/issues).

## Licence and citation

| Component | Licence |
|---|---|
| Code (`scripts/`) | [MIT](LICENSE) © 2026 Satwik K Udupi |
| Documents, figures, maps, tables | [CC BY 4.0](LICENSE-DOCS.md) © 2026 Satwik K Udupi |
| DEM-derived elevation values | CC BY-NC-SA 4.0, inherited from FABDEM ([details](DATA_LICENSES.md)) |
| OpenStreetMap-derived features | ODbL 1.0, © OpenStreetMap contributors ([details](DATA_LICENSES.md)) |

You may use, share and adapt this work, including in reports and publications, **provided you credit the author**. Please cite it as:

> Udupi, S. K. (2026). *Panchganga River Basin: Longitudinal Profiles and Hydraulic Structures Atlas* (Version 1.0.0) [Data set and software]. Outputs of the DST–SERB project "IoT and Geoinformatics Based Flood Monitoring and Prediction System". https://github.com/satwikcccss-crypto/Panchganga-River-Basin-

```bibtex
@misc{udupi2026panchganga,
  author       = {Udupi, Satwik K},
  title        = {Panchganga River Basin: Longitudinal Profiles and Hydraulic Structures Atlas},
  year         = {2026},
  version      = {1.0.0},
  howpublished = {\url{https://github.com/satwikcccss-crypto/Panchganga-River-Basin-}},
  note         = {Outputs of the DST--SERB project "IoT and Geoinformatics Based Flood Monitoring and Prediction System"}
}
```

GitHub's **"Cite this repository"** button (from [`CITATION.cff`](CITATION.cff)) gives APA and BibTeX formats.

## Acknowledgement

This work was supported by the **Science and Engineering Research Board (SERB), Department of Science and Technology (DST), Government of India**, under the project *"IoT and Geoinformatics Based Flood Monitoring and Prediction System"*.

Data credits: FABDEM (Hawker et al., 2022, University of Bristol / Fathom), derived from Copernicus GLO-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA. OpenStreetMap © OpenStreetMap contributors (ODbL 1.0). Some structure names were checked against Google Maps (place names only; no map imagery is redistributed).

---

<p align="center"><sub>© 2026 Satwik K Udupi · Panchganga River Basin Atlas</sub></p>
