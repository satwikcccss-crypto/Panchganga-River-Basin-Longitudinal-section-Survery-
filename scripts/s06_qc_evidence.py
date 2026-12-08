"""s06_qc_evidence.py - Before/After QC evidence: identification tables, basin-clipped DEM, evidence figures."""
import os, sys, pickle, json, math
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from style import *
from matplotlib.path import Path as MPath
import tifffile

S = pickle.load(open(SCRATCH + '/state.pkl', 'rb'))
R, SUM, ST, PB, OD = S['R'], S['SUM'], S['ST'], S['PB'], S['OD']
QC = f"{D['audit']}/QC_evidence"; os.makedirs(QC, exist_ok=True)
dem = DEM(F_DEM)


def hav(lon1, lat1, lon2, lat2):
    x1, y1 = ll_to_utm(lon1, lat1); x2, y2 = ll_to_utm(lon2, lat2); return float(np.hypot(x1 - x2, y1 - y2))


# ============================================================ 1. Dam identification
PUB = {'Radhanagari Dam (D01033), Bhogawati R.': (73.96000, 16.40611, 'Wikipedia/India-WRIS infobox: 16°24′22″N 73°57′36″E; gravity, L = 1 143 m'),
       'Kalammawadi (Dudhganga) Dam': (74.01667, 16.35000, 'Wikipedia infobox: 16°21′N 74°01′E (rounded to 1′)')}
rows = []
for _, d in OD.iterrows():
    best = min(((hav(d.lon, d.lat, v[0], v[1]), k, v[2]) for k, v in PUB.items()))
    ident, status, ev = '', 'UNRESOLVED - no name in OSM; no published coordinate match', ''
    if d.dam_id == 'DAM-06':
        ident = 'Radhanagari Dam (D01033)'; status = f'IDENTIFIED - representative point {best[0]:.0f} m from published coordinates; on Bhogavati at centreline ch 0'
        ev = best[2] + f'; OSM line length {d.embankment_length_m:.0f} m vs published 1 143 m (OSM line includes abutment/spillway segments)'
    elif d.dam_id == 'DAM-05':
        ident = 'Probably an auxiliary structure (saddle/spillway) of Radhanagari Dam'; status = 'PROBABLE - 0.7 km from DAM-06 in same reservoir; 250 m long; verify with WRD'
        ev = f'{hav(d.lon, d.lat, 73.96, 16.40611):.0f} m from published Radhanagari coordinates'
    elif d.dam_id == 'DAM-08':
        ident = 'Probably Kasari Irrigation Project earth dam (Gajapur)'; status = 'PROBABLE - location at Kasari centreline upstream limit (142 m); no published coordinates found'
        ev = 'Lok Sabha unstarred Q. 7089 (16-04-1979): Kasari project earth dam 48.82 m high across the Kasari, releases picked up at twelve submersible weirs downstream'
    else:
        ev = f"Nearest published dam: {best[1]} at {best[0]/1000:.1f} km - no match"
    # researched/client identities (config.DAM_IDS / EXTRA_DAMS, recorded in T05) supersede the earlier screening result
    if isinstance(d.get('name_status'), str) and d.name_status and d.name_status != 'UNVERIFIED':
        ident, status, ev = d['name'], d.name_status, d.name_evidence
    rows.append(dict(dam_id=d.dam_id, osm_id=d.osm_id, lon=d.lon, lat=d.lat, nearest_river=d.nearest_river, dist_to_centreline_m=d.dist_to_centreline_m,
                     relation=d.relation, identification=ident or '-', evidence=ev, status=status))
DAMID = pd.DataFrame(rows); DAMID.to_csv(f"{D['tab']}/T05c_dam_identification_evidence.csv", index=False)

