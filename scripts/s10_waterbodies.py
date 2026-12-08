"""s10_waterbodies.py - Section 12: waterbody extraction from FABDEM hydro-flattened surfaces, classification,
dam association, verified-name register, settlements reference layer, separate GIS layers."""
import os, sys, pickle, json
import numpy as np, pandas as pd
from scipy import ndimage
from skimage import measure
sys.path.insert(0, os.path.dirname(__file__))
from config import *
from gislib import *

S = pickle.load(open(SCRATCH + '/state.pkl', 'rb'))
R, ST, OD = S['R'], S['ST'], S['OD']
dem = DEM(F_DEM); a = dem.a
damid = pd.read_csv(f"{D['tab']}/T05c_dam_identification_evidence.csv")

# ---------------------------------------------------------------- 1. flat (hydro-flattened) components
fin = np.isfinite(a)
eq = fin.copy()
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        if dy == 0 and dx == 0: continue
        sh = np.roll(np.roll(a, dy, 0), dx, 1)
        eq &= (sh == a)
eq[0, :] = eq[-1, :] = eq[:, 0] = eq[:, -1] = False
lab, nlab = ndimage.label(eq, structure=np.ones((3, 3)))
sizes = ndimage.sum(np.ones_like(a), lab, index=np.arange(1, nlab + 1))
MIN_PX = 6                                   # ~0.55 ha at this latitude
px_area = (dem.dx * 111320 * np.cos(np.radians(16.62))) * (dem.dy * 110600)

# river lines (study + OSM) for channel test
lines = [d['xy'] for d in R.values()] + [p[1] for w in read_gpkg(F_GPKG, 'waterways') for p in w['geometry'][1]]
study_lines = {n: d['xy'] for n, d in R.items()}
dams = {d['osm_id']: geom_coords(d['geometry']) for d in read_gpkg(F_GPKG, 'dams')}


def min_dist(pts, line):
    a0, b0 = line[:-1], line[1:]; ab = b0 - a0; L2 = (ab ** 2).sum(1); L2[L2 == 0] = 1e-9
    out = np.empty(len(pts))
    for i, p in enumerate(pts):
        t = np.clip(((p - a0) * ab).sum(1) / L2, 0, 1); f = a0 + ab * t[:, None]; out[i] = np.sqrt(((f - p) ** 2).sum(1)).min()
    return out


ring_basin = basin_ring()
from matplotlib.path import Path as MPath
bpath = MPath(ring_basin)
recs = []
objs = ndimage.find_objects(lab)
for k, sl in enumerate(objs, 1):
    if sizes[k - 1] < MIN_PX: continue
    comp = lab[sl] == k
    val = float(a[sl][comp][0])
    # grow by 1 px into same-valued neighbours (edge pixels are not 'flat' by the 8-neighbour test)
    big = np.zeros((comp.shape[0] + 2, comp.shape[1] + 2), bool); big[1:-1, 1:-1] = comp
    r0, c0 = sl[0].start - 1, sl[1].start - 1
    win = np.full(big.shape, np.nan)
    rr0, rr1 = max(r0, 0), min(r0 + big.shape[0], a.shape[0]); cc0, cc1 = max(c0, 0), min(c0 + big.shape[1], a.shape[1])
    win[rr0 - r0:rr1 - r0, cc0 - c0:cc1 - c0] = a[rr0:rr1, cc0:cc1]
    grown = ndimage.binary_dilation(big, structure=np.ones((3, 3))) & (win == val)
    npx = int(grown.sum()); area_ha = npx * px_area / 1e4
    rows, cols = np.where(grown)
    lon = dem.x0 + (cols + c0 + 0.5) * dem.dx; lat = dem.y0 - (rows + r0 + 0.5) * dem.dy
    ux, uy = ll_to_utm(lon, lat); pts = np.column_stack([ux, uy])
    cx, cy = pts.mean(0)
    if not bpath.contains_point((cx, cy)):
        inbasin = False
    else:
        inbasin = True
    samp = pts[np.linspace(0, len(pts) - 1, min(len(pts), 60)).astype(int)]
    dline = np.min([min_dist(samp, L) for L in lines], axis=0)
    frac_on_river = float((dline <= 90).mean())
    dstudy = {n: float(np.median(min_dist(samp, L))) for n, L in study_lines.items()}
    nearest_study = min(dstudy, key=dstudy.get)
    # dam association: dam line within 200 m of the waterbody
    assoc = ''
    for oid, dl in dams.items():
        dd = min_dist(dl[np.linspace(0, len(dl) - 1, min(len(dl), 30)).astype(int)], pts[np.linspace(0, len(pts) - 1, min(len(pts), 400)).astype(int)]
                      if len(pts) > 1 else np.vstack([pts, pts + 1]))
        if dd.min() <= 200:
            assoc = OD.loc[OD.osm_id == oid, 'dam_id'].iloc[0]; break
    # polygon
    cont = measure.find_contours(np.pad(grown, 1).astype(float), 0.5)
    ring = max(cont, key=len)
    rlon = dem.x0 + (ring[:, 1] - 1 + c0 + 0.5) * dem.dx; rlat = dem.y0 - (ring[:, 0] - 1 + r0 + 0.5) * dem.dy
    rx, ry = ll_to_utm(rlon, rlat); poly = douglas_peucker(np.column_stack([rx, ry]), 8.0)
    if len(poly) < 4: continue
    # elongation: ratio of area to squared max extent
    ext_m = max(np.ptp(ux), np.ptp(uy)) + 30
    compact = (area_ha * 1e4) / (ext_m ** 2)
    recs.append(dict(_poly=poly, z_flat_m=val, area_ha=round(area_ha, 2), n_px=npx, cx=cx, cy=cy, in_basin=inbasin, frac_on_river=round(frac_on_river, 2),
                     nearest_study_river=nearest_study, dist_nearest_study_m=round(dstudy[nearest_study], 0), assoc_dam=assoc, compactness=round(compact, 3)))
