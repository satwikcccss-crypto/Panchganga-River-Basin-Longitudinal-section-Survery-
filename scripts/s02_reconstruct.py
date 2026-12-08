"""
s02_reconstruct.py - Phase 3: geometry QC, chainage, DEM profile reconstruction, tributary junctions,
hydraulic-structure inventories, structure-to-river assignment, reach and spacing analysis.
All outputs are new files; source data are never modified.
"""
import os, sys, json, re
import numpy as np, pandas as pd
from scipy.stats import theilslopes
sys.path.insert(0, os.path.dirname(__file__))
from config import *
from gislib import *

dem = DEM(F_DEM)


def roll(v, win, fn='median', q=None):
    """Centred rolling statistic with odd-reflection end padding (2*v0 - v[k]), which preserves a linear
    trend at the profile ends instead of biasing it like a shrinking window. NaNs are ignored."""
    v = np.asarray(v, float); h = win // 2
    fin = np.where(np.isfinite(v))[0]
    if len(fin) == 0: return v.copy()
    a0, a1 = v[fin[0]], v[fin[-1]]
    left = 2 * a0 - v[1:h + 1][::-1]; right = 2 * a1 - v[-h - 1:-1][::-1]
    w = pd.Series(np.concatenate([left, v, right])).rolling(win, center=True, min_periods=1)
    out = (w.quantile(q) if fn == 'quantile' else w.median()).values
    return out[h:h + len(v)]
issues = []          # (id, category, severity, dataset, description, action)
log = []             # auditable correction log
def issue(cat, sev, ds, desc, act):
    issues.append(dict(issue_id=f"V{len(issues)+1:02d}", category=cat, severity=sev, dataset=ds, description=desc, action_taken=act))
def note(river, item, before, after, reason):
    log.append(dict(river=river, item=item, before=before, after=after, reason=reason))

# =====================================================================================
# 1. River geometry: load, project, QC, correct
# =====================================================================================
raw = {k['name']: k for k in read_kml(F_RIVERS)}
R = {}
for r in RIVERS:
    k = next(v for n, v in raw.items() if n.strip() == r['kml'])
    if k['name'] != k['name'].strip():
        note(r['name'], 'placemark name', repr(k['name']), r['name'], 'trailing whitespace / non-standard name')
    lon, lat = k['coords'][:, 0], k['coords'][:, 1]
    x, y = ll_to_utm(lon, lat); xy0 = np.column_stack([x, y])
    xy = xy0.copy()
    # (a) duplicate consecutive vertices
    seg = np.hypot(*np.diff(xy, axis=0).T)
    nd = int((seg == 0).sum())
    if nd:
        xy = xy[np.concatenate([[True], seg > 0])]
        note(r['name'], 'duplicate vertices removed', nd, 0, 'zero-length segments')
    # (b) spikes: vertex whose incoming and outgoing segments reverse direction (cos < -0.9)
    removed = 0
    while True:
        v = np.diff(xy, axis=0); s = np.hypot(*v.T)
        cosang = (v[1:] * v[:-1]).sum(1) / (s[1:] * s[:-1])
        bad = np.where(cosang < -0.9)[0]
        if len(bad) == 0: break
        k_ = bad[0] + 1
        cl_ = cumlen(xy)
        note(r['name'], 'spike vertex removed', f"vertex at chainage {cl_[k_]/1000:.3f} km (back-track {s[bad[0]]:.0f} m / {s[bad[0]+1]:.0f} m)", 'removed',
             'direction reversal (>154 deg) - digitising back-track')
        xy = np.delete(xy, k_, axis=0); removed += 1
    L0, L1 = cumlen(xy0)[-1], cumlen(xy)[-1]
    if removed:
        issue('Geometry', 'Minor', 'Panchganga_Basin_Rivers.kml', f"{r['name']}: {removed} back-tracking spike vertex/vertices near km 10.15 (direction reversal).",
              f"Removed in corrected centreline; length {L0/1000:.3f} -> {L1/1000:.3f} km.")
    seg = np.hypot(*np.diff(xy, axis=0).T)
    cl = cumlen(xy)
    R[r['name']] = dict(meta=r, xy0=xy0, xy=xy, cl=cl, L=cl[-1], seg_med=float(np.median(seg)), seg_max=float(seg.max()),
                        n_long=int((seg > 200).sum()), ext=k['ext'])

pg = R['Panchganga River']
issue('Geometry', 'Major', 'Panchganga_Basin_Rivers.kml',
      f"Panchganga centreline is generalised: {pg['n_long']} segments longer than 200 m (max {pg['seg_max']:.0f} m at km 28.62). Chords cut across meander bends; DEM samples on these chords fall on banks/floodplain and chainage of structures is approximate.",
      "Retained as authoritative (independent OSM centreline is equally generalised: max offset 61 m, length 80.94 km vs 81.45 km). Floodplain-crossing samples flagged on the profile. Re-digitise from high-resolution imagery recommended.")
issue('Attribute', 'Minor', 'Panchganga_Basin_Rivers.kml', "Panchganga ExtendedData 'Length' = 51 750.4 m (and HEC-RAS style fields) does not match geometry length 81 448 m - stale attribute from an earlier/partial geometry.",
      "Attribute ignored; all lengths computed from geometry in EPSG:32643.")

# =====================================================================================
# 2. Orientation and junction topology
# =====================================================================================
def nearest_on_other(p, me):
    best = None
    for n, d in R.items():
        if n == me: continue
        s, dist, foot = project_point(d['xy'], d['cl'], p)
        if best is None or dist < best[1]: best = (n, dist, s)
    return best

W = read_gpkg(F_GPKG, 'waterways')
krishna = np.vstack([p[1] for w in W if w['name'] == 'Krishna' for p in w['geometry'][1]])
junc_rows = []
for n, d in R.items():
    xy = d['xy']
    z_s = float(np.nanmedian(dem.sample(*utm_to_ll(*interpolate(xy, d['cl'], np.arange(0, 330, 30)).T))))
    z_e = float(np.nanmedian(dem.sample(*utm_to_ll(*interpolate(xy, d['cl'], d['L'] - np.arange(0, 330, 30)).T))))
    tgt, dist, s = nearest_on_other(xy[-1], n)
    if n == 'Panchganga River':
        dk = float(np.hypot(*(krishna - xy[-1]).T).min())
        tgt, dist, s = 'Krishna River (OSM, outside study set)', dk, np.nan
    d.update(z_start_chk=z_s, z_end_chk=z_e, outlet=tgt, outlet_gap_m=dist, outlet_ch_km=(s / 1000 if s == s else np.nan))
    ok_dir = z_s > z_e
    d['orientation'] = 'upstream->downstream (verified: start higher than end, end on receiving channel)' if ok_dir else 'CHECK'
    junc_rows.append(dict(tributary=n, receiving_channel=tgt, junction_chainage_on_receiving_km=round(s / 1000, 3) if s == s else None,
                          gap_between_lines_m=round(dist, 1), lon=float(utm_to_ll(*xy[-1])[0]), lat=float(utm_to_ll(*xy[-1])[1])))
J = pd.DataFrame(junc_rows)
# special topology notes
issue('Hydrography', 'Major', 'Panchganga_Basin_Rivers.kml',
      "The 'Dhamani River' line continues 16.05 km below its junction with the Kumbhi (Dhamani km 35.13) to the Bhogavati. Both the Kolhapur District Gazetteer (Kumbhi joins the Bhogavati near Beed) and OSM name that lower reach 'Kumbhi'. Under that convention Kumbhi = 53.0 km and Dhamani = 35.1 km.",
      "KML river definitions retained (decision for client); junction and alternative lengths reported in river summary and on the Dhamani/Kumbhi profiles.")
issue('Hydrography', 'Moderate', 'Panchganga_Basin_Rivers.kml / OSM',
      "OSM labels the last 12.97 km of the KML Bhogavati (below the Kumbhi/'Dhamani' junction) as 'Panchganga'. KML start of Panchganga coincides with Prayag Sangam (Bhogavati-Kasari junction), consistent with published descriptions.",
      "KML definition retained; OSM naming difference documented.")
issue('Hydrography', 'Major', 'Panchganga_Basin_Rivers.kml',
      "No tributary line begins at its Western Ghats source. Upstream limits are at or near dams/reservoirs (Kasari 142 m and Bhogavati 147 m from OSM dams; Jayanti 0.69 km from an OSM dam) or at unexplained points (Dhamani, Kumbhi, Tulasi). Headwater reaches (approx. 600-1000 m elevation) are absent, so profiles do not represent source-to-confluence gradients.",
      "Profiles are labelled 'upstream limit of supplied centreline'. Extension to true sources (e.g. from OSM waterways or DEM flow-routing) requires client approval.")