# ============================================================ 2. Bridge name evidence (no names invented)
B = {int(b['osm_id']): b for b in read_gpkg(F_GPKG, 'bridges')}
br = ST[ST.category.isin(['Bridge', 'Rail bridge'])].copy()
out = []
for _, b in br.iterrows():
    ids = [int(float(x)) for x in str(b.osm_id).split(';') if x not in ('', 'None', 'nan')]
    tags = [json.loads(B[i]['all_tags'] or '{}') for i in ids if i in B]
    refs = sorted({t.get('ref') for t in tags if t.get('ref')} | {t.get('ref:old') for t in tags if t.get('ref:old')})
    osm_names = sorted({t.get('name') for t in tags if t.get('name')})
    if 'KT Weirs' in b.source:
        src, status = 'Project KML placemark name', 'NAMED - project KML; position confirmed by OSM bridge crossing' if b.cluster_id == b.cluster_id and b.cluster_id is not None else 'NAMED - project KML only (no OSM match)'
    elif osm_names:
        src, status = 'OSM name tag (road name carried by bridge)', 'NAMED (road name) - OSM; not an official bridge name'
    else:
        src, status = 'none', 'UNRESOLVED - unnamed in all supplied sources; official name requires PWD/WRD bridge register'
    if isinstance(b.name_status, str) and b.name_status not in ('', 'Source name', 'OSM name (road name)'):
        src, status = 'Google Maps / client list (see name_evidence)', b.name_status
    elif str(b.display_name).startswith('Deck on'):
        src, status = 'Host KT weir name (project KML)', 'WEIR DECK - identified by the KT weir it is mapped on; no separate bridge name found'
    nearest_w = b.colocation_flag if isinstance(b.colocation_flag, str) and 'weir deck' in b.colocation_flag else ''
    locator = f"{b.river.replace(' River','').replace(' Nala',' Nala')} km {b.chainage_km:.2f} - {b.road_rail or 'road'}" + (f" (ref {', '.join(refs)})" if refs else '')
    out.append(dict(structure_id=b.structure_id, river=b.river, chainage_km=round(b.chainage_km, 3), lat=round(b.lat, 6), lon=round(b.lon, 6), name_used=b.display_name, name_status=b.name_status, name_evidence=b.name_evidence,
                    name_source=src, osm_name_tags='; '.join(osm_names), osm_ref_tags='; '.join(refs), road_rail=b.road_rail,
                    descriptive_locator_not_a_name=locator, weir_colocation=nearest_w, status=status))
BRN = pd.DataFrame(out); BRN.to_csv(f"{D['tab']}/T04d_bridge_name_evidence.csv", index=False)

# ============================================================ 3. Basin-clipped DEM (GeoTIFF)
ring_ll = np.column_stack(utm_to_ll(*basin_ring().T))
cols = dem.x0 + (np.arange(dem.ncols) + 0.5) * dem.dx; rows_ = dem.y0 - (np.arange(dem.nrows) + 0.5) * dem.dy
CX, CY = np.meshgrid(cols, rows_)
inside = MPath(ring_ll).contains_points(np.column_stack([CX.ravel(), CY.ravel()])).reshape(dem.a.shape)
clip = np.where(inside & np.isfinite(dem.a), dem.a, -9999.0).astype('float32')
r0, r1 = np.where(inside.any(1))[0][[0, -1]]; c0, c1 = np.where(inside.any(0))[0][[0, -1]]
clip = clip[r0:r1 + 1, c0:c1 + 1]
x0n, y0n = dem.x0 + c0 * dem.dx, dem.y0 - r0 * dem.dy
gk = (1, 1, 0, 7, 1024, 0, 1, 2, 1025, 0, 1, 1, 2048, 0, 1, 4326, 2049, 34737, 7, 0, 2054, 0, 1, 9102, 2057, 34736, 1, 1, 2059, 34736, 1, 0)
f_clip = f"{D['geom']}/DEM_FABDEM_basin_clipped_EPSG4326.tif"
tifffile.imwrite(f_clip, clip, compression='zlib', tile=(256, 256), extratags=[
    (33550, 'd', 3, (dem.dx, dem.dy, 0.0), True), (33922, 'd', 6, (0.0, 0.0, 0.0, x0n, y0n, 0.0), True),
    (34735, 'H', len(gk), gk, True), (34736, 'd', 2, (298.257223563, 6378137.0), True), (34737, 's', 0, 'WGS 84|', True), (42113, 's', 0, '-9999', True)])
