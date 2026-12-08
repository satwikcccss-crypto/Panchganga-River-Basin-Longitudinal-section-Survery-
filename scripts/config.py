"""
config.py - single source of truth for paths, river registry, symbology and processing parameters.
Panchganga River Basin Longitudinal Profile & Hydraulic Structures Atlas.
"""
import os

SRC = os.environ.get("ATLAS_SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "input_data", "L Sections Panchganaga RB"))   # original archive (read-only)
OUT = os.environ.get("ATLAS_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "PANCHGANGA_RIVER_BASIN_ATLAS"))
SCRATCH = os.environ.get("ATLAS_SCRATCH", os.path.join(OUT, "_scratch")); os.makedirs(SCRATCH, exist_ok=True)

F_RIVERS = f"{SRC}/Input/Panchganga_Basin_Rivers.kml"
F_KTW = f"{SRC}/Input/KT Weirs_Panchganga_Basin.kml"
F_BASIN = f"{SRC}/Input/Panchganga_River_Basin"
F_DEM = f"{SRC}/Output/DEM.tif"
F_GPKG = f"{SRC}/Output/Panchganga_OSM.gpkg"
OLD = f"{SRC}/Output/river_profile_outputs (2)"

D = {k: f"{OUT}/{v}" for k, v in dict(
    audit="01_DATA_AUDIT", geom="02_CORRECTED_GEOMETRIES", ind="03_INDIVIDUAL_RIVER_PROFILES",
    cons="04_CONSOLIDATED_ANALYSIS", atlas="05_HYDRAULIC_STRUCTURE_ATLAS", tab="06_ENGINEERING_TABLES",
    exp="07_FINAL_CARTOGRAPHIC_EXPORTS", code="08_SOURCE_CODE_AND_PROJECT").items()}

# ---------------------------------------------------------------- river registry
# id, standard name, file stem, KML placemark name, KT-weir KML folder, colour (validated categorical slots)
RIVERS = [
    dict(no=1, name="Panchganga River", stem="01_Panchganga_River", folder="01_Panchganga", kml="Panchganga_River", ktfolder="Panchganga_River", color="#2a78d6", short="Panchganga"),
    dict(no=2, name="Kasari River",     stem="02_Kasari_River",     folder="02_Kasari",     kml="Kasari_River",     ktfolder="Kasari_River",     color="#eb6834", short="Kasari"),
    dict(no=3, name="Bhogavati River",  stem="03_Bhogavati_River",  folder="03_Bhogavati",  kml="Bhogavati_River",  ktfolder="Bhogavati_River",  color="#1baf7a", short="Bhogavati"),
    dict(no=4, name="Dhamani River",    stem="04_Dhamani_River",    folder="04_Dhamani",    kml="Dhamani_River",    ktfolder="Dhamni_River",     color="#6250d6", short="Dhamani"),
    dict(no=5, name="Kumbhi River",     stem="05_Kumbhi_River",     folder="05_Kumbhi",     kml="Kumbhi_River",     ktfolder="Kumbhi_ River",    color="#008300", short="Kumbhi"),
    dict(no=6, name="Tulasi River",     stem="06_Tulasi_River",     folder="06_Tulasi",     kml="Tulasi_River",     ktfolder="Tulasii_River",    color="#c98500", short="Tulasi"),
    dict(no=7, name="Jayanti Nala",     stem="07_Jayanti_Nala",     folder="07_Jayanti_Nala", kml="Jayanti nala",   ktfolder=None,               color="#e34948", short="Jayanti"),
]
BY_KML = {r["kml"]: r for r in RIVERS}
BY_NAME = {r["name"]: r for r in RIVERS}

# ---------------------------------------------------------------- processing parameters (documented in report)
SAMPLE_M = 30.0            # profile sampling interval along centreline (~ DEM ground resolution: 30 m N-S, 28.8 m E-W)
TAB_M = 500.0              # engineering chainage table interval
MEDIAN_WIN = 11            # centred running-median window (samples) -> 330 m; display/analysis profile
BASE_WIN = 61              # window (samples, 1.83 km) for local 10th-percentile baseline used to flag off-channel samples
TRANSECT_OFFSETS = (-45, -30, -15, 0, 15, 30, 45)   # m, perpendicular transect for corridor-minimum channel terrain
SPIKE_M = 1.5              # sample flagged off-channel if > SPIKE_M above local baseline
DAM_HEAD_M = 250.0         # head samples within this distance of a mapped dam line may be embankment samples
DAM_GRAD = 50.0            # ... if the head gradient to the toe exceeds this (m/km)
FLAT_MIN = 4               # >= 4 identical consecutive DEM values (>= 120 m) = hydro-flattened plateau
FLAT_MERGE_M = 2000.0      # plateau runs at the same level separated by <= 2 km are one flattened segment
MIN_SUPPORT = 3            # minimum on-channel samples in a 330 m window for a median estimate
FLAT_ISLAND_M = 1500.0     # non-flattened stretches <= 1.5 km between plateaus are bridged plateau-to-plateau
REACH_KM = 5.0             # fixed reach length for gradient analysis
SNAP = dict(kt_cross_m=0.0, kt_offset_max_m=100.0,   # KT weir lines must cross the centreline; else midpoint offset <=100 m
            bridge_cross_m=0.0, bridge_offset_max_m=50.0,
            dam_max_m=500.0, osm_weir_max_m=150.0,
            same_bridge_chainage_m=60.0, kml_osm_match_m=150.0)
H_SCREEN_M = 3.0           # SCREENING value only (typical KT-weir pond height order); NOT a surveyed crest level

# ---------------------------------------------------------------- symbology
INK = "#1f1f1f"; INK2 = "#52514e"; INK3 = "#8a8985"; GRID = "#e4e3df"; SURF = "#fcfcfb"
SYM = {  # structures are shape-coded in neutral ink so they never compete with river identity colours
    "KT weir":      dict(marker="^", face="#1f1f1f", edge="white", size=46, label="KT weir (user KML)"),
    "Weir (other)": dict(marker="v", face="#8a8985", edge="white", size=40, label="Other weir / bandhara"),
    "Bridge":       dict(marker="s", face="white",   edge="#1f1f1f", size=34, label="Bridge"),
    "Rail bridge":  dict(marker="s", face="#52514e", edge="#1f1f1f", size=34, label="Railway bridge"),
    "Dam":          dict(marker="D", face="#7a3b12", edge="white", size=52, label="Dam"),
    "Junction":     dict(marker="o", face="white",   edge="#1f1f1f", size=30, label="Tributary junction"),
}

FONT_PREF = ["Times New Roman", "Liberation Serif", "Tinos", "DejaVu Serif"]
OSM_CREDIT = "(c) OpenStreetMap contributors, ODbL 1.0"
DEM_CREDIT = "FABDEM (Hawker et al., 2022; GEE sat-io collection), derived from Copernicus GLO-30 (c) DLR e.V./Airbus, ESA"
CRS_TEXT = "Projection: WGS 84 / UTM Zone 43N (EPSG:32643)"
VDATUM = "m above EGM2008 geoid (FABDEM/Copernicus vertical reference; not GTS bench-mark levels)"

for p in D.values():
    os.makedirs(p, exist_ok=True)
for r in RIVERS:
    os.makedirs(f"{D['ind']}/{r['folder']}", exist_ok=True)

# ---------------------------------------------------------------- verified structure identities (evidence in T05c / T14)
DAM_IDS = {
    'DAM-06': dict(name='Radhanagari Dam', status='IDENTIFIED',
                   evidence='0.22 km from published coordinates 16.40611N 73.96000E (Wikipedia/India-WRIS D01033); at Bhogavati centreline start'),
    'DAM-05': dict(name='Radhanagari Dam, auxiliary structure', status='PROBABLE',
                   evidence='0.7 km from DAM-06 on the same reservoir; 250 m long'),
    'DAM-08': dict(name='Kasari Dam (Gelwade)', status='IDENTIFIED',
                   evidence='0.18 km from published "Kasari Dam main gate, Gelvade" 16.8561N 73.7942E (Wikimapia); Kasari Irrigation Project earth dam (Lok Sabha Q.7089, 1979); at Kasari centreline start'),
}
EXTRA_DAMS = [dict(dam_id='DAM-11', name='Kumbhi Dam (Lakhamapur)', status='LOCATION FROM PUBLISHED COORDINATES (not in OSM)', lat=16.524722, lon=73.863611,
                   evidence='16°31′29″N 73°51′49″E (Warana Power Co-op, Kumbhi project data); Kumbhi Medium Irrigation Project JI00523, Lakhamapur (India-WRIS); earthen dam, length 906 m, height 42.58 m (Kumbhi Medium Project description)')]

# ---------------------------------------------------------------- Google Maps name research (Nov 2026; see T14 name register)
# Method: (1) Google Maps "bridge"/"dam" place searches; each listed place's plus code decoded and matched to the structure
# coordinate (accepted only if <= 25 m for bridges, <= 150 m for dams);  (2) where no named place matches, Google Maps reverse
# geocode of the structure coordinate gives the plus code + locality -> "Bridge at <locality>" (official name not found).
GM = 'Google Maps (accessed 2026-11-23)'
DAM_IDS.update({
    'DAM-07': dict(name='Kode Budruk Dam', status='IDENTIFIED',
                   evidence=f'{GM}: dam search result "Kode Budruk" JVRF+35W, 42 m from dam line; "Kode Budruk dam lake" JVVC+5VF 0.32 km'),
    'DAM-09': dict(name='Kalamba Lake (Kalamba Tank) bund', status='PROBABLE',
                   evidence=f'{GM}: "Kalamba Lake" place pin 16.65417N 74.21280E, 0.51 km W of dam line (lake approx. 63 ha); reverse geocode M648+3XQ Kalambe Turf Thane'),
    'DAM-01': dict(name='Dam at Dajipur (Olavan)‡', status='LOCALITY ONLY', evidence=f'{GM} reverse geocode 8VH8+W3P Dajipur, Olavan; no named dam within 5 km'),
    'DAM-02': dict(name='Dam at Kumbhavde‡', status='LOCALITY ONLY', evidence=f'{GM} reverse geocode QQRF+VJF Kumbhavde; nearest named dam 4.1 km'),
    'DAM-03': dict(name='Dam at Gavadi (east)‡', status='LOCALITY ONLY', evidence=f'{GM} reverse geocode RQM3+4J5 Gavadi; nearest named dam 4.1 km'),
    'DAM-04': dict(name='Dam at Gavadi (west)‡', status='LOCALITY ONLY', evidence=f'{GM} reverse geocode RPJP+F25 Gavadi; nearest named dam 3.4 km'),
    'DAM-10': dict(name='Dam at Nagaon‡', status='LOCALITY ONLY', evidence=f'{GM} reverse geocode Q73P+CV2 Nagaon; Shiroli Lake 2.2 km (not matched)'),
})
DAM_IDS['DAM-08']['evidence'] += f'; {GM}: "Kasari Dam, Gelawade" VQ4V+WQG, 0.14 km'

# structure_id -> (display name, status, evidence).  ‡ = locality name from Google Maps reverse geocode (official name not found)
BRIDGE_NAMES = {
 'BR-02-06': ('Kasari River Bridge (SH 127)', 'IDENTIFIED', f'{GM}: "Kasari River Bridge" QX47+MFX, SH 127; 1 m'),
 'BR-02-07': ('SH 127 bridge at Porle T. Borgaon‡', 'LOCALITY ONLY', f'OSM ref SH127; {GM} reverse geocode PXXH+6QR Porle T.Borgaon; Porle KT Bandhara 118 m (different structure)'),
 'BR-02-09': ('Kasari R. Bridge (Kale–Pachwad Rd)', 'IDENTIFIED', f'{GM}: "Kasari River Bridge" P3V7+R92, Kale - Pachwad Rd; 6 m'),
 'BR-03-01': ('Bridge at Padali‡', 'LOCALITY ONLY', f'{GM} reverse geocode CX6G+84H Padali'),
 'BR-03-02': ('Bridge at Radhanagari‡', 'LOCALITY ONLY', f'{GM} reverse geocode C2G3+P8F Radhanagari'),
 'BR-03-06': ('Bridge at Rashiwade Bk.‡', 'LOCALITY ONLY', f'{GM} reverse geocode G4Q7+CGJ Rashiwade Bk.'),
 'BR-03-07': ('Bridge at Kurukali‡', 'LOCALITY ONLY', f'{GM} reverse geocode H4C7+989 Kurukali'),
 'BR-03-08': ('Bridge at Haldi‡', 'LOCALITY ONLY', f'{GM} reverse geocode H5W2+8W4 Haldi; Google lists "Bhogavati River Old Bridge" / "Old Haladi Panchaganga River Bridge" without coordinates - not matched'),
 'BR-03-09': ('Bridge at Mahe‡', 'LOCALITY ONLY', f'{GM} reverse geocode J4WQ+XHH Mahe; "Tulashi River Bridge" J4VP+XH5 is 390 m away (not matched)'),
 'BR-03-12': ('Bhogavati River Bridge (NH 166G)', 'IDENTIFIED', f'{GM}: "Bhogavati River Bridge" M5R8+J5W, MH SH 115; 16 m; OSM ref NH166G, ref:old SH115'),
 'BR-04-01': ('Bridge at Baveli‡', 'LOCALITY ONLY', f'{GM} reverse geocode GWCH+RXV Baveli'),
 'BR-04-03': ("SH 277 bridge ('Panchganga R. Br.')", 'IDENTIFIED (Google name)', f'{GM}: "Panchganga River Bridge" P354+FW3, MH SH 277; 15 m. Google river name differs from assigned river (Dhamani)'),
 'BR-05-03': ('Bridge at Gothe‡', 'LOCALITY ONLY', f'{GM} reverse geocode M2WG+HCQ Gothe'),
 'BR-06-02': ('Bridge at Kote‡', 'LOCALITY ONLY', f'{GM} reverse geocode H23J+VV3 Kote'),
}
for _sid, _pc in [('BR-07-01', 'M69F+W6'), ('BR-07-03', 'M6FG+CW'), ('BR-07-06', 'M6QM+J7'), ('BR-07-08', 'M6WM+W3'),
                  ('BR-07-09', 'M6XJ+GQ'), ('BR-07-10', 'P62J+5G'), ('BR-07-11', 'P62J+G9'), ('BR-07-12', 'P64H+FC')]:
    BRIDGE_NAMES[_sid] = (f'Jayanti Nala bridge ({_pc})‡', 'LOCALITY ONLY',
                          f'{GM}: no named bridge place at this crossing; reverse geocode {_pc} Kolhapur (city)')
# Google names for weir-cum-causeway decks (alias appended to the deck label)
DECK_ALIASES = {'BR-02-08': ('Bridge, Dharnakad', 'Q284+C4Q', 11), 'BR-02-10': ('Kasari Bridge', 'Q458+GGX', 3),
                'BR-03-03': ('Tarale Bridge', 'C2XG+6FF', 17), 'BR-06-07': ('Shiroli Bridge', 'J447+WJ8', 8)}

# ---------------------------------------------------------------- client-supplied basin information (2026-11-23)
# Panchganga basin concept note (Mahamitra) as relayed by the client: completed reservoirs Radhanagari, Tulshi, Kasari, Kumbhi;
# Dhamani Dam under construction.  Locations of Tulshi and Dhamani dams taken from Google Maps place plus codes and checked
# against the river centrelines (Tulshi: 92 m from Tulasi km 0.00; Dhamani: 38 m from Dhamani km 0.87).
CLIENT_NOTE = 'Panchganga basin concept note (Mahamitra), list supplied by client 2026-11-23'
EXTRA_DAMS += [
    dict(dam_id='DAM-12', name='Tulshi Dam', status='IDENTIFIED (client concept note + Google Maps location)', lat=16.525112, lon=74.015453,
         evidence=f'{CLIENT_NOTE}: completed reservoir, Tulsi sub-basin. Location: {GM} "Tulashi Dam" G2G8+25W near Dhamod; 92 m from Tulasi centreline start. Not mapped in OSM dam layer.'),
    dict(dam_id='DAM-13', name='Dhamani Dam (under construction)', status='IDENTIFIED (client concept note + Google Maps location)', lat=16.494437, lon=73.925938,
         evidence=f'{CLIENT_NOTE}: under construction, Dhamani sub-basin. Location: {GM} "Dhamani Dam" FWVG+Q9 (6-digit code, +/- 14 m); 38 m from Dhamani centreline km 0.87. Not mapped in OSM dam layer.'),
]
for _e in EXTRA_DAMS:
    if _e['dam_id'] == 'DAM-11':
        _e['status'] = 'IDENTIFIED (client concept note + published coordinates)'
        _e['evidence'] += f'; listed as completed reservoir in {CLIENT_NOTE}'
DAM_IDS['DAM-06']['evidence'] += f'; listed in {CLIENT_NOTE}'
DAM_IDS['DAM-08']['evidence'] += f'; listed in {CLIENT_NOTE}'
# confluence localities (client concept note); attached to junction table, not used to move any junction
JUNCTION_PLACES = {'Tulasi River': 'near Bid (Beed)', 'Kumbhi River': 'near Bahireshwar', 'Dhamani River': 'near Bahireshwar',
                   'Kasari River': 'Prayag Chikhali (Prayag Sangam)', 'Panchganga River': 'Narsinhwadi (Nrusinhwadi), Krishna River'}

DAM_HEAD_PT_M = 500   # toe search radius around a point-located dam (no embankment line available)
DAM_GRAD_PT = 25.0      # head-gradient threshold for point-located dams (river bed gradients here are < 5 m/km)

# ---------------------------------------------------------------- client-supplied bridge names with coordinates (2026-11-23)
# matched to the nearest structure; accepted when <= 70 m (distance recorded in evidence)
CB = 'Client-supplied bridge list 2026-11-23'
BRIDGE_NAMES.update({
 'BR-01-02': ('Chhatrapati Shivaji Maharaj Bridge (Shivaji Pul)', 'IDENTIFIED (client + KML)', f'{CB}: 16.707213N 74.217969E (49 m), Kolhapur–Ratnagiri Road; KML name "Shivaji Maharaj Bridge"; Google "Chhatrapati Shivaji Maharaj Bridge" P649+V57'),
 'BR-01-03': ('New Panchganga River Bridge (NH 166)', 'IDENTIFIED (client + Google)', f'{CB}: 16.707438N 74.217531E (17 m); KML name "NH166 Bridge"; {GM}: "Panchganga River New Bridge, Kolhapur" P648+XX5 (14 m)'),
 'BR-01-06': ('Pune–Bengaluru Hwy (NH 48) Bridge 1', 'IDENTIFIED (client + KML)', f'{CB}: NH-48 bridge 16.712063N 74.281094E (24 m); KML name "NH4 Bridge 1" (NH 4 renumbered NH 48); twin span'),
 'BR-01-07': ('Pune–Bengaluru Hwy (NH 48) Bridge 2', 'IDENTIFIED (client + KML)', f'{CB}: NH-48 bridge 16.712063N 74.281094E (7 m); KML name "NH4 Bridge 2"; twin span'),
 'BR-01-08': ('Panchganga R. Bridge, Valivade (Halondi KT weir deck)', 'IDENTIFIED (client)', f'{CB}: "Panchganga River Bridge, Valivade" 16.720138N 74.305156E (38 m); coincides with Halondi KT weir'),
 'BR-01-12': ('Panchganga Old Bridge, Ingali', 'IDENTIFIED (client + KML)', f'{CB}: 16.681413N 74.394219E (7 m); KML name "Panchganga Old Bridge"'),
 'BR-03-08': ('Old Haladi Panchganga Bridge', 'IDENTIFIED (client + Google)', f'{CB} (name, Kolhapur–Radhanagari Road); {GM}: "Old Haladi Panchaganga River Bridge" place pin 16.59545N 74.15217E, 40 m'),
 'BR-03-11': ('Panchganga R. Bridge, Kuditre–Koge (KT weir 6 deck)', 'IDENTIFIED (client + Google)', f'{CB}: 16.665338N 74.128906E (5 m); {GM}: "Panchganga River Bridge" M48H+4G9 (3 m); coincides with Bhogavati KT weir 6'),
 'BR-07-07': ('Hutatma Park New Bridge (Sathamari Rd)', 'PROBABLE (client name + road match)', f'{CB}: Hutatma Park New Bridge on Sathamari Road (no coordinates); OSM road name "Sathmari Galli"; {GM} "Hutatma Park" M6VM+G26 approx. 0.3 km'),
 'BR-07-10': ('Lady Wilson Bridge', 'IDENTIFIED (client)', f'{CB}: 16.700487N 74.231343E (9 m), Shivaji Road / Wilson Road'),
})
# names supplied without coordinates and not matched (kept in the register as open items):
UNMATCHED_CLIENT_NAMES = ['Kasaba Bawada–Shiye Bridge (KML "Kasaba Bawada Bridge" BR-01-05 retained)', 'Bhausingji Bridge (Bavada Road)',
                          'Juna Pool / Sahu Bridge (Sahu Road)', 'Ravivar Pool (Rajaram Road)']

# ---------------------------------------------------------------- monotone (hydrologically consistent) analysis profile
HEAD_TRIM_M = 300        # samples within 300 m of the upstream limit are not used in the fit (reservoir/dam-toe/junction contamination)
CONF_TRIM_M = 500        # samples within 500 m of the confluence are not used (corridor reaches the receiving channel)
GMAX_FACTOR = 3.0        # maximum allowed local gradient at the head/confluence = 3 x river Theil-Sen gradient ...
GMAX_MIN = 2.0           # ... but not less than 2 m/km
GMIN_M_PER_KM = 0.01     # minimum gradient imposed between fitted points (strict decrease at mm precision)

for _k, _v in DAM_IDS.items():
    if _v['status'] == 'LOCALITY ONLY':
        _v['evidence'] = f"Locality: {_v['name'].replace('‡', '').replace('Dam at ', '')}. " + _v['evidence']
        _v['name'] = 'Unnamed dam (manual review)'; _v['status'] = 'UNNAMED - manual review required'
BIN_FRAC = 1 / 40; BIN_MIN_M = 500; BIN_MAX_M = 2000   # reach-averaging length for the monotone fit
CLOSE_FRAC = 0.5; CLOSE_MIN_M = 2000                  # junction misclosure spread so added gradient <= 0.5 x mean gradient