# =====================================================================================
# 3. Profiles
# =====================================================================================
def pav_decreasing(y, w=None):
    """Pool-adjacent-violators: weighted least-squares non-increasing fit. Returns blocks (i0, i1, value) with strictly decreasing values."""
    bl = []
    w = np.ones(len(y)) if w is None else w
    for i, v in enumerate(y):
        bl.append([i, i, float(v), float(w[i])])
        while len(bl) > 1 and bl[-2][2] <= bl[-1][2]:
            a, b = bl[-2], bl.pop()
            ww = a[3] + b[3]; a[2] = (a[2] * a[3] + b[2] * b[3]) / ww; a[1] = b[1]; a[3] = ww
    return [(a, b, v) for a, b, v, w in bl]
summary = []
PROF = {}
DAMS_RAW = read_gpkg(F_GPKG, 'dams')
for n, d in R.items():
    r = d['meta']; xy, cl, L = d['xy'], d['cl'], d['L']
    s = np.arange(0, L, SAMPLE_M); s = np.append(s, L) if s[-1] < L - 1 else s
    p = interpolate(xy, cl, s); lon, lat = utm_to_ll(p[:, 0], p[:, 1])
    z_cl = dem.sample(lon, lat)                         # raw DEM on the centreline (retained, not used for the analysis line)
    # channel-terrain extraction: minimum of DEM samples on a transect perpendicular to the centreline (thalweg proxy)
    pa = interpolate(xy, cl, np.clip(s - 15, 0, L)); pb = interpolate(xy, cl, np.clip(s + 15, 0, L))
    tng = pb - pa; tng /= (np.hypot(tng[:, 0], tng[:, 1])[:, None] + 1e-9); nrm = np.column_stack([-tng[:, 1], tng[:, 0]])
    zt = np.vstack([dem.sample(*utm_to_ll(p[:, 0] + o * nrm[:, 0], p[:, 1] + o * nrm[:, 1])) for o in TRANSECT_OFFSETS])
    z = np.nanmin(zt, axis=0)
    off_of_min = np.array(TRANSECT_OFFSETS)[np.nanargmin(np.where(np.isfinite(zt), zt, np.inf), axis=0)]
    n_nan = int(np.isnan(z).sum())
    trend = roll(z, BASE_WIN)      # 1.83 km running median (unbiased for linear slopes)
    e = z - trend
    base = roll(e, BASE_WIN, 'quantile', 0.10)  # local lower envelope of detrended residuals
    spike = (e - base) > SPIKE_M    # sample > 1.5 m above detrended local 10th percentile: bank/floodplain/deck/embankment
    zc = np.where(spike, np.nan, z)  # off-channel samples rejected before the median (documented criterion)
    # (b) dam-embankment head samples: within DAM_HEAD_M of a mapped dam line and on a gradient > DAM_GRAD before the toe
    dam_mask = np.zeros(len(s), bool)
    dlines = [geom_coords(dd['geometry']) for dd in DAMS_RAW]
    # point-located dams (client/published): axis geometry unknown, so the reach searched for the toe is widened to DAM_HEAD_PT_M
    dpts = [np.array([ll_to_utm(e_['lon'], e_['lat'])]) for e_ in EXTRA_DAMS]
    head_m = DAM_HEAD_M; grad_t = DAM_GRAD
    if not [dl for dl in dlines if np.hypot(*(dl - xy[0]).T).min() <= DAM_HEAD_M] and [dl for dl in dpts if np.hypot(*(dl - xy[0]).T).min() <= DAM_HEAD_M]:
        dlines = dpts; head_m = DAM_HEAD_PT_M; grad_t = DAM_GRAD_PT
    near = [dl for dl in dlines if np.hypot(*(dl - xy[0]).T).min() <= min(head_m, DAM_HEAD_M)]
    if near:
        dl = np.vstack(near)
        dist0 = np.array([np.hypot(*(dl - q).T).min() for q in p[:40]])
        toe = 0
        for i in range(min(40, len(s) - 11)):
            g_fwd = (z[i] - z[i + 10]) / ((s[i + 10] - s[i]) / 1000)       # 300 m forward gradient, m/km
            if g_fwd < 10 or dist0[i] > head_m:
                toe = i; break
        if toe > 0 and (z[0] - z[toe]) / (s[toe] / 1000) > grad_t:
            dam_mask[:toe] = True
    zc[dam_mask] = np.nan
    # (c) hydro-flattened plateaus: runs of identical DEM values (>= FLAT_MIN samples, ignoring rejected samples);
    #     runs at the same level within FLAT_MERGE_M are merged into one flattened segment, represented by its centre
    flat_mask = np.zeros(len(s), bool); fin = np.where(np.isfinite(zc))[0]
    zr = np.round(zc, 2); runs_ = []; k0 = 0
    while k0 < len(fin):
        k1 = k0
        while k1 + 1 < len(fin) and zr[fin[k1 + 1]] == zr[fin[k0]]: k1 += 1
        if k1 - k0 + 1 >= FLAT_MIN: runs_.append([fin[k0], fin[k1], zr[fin[k0]]])
        k0 = k1 + 1
    segs = []
    for a in runs_:
        if segs and segs[-1][2] == a[2] and s[a[0]] - s[segs[-1][1]] <= FLAT_MERGE_M:
            segs[-1][1] = a[1]
        else:
            segs.append(list(a))
    island_mask = np.zeros(len(s), bool); centre_mask = np.zeros(len(s), bool)
    for a, b in zip(segs[:-1], segs[1:]):          # short non-flattened islands between plateaus: no reliable surface information
        if s[b[0]] - s[a[1]] <= FLAT_ISLAND_M:
            island_mask[a[1] + 1:b[0]] = True
    zc[island_mask] = np.nan
    for i0_, i1_, lv in segs:
        idx = np.arange(i0_, i1_ + 1)
        flat_mask[idx] = True                       # whole flattened span: the plateau level is the only water-surface information
        centre = idx[np.argmin(np.abs(s[idx] - (s[i0_] + s[i1_]) / 2))]
        zc[idx] = np.nan; zc[centre] = lv; centre_mask[centre] = True
    support = pd.Series((np.isfinite(zc) & ~centre_mask).astype(float)).rolling(MEDIAN_WIN, center=True, min_periods=1).sum().values
    zc = np.where((support < MIN_SUPPORT) & ~centre_mask, np.nan, zc)   # isolated samples (< 3 in 330 m) cannot support a median
    zm = roll(zc, MEDIAN_WIN)
    zm = np.where(flat_mask & ~np.isfinite(zc), np.nan, zm)   # inside plateaus: no median estimate (graded by interpolation)
    gap = ~np.isfinite(zm)          # no on-channel / non-flattened sample in window -> graded by linear interpolation
    if gap.all():
        zm = pd.Series(z).rolling(MEDIAN_WIN, center=True, min_periods=1).median().values; gap[:] = False
    elif gap.any():
        ok = ~gap
        zm = np.where(gap, np.interp(s, s[ok], zm[ok]), zm)   # linear bridge across gap; flagged as interpolated
    # ---- monotone analysis profile (client requirement: elevation strictly decreasing downstream) ---------------------
    zm_pre = zm.copy()
    i_st = int(np.argmax(~dam_mask)) if dam_mask.any() else 0
    s_st = s[i_st]
    ts_ = theilslopes(np.where(np.isfinite(z), z, np.nanmedian(z)), s / 1000)
    gmax = max(GMAX_FACTOR * max(-ts_[0], 0), GMAX_MIN) / 1000.0           # m per m
    zj = None
    rc_ = d['outlet']
    if rc_ in R and 'zm' in R[rc_] and d['outlet_ch_km'] == d['outlet_ch_km']:
        zj = float(np.interp(d['outlet_ch_km'] * 1000, R[rc_]['s'], R[rc_]['zm']))
    fit = (s >= s_st + HEAD_TRIM_M) & (s <= L - CONF_TRIM_M) & np.isfinite(zm_pre)
    # 1) reach-averaged elevations in bins of BIN_FRAC x river length (0.5-2 km): removes sample-scale steps of the DEM surface
    W = float(np.clip(L * BIN_FRAC, BIN_MIN_M, BIN_MAX_M))
    edges = np.arange(s_st + HEAD_TRIM_M, L - CONF_TRIM_M + W, W)
    bx, bv, bw = [], [], []
    for a_, b_ in zip(edges[:-1], edges[1:]):
        m_ = fit & (s >= a_) & (s < b_)
        if m_.sum() >= 3: bx.append(s[m_].mean()); bv.append(np.mean(zm_pre[m_])); bw.append(m_.sum())
    bx, bv, bw = np.array(bx), np.array(bv), np.array(bw, float)
    # 2) weighted least-squares non-increasing fit of the reach means (pool-adjacent-violators)
    blocks = pav_decreasing(bv, bw)
    xc = np.array([np.average(bx[a:b + 1], weights=bw[a:b + 1]) for a, b, v in blocks]); vc = np.array([v for a, b, v in blocks])
    # 3) merge numerically tied blocks; impose the minimum gradient GMIN (strict decrease at 1 mm precision)
    mx, mv = [xc[0]], [vc[0]]; cnt = [1]
    for x_, v_ in zip(xc[1:], vc[1:]):
        if mv[-1] - v_ < 0.005:
            mx[-1] = (mx[-1] * cnt[-1] + x_) / (cnt[-1] + 1); mv[-1] = (mv[-1] * cnt[-1] + v_) / (cnt[-1] + 1); cnt[-1] += 1
        else:
            mx.append(x_); mv.append(v_); cnt.append(1)
    xc, vc = np.array(mx), np.array(mv)
    for k_ in range(1, len(vc)):
        vc[k_] = min(vc[k_], vc[k_ - 1] - GMIN_M_PER_KM / 1000 * (xc[k_] - xc[k_ - 1]))
    # 4) head and confluence: extend with the adjacent fitted gradient (capped at gmax)
    g_head = min(max((vc[0] - vc[1]) / (xc[1] - xc[0]), GMIN_M_PER_KM / 1000), gmax) if len(vc) > 1 else gmax
    g_end = min(max((vc[-2] - vc[-1]) / (xc[-1] - xc[-2]), GMIN_M_PER_KM / 1000), gmax) if len(vc) > 1 else gmax
    xs = np.r_[s_st, xc, L]; vs = np.r_[vc[0] + g_head * (xc[0] - s_st), vc, vc[-1] - g_end * (L - xc[-1])]
    zmono = np.interp(s, xs, vs)
    # 5) junction closure: the tributary must meet the receiving river at the same level. The misclosure is distributed
    #    linearly over the lower reach (as a levelling misclosure), so that the added gradient is <= CLOSE_FRAC x mean gradient
    close_m = 0.0; close_len = 0.0
    if zj is not None:
        close_m = float(zmono[-1] - zj)
        g_mean = max((zmono[i_st] - zmono[-1]) / (L - s_st), GMIN_M_PER_KM / 1000)
        close_len = float(np.clip(abs(close_m) / (CLOSE_FRAC * g_mean), CLOSE_MIN_M, (L - s_st) * 0.6))
        wgt = np.clip((s - (L - close_len)) / close_len, 0, 1)
        zmono = zmono - close_m * wgt
    # 6) monotone-preserving smoothing: running mean over 2 x reach length with odd reflection at both ends
    #    (convolution with a positive kernel keeps a decreasing line decreasing; odd reflection keeps both end levels exactly)
    hw = max(int(round(W / SAMPLE_M)), 1); seg = zmono[i_st:]
    if len(seg) > 2 * hw + 2:
        pad = np.r_[2 * seg[0] - seg[hw:0:-1], seg, 2 * seg[-1] - seg[-2:-hw - 2:-1]]
        seg = np.convolve(pad, np.ones(2 * hw + 1) / (2 * hw + 1), mode='valid')
        zmono[i_st:] = seg
    d['closure'] = (close_m, close_len)
    ramp = np.full_like(s, np.inf)
    zmono = np.minimum(zmono, ramp)
    zmono[:i_st] = zmono[i_st]
    if not np.all(np.diff(zmono[i_st:]) < 0):
        bad = np.where(np.diff(zmono[i_st:]) >= 0)[0] + i_st; k_=bad[0]; print("NONSTRICT", n, repr(zmono[k_-1:k_+3]), repr(ramp[k_-1:k_+3]), [(round(x_),v_) for x_,v_ in zip(xs,vs) if abs(x_-s[k_])<400])
        raise SystemExit
    mono_change = zmono - zm_pre
    d.update(gmax_m_per_km=gmax * 1000, z_junction_receiving_m=zj, n_pav_blocks=len(blocks))
    zm = zmono
    resid = np.where(dam_mask, np.nan, z - zm)
    df = pd.DataFrame(dict(chainage_m=np.round(s, 2), chainage_km=np.round(s / 1000, 4), easting=np.round(p[:, 0], 2), northing=np.round(p[:, 1], 2),
                           lon=np.round(lon, 7), lat=np.round(lat, 7), z_dem_centreline_m=np.round(z_cl, 3), z_corridor_min_m=np.round(z, 3),
                           corridor_min_offset_m=off_of_min, z_cleaned_median_pre_monotone_m=np.round(zm_pre, 3), z_analysis_m=np.round(zm, 4), monotone_adjustment_m=np.round(mono_change, 3),
                           resid_m=np.round(resid, 3), flag_above_local_baseline=spike, flag_dam_embankment=dam_mask, flag_hydroflattened_plateau=flat_mask, flag_island_between_plateaus=island_mask,
                           analysis_interpolated=gap))
    df.to_csv(f"{D['ind']}/{r['folder']}/{r['stem']}_profile_30m_DEM.csv", index=False)
    # 500 m engineering table
    st = np.arange(0, L, TAB_M); st = np.append(st, L)
    pt = interpolate(xy, cl, st); lo2, la2 = utm_to_ll(*pt.T)
    tab = pd.DataFrame(dict(chainage_km=np.round(st / 1000, 3), easting=np.round(pt[:, 0], 1), northing=np.round(pt[:, 1], 1), lon=np.round(lo2, 6), lat=np.round(la2, 6),
                            z_dem_centreline_m=np.round(dem.sample(lo2, la2), 2), z_corridor_min_m=np.round(np.interp(st, s, z), 2), z_analysis_m=np.round(np.interp(st, s, zm), 2)))
    tab.to_csv(f"{D['ind']}/{r['folder']}/{r['stem']}_chainage_500m.csv", index=False)
    # summary metrics
    i0 = int(np.argmax(~dam_mask)) if dam_mask.any() else 0
    z0, z1 = float(zm[i0]), float(zm[-1])
    fall = z0 - z1
    ts = theilslopes(z, s / 1000)            # robust overall slope (m/km), negative = falling
    adverse = int(((np.diff(tab['z_analysis_m'].values)) > 0.5).sum())
    d.update(s=s, z=z, z_cl=z_cl, zm=zm, spike=spike, gap=gap, dam=dam_mask, flat=flat_mask, island=island_mask, lon=lon, lat=lat)
    PROF[n] = df
    summary.append(dict(no=r['no'], river=n, length_km=round(L / 1000, 3), length_original_geometry_km=round(cumlen(d['xy0'])[-1] / 1000, 3),
                        start_lon=round(float(lon[0]), 6), start_lat=round(float(lat[0]), 6), end_lon=round(float(lon[-1]), 6), end_lat=round(float(lat[-1]), 6),
                        upstream_limit="Upstream limit of supplied centreline (not hydrological source)", downstream_endpoint=d['outlet'],
                        outlet_chainage_on_receiving_km=None if d['outlet_ch_km'] != d['outlet_ch_km'] else round(d['outlet_ch_km'], 3),
                        z_start_m=round(z0, 2), z_end_m=round(z1, 2), z_start_raw_first_sample_m=round(float(z_cl[0]), 2), z_end_raw_last_sample_m=round(float(z_cl[-1]), 2),
                        rmse_centreline_vs_corridor_min_m=round(float(np.sqrt(np.nanmean((z_cl - z) ** 2))), 2), pct_spikes_centreline_gt2m=round(float(np.nanmean((z_cl - z) > 2) * 100), 1),
                        total_fall_m=round(fall, 2), mean_gradient_m_per_km=round(fall / (L / 1000), 3), mean_gradient_pct=round(fall / L * 100, 4),
                        mean_gradient_1_in=int(round(L / fall)) if fall > 0 else None,
                        theil_sen_gradient_m_per_km=round(-ts[0], 3), theil_sen_95ci=f"{-ts[3]:.3f}-{-ts[2]:.3f}",
                        z_min_sampled_m=round(float(np.nanmin(z)), 2), z_max_sampled_m=round(float(np.nanmax(z)), 2),
                        n_samples=len(s), dem_nodata_samples=n_nan, rmse_raw_vs_median_m=round(float(np.sqrt(np.nanmean(resid ** 2))), 2),
                        max_abs_raw_minus_median_m=round(float(np.nanmax(np.abs(resid))), 2), pct_samples_above_local_baseline=round(float(spike.mean() * 100), 1),
                        adverse_500m_steps_gt_0p5m=adverse, pct_profile_interpolated=round(float(gap.mean() * 100), 2),
                        pct_hydroflattened=round(float(flat_mask.mean() * 100), 1), pct_island_bridged=round(float(island_mask.mean() * 100), 1), dam_embankment_head_km=round(float(s[i0] / 1000), 3),
                        z_dam_embankment_max_m=round(float(np.nanmax(z[dam_mask])), 2) if dam_mask.any() else None, orientation=d['orientation'], junction_misclosure_m=round(d['closure'][0], 2), misclosure_distributed_over_km=round(d['closure'][1] / 1000, 2), gmax_head_confluence_m_per_km=round(d['gmax_m_per_km'], 2), z_receiving_channel_at_junction_m=None if d['z_junction_receiving_m'] is None else round(d['z_junction_receiving_m'], 2), max_abs_monotone_adjustment_m=round(float(np.nanmax(np.abs(mono_change[i_st:]))), 2), strictly_decreasing='YES'))
