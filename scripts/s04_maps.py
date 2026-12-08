"""s04_maps.py - Phases 5-6: river-wise structure maps (Map 5.n), basin river index map (Figure 1) and atlas Maps 1-4."""
import os, sys, pickle, shutil, textwrap
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from style import *

S = pickle.load(open(SCRATCH + '/state.pkl', 'rb'))
R, SUM, ST, PB, OD, OW, J, JUNC = S['R'], S['SUM'], S['ST'], S['PB'], S['OD'], S['OW'], S['J'], S['JUNC']
CARTO = {r['name']: chaikin(douglas_peucker(R[r['name']]['xy'], 2.0), 2) for r in RIVERS}
RING = basin_ring()
MAP_FOOT = (f"{CRS_TEXT}. Graticule: WGS 84 geographic. Basemap: hillshade and muted elevation tint from {DEM_CREDIT}. "
            f"River centrelines: project KML (cartographic smoothing for display only; chainage from engineering geometry). KT weirs: project KML. "
            f"Bridges, dams, generic weirs and background waterways: {OSM_CREDIT} (retrieved 2026-10-01).")
BASIN_EXT = (358000, 469000, 1799000, 1878000)


def nice_len(span_m):
    for v in (1, 2, 5, 10, 20, 25, 50):
        if v * 1000 >= span_m / 7: return v
    return 50


def fit_extent(xmin, xmax, ymin, ymax, aspect, pad=0.07):
    w, h = xmax - xmin, ymax - ymin; cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    w *= 1 + 2 * pad; h *= 1 + 2 * pad
    if w / h > aspect: h = w / aspect
    else: w = h * aspect
    return cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2


def base_map(ax, ext, focus=None, rivers_lw=1.8, label_rivers=True, ww=True):
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.set_aspect('equal')
    draw_basemap(ax)
    ax.fill(RING[:, 0], RING[:, 1], fc='none', ec='#6d6b65', lw=1.0, ls=(0, (6, 2, 1, 2)), zorder=3)
    if ww:
        for nm, parts in osm_waterways():
            for p in parts: ax.plot(p[:, 0], p[:, 1], color='#a9c4dc', lw=0.6, zorder=4, solid_capstyle='round')
    for r in RIVERS:
        c = CARTO[r['name']]
        if focus and r['name'] != focus:
            ax.plot(c[:, 0], c[:, 1], color='#8fa9bf', lw=1.0, zorder=5)
        else:
            lw = rivers_lw * (1.35 if r['no'] == 1 else 1.0)
            ax.plot(c[:, 0], c[:, 1], color='white', lw=lw + 1.8, zorder=5, solid_capstyle='round')
            ax.plot(c[:, 0], c[:, 1], color=r['color'], lw=lw, zorder=6, solid_capstyle='round')
    graticule(ax, step=0.2 if (ext[1] - ext[0]) > 40000 else 0.1)


LBL = {1: (0.62, (0, 2600), 'center'), 2: (0.36, (0, 2400), 'center'), 3: (0.28, (1600, 0), 'left'), 4: (0.22, (1500, 0), 'left'),
       5: (0.32, (-1600, 0), 'right'), 6: (0.45, (-1500, 0), 'right'), 7: (0.45, (1300, 0), 'left')}


def river_label_fixed(ax, r, fs=10):
    f, off, ha = LBL[r['no']]
    d = R[r['name']]; p = interpolate(d['xy'], d['cl'], [d['L'] * f])[0]
    ax.text(p[0] + off[0], p[1] + off[1], f"{r['short']}", fontsize=fs, fontweight='bold', color=INK, ha=ha, va='center',
            path_effects=[pe.withStroke(linewidth=3, foreground='white')], zorder=25)


def river_label(ax, r, frac, offset=(0, 0), fs=10, rot=True):
    d = R[r['name']]; s = d['L'] * frac
    p = interpolate(d['xy'], d['cl'], [s - 600, s, s + 600])
    ang = np.degrees(np.arctan2(p[2, 1] - p[0, 1], p[2, 0] - p[0, 0]))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    ax.text(p[1, 0] + offset[0], p[1, 1] + offset[1], f"{r['name']}", fontsize=fs, fontweight='bold', color=INK, rotation=ang if rot else 0,
            rotation_mode='anchor', ha='center', va='center', path_effects=[pe.withStroke(linewidth=3, foreground='white')], zorder=25)


def inset(fig, rect, focus=None, box=None):
    a = fig.add_axes(rect); a.set_aspect('equal')
    a.fill(RING[:, 0], RING[:, 1], fc='#f3f1ea', ec='#6d6b65', lw=0.6)
    for r in RIVERS:
        c = CARTO[r['name']]
        a.plot(c[:, 0], c[:, 1], color=r['color'] if (focus is None or r['name'] == focus) else '#b9c6d2', lw=1.4 if r['name'] == focus else 0.7)
    if box is not None:
        a.add_patch(Rectangle((box[0], box[2]), box[1] - box[0], box[3] - box[2], fill=False, ec=INK, lw=0.9))
    a.set_xlim(BASIN_EXT[0], BASIN_EXT[1]); a.set_ylim(BASIN_EXT[2], BASIN_EXT[3])
    a.set_xticks([]); a.set_yticks([])
    for sp in a.spines.values(): sp.set_color(INK3); sp.set_linewidth(0.6)
    a.set_title('Location in Panchganga basin', fontsize=8.5, color=INK2, pad=3)
    return a