chk = tifffile.TiffFile(f_clip); arr = chk.pages[0].asarray(); chk.close()
valid_px = int((arr > -9999).sum()); px_area = (dem.dx * 111320 * math.cos(math.radians(16.62))) * (dem.dy * 110600)
demclip = dict(original_shape=list(dem.a.shape), original_extent=[round(v, 5) for v in dem.extent], original_valid_px=int(np.isfinite(dem.a).sum()),
               original_valid_area_km2=round(np.isfinite(dem.a).sum() * px_area / 1e6, 1), clipped_shape=list(clip.shape),
               clipped_extent=[round(x0n, 5), round(x0n + clip.shape[1] * dem.dx, 5), round(y0n - clip.shape[0] * dem.dy, 5), round(y0n, 5)],
               clipped_valid_px=valid_px, clipped_valid_area_km2=round(valid_px * px_area / 1e6, 1), basin_polygon_area_km2=round(polygon_area(basin_ring()) / 1e6, 1),
               readback_identical=bool(np.array_equal(arr, clip)), nodata=-9999,
               z_range_original=[round(float(np.nanmin(dem.a)), 2), round(float(np.nanmax(dem.a)), 2)],
               z_range_clipped=[round(float(arr[arr > -9999].min()), 2), round(float(arr[arr > -9999].max()), 2)])
json.dump(demclip, open(f"{QC}/dem_clip_check.json", 'w'), indent=1)

# ============================================================ 4. Evidence figures
OLD = f"{SRC}/Output/river_profile_outputs (2)"