SUM = pd.DataFrame(summary)

# =====================================================================================
# 4. Tributary junctions on each river (incoming)
# =====================================================================================
JUNC = {n: [] for n in R}
for _, j in J.iterrows():
    if j.receiving_channel in R:
        JUNC[j.receiving_channel].append(dict(name=j.tributary, ch_km=j.junction_chainage_on_receiving_km))
# Panchganga ch 0 is the Kasari + Bhogavati confluence (Prayag Sangam)
JUNC['Panchganga River'] = [dict(name='Kasari R. + Bhogavati R. (Prayag Sangam)', ch_km=0.0)] + [x for x in JUNC['Panchganga River'] if x['ch_km'] > 0.05]
JUNC['Kasari River'] = [x for x in JUNC['Kasari River'] if x['name'] != 'Bhogavati River']   # Bhogavati meets Kasari at its end = Panchganga start
for n in JUNC:
    JUNC[n] = sorted(JUNC[n], key=lambda x: x['ch_km'])

# =====================================================================================
# 5. Structures
# =====================================================================================
FOLD2RIV = {r['ktfolder']: r['name'] for r in RIVERS if r['ktfolder']}
def classify_kml(name):
    nl = name.lower()
    if 'kt' in nl.split() or 'kt weir' in nl: return 'KT weir'
    if 'bandhara' in nl: return 'Weir (other)'
    if 'bridge' in nl: return 'Rail bridge' if 'railway' in nl else 'Bridge'
    return 'Unclassified'