def chainage_ticks(ax, n, step_km, ext, label_every=None, avoid=None):
    d = R[n]; xy, cl = d['xy'], d['cl']
    span = ext[1] - ext[0]; tl = span * 0.006
    for k in np.arange(0, d['L'] / 1000 + 1e-6, step_km):
        p = interpolate(xy, cl, [max(k * 1000 - 50, 0), k * 1000, min(k * 1000 + 50, d['L'])])
        t = p[2] - p[0]; t = t / (np.hypot(*t) + 1e-9); nrm = np.array([-t[1], t[0]])
        a, b = p[1] - nrm * tl, p[1] + nrm * tl
        ax.plot([a[0], b[0]], [a[1], b[1]], color=INK, lw=0.9, zorder=8)
        if label_every and (round(k / step_km) % round(label_every / step_km)) != 0: continue
        q = p[1] - nrm * tl * 3.4
        if avoid is not None and len(avoid) and np.hypot(avoid[:, 0] - q[0], avoid[:, 1] - q[1]).min() < span * 0.03: continue
        ax.text(q[0], q[1], f"{k:g} km", fontsize=7, color=INK2, ha='center', va='center', path_effects=HALO, zorder=9, style='italic')


def group_labels(st, tol_m):
    """merge structures closer than tol_m (map distance) into one label group."""
    groups = []
    for _, row in st.sort_values('chainage_km').iterrows():
        if groups and np.hypot(row.easting - groups[-1]['x'][-1], row.northing - groups[-1]['y'][-1]) < tol_m:
            groups[-1]['nos'].append(row.map_no); groups[-1]['x'].append(row.easting); groups[-1]['y'].append(row.northing); groups[-1]['ch'].append(row.chainage_km * 1000)
        else:
            groups.append(dict(nos=[row.map_no], x=[row.easting], y=[row.northing], ch=[row.chainage_km * 1000]))
    return groups


def label_structures(ax, n, st, ext, side_seed=0, fs=7.5):
    span = ext[1] - ext[0]
    groups = group_labels(st, span * 0.012)
    d = R[n]
    for k, g in enumerate(groups):
        ch = np.mean(g['ch'])
        p = interpolate(d['xy'], d['cl'], [max(ch - 150, 0), min(ch + 150, d['L'])])
        t = p[1] - p[0]; t = t / (np.hypot(*t) + 1e-9); nrm = np.array([-t[1], t[0]])
        sgn = 1 if (k + side_seed) % 2 == 0 else -1
        cx, cy = np.mean(g['x']), np.mean(g['y'])
        off = span * 0.020
        tx, ty = cx + sgn * nrm[0] * off, cy + sgn * nrm[1] * off
        nos = g['nos']
        lab = str(nos[0]) if len(nos) == 1 else (f"{nos[0]}–{nos[-1]}" if nos == list(range(nos[0], nos[-1] + 1)) else ",".join(map(str, nos)))
        ax.plot([cx, tx - sgn * nrm[0] * off * 0.35], [cy, ty - sgn * nrm[1] * off * 0.35], color=INK2, lw=0.5, zorder=18)
        ax.text(tx, ty, lab, fontsize=fs, color=INK, ha='center', va='center', zorder=26,
                bbox=dict(boxstyle='round,pad=0.18', fc='white', ec=INK3, lw=0.4, alpha=0.92))


def draw_structs(ax, st, s_scale=1.0):
    for cat in ['Bridge', 'Rail bridge', 'Dam', 'Weir (other)', 'Unclassified', 'KT weir']:
        g = st[st.category == cat]
        if len(g):
            c = cat if cat != 'Unclassified' else 'Weir (other)'
            plot_struct(ax, g.easting, g.northing, c, zorder=20 if cat != 'KT weir' else 22, s=SYM[c]['size'] * s_scale)


def right_table(fig, st, x0, y, ymin=0.10, title='Structure identification (upstream → downstream)'):
    fig.text(x0, y, title, fontsize=11, fontweight='bold', color=INK, va='top'); y -= 0.022
    cols = [(x0, 'No.'), (x0 + 0.020, 'ID'), (x0 + 0.062, 'Name / identification'), (x0 + 0.180, 'Type'), (0.965, 'km')]
    for xx, h in cols: fig.text(xx, y, h, fontsize=7.8, fontweight='bold', color=INK, va='top', ha='right' if h == 'km' else 'left')
    y -= 0.016; fig.add_artist(Line2D([x0, 0.965], [y, y], transform=fig.transFigure, color=INK3, lw=0.5)); y -= 0.005
    rh = min(0.0145, (y - ymin) / max(len(st), 1)); fs = 7.3 if rh > 0.0125 else 6.5
    CAT = {'KT weir': 'KT weir', 'Weir (other)': 'Bandhara', 'Bridge': 'Bridge', 'Rail bridge': 'Rail br.', 'Dam': 'Dam', 'Unclassified': 'Unclass.'}
    for _, row in st.iterrows():
        nm = str(row.display_name); nm = nm if len(nm) <= 36 else nm[:35] + '…'
        for (xx, h), v in zip(cols, [str(row.map_no), row.structure_id, nm, CAT[row.category], f"{row.chainage_km:.2f}"]):
            fig.text(xx, y, v, fontsize=fs, color=INK, va='top', ha='right' if h == 'km' else 'left')
        y -= rh
    return y