def fig_spike():
    d = R['Panchganga River']; xy, cl = d['xy'], d['cl']; s = d['s'] / 1000
    osm = np.load(SCRATCH + '/osm_pg.npy'); clo = cumlen(osm)
    z = d['z']; zm = d['zm']; sp = d['spike']
    m = (s >= 28.3) & (s <= 30.0)
    k = np.where(m & sp)[0]
    # distance of each flagged sample from the independent OSM channel line + DEM on OSM line opposite
    pts = interpolate(xy, cl, d['s'][m])
    offs = np.array([project_point(osm, clo, p)[1] for p in pts])
    feet = np.array([project_point(osm, clo, p)[2] for p in pts])
    zf = dem.sample(*utm_to_ll(feet[:, 0], feet[:, 1]))
    tab = pd.DataFrame(dict(chainage_km=np.round(s[m], 3), lon=np.round(d['lon'][m], 6), lat=np.round(d['lat'][m], 6), z_dem_raw_m=np.round(z[m], 2),
                            flagged_off_channel=sp[m], offset_from_OSM_channel_m=np.round(offs, 1), z_dem_on_OSM_channel_m=np.round(zf, 2), z_analysis_m=np.round(zm[m], 2),
                            gap_interpolated=d['gap'][m]))
    tab.to_csv(f"{QC}/E02_Panchganga_km28-30_spike_samples.csv", index=False)
    old = pd.read_csv(f"{OLD}/Panchganga_River_profile_500m.csv")
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, 'QC Evidence E2', 'Panchganga River km 28.3–30.0 — origin of the +10 m DEM spike',
                'Raw DEM samples on the supplied centreline versus the independent OSM channel line; the spike coincides with a 970 m straight chord of the generalised centreline')
    a = fig.add_axes([0.04, 0.12, 0.44, 0.72])
    ext = (xy[np.searchsorted(cl, 27800), 0] - 600, xy[np.searchsorted(cl, 30500), 0] + 600)
    seg = (cl > 27000) & (cl < 31500)
    xx = xy[seg]; X0, X1 = xx[:, 0].min() - 700, xx[:, 0].max() + 700; Y0, Y1 = xx[:, 1].min() - 700, xx[:, 1].max() + 700
    w = max(X1 - X0, Y1 - Y0); cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; X0, X1, Y0, Y1 = cx - w / 2, cx + w / 2, cy - w / 2, cy + w / 2
    gx = np.arange(X0, X1, 15.); gy = np.arange(Y1, Y0, -15.); GX, GY = np.meshgrid(gx, gy)
    Z = dem.sample(*utm_to_ll(GX.ravel(), GY.ravel())).reshape(GX.shape)
    im = a.imshow(Z, extent=(X0, X1, Y0, Y1), cmap='Greys', vmin=526, vmax=545, interpolation='nearest')
    a.plot(osm[:, 0], osm[:, 1], color='#1baf7a', lw=2.2, label='OSM Panchganga channel (independent)')
    a.plot(xy[seg, 0], xy[seg, 1], color='#2a78d6', lw=1.8, label='Supplied (engineering) centreline')
    k970 = np.argmax(np.diff(cl) * ((cl[:-1] > 28000) & (cl[:-1] < 29500)))
    a.plot(xy[k970:k970 + 2, 0], xy[k970:k970 + 2, 1], color='#e34948', lw=3.2, label=f"Chord {cl[k970]/1000:.2f}–{cl[k970+1]/1000:.2f} km ({np.diff(cl)[k970]:.0f} m)")
    a.scatter(pts[:, 0], pts[:, 1], s=14, c=np.where(sp[m], '#e34948', 'white'), edgecolors=INK, linewidths=0.5, zorder=6)
    a.set_xlim(X0, X1); a.set_ylim(Y0, Y1); a.set_aspect('equal'); a.set_xticks([]); a.set_yticks([])
    a.legend(loc='upper left', fontsize=8.5, frameon=True, framealpha=0.85)
    cb = fig.colorbar(im, ax=a, fraction=0.035, pad=0.01); cb.set_label('FABDEM elevation (m, EGM2008)', fontsize=9)
    a.set_title('DEM (15 m display grid) with sample points: red = flagged off-channel', fontsize=10, loc='left')
    b = fig.add_axes([0.55, 0.50, 0.41, 0.33])
    mm = (s >= 26) & (s <= 32)
    b.plot(s[mm], z[mm], color='#9b9993', lw=0.8, marker='o', ms=2.5, label='Raw DEM samples (30 m) - retained')
    b.scatter(s[mm & sp], z[mm & sp], s=14, c='#e34948', zorder=5, label='Flagged off-channel')
    om = (old.Chainage_km >= 26) & (old.Chainage_km <= 32)
    b.plot(old.Chainage_km[om], old.Elevation_m[om], color='#eb6834', lw=1.6, ls='--', label='Previous output (v3, forced monotonic)')
    b.plot(s[mm], np.where(d['gap'], np.nan, zm)[mm], color='#2a78d6', lw=2, label='QC analysis profile (on-channel median)')
    b.plot(s[mm], np.where(np.convolve(d['gap'], [1, 1, 1], 'same') > 0, zm, np.nan)[mm], color='#2a78d6', lw=1.2, ls=':', label='Linear bridge (no on-channel sample)')
    b.axvspan(cl[k970] / 1000, cl[k970 + 1] / 1000, color='#fde3e2', zorder=0)
    b.set_xlabel('Chainage (km)'); b.set_ylabel('Elevation (m, EGM2008)'); b.legend(fontsize=8, loc='upper right'); b.grid(True)
    for sp_ in ('top', 'right'): b.spines[sp_].set_visible(False)
    c = fig.add_axes([0.55, 0.13, 0.41, 0.28])
    c.plot(s[m], offs, color=INK, lw=1.2, label='Offset of sample from OSM channel line (m)')
    c2 = c.twinx(); c2.plot(s[m], z[m] - zf, color='#e34948', lw=1.2, label='z(centreline) − z(OSM channel) (m)')
    c.set_xlabel('Chainage (km)'); c.set_ylabel('Offset from OSM channel (m)'); c2.set_ylabel('Elevation excess (m)', color='#e34948')
    c.set_title('Diagnostic: samples on the chord lie up to %.0f m off the channel and up to %.1f m above the channel DEM' % (offs.max(), np.nanmax(z[m] - zf)), fontsize=9.5, loc='left')
    for sp_ in ('top',): c.spines[sp_].set_visible(False)
    footer(fig, "Evidence table: 01_DATA_AUDIT/QC_evidence/E02_Panchganga_km28-30_spike_samples.csv. The two-axis diagnostic panel shows two different quantities (offset, elevation excess) for one sample set; values are not compared across axes.")
    save(fig, f"{QC}/E02_Panchganga_spike_evidence")
    return tab, float(np.diff(cl)[k970]), cl[k970] / 1000, float(offs.max()), float(np.nanmax(z[m] - zf))