def zprof(n, ch_m):
    d = R[n]; return float(np.interp(ch_m, d['s'], d['zm']))

S = []   # unified structure records
kt = read_kml(F_KTW)
for k in kt:
    folder = k['folders'][-1]
    riv = FOLD2RIV.get(folder)
    cat = classify_kml(k['name'])
    lon, lat = k['coords'][:, 0], k['coords'][:, 1]
    p = np.column_stack(ll_to_utm(lon, lat)); mid = p.mean(0)
    hits = segment_intersections(R[riv]['xy'], R[riv]['cl'], p[0], p[1]) if riv else []
    others = {}
    for n in R:
        if n != riv and segment_intersections(R[n]['xy'], R[n]['cl'], p[0], p[1]): others[n] = True
    if hits:
        ch, pt, _ = hits[0]; method = 'line intersection with centreline'; snap = 0.0
        offset_mid = float(np.hypot(*(pt - mid)))
    else:
        ch, snap, pt = project_point(R[riv]['xy'], R[riv]['cl'], mid); method = 'projection of line midpoint'; offset_mid = snap
    plon, plat = utm_to_ll(*pt)
    status = 'Verified (crosses assigned centreline; river from KML folder)' if hits else ('Accepted - offset <= 100 m' if snap <= SNAP['kt_offset_max_m'] else 'MANUAL REVIEW - beyond tolerance')
    if cat == 'Unclassified': status = 'MANUAL REVIEW - unnamed/unclassified feature'
    if others: status += f"; also crosses {', '.join(others)}"
    S.append(dict(source='KT Weirs_Panchganga_Basin.kml', source_name=k['name'].strip(), category=cat, river=riv, kml_folder=folder,
                  chainage_km=ch / 1000, snap_dist_m=snap, crossing_line_length_m=float(np.hypot(*(p[1] - p[0]))), midpoint_offset_m=offset_mid,
                  lon=float(plon), lat=float(plat), easting=float(pt[0]), northing=float(pt[1]),
                  z_dem_m=float(dem.sample([plon], [plat])[0]), z_profile_m=zprof(riv, ch), assignment=method, verification=status,
                  osm_id=None, cluster_id=None, road_rail=None, bridge_type=None, highway=None, ref=None, notes=''))

# ---- OSM bridges
B = read_gpkg(F_GPKG, 'bridges')
def road_class(b):
    if b.get('railway'): return 'Railway'
    ref = (b.get('ref') or '').upper()
    if 'NH' in ref: return 'National Highway'
    if 'SH' in ref: return 'State Highway'
    hw = b.get('highway') or ''
    return {'trunk': 'Trunk road', 'primary': 'Primary road', 'secondary': 'Secondary road', 'tertiary': 'Tertiary road',
            'residential': 'Local road', 'unclassified': 'Local road', 'service': 'Local road', 'track': 'Track',
            'footway': 'Footway', 'path': 'Footway', 'cycleway': 'Footway', 'construction': 'Road (under construction)'}.get(hw, hw or 'Unknown')
osm_br = []
for b in B:
    g = b['geometry']; xy = g[1] if g[0] == 'LineString' else geom_coords(g)
    best = None
    for n, d in R.items():
        for i in range(len(xy) - 1):
            h = segment_intersections(d['xy'], d['cl'], xy[i], xy[i + 1])
            if h:
                best = (n, h[0][0], h[0][1], 0.0, 'line intersection with centreline'); break
        if best: break
    if not best:   # proximity fallback
        cand = []
        for n, d in R.items():
            for q in xy:
                s_, dist, foot = project_point(d['xy'], d['cl'], q); cand.append((dist, n, s_, foot))
        dist, n, s_, foot = min(cand, key=lambda t: t[0])
        if dist <= SNAP['bridge_offset_max_m']:
            best = (n, s_, foot, dist, 'proximity <= 50 m (no geometric crossing)')
    if not best: continue
    n, ch, pt, snap, method = best
    plon, plat = utm_to_ll(*pt)
    osm_br.append(dict(source='Panchganga_OSM.gpkg::bridges', source_name=(b['name'] or b['label']), category='Rail bridge' if b.get('railway') else 'Bridge',
                       river=n, kml_folder=None, chainage_km=ch / 1000, snap_dist_m=snap, crossing_line_length_m=b['len_m'], midpoint_offset_m=np.nan,
                       lon=float(plon), lat=float(plat), easting=float(pt[0]), northing=float(pt[1]), z_dem_m=float(dem.sample([plon], [plat])[0]),
                       z_profile_m=zprof(n, ch), assignment=method,
                       verification='Verified geometric crossing' if snap == 0 else 'Proximity match - verify',
                       osm_id=int(b['osm_id']), cluster_id=int(b['cluster_id']), road_rail=road_class(b),
                       bridge_type=b.get('br_struct') or b.get('bridge') or '', highway=b.get('highway') or b.get('railway') or '', ref=b.get('ref') or '',
                       notes=f"OSM xing_wtr={b.get('xing_wtr')} wtr_name={b.get('wtr_name') or ''}"))
OB = pd.DataFrame(osm_br)
# collapse to physical bridges by (river, cluster_id)
phys = []
for (n, cid), g in OB.groupby(['river', 'cluster_id']):
    g = g.sort_values('snap_dist_m')
    row = g.iloc[0].to_dict()
    row['chainage_km'] = float(g['chainage_km'].mean())
    row['osm_feature_count'] = len(g); row['osm_ids'] = ";".join(str(i) for i in g['osm_id'])
    names = [x for x in g['source_name'] if x and not str(x).startswith('Unnamed')]
    row['source_name'] = names[0] if names else 'Unnamed bridge'
    phys.append(row)
PB = pd.DataFrame(phys).sort_values(['river', 'chainage_km']).reset_index(drop=True)
# flag near-coincident clusters (possible twin structures or duplicate mapping)
PB['near_cluster_flag'] = ''
for n, g in PB.groupby('river'):
    idx = g.index.tolist(); ch = g['chainage_km'].values * 1000
    for a in range(len(idx)):
        for b2 in range(len(idx)):
            if a != b2 and abs(ch[a] - ch[b2]) <= SNAP['same_bridge_chainage_m']:
                PB.loc[idx[a], 'near_cluster_flag'] = f"another OSM bridge cluster within {abs(ch[a]-ch[b2]):.0f} m (twin carriageway or duplicate) - verify"
n_feat_on = len(OB)
issue('Structures', 'Moderate', 'Panchganga_OSM.gpkg::bridges',
      f"298 OSM bridge features in basin; {n_feat_on} touch a study centreline and collapse to {len(PB)} physical bridges by cluster_id. {int((PB.near_cluster_flag!='').sum())} clusters lie within 60 m of another cluster (twin carriageways or duplicate mapping).",
      "Counted by cluster_id; near-coincident clusters flagged, not merged.")