# ======================================================================================= Map 5.n
def river_map(r):
    n = r['name']; d = R[n]; st = ST[ST.river == n].sort_values('chainage_km'); sm = SUM[SUM.river == n].iloc[0]
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, '', f"Hydraulic Structures along the {n}",
                "Verified KT weirs, bridges and dams assigned to the engineering centreline; numbers correspond to the longitudinal profile of the same river")
    rect = [0.035, 0.085, 0.655, 0.775]
    asp = (rect[2] * A3[0]) / (rect[3] * A3[1])
    xy = d['xy']; ext = fit_extent(xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max(), asp, pad=0.09)
    ax = fig.add_axes(rect)
    base_map(ax, ext, focus=n, rivers_lw=2.4)
    for rr in RIVERS:
        if rr['name'] != n:
            c = CARTO[rr['name']]; inside = (c[:, 0] > ext[0]) & (c[:, 0] < ext[1]) & (c[:, 1] > ext[2]) & (c[:, 1] < ext[3])
            if inside.sum() > 20:
                k = np.where(inside)[0][len(np.where(inside)[0]) // 2]
                ax.text(c[k, 0], c[k, 1], rr['name'], fontsize=8, color='#4f6b85', style='italic', ha='center', va='bottom', path_effects=HALO, zorder=24)
    step = 5 if d['L'] > 30000 else (2 if d['L'] > 12000 else 1)
    chainage_ticks(ax, n, step, ext, label_every=step * 2, avoid=st[['easting', 'northing']].values)
    draw_structs(ax, st)
    label_structures(ax, n, st, ext)
    # start / end / junctions
    ax.plot(*xy[0], marker='o', ms=8, mfc='#2f7d32', mec='white', mew=1.2, zorder=27)
    ax.plot(*xy[-1], marker='o', ms=8, mfc='#b5492f', mec='white', mew=1.2, zorder=27)
    for j in JUNC[n]:
        if j['ch_km'] > 0.05:
            p = interpolate(xy, d['cl'], [j['ch_km'] * 1000])[0]
            ax.plot(*p, marker='o', ms=6, mfc='white', mec=INK, mew=1.0, zorder=27)
    W, H = ext[1] - ext[0], ext[3] - ext[2]
    def occ(x0f):
        bx0 = ext[0] + x0f * W; m = (xy[:, 0] > bx0) & (xy[:, 0] < bx0 + 0.42 * W) & (xy[:, 1] < ext[2] + 0.16 * H)
        return m.sum() + 5 * len(st[(st.easting > bx0) & (st.easting < bx0 + 0.42 * W) & (st.northing < ext[2] + 0.16 * H)])
    sx = 0.035 if occ(0.02) <= occ(0.55) else 0.55
    avail_km = (0.93 - sx) * W / 1000 * 0.80
    bar_km = max(v for v in (0.5, 1, 2, 2.5, 4, 5, 10, 20, 25, 40, 50) if v <= min(avail_km, 0.32 * W / 1000))
    scale_bar(ax, bar_km, x0=sx, y0=0.04)
    north_arrow(ax)
    denom = map_scale_denominator(ax, fig)
    # right panel
    x0 = 0.715
    leg = [Line2D([], [], color=r['color'], lw=2.6, label=f"{n} (engineering chainage ticks, km)"),
           Line2D([], [], color='#8fa9bf', lw=1.0, label='Other study rivers'),
           Line2D([], [], color='#a9c4dc', lw=0.8, label='OSM waterways (context)'),
           Line2D([], [], color='#6d6b65', lw=1.0, ls=(0, (6, 2, 1, 2)), label='Panchganga basin boundary'),
           Line2D([], [], ls='none', marker='o', ms=7, mfc='#2f7d32', mec='white', label='Upstream limit of centreline (ch 0)'),
           Line2D([], [], ls='none', marker='o', ms=7, mfc='#b5492f', mec='white', label='Downstream end / junction'),
           Line2D([], [], ls='none', marker='o', ms=6, mfc='white', mec=INK, label='Tributary junction')]
    cats = [c for c in ['KT weir', 'Weir (other)', 'Bridge', 'Rail bridge', 'Dam'] if (st.category == c).any() or (c == 'Weir (other)' and (st.category == 'Unclassified').any())]
    lg = fig.legend(handles=leg + struct_handles(cats), loc='upper left', bbox_to_anchor=(x0 - 0.006, 0.865), fontsize=8.3, ncol=1, labelspacing=0.55, handlelength=2.2)
    fig.canvas.draw()
    y = lg.get_window_extent().transformed(fig.transFigure.inverted()).y0 - 0.012
    info = [f"Length {sm.length_km:.2f} km · fall {sm.total_fall_m:.1f} m · mean gradient {sm.mean_gradient_m_per_km:.3f} m/km",
            f"KT weirs {sm.n_kt_weir} · other weirs {sm.n_weir_other + sm.n_unclassified} · bridges {sm.n_bridges_total} ({sm.n_bridges_at_weirs_flagged} at weirs*) · dams {sm.n_dam}",
            f"Map scale ≈ 1:{round(denom, -3):,.0f} at A3"]
    for t in info:
        fig.text(x0, y, t, fontsize=8.2, color=INK2, va='top'); y -= 0.017
    ia = inset(fig, [0.80, 0.07, 0.165, 0.11], focus=n, box=ext)
    if len(st):
        yb = right_table(fig, st, x0, y - 0.012, ymin=0.225)
        fig.text(x0, yb - 0.006, "† road name carried by the bridge (OSM). Unnamed structures: name to be confirmed by manual review.", fontsize=7.2, color=INK2, va='top')
    else:
        fig.text(x0, y - 0.02, 'No structures assigned to this centreline in the supplied datasets.', fontsize=8.5, style='italic', color=INK2, va='top')
    footer(fig, MAP_FOOT + " Structure positions are mapped locations only; no hydraulic effect is implied.", width=200)
    out = f"{D['atlas']}/{r['stem']}_structure_map"
    save(fig, out)
    for ext_ in ('.pdf', '.png'):
        shutil.copy(out + ext_, f"{D['ind']}/{r['folder']}/{r['stem']}_structure_map{ext_}")


# ======================================================================================= Figure 1
def basin_index_map():
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, "", "Panchganga River Basin — Study Rivers and Profile Index",
                "Seven study rivers numbered as in all profiles, tables and maps; upstream limits, downstream junctions and the Krishna confluence")
    rect = [0.035, 0.085, 0.69, 0.775]; asp = (rect[2] * A3[0]) / (rect[3] * A3[1])
    ext = fit_extent(*BASIN_EXT, asp, pad=0.0)
    ax = fig.add_axes(rect); base_map(ax, ext, rivers_lw=2.2)
    for r in RIVERS:
        river_label_fixed(ax, r, fs=10.5)
        xy = R[r['name']]['xy']
        ax.plot(*xy[0], marker='o', ms=7.5, mfc='#2f7d32', mec='white', mew=1.1, zorder=27)
    for _, j in J.iterrows():
        x, y = ll_to_utm(j.lon, j.lat); ax.plot(x, y, marker='o', ms=6, mfc='white', mec=INK, mew=1.0, zorder=28)
    xy1 = R['Panchganga River']['xy']
    ax.annotate('Prayag Sangam\n(Kasari + Bhogavati → Panchganga)', xy=xy1[0], xytext=(xy1[0, 0] + 1500, xy1[0, 1] + 7500), fontsize=8.5, ha='center', color=INK,
                arrowprops=dict(arrowstyle='-', lw=0.6, color=INK2), path_effects=HALO, zorder=29)
    ax.annotate('Krishna River confluence\n(Kurundwad)', xy=xy1[-1], xytext=(xy1[-1, 0] - 3000, xy1[-1, 1] + 6500), fontsize=8.5, ha='center', color=INK,
                arrowprops=dict(arrowstyle='-', lw=0.6, color=INK2), path_effects=HALO, zorder=29)
    scale_bar(ax, 20, x0=0.035, y0=0.04); north_arrow(ax)
    denom = map_scale_denominator(ax, fig)
    x0 = 0.745
    fig.legend(handles=[Line2D([], [], color=r['color'], lw=2.6 if r['no'] > 1 else 3.2, label=f"{r['name']}") for r in RIVERS] +
               [Line2D([], [], color='#a9c4dc', lw=0.8, label='Other OSM waterways'), Line2D([], [], color='#6d6b65', lw=1.0, ls=(0, (6, 2, 1, 2)), label='Basin boundary (2 566 km²)'),
                Line2D([], [], ls='none', marker='o', ms=7, mfc='#2f7d32', mec='white', label='Upstream limit of supplied centreline'),
                Line2D([], [], ls='none', marker='o', ms=6, mfc='white', mec=INK, label='Junction / downstream end')],
               loc='upper left', bbox_to_anchor=(x0 - 0.006, 0.865), fontsize=9, labelspacing=0.6, handlelength=2.4, title='Study rivers', title_fontsize=10, alignment='left')
    y = 0.47
    fig.text(x0, y, 'Profile index', fontsize=11, fontweight='bold', color=INK, va='top'); y -= 0.024
    hdr = [(x0, ''), (x0 + 0.025, 'River'), (x0 + 0.105, 'km'), (x0 + 0.145, 'Fall m'), (x0 + 0.195, 'Elev. m')]
    for xx, h in hdr: fig.text(xx, y, h, fontsize=8, fontweight='bold', va='top', color=INK)
    y -= 0.016; fig.add_artist(Line2D([x0, 0.965], [y, y], transform=fig.transFigure, color=INK3, lw=0.5)); y -= 0.006
    for r in RIVERS:
        sm = SUM[SUM.river == r['name']].iloc[0]
        for (xx, h), v in zip(hdr, ['', r['name'], f"{sm.length_km:.2f}", f"{sm.total_fall_m:.1f}", f"{sm.z_start_m:.1f} → {sm.z_end_m:.1f}"]):
            fig.text(xx, y, v, fontsize=8.5, va='top', color=INK)
        y -= 0.018
    y -= 0.01
    note = ("Upstream limits are those of the supplied centrelines (at or near dams/reservoirs), not the Western Ghats sources. "
            "Below the Kumbhi junction, the lower 'Dhamani' reach (16.05 km) is named Kumbhi in the Kolhapur Gazetteer and OSM; "
            "KML naming retained pending client decision. A geographic river map is not a hydraulic cross-section.")
    fig.text(x0, y, "\n".join(textwrap.wrap(note, 62)), fontsize=8, color=INK2, va='top', style='italic', linespacing=1.35)
    fig.text(x0, 0.10, f"Map scale ≈ 1:{round(denom, -3):,.0f} at A3", fontsize=8.2, color=INK2)
    footer(fig, MAP_FOOT, width=200)
    save(fig, f"{D['cons']}/Basin_river_index_map")