W = pd.DataFrame(recs)

# ---------------------------------------------------------------- 2. classification (evidence-based)
def classify(r):
    if r.assoc_dam:
        return 'Major reservoir' if r.area_ha >= 100 else 'Minor reservoir / irrigation tank'
    if r.frac_on_river >= 0.5 and r.compactness < 0.25:
        return 'River channel water surface (flattened)'
    if r.area_ha >= 100: return 'Major waterbody (unverified type)'
    if r.area_ha >= 5: return 'Minor reservoir / tank (unverified type)'
    return 'Pond / village tank'
W['category'] = W.apply(classify, axis=1)
W = W[W.in_basin].copy()
# KT-weir adjoining channel water surfaces (NOT backwater)
kt = ST[ST.category.isin(['KT weir', 'Weir (other)'])]
W['adjoining_structure'] = ''
for i, r in W[W.category.str.startswith('River channel')].iterrows():
    near = kt[np.hypot(kt.easting - r.cx, kt.northing - r.cy) < 6000]
    hits = []
    for _, k in near.iterrows():
        if min_dist(np.array([[k.easting, k.northing]]), r._poly)[0] <= 120: hits.append(k.structure_id)
    if hits:
        W.at[i, 'adjoining_structure'] = ';'.join(hits)
        W.at[i, 'category'] = 'Channel water surface adjoining KT weir/bandhara'
W = W.sort_values('area_ha', ascending=False).reset_index(drop=True)
W.insert(0, 'wb_id', [f"WB-{i+1:03d}" for i in range(len(W))])
cxl, cyl = utm_to_ll(W.cx.values, W.cy.values); W['lon'] = np.round(cxl, 6); W['lat'] = np.round(cyl, 6)
# connectivity to study river network
def conn(r):
    if r.category.startswith('River channel') or r.category.startswith('Channel water'):
        return f"On study river ({r.nearest_study_river})" if r.dist_nearest_study_m <= 150 else 'On OSM tributary channel'
    if r.dist_nearest_study_m <= 300: return f"Adjacent to {r.nearest_study_river} (≤ 300 m)"
    if r.frac_on_river > 0: return 'Connected via OSM tributary (≤ 90 m from a mapped waterway)'
    return 'Not connected to mapped drainage (isolated)'
W['connectivity'] = W.apply(conn, axis=1)