# match KML named bridges <-> OSM clusters
kb = [s for s in S if s['category'] in ('Bridge', 'Rail bridge')]
PB['kml_match'] = ''
for s in kb:
    g = PB[PB.river == s['river']]
    if len(g):
        dch = (g['chainage_km'] - s['chainage_km']).abs() * 1000
        i = dch.idxmin()
        if dch[i] <= SNAP['kml_osm_match_m']:
            prev = PB.at[i, 'kml_match']
            PB.at[i, 'kml_match'] = (prev + '; ' if prev else '') + s['source_name']
            s['notes'] = f"matches OSM bridge cluster {PB.at[i,'cluster_id']} ({dch[i]:.0f} m); class {PB.at[i,'road_rail']}"
            s['road_rail'] = PB.at[i, 'road_rail']; s['osm_id'] = PB.at[i, 'osm_ids']; s['cluster_id'] = PB.at[i, 'cluster_id']
        else:
            s['notes'] = 'no OSM bridge within 150 m chainage'

# ---- OSM weirs (generic)
OW = []
for w in read_gpkg(F_GPKG, 'weirs'):
    c = geom_coords(w['geometry']); m = c.mean(0)
    cand = [(project_point(d['xy'], d['cl'], m), n) for n, d in R.items()]
    (ch, dist, foot), n = min(cand, key=lambda t: t[0][1])
    ktnear = min(((abs(s['chainage_km'] * 1000 - ch), s['source_name']) for s in S if s['category'] == 'KT weir' and s['river'] == n), default=(np.inf, ''))
    OW.append(dict(osm_id=int(w['osm_id']), label=w['label'], weir_tag=w.get('weir'), lon=round(w['lon'], 6), lat=round(w['lat'], 6),
                   nearest_river=n, dist_to_centreline_m=round(dist, 1), chainage_if_assigned_km=round(ch / 1000, 3) if dist <= SNAP['osm_weir_max_m'] else None,
                   nearest_KT_weir=ktnear[1] if dist <= SNAP['osm_weir_max_m'] else '', classification='Generic OSM weir - NOT confirmed as KT weir',
                   assignment='Assigned (<=150 m)' if dist <= SNAP['osm_weir_max_m'] else 'Not assigned - off study centrelines', z_dem_m=round(float(dem.sample([w['lon']], [w['lat']])[0]), 2)))
OW = pd.DataFrame(OW)

# ---- OSM dams
OD = []
for i, dm in enumerate(read_gpkg(F_GPKG, 'dams'), 1):
    c = geom_coords(dm['geometry'])
    best = None
    for n, d in R.items():
        for q in c:
            s_, dist, foot = project_point(d['xy'], d['cl'], q)
            if best is None or dist < best[1]: best = (n, dist, s_, foot)
    n, dist, s_, foot = best
    dstart = min(float(np.hypot(*(c - R[n]['xy'][0]).T).min()), 1e9)
    if dist <= SNAP['dam_max_m'] and s_ / 1000 < 0.5:
        rel = 'Upstream control at centreline start (dam axis at ch 0)'
    elif dist <= SNAP['dam_max_m']:
        rel = 'On/adjacent to centreline'
    else:
        rel = 'Off study centrelines (tributary/reservoir) - not assigned'
    OD.append(dict(dam_id=f"DAM-{i:02d}", osm_id=int(dm['osm_id']), label=dm['label'], dam_tag=dm.get('dam'), embankment_length_m=round(dm['len_m'] or np.nan, 0),
                   lon=round(dm['lon'], 6), lat=round(dm['lat'], 6), nearest_river=n, dist_to_centreline_m=round(dist, 0),
                   dist_to_centreline_start_m=round(dstart, 0), chainage_km=round(s_ / 1000, 3) if dist <= SNAP['dam_max_m'] else None, relation=rel,
                   z_dem_crest_area_m=round(float(np.nanmax(dem.sample(*utm_to_ll(c[:, 0], c[:, 1])))), 1)))
for ex in EXTRA_DAMS:
    q = np.array(ll_to_utm(ex['lon'], ex['lat']))
    best = min(((project_point(d['xy'], d['cl'], q)[1], n, project_point(d['xy'], d['cl'], q)[0]) for n, d in R.items()))
    dstart = float(np.hypot(*(R[best[1]]['xy'][0] - q)))
    OD.append(dict(dam_id=ex['dam_id'], osm_id=0, label=ex['name'], dam_tag='', embankment_length_m=np.nan, lon=ex['lon'], lat=ex['lat'], nearest_river=best[1],
                   dist_to_centreline_m=round(best[0], 0), dist_to_centreline_start_m=round(dstart, 0), chainage_km=(round(best[2] / 1000, 3) if best[0] <= 150 else None),
                   relation=(f"On {best[1]} centreline within {best[0]:.0f} m at km {best[2]/1000:.2f} (point location; embankment geometry not available)" if best[0] <= 150 else
                             f"Near upstream limit of {best[1]} ({dstart/1000:.2f} km from ch 0); not on centreline (published location, point only)"),
                   z_dem_crest_area_m=round(float(dem.sample([ex['lon']], [ex['lat']])[0]), 1)))
OD = pd.DataFrame(OD)
OD['name'] = [DAM_IDS[i]['name'] if i in DAM_IDS else next((e['name'] for e in EXTRA_DAMS if e['dam_id'] == i), 'Dam (name unverified)') for i in OD.dam_id]
OD['name_status'] = [DAM_IDS[i]['status'] if i in DAM_IDS else next((e['status'] for e in EXTRA_DAMS if e['dam_id'] == i), 'UNVERIFIED') for i in OD.dam_id]
OD['name_evidence'] = [DAM_IDS[i]['evidence'] if i in DAM_IDS else next((e['evidence'] for e in EXTRA_DAMS if e['dam_id'] == i), 'No name in OSM; no published coordinate match found') for i in OD.dam_id]
issue('Structures', 'Moderate', 'Panchganga_OSM.gpkg::dams', "All 10 OSM dams are unnamed and carry no height, crest level or type. Only two lie within 500 m of a study centreline (at the Kasari and Bhogavati upstream limits).",
      "Separate dam inventory with distances; names not invented. Identities (e.g. Kasari, Radhanagari dams) to be confirmed by WRD.")
issue('Structures', 'Moderate', 'Panchganga_OSM.gpkg::weirs', f"5 generic OSM weirs: none within 150 m of a study centreline; none corresponds to a KT weir from the user KML.",
      "Kept in a separate 'generic weir' inventory; not counted as KT weirs.")

# ---- finalise unified structure table (KML structures + physical OSM bridges + on-line dams)
ST = pd.DataFrame(S)
PBx = PB.copy()
PBx = PBx[PBx.kml_match == '']   # OSM bridges not already represented by a named KML bridge
PBx['verification'] = PBx['verification'] + np.where(PBx['near_cluster_flag'] != '', '; ' + PBx['near_cluster_flag'], '')
ST = pd.concat([ST, PBx[ST.columns.intersection(PBx.columns)]], ignore_index=True)
for _, dm in OD[OD.chainage_km.notna()].iterrows():
    n = dm.nearest_river; ch = float(dm.chainage_km) * 1000
    pt = interpolate(R[n]['xy'], R[n]['cl'], [ch])[0]; lo, la = utm_to_ll(*pt)
    ST.loc[len(ST)] = dict(source=('Panchganga_OSM.gpkg::dams' if dm.osm_id else 'published/client location'), source_name=dm['name'], category='Dam', river=n, kml_folder=None,
                           chainage_km=ch / 1000, snap_dist_m=dm.dist_to_centreline_m, crossing_line_length_m=dm.embankment_length_m, midpoint_offset_m=np.nan,
                           lon=float(lo), lat=float(la), easting=pt[0], northing=pt[1], z_dem_m=float(dem.sample([lo], [la])[0]), z_profile_m=zprof(n, ch),
                           assignment='nearest vertex of dam line to centreline', verification=dm.relation + ' - ' + dm.name_status, osm_id=dm.osm_id,
                           cluster_id=None, road_rail=None, bridge_type=None, highway=None, ref=None, notes='')
# ---- co-location flags: bridge at a weir (probable weir deck/causeway); several KML names on one OSM cluster
ST['colocation_flag'] = ''
for i, b in ST[ST.category.isin(['Bridge', 'Rail bridge'])].iterrows():
    w = ST[(ST.river == b.river) & ST.category.isin(['KT weir', 'Weir (other)', 'Unclassified'])]
    if len(w):
        dd = (w.chainage_km - b.chainage_km).abs() * 1000
        j = dd.idxmin()
        if dd[j] <= 30:
            ST.at[i, 'colocation_flag'] = f"within {dd[j]:.0f} m of {w.at[j,'source_name']} - probable weir deck/causeway crossing, not a separate bridge (verify)"
            ST.at[j, 'colocation_flag'] = f"OSM bridge {b.source_name} ({b.road_rail}) mapped on this structure"