# ======================================================================================= Atlas Maps 1-4
def atlas_frame(fig_no, title, subtitle):
    fig = plt.figure(figsize=A3); neatline(fig); title_block(fig, fig_no, title, subtitle)
    rect = [0.035, 0.085, 0.69, 0.775]; asp = (rect[2] * A3[0]) / (rect[3] * A3[1])
    ext = fit_extent(*BASIN_EXT, asp, pad=0.0)
    ax = fig.add_axes(rect); return fig, ax, ext


def map1_kt():
    fig, ax, ext = atlas_frame("", "Distribution of KT Weirs — Panchganga River Basin",
                               "51 Kolhapur-type (KT) weirs from the project KML, each verified by geometric crossing of its river centreline; colour = river")
    base_map(ax, ext, rivers_lw=1.6)
    kt = ST[ST.category == 'KT weir']
    for r in RIVERS:
        g = kt[kt.river == r['name']]
        if len(g):
            ax.scatter(g.easting, g.northing, marker='^', s=62, c=r['color'], edgecolors=INK, linewidths=0.8, zorder=22)
            for _, row in g.iterrows():
                ax.text(row.easting + 700, row.northing + 450, row.structure_id.split('-')[-1].lstrip('0'), fontsize=6.6, color=INK, path_effects=HALO, zorder=23)
    oth = ST[ST.category.isin(['Weir (other)', 'Unclassified'])]
    plot_struct(ax, oth.easting, oth.northing, 'Weir (other)', zorder=22, s=50)
    scale_bar(ax, 20, x0=0.035, y0=0.04); north_arrow(ax)
    x0 = 0.745
    hs = [Line2D([], [], ls='none', marker='^', ms=8.5, mfc=r['color'], mec=INK, mew=0.8, label=f"{r['name']} — {int((kt.river == r['name']).sum())} KT weirs") for r in RIVERS if (kt.river == r['name']).any()]
    hs += struct_handles(['Weir (other)'])
    hs[-1].set_label('Bandhara / unclassified crossing (Panchganga) — 2')
    hs += [Line2D([], [], color='#6d6b65', lw=1.0, ls=(0, (6, 2, 1, 2)), label='Basin boundary')]
    fig.legend(handles=hs, loc='upper left', bbox_to_anchor=(x0 - 0.006, 0.865), fontsize=8.8, labelspacing=0.7, title='KT weirs by river (label = sequence no.)', title_fontsize=9.5, alignment='left')
    y = 0.56
    fig.text(x0, y, 'KT weir summary', fontsize=11, fontweight='bold', va='top'); y -= 0.024
    hdr = [(x0, 'River'), (x0 + 0.080, 'n'), (x0 + 0.105, 'First–last km'), (x0 + 0.180, 'Median spacing km')]
    for xx, h in hdr: fig.text(xx, y, h, fontsize=8, fontweight='bold', va='top')
    y -= 0.016; fig.add_artist(Line2D([x0, 0.965], [y, y], transform=fig.transFigure, color=INK3, lw=0.5)); y -= 0.006
    for r in RIVERS:
        g = kt[kt.river == r['name']].sort_values('chainage_km')
        if not len(g): continue
        sp = np.diff(g.chainage_km.values)
        for (xx, h), v in zip(hdr, [r['name'], str(len(g)), f"{g.chainage_km.min():.1f}–{g.chainage_km.max():.1f}", f"{np.median(sp):.2f}" if len(sp) else '–']):
            fig.text(xx, y, v, fontsize=8.5, va='top')
        y -= 0.018
    fig.text(x0, y - 0.004, f"Total {len(kt)} KT weirs; 0 assignment conflicts; all snap distances 0 m (line crossing).", fontsize=8.3, va='top', color=INK2)
    note = ("The 5 generic OSM weirs in the basin lie 1.3–13.4 km from the study centrelines and are not KT weirs (see the dams map). "
            "No crest levels, gate details or dimensions are available in the supplied data.")
    fig.text(x0, y - 0.03, "\n".join(textwrap.wrap(note, 62)), fontsize=8, va='top', color=INK2, style='italic', linespacing=1.35)
    footer(fig, MAP_FOOT, width=200)
    save(fig, f"{D['atlas']}/KT_weir_distribution_map")