def fig_kasari():
    d = R['Kasari River']; s = d['s'] / 1000
    old = pd.read_csv(f"{OLD}/Kasari_River_profile_500m.csv")
    new500 = pd.read_csv(f"{D['ind']}/02_Kasari/02_Kasari_River_chainage_500m.csv")
    diff_old = old.Elevation_m - old.Elevation_raw_DEM_m
    zi = np.interp(d['s'], d['s'], d['zm']); diff_new = d['zm'] - d['z']
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, 'QC Evidence E3', 'Kasari River — original DEM observations versus previous and QC-controlled profiles',
                'Previous v3 output (isotonic + forced 0.02 m/km fall + 3-pass moving average) compared with the QC analysis profile (on-channel 330 m running median)')
    a = fig.add_axes([0.06, 0.50, 0.90, 0.34])
    a.plot(s, d['z'], color='#b5b3ac', lw=0.5, label='Raw DEM samples, 30 m (retained in *_profile_30m_DEM.csv)')
    a.plot(old.Chainage_km, old.Elevation_m, color=INK, lw=1.5, ls='--', label='Previous output v3 (500 m)')
    a.plot(s, np.where(d['gap'], np.nan, d['zm']), color='#eb6834', lw=1.8, label='QC analysis profile')
    a.set_xlabel('Chainage (km)'); a.set_ylabel('Elevation (m, EGM2008)'); a.legend(fontsize=9); a.grid(True)
    a.annotate(f"Start: raw {d['z'][0]:.1f} m; v3 {old.Elevation_m.iloc[0]:.1f} m (−{d['z'][0]-old.Elevation_m.iloc[0]:.1f} m); QC {d['zm'][0]:.1f} m", xy=(0, d['z'][0]),
               xytext=(6, 612), fontsize=9, arrowprops=dict(arrowstyle='->', lw=0.7))
    for sp_ in ('top', 'right'): a.spines[sp_].set_visible(False)
    b = fig.add_axes([0.06, 0.12, 0.40, 0.29])
    b.plot(old.Chainage_km, diff_old, color=INK, lw=1, label='v3 − raw (500 m stations)')
    b.plot(s, diff_new, color='#eb6834', lw=0.6, alpha=0.9, label='QC − raw (30 m samples)')
    b.axhline(0, color=INK2, lw=0.6); b.set_ylim(-12, 6); b.set_xlabel('Chainage (km)'); b.set_ylabel('Departure from raw DEM (m)')
    b.legend(fontsize=8.5); b.grid(True); b.set_title('Departure from observations along chainage (axis clipped at −12 m)', fontsize=10, loc='left')
    for sp_ in ('top', 'right'): b.spines[sp_].set_visible(False)
    c = fig.add_axes([0.55, 0.12, 0.41, 0.29]); c.axis('off')
    on = ~d['spike']
    stats = [('Statistic', 'v3 − raw', 'QC − raw (all)', 'QC − raw (on-channel)'),
             ('n', f"{len(diff_old)}", f"{np.isfinite(diff_new).sum()}", f"{on.sum()}"),
             ('Mean (m)', f"{diff_old.mean():+.2f}", f"{np.nanmean(diff_new):+.2f}", f"{np.nanmean(diff_new[on]):+.2f}"),
             ('Median (m)', f"{diff_old.median():+.2f}", f"{np.nanmedian(diff_new):+.2f}", f"{np.nanmedian(diff_new[on]):+.2f}"),
             ('RMSE (m)', f"{np.sqrt((diff_old**2).mean()):.2f}", f"{np.sqrt(np.nanmean(diff_new**2)):.2f}", f"{np.sqrt(np.nanmean(diff_new[on]**2)):.2f}"),
             ('Min / max (m)', f"{diff_old.min():+.1f} / {diff_old.max():+.1f}", f"{np.nanmin(diff_new):+.1f} / {np.nanmax(diff_new):+.1f}", f"{np.nanmin(diff_new[on]):+.1f} / {np.nanmax(diff_new[on]):+.1f}"),
             ('Values outside raw range', f"{int(((old.Elevation_m < old.Elevation_raw_DEM_m.min()) | (old.Elevation_m > old.Elevation_raw_DEM_m.max())).sum())}",
              f"{int(((d['zm'] < np.nanmin(d['z'])) | (d['zm'] > np.nanmax(d['z']))).sum())}", '–'),
             ('Samples flagged off-channel', '–', f"{int(d['spike'].sum())} ({d['spike'].mean()*100:.1f} %)", '–')]
    for i, row in enumerate(stats):
        for j, v in enumerate(row):
            c.text([0.0, 0.34, 0.58, 0.82][j], 0.95 - i * 0.11, v, fontsize=9.5, fontweight='bold' if i == 0 or j == 0 else 'normal', transform=c.transAxes, va='top')
    c.set_title('Agreement with original DEM observations', fontsize=10, loc='left')
    footer(fig, "Raw values for v3 are its own 'Elevation_raw_DEM_m' column (same DEM, 500 m stations). Negative departures = profile below the observation. "
           "QC departures are positive where off-channel samples (banks/decks) were rejected from the median, i.e. the analysis profile sits on the lower, on-channel samples.")
    save(fig, f"{QC}/E03_Kasari_before_after")
    return dict(v3_rmse=float(np.sqrt((diff_old**2).mean())), v3_min=float(diff_old.min()), v3_max=float(diff_old.max()),
                qc_rmse_on=float(np.sqrt(np.nanmean(diff_new[on]**2))), qc_min_on=float(np.nanmin(diff_new[on])), qc_max_on=float(np.nanmax(diff_new[on])),
                n_flag=int(d['spike'].sum()), start_raw=float(d['z'][0]), start_v3=float(old.Elevation_m.iloc[0]), start_qc=float(d['zm'][0]))