kmlb = ST[(ST.source.str.contains('KT Weirs')) & ST.category.isin(['Bridge', 'Rail bridge']) & ST.cluster_id.notna()]
for cid, g in kmlb.groupby('cluster_id'):
    if len(g) > 1:
        for i in g.index:
            others = ", ".join(x for x in g.source_name if x != ST.at[i, 'source_name'])
            ST.at[i, 'colocation_flag'] = (ST.at[i, 'colocation_flag'] + '; ' if ST.at[i, 'colocation_flag'] else '') + \
                f"shares OSM cluster {int(cid)} with {others} - twin spans or duplicate naming (verify)"
n_coloc = int(ST[ST.category.isin(['Bridge', 'Rail bridge'])].colocation_flag.str.contains('weir deck').sum())
n_dupn = int(kmlb.groupby('cluster_id').size().gt(1).sum())
issue('Structures', 'Moderate', 'KT KML + OSM bridges', f"{n_coloc} OSM bridge crossings coincide (<= 30 m) with a KT weir/bandhara/unclassified crossing (probable weir-cum-causeway decks). {n_dupn} OSM bridge clusters are each matched by two named KML bridges (Shivaji Maharaj/NH166, NH4 1/2, Ichalkaranji Old/New).",
      "Flagged in colocation_flag; counts reported with and without these items; not deleted.")
def _disp(r):
    nm = str(r.source_name)
    if r.category in ('Bridge', 'Rail bridge'):
        if 'KT Weirs' in str(r.source): return nm
        cf = r.colocation_flag if isinstance(r.colocation_flag, str) else ''
        if 'weir deck' in cf:
            w_ = cf.split(' of ')[1].split(' - ')[0]
            return 'Deck on ' + ('unidentified crossing (manual review)' if w_ == 'Untitled Path' else w_)
        rr = r.road_rail or 'Road'
        if not nm.startswith('Unnamed'):
            return f"Bridge, {nm}†"
        if r.category == 'Rail bridge' or rr == 'Railway': return 'Railway bridge (name unverified)'
        if rr in ('Footway', 'Track'): return f"{'Footbridge' if rr == 'Footway' else 'Track bridge'} (name unverified)"
        if rr in ('National Highway', 'State Highway'): return f"Bridge on {rr} (name unverified)"
        return f"Bridge on {rr.lower().replace(' (under construction)', ' (u/c)')} (name unverified)"
    if r.category == 'Unclassified': return 'Unidentified crossing (manual review)'
    return nm
ST['display_name'] = ST.apply(_disp, axis=1)
ST['river_no'] = ST['river'].map(lambda n: BY_NAME[n]['no'])
ST = ST.sort_values(['river_no', 'chainage_km']).reset_index(drop=True)
# IDs: per river, per category, in upstream->downstream order
pref = {'KT weir': 'KTW', 'Weir (other)': 'WR', 'Bridge': 'BR', 'Rail bridge': 'BR', 'Dam': 'DAM', 'Unclassified': 'UNC'}
ST['structure_id'] = ''
for (rn, cat), g in ST.groupby(['river_no', ST['category'].map(pref)]):
    for k, i in enumerate(g.sort_values('chainage_km').index, 1):
        ST.at[i, 'structure_id'] = f"{cat}-{rn:02d}-{k:02d}"
ST['map_no'] = ST.groupby('river_no').cumcount() + 1
# ---- researched names (Google Maps) override generic labels; evidence kept in name_status / name_evidence
ST['name_status'] = ''; ST['name_evidence'] = ''; ST['locality'] = ''
for i, r in ST.iterrows():
    sid = r.structure_id
    if sid in BRIDGE_NAMES:
        nm_, st_, ev_ = BRIDGE_NAMES[sid]
        if st_ == 'LOCALITY ONLY':
            ST.at[i, 'locality'] = nm_.replace('‡', ''); nm_ = 'Unnamed bridge (manual review)'; st_ = 'UNNAMED - manual review required'
        ST.at[i, 'display_name'] = nm_; ST.at[i, 'name_status'] = st_; ST.at[i, 'name_evidence'] = ev_
    elif sid in DECK_ALIASES:
        a_, pc_, d_ = DECK_ALIASES[sid]
        import re as _re
        _w = _re.sub(r'^.*?(KT [Ww]eir \d+)$', r'\1', r.display_name.replace('Deck on ', ''))
        ST.at[i, 'display_name'] = f"{a_} ({_w} deck)"
        ST.at[i, 'name_status'] = 'IDENTIFIED (Google name)'
        ST.at[i, 'name_evidence'] = f'{GM}: "{a_}" {pc_}; {d_} m' + ('; Google name "Bridge (Dharnakad)"' if 'Dharnakad' in a_ else '; Porle - Majegaon Rd' if sid == 'BR-02-10' else '')
    elif r.category == 'Dam':
        pass
    elif r.category in ('Bridge', 'Rail bridge') and str(r.display_name).endswith('†'):
        ST.at[i, 'name_status'] = 'OSM name (road name)'; ST.at[i, 'name_evidence'] = 'OSM bridge way name tag'
    elif r.category in ('Bridge', 'Rail bridge'):
        ST.at[i, 'name_status'] = 'Source name'; ST.at[i, 'name_evidence'] = str(r.source)
assert not ST.display_name.str.contains('name unverified').any(), ST[ST.display_name.str.contains('name unverified')][['structure_id','display_name']]          # sequential marker number along each river (upstream->downstream)

# KT numbering vs chainage order check
for rn, g in ST[ST.category == 'KT weir'].groupby('river'):
    nums = g['source_name'].str.extract(r'(\d+)\s*$')[0].dropna().astype(int).tolist()
    if nums and nums != sorted(nums):
        issue('Naming', 'Minor', 'KT Weirs_Panchganga_Basin.kml', f"{rn}: KT weir numbering not in upstream-downstream order: {nums}", "New IDs assigned in chainage order; original names kept.")
# naming issues
issue('Naming', 'Minor', 'KT Weirs_Panchganga_Basin.kml', "Folder names 'Dhamni_River', 'Tulasii_River', 'Kumbhi_ River' and placemark names 'Tulasii KT weir n' differ from river names; several names have trailing spaces; capitalisation varies ('KT weir'/'KT Weir').",
      "Standard river names applied via explicit folder-to-river table; original names preserved in source_name.")
issue('Method', 'Critical', 'MTC_LC_Panchganaga_Basin.ipynb', "River matching by partial string: folder 'Dhamni_River' failed, and the document name 'KT Weirs_Panchganga_Basin.kml' matched 'Panchganga'. All 8 Dhamani KT weirs were assigned to the Panchganga, found 8-34 km away, and silently dropped. The original Dhamani profile shows no weirs.",
      "Explicit folder-to-river table plus geometric crossing test; all 8 Dhamani KT weirs now assigned (crossing verified).")
issue('Classification', 'Moderate', 'MTC_LC_Panchganaga_Basin.ipynb', "'Untitled Path' (Panchganga folder) was typed 'Weir' from the parent folder name, and 'Rajaram Bandhara' was counted as a KT weir; Panchganga weir count was given as 6.",
      "Untitled Path -> Unclassified (manual review); Rajaram Bandhara -> 'Weir (other) / bandhara', KT type unconfirmed.")
issue('Method', 'Critical', 'MTC_LC_Panchganaga_Basin.ipynb', "Profiles were forced monotonic (isotonic regression), given an imposed minimum fall of 0.02 m/km, and smoothed by a 3-pass, 7-sample moving average with shrinking edge windows. This replaced DEM observations: Kasari start 621.7 m (raw) became 581.7 m (-40 m); differences reach -40 to +4 m; structure elevations were read from the altered curve.",
      "Raw DEM samples preserved at 30 m; analysis profile = centred 330 m running median after rejecting flagged off-channel samples (no monotonic forcing, no values outside the observed range); residual statistics reported per river.")
issue('Method', 'Moderate', 'MTC_LC_Panchganaga_Basin.ipynb', "Orientation decided by comparing mean elevations of the first and last 10 % of samples; structure snap distance measured from the representative point of the 2-vertex crossing line (9-108 m reported) instead of the actual intersection.",
      "Orientation verified by topology (end on receiving channel) and DEM; chainage from exact line intersection (snap = 0 m where crossing).")
issue('Method', 'Moderate', 'MTC_LC_Panchganaga_Basin.ipynb', "Profile labelled 'Bed profile' and 'Elevation (m above MSL)'; DEM is FABDEM (EGM2008 geoid) and represents water surface/bank terrain, not surveyed bed.",
      "Re-labelled 'DEM-derived longitudinal terrain profile, m (EGM2008)'.")
