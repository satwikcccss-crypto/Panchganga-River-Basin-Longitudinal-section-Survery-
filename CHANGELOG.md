# Changelog

## [1.0.0] — 2026-12-08

First public release.

### Added
- Longitudinal profiles of seven rivers (Panchganga, Kasari, Bhogavati, Dhamani, Kumbhi, Tulasi, Jayanti Nala). The profiles fall continuously downstream, and tributaries meet the receiving river at the same level.
- Inventories of 51 KT weirs, 71 bridges, 13 dams, 1 bandhara and 1 unclassified crossing, assigned to the river centrelines by exact geometric intersection.
- A structure name register with source, status and evidence for every name, from client lists, the project KML, Google Maps and OSM.
- Dam identification: Radhanagari, Kasari, Kumbhi, Tulshi, Dhamani (under construction) and Kode Budruk; Kalamba Lake bund (probable).
- Basin, KT-weir, bridge, dam and per-river structure maps (A3, Times New Roman, transparent legends, north arrow and scale bar).
- A 32-page A3 atlas, a QC before/after report and engineering tables (CSV/XLSX).
- A reproducible pure-Python pipeline (`scripts/s01`–`s09`).

### Corrected (see docs/06_QC_Before_After_Report.md)
- Panchganga km 10.15 elevation spike (off-channel centreline vertex).
- Kasari and Tulasi head reaches sampled on dam embankments.
- Staircase steps from hydro-flattened DEM plateaus.
- Abrupt drops and rises at the upstream limits and confluences.