# ---------------------------------------------------------------- 3. names and published attributes (verified only)
PUB = {'DAM-06': dict(name='Radhanagari reservoir (Radhanagari Dam, D01033)', status='VERIFIED (dam identified; see T05c)', capacity_MCM=220.0, dam_height_m=42.68,
                      src='Wikipedia/India-WRIS infobox (Radhanagari Dam D01033): gross capacity 220,000,000 m3; height 42.68 m; length 1 143 m'),
       'DAM-05': dict(name='Radhanagari reservoir (auxiliary dam DAM-05)', status='PROBABLE', capacity_MCM=None, dam_height_m=None, src='see T05c'),
       'DAM-08': dict(name='Kasari reservoir (Kasari Irrigation Project) - probable', status='PROBABLE (no published coordinates)', capacity_MCM=78.565, dam_height_m=48.82,
                      src='Lok Sabha unstarred Q.7089, 16-04-1979: proposed earth dam 48.82 m high, gross capacity 78.565 M m3 (as proposed, not as built)')}
W['verified_name'] = 'Name unverified'; W['name_status'] = 'Name unverified'; W['storage_capacity_MCM'] = None; W['dam_height_m'] = None
W['FRL_m'] = None; W['MWL_m'] = None; W['catchment_km2'] = None; W['attribute_source'] = ''
for i, r in W.iterrows():
    if r.assoc_dam in PUB and r.category.startswith(('Major reservoir', 'Minor reservoir')):
        p = PUB[r.assoc_dam]; W.at[i, 'verified_name'] = p['name']; W.at[i, 'name_status'] = p['status']
        W.at[i, 'storage_capacity_MCM'] = p['capacity_MCM']; W.at[i, 'dam_height_m'] = p['dam_height_m']; W.at[i, 'attribute_source'] = p['src']
    elif r.assoc_dam:
        W.at[i, 'verified_name'] = f"Reservoir of {r.assoc_dam} - name unverified"
W['source'] = 'Extracted from FABDEM hydro-flattened surface (Copernicus WorldDEM water editing; TanDEM-X 2010-2015); area from pixel count'
W['verification_status'] = np.where(W.verified_name != 'Name unverified', W.name_status, 'Extent remotely sensed (DEM); identity/type unverified')
W['water_surface_note'] = 'Mapped water surface at DEM acquisition - not FRL/MWL extent, not a backwater or inundation model'

# ---------------------------------------------------------------- 4. settlements & landmarks reference layer
SET = pd.DataFrame([
    ('Kolhapur', 'City', 16.69167, 74.23333, 'Wikipedia infobox (16°41′30″N 74°14′00″E)'),
    ('Ichalkaranji', 'City', 16.70, 74.47, 'Wikipedia infobox (16°42′N 74°28′E, rounded to 1′)'),
    ('Kurundwad', 'Town', 16.691612, 74.591821, 'Wikipedia infobox'),
    ('Radhanagari', 'Town', 16.41389, 73.99778, 'Wikipedia infobox (16°24′50″N 73°59′52″E)'),
    ('Gaganbawada', 'Town', 16.5457904, 73.8311296, 'Wikipedia infobox'),
    ('Panhala', 'Town', 16.82, 74.12, 'Wikipedia infobox (16°49′N 74°07′E)'),
    ('Panchganga Ghat', 'Landmark', 16.7048, 74.2167, 'ambabai.com (temple trust page) - approximate; verify'),
    ('Prayag Sangam (Prayag Chikhali)', 'Landmark', 16.73444, 74.17583, 'Wikipedia (Panchganga River infobox: source)'),
], columns=['name', 'type', 'lat', 'lon', 'coordinate_source'])
sx, sy = ll_to_utm(SET.lon.values, SET.lat.values); SET['easting'] = np.round(sx, 1); SET['northing'] = np.round(sy, 1)
SET['in_basin'] = [bpath.contains_point((x, y)) for x, y in zip(sx, sy)]
pg = R['Panchganga River']
SET['dist_to_panchganga_m'] = [round(project_point(pg['xy'], pg['cl'], np.array([x, y]))[1]) for x, y in zip(sx, sy)]
SET.to_csv(f"{D['tab']}/T15_settlements_landmarks_reference.csv", index=False)

# ---------------------------------------------------------------- 5. tables & layers
cols = ['wb_id', 'verified_name', 'name_status', 'category', 'nearest_study_river', 'connectivity', 'assoc_dam', 'adjoining_structure', 'lon', 'lat', 'area_ha', 'z_flat_m',
        'storage_capacity_MCM', 'FRL_m', 'MWL_m', 'dam_height_m', 'catchment_km2', 'source', 'attribute_source', 'verification_status', 'water_surface_note']