BCLS = {'National Highway': 'NH / SH', 'State Highway': 'NH / SH', 'Trunk road': 'Major road', 'Primary road': 'Major road', 'Secondary road': 'Major road',
        'Tertiary road': 'Minor road', 'Local road': 'Minor road', 'Road (under construction)': 'Minor road', 'Track': 'Track / footway', 'Footway': 'Track / footway', 'Railway': 'Railway'}
BSTY = {'NH / SH': dict(marker='s', s=70, fc=INK, ec='white'), 'Major road': dict(marker='s', s=48, fc='#6d6b65', ec='white'),
        'Minor road': dict(marker='s', s=36, fc='white', ec=INK), 'Track / footway': dict(marker='s', s=20, fc='white', ec=INK2), 'Railway': dict(marker='P', s=80, fc=INK, ec='white')}


def map2_bridges():
    fig, ax, ext = atlas_frame("", "Distribution of Bridges by River and Road/Rail Class",
                               "Physical bridges (OSM clusters, merged with named project-KML bridges) crossing the seven study centrelines")
    base_map(ax, ext, rivers_lw=1.6)
    allb = read_gpkg(F_GPKG, 'bridges_points')
    on = set(PB.osm_ids.str.split(';').explode().astype(int))
    xs = [b['geometry'][1] for b in allb if int(b['osm_id']) not in on]
    xs = np.array(xs); ax.scatter(xs[:, 0], xs[:, 1], s=4, c='#9b9993', lw=0, zorder=15)
    br = ST[ST.category.isin(['Bridge', 'Rail bridge'])].copy()
    br['cls'] = br.road_rail.map(BCLS).fillna('Minor road')
    br.loc[br.category == 'Rail bridge', 'cls'] = 'Railway'
    for cls, sty in BSTY.items():
        g = br[br.cls == cls]
        if len(g): ax.scatter(g.easting, g.northing, marker=sty['marker'], s=sty['s'], c=sty['fc'], edgecolors=sty['ec'], linewidths=0.9, zorder=22)
    fl = br[br.colocation_flag.fillna('').str.contains('weir deck')]
    ax.scatter(fl.easting, fl.northing, marker='o', s=150, facecolors='none', edgecolors='#b5492f', linewidths=0.9, zorder=21)
    scale_bar(ax, 20, x0=0.035, y0=0.04); north_arrow(ax)
    x0 = 0.745
    hs = [Line2D([], [], ls='none', marker=v['marker'], ms=np.sqrt(v['s']) * 0.95, mfc=v['fc'], mec=v['ec'] if v['ec'] != 'white' else INK, mew=0.6, label=f"{k} ({int((br.cls == k).sum())})") for k, v in BSTY.items()]
    hs += [Line2D([], [], ls='none', marker='o', ms=11, mfc='none', mec='#b5492f', label=f"At a KT weir/bandhara — probable weir deck ({len(fl)})"),
           Line2D([], [], ls='none', marker='o', ms=3, mfc='#9b9993', mec='none', label=f"OSM bridges not on study centrelines ({len(xs)})")]
    fig.legend(handles=hs, loc='upper left', bbox_to_anchor=(x0 - 0.006, 0.865), fontsize=8.8, labelspacing=0.75, title='Bridge class (count on study rivers)', title_fontsize=9.5, alignment='left')
    y = 0.58
    fig.text(x0, y, 'Bridges by river', fontsize=11, fontweight='bold', va='top'); y -= 0.024
    hdr = [(x0, 'River'), (x0 + 0.085, 'Total'), (x0 + 0.120, 'At weirs*'), (x0 + 0.165, 'NH/SH'), (x0 + 0.198, 'Named')]
    for xx, h in hdr: fig.text(xx, y, h, fontsize=8, fontweight='bold', va='top')
    y -= 0.016; fig.add_artist(Line2D([x0, 0.965], [y, y], transform=fig.transFigure, color=INK3, lw=0.5)); y -= 0.006
    for r in RIVERS:
        g = br[br.river == r['name']]
        vals = [r['name'], str(len(g)), str(int(g.colocation_flag.fillna('').str.contains('weir deck').sum())), str(int((g.cls == 'NH / SH').sum())), str(int((~g.name_status.fillna('').str.contains('LOCALITY')).sum()))]
        for (xx, h), v in zip(hdr, vals): fig.text(xx, y, v, fontsize=8.5, va='top')
        y -= 0.018
    fig.text(x0, y, f"Total {len(br)} (incl. {len(fl)} probable weir decks)", fontsize=8.5, va='top', fontweight='bold'); y -= 0.03
    note = (f"{len(S['OB'])} OSM bridge features touch a study centreline; collapsed by cluster_id to {len(PB)} physical bridges. Named KML bridges matched to OSM within 150 m. "
            "Three OSM clusters are each matched by two named KML bridges (Shivaji Maharaj/NH166, NH4 1/2, Ichalkaranji Old/New): twin spans or duplicate naming — verify. "
            "Class from OSM highway/railway/ref tags; structural type tags are largely absent.")
    fig.text(x0, y, "\n".join(textwrap.wrap(note, 62)), fontsize=8, va='top', color=INK2, style='italic', linespacing=1.35)
    footer(fig, MAP_FOOT, width=200)
    save(fig, f"{D['atlas']}/Bridge_distribution_map")