def fig_dem_clip():
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, 'QC Evidence E5', 'DEM extent — original export versus basin-clipped output',
                'Original FABDEM export (basin + 2 km buffer, EPSG:4326, no NoData tag) and corrected basin-clipped GeoTIFF with NoData = −9999')
    ring = ring_ll
    for k, (arr, ext, ttl) in enumerate([(dem.a, dem.extent, f"Original DEM.tif — {dem.a.shape[1]} × {dem.a.shape[0]} px; valid area {demclip['original_valid_area_km2']:,} km²; outside buffer = NaN (no tag)"),
                                         (np.where(clip > -9999, clip, np.nan), tuple(demclip['clipped_extent']), f"Clipped — {clip.shape[1]} × {clip.shape[0]} px; valid area {demclip['clipped_valid_area_km2']:,} km² (polygon {demclip['basin_polygon_area_km2']:,} km²)")]):
        a = fig.add_axes([0.04 + k * 0.48, 0.16, 0.44, 0.66])
        a.imshow(np.ma.masked_invalid(arr), extent=ext, cmap='terrain', vmin=450, vmax=1050, interpolation='nearest')
        a.plot(ring[:, 0], ring[:, 1], color='#e34948', lw=0.9)
        e = dem.extent; a.add_patch(Rectangle((e[0], e[2]), e[1] - e[0], e[3] - e[2], fill=False, ec=INK, lw=0.8, ls='--'))
        a.set_xlim(dem.extent[0] - 0.01, dem.extent[1] + 0.01); a.set_ylim(dem.extent[2] - 0.01, dem.extent[3] + 0.01); a.set_aspect(1 / math.cos(math.radians(16.6)))
        a.set_title(ttl, fontsize=9.5, loc='left'); a.tick_params(labelsize=8)
    fig.text(0.04, 0.12, f"Dashed = original raster extent {dem.extent[0]:.4f}–{dem.extent[1]:.4f}°E, {dem.extent[2]:.4f}–{dem.extent[3]:.4f}°N. Red = basin boundary (main polygon; 630 m² sliver excluded). "
             f"Clipped elevation range {demclip['z_range_clipped'][0]}–{demclip['z_range_clipped'][1]} m (original {demclip['z_range_original'][0]}–{demclip['z_range_original'][1]} m incl. Konkan scarp in buffer). "
             f"Read-back of written GeoTIFF identical to array: {demclip['readback_identical']}.", fontsize=8.5, color=INK2)
    footer(fig, f"Output: 02_CORRECTED_GEOMETRIES/DEM_FABDEM_basin_clipped_EPSG4326.tif (float32, zlib, 256 px tiles, GDAL_NODATA = −9999, geokeys copied from source). Pixel centres inside the basin polygon retained. Profiles were sampled from the unclipped DEM (identical values inside the basin).")
    save(fig, f"{QC}/E05_DEM_clip_before_after")