W[cols].to_csv(f"{D['tab']}/T13_reservoir_waterbody_inventory.csv", index=False)

# verified structure-name register
reg = []
for _, r in damid.iterrows():
    reg.append(dict(feature_id=r.dam_id, feature_type='Dam', source_dataset='OSM', original_source_name='Unnamed dam', verified_name=r.identification if r.identification != '-' else 'Name unverified',
                    verification_status=r.status.split(' - ')[0], evidence=r.evidence))
for _, r in W[W.verified_name != 'Name unverified'].iterrows():
    reg.append(dict(feature_id=r.wb_id, feature_type=r.category, source_dataset='FABDEM-derived', original_source_name='-', verified_name=r.verified_name,
                    verification_status=r.name_status, evidence=r.attribute_source or f"impounded by {r.assoc_dam}"))
for _, r in ST.iterrows():
    reg.append(dict(feature_id=r.structure_id, feature_type=r.category, source_dataset=r.source.split('::')[0], original_source_name=r.source_name,
                    verified_name=r.source_name if not str(r.source_name).startswith('Unnamed') else 'Name unverified',
                    verification_status='Name from project KML' if 'KT Weirs' in r.source else ('Road name (OSM tag)' if not str(r.source_name).startswith('Unnamed') else 'Name unverified'),
                    evidence=f"{r.river} km {r.chainage_km:.2f}"))
pd.DataFrame(reg).to_csv(f"{D['tab']}/T14_verified_structure_name_register.csv", index=False)

def feats(df):
    out = []
    for _, r in df.iterrows():
        f = {c: (None if (isinstance(r[c], float) and np.isnan(r[c])) else r[c]) for c in cols if c not in ('lon', 'lat')}
        f['_geom'] = [r._poly]; out.append(f)
    return out
L = []
grp = {'major_reservoirs': W.category.isin(['Major reservoir']), 'minor_reservoirs_irrigation_tanks': W.category.isin(['Minor reservoir / irrigation tank']),
       'kt_weir_adjoining_channel_water': W.category.str.startswith('Channel water surface adjoining'),
       'river_channel_water_surface': W.category.str.startswith('River channel'),
       'unverified_waterbodies_major_minor': W.category.str.contains('unverified type'), 'ponds_village_tanks': W.category.eq('Pond / village tank')}
for nm, m in grp.items():
    L.append(dict(name=nm, gtype='Polygon', srs=32643, features=feats(W[m])))
for nm in ['natural_lakes', 'perennial_waterbodies', 'mapped_backwater_areas', 'other_artificial_storage']:
    L.append(dict(name=nm, gtype='Polygon', srs=32643, features=[], description='No evidence in supplied data - layer intentionally empty'))
L.append(dict(name='dams_barrages', gtype='Point', srs=32643, features=[dict(dam_id=r.dam_id, identification=r.identification, status=r.status, osm_id=str(r.osm_id),
                                                                             _geom=np.array(ll_to_utm(r.lon, r.lat))) for _, r in damid.iterrows()]))
L.append(dict(name='kt_weirs', gtype='Point', srs=32643, features=[dict(structure_id=r.structure_id, name=r.source_name, river=r.river, chainage_km=round(r.chainage_km, 3),
                                                                         _geom=np.array([r.easting, r.northing])) for _, r in ST[ST.category == 'KT weir'].iterrows()]))
L.append(dict(name='settlements_landmarks', gtype='Point', srs=32643, features=[dict(name=r['name'], type=r['type'], source=r.coordinate_source, _geom=np.array([r.easting, r.northing])) for _, r in SET.iterrows()]))
write_gpkg(f"{D['geom']}/Panchganga_Waterbodies_and_Storage_EPSG32643.gpkg", L)
pickle.dump(dict(W=W, SET=SET), open(SCRATCH + '/waterbodies.pkl', 'wb'))
print(W.category.value_counts()); print(W[W.assoc_dam != ''][['wb_id', 'verified_name', 'area_ha', 'z_flat_m', 'assoc_dam']].to_string())
print(W.head(12)[['wb_id', 'category', 'area_ha', 'z_flat_m', 'nearest_study_river', 'connectivity', 'compactness', 'frac_on_river']].to_string())
print(SET[['name', 'in_basin', 'dist_to_panchganga_m']].to_string())