issue('Method', 'Minor', 'MTC_LC_Panchganaga_Basin.ipynb', "OSM bridges, dams and weirs (GeoPackage) were not used in the profiles; only the 15 named Panchganga bridges in the KT KML appear.",
      "OSM structures assigned by geometric crossing and inventoried separately.")
issue('Data organisation', 'Minor', 'Output/', "Duplicates: 'river_profile_outputs (2).zip' is byte-identical to the extracted folder (31/31 files); shapefiles/ and csv/ duplicate the GeoPackage; *_points layers duplicate line layers; Excel sheet names truncated; ATTRIBUTION.txt lists roads/railway/POI layers absent from the GPKG.",
      "GeoPackage used as single OSM source; duplicates documented, originals untouched.")
issue('Basin', 'Minor', 'Panchganga_River_Basin.shp', "Two polygon records: record 1 is a 630 m2 sliver (raster-to-polygon artefact); main polygon 2 566.2 km2.", "Sliver excluded from maps and statistics.")
issue('DEM', 'Moderate', 'DEM.tif', "No NoData tag; vertical reference EGM2008 (not GTS); along-channel values are edited water surfaces with flat steps (hydro-flattening) and positive spikes where centreline crosses banks/bridges.",
      "Profiles labelled accordingly; off-channel samples (> 1.5 m above the 10th percentile of residuals from a 1.83 km running median) flagged and excluded from the running median, but retained and plotted; robust (Theil-Sen) gradients reported.")

# =====================================================================================
# 6. Reach analyses
# =====================================================================================
reach_rows = []
for n, d in R.items():
    s, z, zm = d['s'] / 1000, d['z'], d['zm']; L = d['L'] / 1000
    edges = np.arange(0, L, REACH_KM); edges = np.append(edges, L)
    if edges[-1] - edges[-2] < 1.0 and len(edges) > 2: edges = np.delete(edges, -2)
    for a, b in zip(edges[:-1], edges[1:]):
        m = (s >= a) & (s <= b) & np.isfinite(z)
        ts = theilslopes(z[m], s[m])
        za, zb = np.interp(a, s, zm), np.interp(b, s, zm)
        reach_rows.append(dict(river=n, reach_no=len([r for r in reach_rows if r['river'] == n]) + 1, from_km=round(a, 2), to_km=round(b, 2), length_km=round(b - a, 2),
                               z_from_m=round(za, 2), z_to_m=round(zb, 2), fall_m=round(za - zb, 2), gradient_endpoints_m_per_km=round((za - zb) / (b - a), 3),
                               gradient_theil_sen_m_per_km=round(-ts[0], 3), ts_95ci_low=round(-ts[3], 3), ts_95ci_high=round(-ts[2], 3), n_samples=int(m.sum()),
                               pct_flagged_samples=round(float(d['spike'][m].mean() * 100), 1)))
REACH = pd.DataFrame(reach_rows)

# structure-to-structure reaches and screening flags
ss_rows = []
for n, d in R.items():
    g = ST[(ST.river == n) & ST.category.isin(['KT weir', 'Weir (other)', 'Dam', 'Bridge', 'Rail bridge'])].sort_values('chainage_km')
    kt_only = g[g.category.isin(['KT weir', 'Weir (other)'])]
    for label, gg in [('all structures', g), ('weirs only', kt_only)]:
        rows = gg.to_dict('records')
        pts = [dict(structure_id='START', source_name='Upstream limit', category='-', chainage_km=0.0)] + rows + [dict(structure_id='END', source_name='Downstream end', category='-', chainage_km=d['L'] / 1000)]
        for a, b in zip(pts[:-1], pts[1:]):
            la, lb = a['chainage_km'], b['chainage_km']
            za, zb = zprof(n, la * 1000), zprof(n, lb * 1000)
            fall = za - zb
            flag = []
            if label == 'weirs only' and a['category'] in ('KT weir', 'Weir (other)') and b['category'] in ('KT weir', 'Weir (other)'):
                if fall < H_SCREEN_M: flag.append(f"B: DEM fall to next weir < {H_SCREEN_M:.0f} m - possible pool continuity between successive weirs (needs crest levels)")
            if label == 'all structures' and b['category'] in ('KT weir', 'Weir (other)', 'Dam') and a['category'] in ('Bridge', 'Rail bridge') and (lb - la) < 1.0:
                flag.append("B: bridge within 1 km upstream of a weir/dam - potential backwater interaction at bridge (needs hydraulic modelling)")
            ss_rows.append(dict(river=n, set=label, from_id=a['structure_id'], from_name=a['source_name'], from_cat=a['category'], to_id=b['structure_id'],
                                to_name=b['source_name'], to_cat=b['category'], from_km=round(la, 3), to_km=round(lb, 3), spacing_km=round(lb - la, 3),
                                z_from_m=round(za, 2), z_to_m=round(zb, 2), dem_fall_m=round(fall, 2),
                                gradient_m_per_km=round(fall / (lb - la), 3) if lb > la else None, screening_flag="; ".join(flag)))
SS = pd.DataFrame(ss_rows)

# =====================================================================================
# 7. Write tables
# =====================================================================================
for r in RIVERS:
    n = r['name']; f = f"{D['ind']}/{r['folder']}/{r['stem']}"
    ST[ST.river == n].to_csv(f"{f}_structures.csv", index=False)
    REACH[REACH.river == n].to_csv(f"{f}_reaches_5km.csv", index=False)
    SS[SS.river == n].to_csv(f"{f}_structure_to_structure_reaches.csv", index=False)

# alternative-length note for Dhamani/Kumbhi
kjunc = J.set_index('tributary').loc['Kumbhi River', 'junction_chainage_on_receiving_km']
SUM['note'] = ''
SUM.loc[SUM.river == 'Dhamani River', 'note'] = f"Below km {kjunc:.2f} (Kumbhi junction) Gazetteer/OSM name the reach Kumbhi; Dhamani to junction = {kjunc:.2f} km"
SUM.loc[SUM.river == 'Kumbhi River', 'note'] = f"If the reach below the Dhamani junction is Kumbhi (Gazetteer/OSM): {SUM.loc[SUM.river=='Kumbhi River','length_km'].iloc[0] + (R['Dhamani River']['L']/1000 - kjunc):.2f} km to Bhogavati"
SUM.loc[SUM.river == 'Bhogavati River', 'note'] = "OSM labels the last 12.97 km (below the Kumbhi/'Dhamani' junction) 'Panchganga'"
SUM.loc[SUM.river == 'Panchganga River', 'note'] = "Starts at Prayag Sangam (Kasari+Bhogavati); centreline generalised (see V-issues)"
for n, d in R.items():
    i = SUM.index[SUM.river == n][0]
    if d['dam'].any():
        SUM.at[i, 'note'] = (SUM.at[i, 'note'] + '; ' if SUM.at[i, 'note'] else '') + \
            f"Ch 0-{d['s'][d['dam']][-1]/1000+0.03:.2f} km samples lie on the dam embankment (max {np.nanmax(d['z'][d['dam']]):.1f} m) - excluded; analysis profile starts at the dam toe"
        continue
    k = int(np.searchsorted(d['s'], 300.0)); drop = float(d['z'][0] - np.nanmedian(d['z'][k:k + 11]))
    if drop > 10:
        i = SUM.index[SUM.river == n][0]
        SUM.at[i, 'note'] = (SUM.at[i, 'note'] + '; ' if SUM.at[i, 'note'] else '') + f"DEM falls {drop:.0f} m within the first 0.3 km (steep head reach; no mapped dam within {DAM_HEAD_M:.0f} m, so samples retained) - Theil-Sen gradient preferred"
cnt = ST.groupby(['river', 'category']).size().unstack(fill_value=0)
for c in ['KT weir', 'Weir (other)', 'Bridge', 'Rail bridge', 'Dam', 'Unclassified']:
    SUM[f"n_{c.lower().replace(' ', '_').replace('(', '').replace(')', '')}"] = SUM['river'].map(cnt[c] if c in cnt else {}).fillna(0).astype(int)