def map3_dams():
    fig, ax, ext = atlas_frame("", "Dams and Other Hydraulic Structures",
                               "Dams, generic weirs, the Panchganga bandhara and unclassified crossing, relative to the study centrelines")
    base_map(ax, ext, rivers_lw=1.6)
    for _, dm in OD.iterrows():
        x, y = ll_to_utm(dm.lon, dm.lat)
        on = dm.chainage_km == dm.chainage_km
        ax.scatter([x], [y], marker='D', s=80 if on else 60, c=SYM['Dam']['face'] if on else 'white', edgecolors=SYM['Dam']['face'], linewidths=1.3, zorder=22)
    for k, (_, w) in enumerate(OW.iterrows(), 1):
        x, y = ll_to_utm(w.lon, w.lat)
        ax.scatter([x], [y], marker='v', s=55, c='white', edgecolors=INK, linewidths=1.0, zorder=22)
    oth = ST[ST.category.isin(['Weir (other)', 'Unclassified'])]
    plot_struct(ax, oth.easting, oth.northing, 'Weir (other)', zorder=22, s=60)
    lx, ly, lt = [], [], []
    for _, dm in OD.iterrows():
        x, y = ll_to_utm(dm.lon, dm.lat); lx.append(float(x)); ly.append(float(y)); lt.append(dm.dam_id)
    for k, (_, w) in enumerate(OW.iterrows(), 1):
        x, y = ll_to_utm(w.lon, w.lat); lx.append(float(x)); ly.append(float(y)); lt.append(f"OW-{k}")
    for _, o in oth.iterrows():
        lx.append(o.easting); ly.append(o.northing); lt.append(o.structure_id)
    place_labels(ax, lx, ly, lt, fs=7.5, color=INK, path_effects=HALO, zorder=23)
    scale_bar(ax, 20, x0=0.035, y0=0.04); north_arrow(ax)
    x0 = 0.745
    hs = [Line2D([], [], ls='none', marker='D', ms=8, mfc=SYM['Dam']['face'], mec=SYM['Dam']['face'], label='Dam at a centreline upstream limit (≤ 500 m)'),
          Line2D([], [], ls='none', marker='D', ms=7, mfc='white', mec=SYM['Dam']['face'], mew=1.3, label='Dam off the study centrelines'),
          Line2D([], [], ls='none', marker='v', ms=7.5, mfc='white', mec=INK, label='Generic OSM weir (not a confirmed KT weir)'),
          Line2D([], [], ls='none', marker='v', ms=7.5, mfc=SYM['Weir (other)']['face'], mec='white', label='Bandhara / unclassified crossing (project KML)')]
    fig.legend(handles=hs, loc='upper left', bbox_to_anchor=(x0 - 0.006, 0.865), fontsize=8.8, labelspacing=0.8, alignment='left')
    y = 0.73
    fig.text(x0, y, 'Dam inventory', fontsize=11, fontweight='bold', va='top'); y -= 0.024
    hdr = [(x0, 'ID'), (x0 + 0.042, 'Name'), (x0 + 0.160, 'River'), (x0 + 0.207, 'Dist. m')]
    for xx, h in hdr: fig.text(xx, y, h, fontsize=8, fontweight='bold', va='top')
    y -= 0.016; fig.add_artist(Line2D([x0, 0.965], [y, y], transform=fig.transFigure, color=INK3, lw=0.5)); y -= 0.006
    for _, dm in OD.iterrows():
        for (xx, h), v in zip(hdr, [dm.dam_id, (dm['name'] if len(dm['name']) <= 28 else dm['name'][:27] + '…'), dm.nearest_river.replace(' River', '').replace(' Nala', ' N.'), f"{dm.dist_to_centreline_m:,.0f}"]):
            fig.text(xx, y, v, fontsize=8.3, va='top')
        y -= 0.0175
    y -= 0.012
    fig.text(x0, y, 'Generic OSM weirs', fontsize=11, fontweight='bold', va='top'); y -= 0.024
    for k, (_, w) in enumerate(OW.iterrows(), 1):
        fig.text(x0, y, f"OW-{k}  osm {w.osm_id} — {w.dist_to_centreline_m/1000:.1f} km from {w.nearest_river}", fontsize=8.3, va='top'); y -= 0.0175
    y -= 0.012
    note = ("Names from published coordinates, the Panchganga basin concept note and Google Maps (evidence in the name register). "
            "Tulshi, Dhamani and Kumbhi dams are point locations (not in OSM). Unnamed dams: name to be confirmed by manual review.")
    fig.text(x0, y, "\n".join(textwrap.wrap(note, 62)), fontsize=8, va='top', color=INK2, style='italic', linespacing=1.35)
    footer(fig, MAP_FOOT, width=200)
    save(fig, f"{D['atlas']}/Dams_and_other_structures_map")