def fig_hillshade():
    from matplotlib.colors import LinearSegmentedColormap
    hs, Z, ext = basemap_arrays()
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, 'QC Evidence E6', 'Shaded relief basemap — before and after correction',
                'Left: first-pass rendering (alpha 0.55, buffer terrain shown to the ragged DEM edge). Right: corrected (alpha 0.42, lighter tint, clipped to the basin polygon)')
    from style import _basin_mask_grid
    mask = _basin_mask_grid()
    for k in range(2):
        a = fig.add_axes([0.03 + k * 0.48, 0.13, 0.45, 0.70])
        cm = LinearSegmentedColormap.from_list('muted', ['#f3f1ea', '#ebe6d8', '#e2dccb', '#d9d2c0', '#cfc8b8'])
        if k == 0:
            a.imshow(np.ma.masked_invalid(Z), extent=ext, cmap=cm, vmin=500, vmax=1000, zorder=0)
            a.imshow(np.ma.masked_invalid(hs), extent=ext, cmap='Greys_r', vmin=0, vmax=1.15, alpha=0.55, zorder=1)
        else:
            draw_basemap(a)
        r = basin_ring(); a.plot(r[:, 0], r[:, 1], color='#6d6b65', lw=0.8, ls=(0, (6, 2, 1, 2)))
        a.set_xlim(358000, 469000); a.set_ylim(1799000, 1878000); a.set_aspect('equal'); a.set_xticks([]); a.set_yticks([])
        a.set_title(['Before', 'After (used in all final maps)'][k], fontsize=11, loc='left')
    footer(fig, "Hillshade: azimuth 315°, altitude 45°, z-factor 1.6, computed on a 50 m EPSG:32643 grid resampled bilinearly from FABDEM. Correction is cartographic only; no elevation data altered.")
    save(fig, f"{QC}/E06_hillshade_before_after")


if __name__ == '__main__':
    spike = fig_spike(); kas = fig_kasari(); fig_dem_clip(); fig_hillshade()
    json.dump(dict(spike=dict(chord_m=spike[1], chord_start_km=spike[2], max_offset_m=spike[3], max_excess_m=spike[4]), kasari=kas, demclip=demclip),
              open(f"{QC}/qc_numbers.json", 'w'), indent=1, default=float)
    print(json.dumps(dict(spike=spike[1:], kasari=kas, demclip=demclip), default=float, indent=1)); print(DAMID[['dam_id', 'identification', 'status']].to_string())
    print(BRN.status.value_counts())