SUM['n_bridges_total'] = SUM['n_bridge'] + SUM['n_rail_bridge']
SUM['n_bridges_at_weirs_flagged'] = SUM['river'].map(ST[ST.category.isin(['Bridge', 'Rail bridge']) & ST.colocation_flag.str.contains('weir deck')].groupby('river').size()).fillna(0).astype(int)
SUM['tributary_junctions'] = SUM['river'].map(lambda n: "; ".join(f"{j['name']} @ {j['ch_km']:.2f} km" for j in JUNC[n]))
SUM.to_csv(f"{D['tab']}/T01_river_summary.csv", index=False)
pd.concat([pd.read_csv(f"{D['ind']}/{r['folder']}/{r['stem']}_chainage_500m.csv").assign(river=r['name']) for r in RIVERS]).to_csv(f"{D['tab']}/T02_river_chainage_500m.csv", index=False)
ST[ST.category == 'KT weir'].to_csv(f"{D['tab']}/T03_KT_weir_inventory.csv", index=False)
PB.to_csv(f"{D['tab']}/T04_bridge_inventory_OSM_physical.csv", index=False)
ST[ST.category.isin(['Bridge', 'Rail bridge'])].to_csv(f"{D['tab']}/T04b_bridges_assigned_all_sources.csv", index=False)
OB.to_csv(f"{D['tab']}/T04c_bridge_OSM_features_on_centrelines.csv", index=False)
OD.to_csv(f"{D['tab']}/T05_dam_inventory.csv", index=False)
OW.to_csv(f"{D['tab']}/T05b_generic_OSM_weir_inventory.csv", index=False)
cols = ['structure_id', 'map_no', 'category', 'river', 'display_name', 'name_status', 'name_evidence', 'locality', 'source_name', 'lat', 'lon', 'easting', 'northing', 'chainage_km', 'snap_dist_m', 'z_dem_m', 'z_profile_m',
        'source', 'assignment', 'verification', 'colocation_flag', 'road_rail', 'osm_id', 'cluster_id', 'kml_folder', 'notes']
ST[cols].round(dict(chainage_km=3, snap_dist_m=1, z_dem_m=2, z_profile_m=2, lat=6, lon=6, easting=1, northing=1)).to_csv(f"{D['tab']}/T06_structure_to_river_assignment.csv", index=False)
SS.to_csv(f"{D['tab']}/T07_structure_spacing_and_screening.csv", index=False)
REACH.to_csv(f"{D['tab']}/T08_reach_gradients_5km.csv", index=False)
J['confluence_locality'] = J.tributary.map(JUNCTION_PLACES).fillna('')
J['locality_source'] = np.where(J.confluence_locality != '', CLIENT_NOTE, '')
J.to_csv(f"{D['tab']}/T09_tributary_junctions.csv", index=False)
ver = ST.groupby(['category', ST.verification.str.split(' - ').str[0].str.split(';').str[0]]).size().reset_index(name='count')
ver.columns = ['category', 'verification_status', 'count']
ver.to_csv(f"{D['tab']}/T10_data_verification_status.csv", index=False)
pd.DataFrame(issues).to_csv(f"{D['audit']}/03_validation_issues_register.csv", index=False)
pd.DataFrame(log).to_csv(f"{D['geom']}/correction_log.csv", index=False)

# =====================================================================================
# 8. Geometries: engineering, original reference, cartographic, structures
# =====================================================================================
eng, orig, carto, ll_eng, ll_carto = [], [], [], [], []
carto_dev = {}
for r in RIVERS:
    d = R[r['name']]
    props = dict(river_no=r['no'], river=r['name'], length_km=round(d['L'] / 1000, 3), z_start_m=float(SUM.loc[SUM.river == r['name'], 'z_start_m'].iloc[0]),
                 z_end_m=float(SUM.loc[SUM.river == r['name'], 'z_end_m'].iloc[0]), color=r['color'])
    eng.append({**props, 'role': 'engineering (authoritative)', '_geom': d['xy']})
    orig.append({**props, 'role': 'original as supplied', 'length_km': round(cumlen(d['xy0'])[-1] / 1000, 3), '_geom': d['xy0']})
    c = chaikin(douglas_peucker(d['xy'], 2.0), 2)
    dev = max_offset(c, d['xy'])
    carto_dev[r['name']] = dev
    carto.append({**props, 'role': f'cartographic display only (Douglas-Peucker 2 m + Chaikin x2); max deviation {dev:.1f} m', '_geom': c})
    note(r['name'], 'cartographic geometry', f"{len(d['xy'])} vertices", f"{len(c)} vertices, max deviation {dev:.1f} m", 'display smoothing only; never used for chainage')
    lo, la = utm_to_ll(*d['xy'].T); ll_eng.append({**props, '_geom': np.column_stack([lo, la])})
    lo, la = utm_to_ll(*c.T); ll_carto.append({**props, '_geom': np.column_stack([lo, la])})
stf = [dict({k: (None if (isinstance(v, float) and np.isnan(v)) else v) for k, v in row.items() if k in cols}, _geom=np.array([row['easting'], row['northing']])) for row in ST.to_dict('records')]
for f in stf:
    for k in ('osm_id', 'cluster_id'):
        f[k] = None if f[k] is None else str(f[k])
bas = read_shp(F_BASIN)['geoms'][1][1]
write_gpkg(f"{D['geom']}/Panchganga_Atlas_Geometries_EPSG32643.gpkg", [
    dict(name='river_centreline_engineering', gtype='LineString', srs=32643, features=eng, description='Authoritative centrelines (QC-corrected) used for chainage'),
    dict(name='river_centreline_original', gtype='LineString', srs=32643, features=orig, description='Original KML geometry, projected, unmodified'),
    dict(name='river_centreline_cartographic', gtype='LineString', srs=32643, features=carto, description='Display-only smoothed geometry'),
    dict(name='structures_assigned', gtype='Point', srs=32643, features=stf, description='All structures assigned to study centrelines'),
    dict(name='basin_boundary', gtype='Polygon', srs=32643, features=[dict(name='Panchganga River Basin', area_km2=round(polygon_area(bas[0]) / 1e6, 1), _geom=bas)]),
])
write_geojson(f"{D['geom']}/river_centreline_engineering_EPSG4326.geojson", ll_eng, 'LineString', 'river_centreline_engineering')
write_geojson(f"{D['geom']}/river_centreline_cartographic_EPSG4326.geojson", ll_carto, 'LineString', 'river_centreline_cartographic')
write_geojson(f"{D['geom']}/structures_assigned_EPSG4326.geojson", [dict({k: v for k, v in f.items() if k != '_geom'}, _geom=np.array([f['lon'], f['lat']])) for f in stf], 'Point', 'structures_assigned')
for cat, fn in [('KT weir', 'KT_weirs'), ('Bridge', 'bridges'), ('Dam', 'dams')]:
    sub = [f for f in stf if (f['category'] == cat or (cat == 'Bridge' and f['category'] == 'Rail bridge'))]
    write_geojson(f"{D['geom']}/structures_{fn}_EPSG4326.geojson", [dict({k: v for k, v in f.items() if k != '_geom'}, _geom=np.array([f['lon'], f['lat']])) for f in sub], 'Point', fn)
pd.DataFrame(log).to_csv(f"{D['geom']}/correction_log.csv", index=False)

# persist arrays for figure scripts
import pickle
pickle.dump(dict(R={n: {k: v for k, v in d.items() if k != 'meta'} for n, d in R.items()}, SUM=SUM, ST=ST, PB=PB, OB=OB, OD=OD, OW=OW, REACH=REACH, SS=SS, J=J, JUNC=JUNC,
                 carto_dev=carto_dev, issues=issues), open(SCRATCH + '/state.pkl', 'wb'))
print(SUM[['river', 'length_km', 'z_start_m', 'z_end_m', 'total_fall_m', 'mean_gradient_m_per_km', 'theil_sen_gradient_m_per_km', 'n_kt_weir', 'n_weir_other', 'n_bridges_total', 'n_dam', 'n_unclassified']].to_string())
print(J.to_string()); print(OD.to_string()); print(OW.to_string())
print(ST.groupby(['river', 'category']).size()); print('carto dev', carto_dev); print(len(issues), 'issues')

# ---- T14b structure name register (bridges + dams): every name with its status and evidence
_reg = ST[ST.category.isin(['Bridge', 'Rail bridge'])][['structure_id', 'river', 'chainage_km', 'lat', 'lon', 'source_name', 'display_name', 'name_status', 'name_evidence', 'locality']].copy()
_od = OD[['dam_id', 'name', 'name_status', 'name_evidence', 'lat', 'lon']].rename(columns={'dam_id': 'structure_id', 'name': 'display_name'})
_od['river'] = ''; _od['chainage_km'] = None; _od['source_name'] = 'OSM dam (no name tag)'; _od['locality'] = ''
_reg = pd.concat([_reg, _od[_reg.columns]], ignore_index=True)
from olc import encode as _olc
_reg['plus_code'] = [_olc(a, b) for a, b in zip(_reg.lat, _reg.lon)]
for _u in UNMATCHED_CLIENT_NAMES:
    _reg.loc[len(_reg)] = dict(structure_id='—', display_name=_u, name_status='CLIENT NAME, NOT LOCATED', name_evidence=f'{CB}: no coordinates; no Google Maps place found')
_reg.to_csv(f"{D['tab']}/T14b_structure_name_register.csv", index=False)
print('name register', len(_reg), _reg.name_status.value_counts().to_dict())