def map4_integrated():
    fig, ax, ext = atlas_frame("", "Integrated Hydraulic Structure Map",
                               "Study rivers with all assigned KT weirs, bridges and dams; river network as the primary geographic reference")
    base_map(ax, ext, rivers_lw=2.0)
    for r in RIVERS:
        river_label_fixed(ax, r, fs=9.5)
    draw_structs(ax, ST, s_scale=0.75)
    for _, dm in OD[OD.chainage_km.isna()].iterrows():
        x, y = ll_to_utm(dm.lon, dm.lat); ax.scatter([x], [y], marker='D', s=40, c='white', edgecolors=SYM['Dam']['face'], linewidths=1.1, zorder=19)
    scale_bar(ax, 20, x0=0.035, y0=0.04); north_arrow(ax)
    x0 = 0.745
    hs = struct_handles(['KT weir', 'Weir (other)', 'Bridge', 'Rail bridge', 'Dam'])
    hs.append(Line2D([], [], ls='none', marker='D', ms=6, mfc='white', mec=SYM['Dam']['face'], mew=1.1, label='Dam off study centrelines'))
    hs += [Line2D([], [], color=r['color'], lw=2.4, label=f"{r['name']}") for r in RIVERS]
    fig.legend(handles=hs, loc='upper left', bbox_to_anchor=(x0 - 0.006, 0.865), fontsize=8.8, labelspacing=0.65, alignment='left')
    y = 0.47
    fig.text(x0, y, 'Structures assigned to study rivers', fontsize=11, fontweight='bold', va='top'); y -= 0.024
    hdr = [(x0, 'River'), (x0 + 0.085, 'KT'), (x0 + 0.110, 'Other wr.'), (x0 + 0.150, 'Bridges'), (x0 + 0.190, 'Dams')]
    for xx, h in hdr: fig.text(xx, y, h, fontsize=8, fontweight='bold', va='top')
    y -= 0.016; fig.add_artist(Line2D([x0, 0.965], [y, y], transform=fig.transFigure, color=INK3, lw=0.5)); y -= 0.006
    tot = np.zeros(4, int)
    for r in RIVERS:
        sm = SUM[SUM.river == r['name']].iloc[0]
        v = [sm.n_kt_weir, sm.n_weir_other + sm.n_unclassified, sm.n_bridges_total, sm.n_dam]; tot += np.array(v)
        for (xx, h), t in zip(hdr, [r['name']] + [str(x) for x in v]): fig.text(xx, y, t, fontsize=8.5, va='top')
        y -= 0.018
    for (xx, h), t in zip(hdr, ['Total'] + [str(x) for x in tot]): fig.text(xx, y, t, fontsize=8.5, va='top', fontweight='bold')
    y -= 0.03
    note = ("Bridge totals include crossings flagged as probable KT-weir decks (see the bridge map). Mapped structure locations only — potential backwater, "
            "ponding or contraction effects require crest/deck levels, channel geometry and hydraulic modelling (e.g. HEC-RAS).")
    fig.text(x0, y, "\n".join(textwrap.wrap(note, 62)), fontsize=8, va='top', color=INK2, style='italic', linespacing=1.35)
    footer(fig, MAP_FOOT, width=200)
    save(fig, f"{D['atlas']}/Integrated_hydraulic_structures_map")


if __name__ == '__main__':
    which = sys.argv[1:] or ['rivers', 'index', 'm1', 'm2', 'm3', 'm4']
    if 'rivers' in which or any(w.startswith('r') and w[1:].isdigit() for w in which):
        sel = [int(w[1:]) for w in which if w.startswith('r') and w[1:].isdigit()] or [r['no'] for r in RIVERS]
        for r in RIVERS:
            if r['no'] in sel: river_map(r); print('map', r['name'])
    if 'index' in which: basin_index_map(); print('index')
    if 'm1' in which: map1_kt(); print('m1')
    if 'm2' in which: map2_bridges(); print('m2')
    if 'm3' in which: map3_dams(); print('m3')
    if 'm4' in which: map4_integrated(); print('m4')
