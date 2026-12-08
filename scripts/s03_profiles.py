"""s03_profiles.py - Phase 4: individual engineering longitudinal profiles (Figure 6.n) and statistical figures (Figure 7.n)."""
import os, sys, pickle
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from style import *

S = pickle.load(open(SCRATCH + '/state.pkl', 'rb'))
R, SUM, ST, REACH, SS, JUNC = S['R'], S['SUM'], S['ST'], S['REACH'], S['SS'], S['JUNC']
RIVER_COLOR = ['#2a78d6']
LANES = [('Weirs', ['KT weir', 'Weir (other)', 'Unclassified']), ('Bridges', ['Bridge', 'Rail bridge']), ('Dams', ['Dam'])]
CATLBL = {'KT weir': 'KT weir', 'Weir (other)': 'Bandhara', 'Bridge': 'Bridge', 'Rail bridge': 'Rail br.', 'Dam': 'Dam', 'Unclassified': 'Unclass.'}


def nice_step(L):
    for st in (1, 2, 5, 10):
        if L / st <= 18: return st
    return 10


def stagger(xs, min_gap):
    """assign label levels 0/1/2 so labels closer than min_gap alternate."""
    lv = []; last = {0: -1e9, 1: -1e9, 2: -1e9}
    for x in xs:
        for k in (0, 1, 2):
            if x - last[k] >= min_gap:
                lv.append(k); last[k] = x; break
        else:
            k = int(np.argmin([last[0], last[1], last[2]])); lv.append(k); last[k] = x
    return lv


def dam_inset(fig, ax, d, sm):
    """Head-reach detail at full vertical scale: dam embankment samples vs channel profile (not discarded)."""
    s = d['s'] / 1000; m = s <= max(1.0, s[d['dam']][-1] * 4)
    bb = ax.get_position()
    ia = fig.add_axes([bb.x0 + bb.width * 0.62, bb.y0 + bb.height * 0.50, bb.width * 0.34, bb.height * 0.40])
    ia.plot(s[m], d['z_cl'][m], color='#8a8985', lw=0.8, label='Centreline DEM')
    ia.scatter(s[m & d['dam']], d['z'][m & d['dam']], s=10, c='#7a3b12', zorder=4, label='Embankment samples')
    ia.plot(s[m & ~d['dam']], d['zm'][m & ~d['dam']], color=RIVER_COLOR[0], lw=1.8, zorder=5, label='Channel profile')
    toe = s[~d['dam']][0]
    ia.axvline(toe, color=INK2, lw=0.6, ls=(0, (3, 2)))
    ia.text(toe, ia.get_ylim()[1], f' toe {toe:.2f} km', fontsize=7, va='top', color=INK2)
    ia.set_title(f"Head reach, full scale: dam embankment (max {np.nanmax(d['z_cl'][d['dam']]):.1f} m)", fontsize=8.2, loc='left')
    ia.tick_params(labelsize=7); ia.set_xlabel('km', fontsize=7.5, labelpad=1); ia.set_ylabel('m', fontsize=7.5, labelpad=1)
    ia.legend(fontsize=6.8, loc='upper right', frameon=True, framealpha=0.9)
    ia.grid(True, color=GRID, lw=0.4)
    return ia


def profile_figure(r):
    n = r['name']; d = R[n]; sm = SUM[SUM.river == n].iloc[0]
    s = d['s'] / 1000; z = d['z']; zm = d['zm']; L = d['L'] / 1000
    RIVER_COLOR[0] = r['color']
    st = ST[ST.river == n].sort_values('chainage_km')
    fig = plt.figure(figsize=A3)
    neatline(fig)
    outlet = sm.downstream_endpoint if 'Krishna' not in str(sm.downstream_endpoint) else 'Krishna River (Kurundwad)'
    title_block(fig, '', f"Longitudinal Profile — {n}",
                f"River-bed longitudinal profile from the upstream limit of the study reach to the confluence with the {outlet}")
    ax = fig.add_axes([0.065, 0.372, 0.635, 0.488])
    axb = fig.add_axes([0.065, 0.255, 0.635, 0.095], sharex=ax)
    axt = fig.add_axes([0.065, 0.165, 0.635, 0.075], sharex=ax)

    dm_ = d['dam']; ok_ = ~dm_ & ~d['spike']
    # channel-terrain samples (corridor minimum, accepted) as faint dots; centreline raw samples are retained in the CSV, not plotted
    zline = np.where(dm_, np.nan, zm)
    ax.plot(s, zline, color='white', lw=3.6, zorder=3)
    ax.plot(s, zline, color=r['color'], lw=2.1, zorder=4)
    lo = np.nanmin(zline); hi = max(np.nanmax(zline), np.nanmax(st.z_profile_m) if len(st) else -1e9)
    pad = max(1.0, 0.06 * (hi - lo))
    ax.set_ylim(np.floor(lo - pad), np.ceil(hi + pad * 2.6))
    ax.set_xlim(-0.01 * L, L * 1.01)
    ax.set_ylabel('Elevation (m above EGM2008 geoid)')
    ax.grid(axis='y', color=GRID, lw=0.5); ax.set_axisbelow(True)
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
    plt.setp(ax.get_xticklabels(), visible=False)
    for cat in ['KT weir', 'Weir (other)', 'Unclassified', 'Bridge', 'Rail bridge', 'Dam']:
        g = st[st.category == cat]
        if len(g):
            c_ = cat if cat != 'Unclassified' else 'Weir (other)'
            plot_struct(ax, g.chainage_km, g.z_profile_m, c_, zorder=6, s=SYM[c_]['size'] * 0.8)
    for j in JUNC[n]:
        zj = float(np.interp(j['ch_km'] * 1000, d['s'], zm))
        ax.scatter([j['ch_km']], [zj], marker='o', s=42, c='white', edgecolors=INK, linewidths=1.0, zorder=7)
    i0 = int(np.argmax(~dm_)) if dm_.any() else 0
    ax.scatter([s[i0], L], [zm[i0], zm[-1]], marker='o', s=34, c=['#2f7d32', '#b5492f'], edgecolors='white', linewidths=1.0, zorder=8)
    yl = ax.get_ylim(); dy = yl[1] - yl[0]
    ax.annotate('Upstream limit' + (' (dam toe)' if i0 else ''), xy=(s[i0], zm[i0]), xytext=(8, 10), textcoords='offset points',
                fontsize=8.5, color=INK, path_effects=HALO, zorder=9)
    ax.annotate('Confluence' if 'Krishna' not in str(sm.downstream_endpoint) else 'Krishna confluence', xy=(L, zm[-1]), xytext=(-6, 10), textcoords='offset points', ha='right', fontsize=8.5, color=INK, path_effects=HALO, zorder=9)
    cats_present = [c for c in ['KT weir', 'Weir (other)', 'Bridge', 'Rail bridge', 'Dam'] if (st.category == c).any() or (c == 'Weir (other)' and (st.category == 'Unclassified').any())]
    nrej = int((d['spike'] & ~dm_).sum())
    hand = [Line2D([], [], color=r['color'], lw=2.1, label='Longitudinal profile (river bed, DEM-derived)'),
            Line2D([], [], ls='none', marker='o', ms=6, mfc='white', mec=INK, label='Tributary junction'),
            Line2D([], [], ls='none', marker='o', ms=6, mfc='#2f7d32', mec='white', label='Upstream limit / channel start'),
            Line2D([], [], ls='none', marker='o', ms=6, mfc='#b5492f', mec='white', label='Downstream end')]
    fig.legend(handles=hand + struct_handles(cats_present), loc='upper left', ncol=5, fontsize=8.3, bbox_to_anchor=(0.06, 0.128), handlelength=2.0, columnspacing=1.3)

    # structure & junction strip
    axb.set_ylim(-0.75, 3.6); axb.set_yticks([3, 2, 1, 0]); axb.set_yticklabels(['Weirs', 'Bridges', 'Dams', 'Junctions'], fontsize=8.5)
    for sp in ('top', 'right'): axb.spines[sp].set_visible(False)
    for yy in (0, 1, 2, 3): axb.axhline(yy, color=GRID, lw=0.6, zorder=0)
    plt.setp(axb.get_xticklabels(), visible=False); axb.tick_params(axis='y', length=0)
    for lane_y, (lane, cats) in zip((3, 2, 1), LANES):
        g = st[st.category.isin(cats)].sort_values('chainage_km')
        if not len(g): continue
        lv = stagger(g.chainage_km.values, 0.022 * L)
        for (_, row), k in zip(g.iterrows(), lv):
            c = row.category if row.category != 'Unclassified' else 'Weir (other)'
            plot_struct(axb, [row.chainage_km], [lane_y], c, zorder=5, s=SYM[c]['size'] * 0.7)
            if lane_y == 2:   # bridge numbers below the lane, weir/dam numbers above: no collisions between lanes
                axb.text(row.chainage_km, lane_y - 0.22 - 0.26 * k, str(row.map_no), ha='center', va='top', fontsize=6.6, color=INK, zorder=6)
            else:
                axb.text(row.chainage_km, lane_y + 0.2 + 0.26 * k, str(row.map_no), ha='center', va='bottom', fontsize=6.6, color=INK, zorder=6)
    jl = stagger([j['ch_km'] for j in JUNC[n]], 0.16 * L)
    for j, k in zip(JUNC[n], jl):
        axb.scatter([j['ch_km']], [0], marker='o', s=34, c='white', edgecolors=INK, linewidths=1.0, zorder=5)
        nm = j['name'].replace(' River', ' R.').replace(' Nala', ' N.')
        axb.text(j['ch_km'] + 0.008 * L, 0.12 if k == 0 else -0.55, (nm if j['ch_km'] > 0.05 else nm.split(' (')[0]) + f" ({j['ch_km']:.2f} km)",
                 fontsize=7.2, color=INK2, va='bottom', ha='left', zorder=6)

    # L-section data band
    step = nice_step(L)
    stations = np.arange(0, L + 1e-6, step)
    axt.set_ylim(0, 2); axt.set_yticks([1.45, 0.45]); axt.set_yticklabels(['Chainage (km)', 'Elevation (m)'], fontsize=8.5)
    axt.tick_params(axis='y', length=0, pad=14)
    for sp in ('top', 'right', 'left'): axt.spines[sp].set_visible(False)
    axt.axhline(0.95, color=INK3, lw=0.5); axt.axhline(1.95, color=INK3, lw=0.5)
    for x in stations:
        axt.axvline(x, ymin=0, ymax=0.975, color=GRID, lw=0.5)
        axt.text(x, 1.45, f"{x:g}", ha='center', va='center', fontsize=8, color=INK)
        zx = np.interp(x * 1000, d['s'], zm) if not (dm_.any() and x * 1000 < s[i0] * 1000) else zm[i0]
        axt.text(x, 0.45, f"{zx:.1f}", ha='center', va='center', fontsize=7.5, color=INK, rotation=90 if len(stations) > 14 else 0)
    axt.set_xticks(stations); axt.tick_params(axis='x', labelsize=0, length=3)
    plt.setp(axt.get_xticklabels(), visible=False)
    axt.set_xlabel('Chainage from upstream limit of centreline (km), increasing downstream', fontsize=10, labelpad=4)

    # vertical exaggeration
    fig.canvas.draw()
    bb = ax.get_window_extent().transformed(fig.dpi_scale_trans.inverted())
    hx = (ax.get_xlim()[1] - ax.get_xlim()[0]) * 1000 / (bb.width * 0.0254)       # horizontal scale denominator
    vy = (ax.get_ylim()[1] - ax.get_ylim()[0]) / (bb.height * 0.0254)            # vertical scale denominator
    ve = hx / vy

    # right panel: key parameters
    X0 = 0.725
    fig.text(X0, 0.86, 'Key parameters', fontsize=11.5, fontweight='bold', color=INK, va='top')
    kp = [('River length (engineering centreline)', f"{sm.length_km:.2f} km"),
          ('Elevation at upstream limit', f"{sm.z_start_m:.1f} m"),
          ('Elevation at confluence', f"{sm.z_end_m:.1f} m"),
          ('Total elevation fall', f"{sm.total_fall_m:.1f} m"),
          ('Mean gradient (end points)', f"{sm.mean_gradient_m_per_km:.3f} m/km  (1 in {sm.mean_gradient_1_in:,})"),
          ('KT weirs / other weirs', f"{sm.n_kt_weir} / {sm.n_weir_other + sm.n_unclassified}"),
          ('Bridges (of which decks on weirs)', f"{sm.n_bridges_total} ({sm.n_bridges_at_weirs_flagged})"),
          ('Dams on centreline', f"{sm.n_dam}"),
          ('Horizontal scale (A3)', f"1:{hx:,.0f}"),
          ('Vertical scale (A3)', f"1:{vy:,.0f}")]
    y = 0.835
    for k, v in kp:
        fig.text(X0, y, k, fontsize=8.3, color=INK2, va='top'); fig.text(0.965, y, v, fontsize=8.3, color=INK, va='top', ha='right'); y -= 0.0175
    if False:
        import textwrap
        nl = textwrap.wrap("Note: " + str(sm.note), 78)
        fig.text(X0, y - 0.002, "\n".join(nl), fontsize=7.6, color=INK2, va='top', style='italic', linespacing=1.3)
        y -= 0.006 + 0.0135 * len(nl)
    # structure table
    y -= 0.012
    fig.text(X0, y, 'Structure identification (upstream → downstream)', fontsize=11.5, fontweight='bold', color=INK, va='top'); y -= 0.022
    cols = [(X0, 'No.'), (X0 + 0.018, 'ID'), (X0 + 0.058, 'Name / identification'), (X0 + 0.170, 'Type'), (0.938, 'km'), (0.965, 'z (m)')]
    for xx, h in cols:
        fig.text(xx, y, h, fontsize=7.8, fontweight='bold', color=INK, va='top', ha='right' if h in ('km', 'z (m)') else 'left')
    y -= 0.016
    fig.add_artist(Line2D([X0, 0.965], [y, y], transform=fig.transFigure, color=INK3, lw=0.5)); y -= 0.005
    nrows = len(st); rh = min(0.0148, (y - 0.135) / max(nrows, 1)); fs = 7.4 if rh >= 0.0135 else 6.6
    for _, row in st.iterrows():
        nm = str(row.display_name); nm = nm if len(nm) <= 36 else nm[:35] + '…'
        flag = ''
        vals = [str(row.map_no), row.structure_id, nm + flag, CATLBL[row.category], f"{row.chainage_km:.2f}", f"{row.z_profile_m:.1f}"]
        for (xx, h), v in zip(cols, vals):
            fig.text(xx, y, v, fontsize=fs, color=INK, va='top', ha='right' if h in ('km', 'z (m)') else 'left')
        y -= rh
    if nrows == 0:
        fig.text(X0, y, 'No structures assigned to this centreline in the supplied datasets.', fontsize=8, color=INK2, va='top', style='italic')

    foot = ("Elevations from FABDEM 30 m DEM (m above EGM2008 geoid); DEM-derived, not surveyed bed levels. Profile follows the lowest DEM elevation across the channel "
            "along the river centreline and is fitted as a continuously falling line; tributary profiles meet the receiving river at the same level. "
            "z (m) = profile elevation at the structure. † name is the road carried by the bridge (OSM). Unnamed structures: name to be confirmed by manual review.\n"
            f"Chainage along the river centreline, WGS 84 / UTM Zone 43N (EPSG:32643). Sources: river and KT-weir KML (project); {DEM_CREDIT}; bridges/dams {OSM_CREDIT}; names: project KML, client lists, Google Maps.")
    footer(fig, foot)
    out = f"{D['ind']}/{r['folder']}/{r['stem']}_longitudinal_profile"
    save(fig, out, dpi=300)
    return dict(river=n, H_scale=round(hx), V_scale=round(vy), VE=round(ve))


def stats_figure(r):
    n = r['name']; d = R[n]; sm = SUM[SUM.river == n].iloc[0]
    rc = REACH[REACH.river == n]
    st = ST[ST.river == n].sort_values('chainage_km')
    ss = SS[(SS.river == n) & (SS.set == 'weirs only')]
    ssw = ss[ss.from_cat.isin(['KT weir', 'Weir (other)']) & ss.to_cat.isin(['KT weir', 'Weir (other)'])]
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, '', f"Statistical and Geomorphological Analysis — {n}",
                "Reach gradients, elevation distribution and structure spacing derived from the DEM profile and the verified structure assignment")
    gs = fig.add_gridspec(2, 2, left=0.065, right=0.965, top=0.86, bottom=0.13, hspace=0.36, wspace=0.18)
    # (a) reach gradient
    a = fig.add_subplot(gs[0, 0])
    mid = (rc.from_km + rc.to_km) / 2
    a.bar(mid, rc.gradient_theil_sen_m_per_km, width=rc.length_km * 0.92, color=r['color'], edgecolor='white', linewidth=1.0, zorder=3, label='Theil–Sen gradient of raw samples')
    a.errorbar(mid, rc.gradient_theil_sen_m_per_km, yerr=[rc.gradient_theil_sen_m_per_km - rc.ts_95ci_low, rc.ts_95ci_high - rc.gradient_theil_sen_m_per_km],
               fmt='none', ecolor=INK, elinewidth=0.7, capsize=2, zorder=4, label='95% confidence interval')
    a.plot(mid, rc.gradient_endpoints_m_per_km, ls='none', marker='o', ms=4.5, mfc='white', mec=INK, mew=0.8, zorder=5, label='End-point gradient (median profile)')
    a.axhline(0, color=INK2, lw=0.6)
    a.axhline(sm.mean_gradient_m_per_km, color=INK2, lw=0.8, ls=(0, (5, 3)), zorder=2)
    a.text(0.995, sm.mean_gradient_m_per_km, f" river mean {sm.mean_gradient_m_per_km:.2f}", transform=a.get_yaxis_transform(), ha='right', va='bottom', fontsize=8, color=INK2)
    top = max(np.nanmax(rc.ts_95ci_high), sm.mean_gradient_m_per_km, 0.2) * 1.35
    ylo = min(0, np.nanmin(rc.ts_95ci_low), np.nanmin(rc.gradient_endpoints_m_per_km)) * 1.2 - 0.02 * top
    a.set_ylim(max(ylo, -top * 0.5), top)
    for xm, gv in zip(mid, rc.gradient_endpoints_m_per_km):
        if gv > top:
            a.annotate(f"{gv:.1f} (off scale)", xy=(xm, top), xytext=(8, -12), textcoords='offset points', fontsize=7.5, color=INK2, ha='left', va='top',
                       arrowprops=dict(arrowstyle='->', lw=0.6, color=INK2))
    a.set_xlabel('Chainage (km)'); a.set_ylabel('Gradient (m/km)')
    a.set_title(f'(a) Reach-wise longitudinal gradient, {REACH_KM:g} km reaches', loc='left', fontsize=11, color=INK, pad=24)
    a.legend(loc='lower left', bbox_to_anchor=(0, 1.0), ncol=3, fontsize=8, borderaxespad=0.3); a.grid(axis='y'); a.set_axisbelow(True)
    for sp in ('top', 'right'): a.spines[sp].set_visible(False)
    # (b) elevation along chainage with quartile envelope? -> elevation distribution
    b = fig.add_subplot(gs[0, 1])
    zv = d['z'][np.isfinite(d['z']) & ~d['dam']]
    bins = np.arange(np.floor(zv.min()), np.ceil(zv.max()) + 1, max(1, round((zv.max() - zv.min()) / 30)))
    b.hist(zv, bins=bins, orientation='horizontal', color=r['color'], alpha=0.85, edgecolor='white', linewidth=0.8, zorder=3)
    for q, lab in [(np.percentile(zv, 50), 'median')]:
        b.axhline(q, color=INK, lw=0.8, ls=(0, (5, 3))); b.text(b.get_xlim()[1] * 0.98, q, f"{lab} {q:.1f} m", ha='right', va='bottom', fontsize=8, color=INK)
    b.set_xlabel('Number of 30 m samples'); b.set_ylabel('Elevation (m, EGM2008)')
    b.set_title('(b) Distribution of DEM elevations along the centreline', loc='left', fontsize=11)
    b.grid(axis='x'); b.set_axisbelow(True)
    for sp in ('top', 'right'): b.spines[sp].set_visible(False)
    # (c) structure positions & spacing
    c = fig.add_subplot(gs[1, 0])
    if len(ssw):
        c.bar((ssw.from_km + ssw.to_km) / 2, ssw.spacing_km, width=(ssw.to_km - ssw.from_km) * 0.9, color='#cfcdc6', edgecolor='white', linewidth=1.0, zorder=3, label='Spacing between successive weirs')
        for _, q in ssw.iterrows():
            c.text((q.from_km + q.to_km) / 2, q.spacing_km, f"{q.spacing_km:.1f}", ha='center', va='bottom', fontsize=7.5, color=INK)
        c.axhline(ssw.spacing_km.median(), color=INK2, lw=0.8, ls=(0, (5, 3)))
        c.text(0.995, ssw.spacing_km.median(), f"median {ssw.spacing_km.median():.2f} km ", transform=c.get_yaxis_transform(), ha='right', va='bottom', fontsize=8, color=INK2)
        c.set_ylabel('Spacing (km)')
    else:
        c.text(0.5, 0.5, 'Fewer than two weirs on this centreline — spacing not applicable', transform=c.transAxes, ha='center', va='center', fontsize=10, color=INK2, style='italic')
        c.set_yticks([])
    gw = st[st.category.isin(['KT weir', 'Weir (other)'])]
    if len(gw): plot_struct(c, gw.chainage_km, np.zeros(len(gw)), 'KT weir', zorder=6, s=34, clip_on=False)
    c.set_xlim(-0.01 * d['L'] / 1000, d['L'] / 1000 * 1.01)
    c.set_xlabel('Chainage (km)')
    c.legend(handles=([Rectangle((0, 0), 1, 1, fc='#cfcdc6', label='Weir-to-weir spacing (bar spans the reach)')] if len(ssw) else []) + (struct_handles(['KT weir'], ms=6) if len(gw) else []),
             loc='lower left', bbox_to_anchor=(0, 1.0), ncol=2, fontsize=8, borderaxespad=0.3)
    c.set_title('(c) Weir positions (▲) and weir-to-weir spacing', loc='left', fontsize=11, pad=24)
    for sp in ('top', 'right'): c.spines[sp].set_visible(False)
    # (d) DEM fall between successive weirs vs spacing
    e = fig.add_subplot(gs[1, 1])
    if len(ssw):
        sc = e.scatter(ssw.spacing_km, ssw.dem_fall_m, s=40, c=r['color'], edgecolors='white', linewidths=0.8, zorder=4)
        e.axhline(H_SCREEN_M, color='#b5492f', lw=0.9, ls=(0, (5, 3)), zorder=3)
        e.text(0.99, H_SCREEN_M, f"screening height {H_SCREEN_M:g} m (not a surveyed crest)", transform=e.get_yaxis_transform(), ha='right', va='bottom', fontsize=8, color='#b5492f')
        e.axhline(0, color=INK2, lw=0.6)
        place_labels(e, ssw.spacing_km.values, ssw.dem_fall_m.values, [f"{q.from_id.split('-')[-1]}→{q.to_id.split('-')[-1]}" for _, q in ssw.iterrows()], fs=7)
        nflag = int((ssw.dem_fall_m < H_SCREEN_M).sum())
        e.text(0.02, 0.97, f"{nflag} of {len(ssw)} weir-to-weir reaches fall < {H_SCREEN_M:g} m (category B screening flag)", transform=e.transAxes, fontsize=8.5, va='top', color=INK)
        e.set_xlabel('Spacing between successive weirs (km)'); e.set_ylabel('DEM fall between weirs (m)')
        e.grid(True); e.set_axisbelow(True)
    else:
        e.text(0.5, 0.5, 'Not applicable (fewer than two weirs)', transform=e.transAxes, ha='center', va='center', fontsize=10, color=INK2, style='italic'); e.set_xticks([]); e.set_yticks([])
    e.set_title('(d) Elevation difference between successive weirs', loc='left', fontsize=11)
    for sp in ('top', 'right'): e.spines[sp].set_visible(False)
    foot = ("Gradients: Theil–Sen (median of pairwise slopes) of raw 30 m DEM samples within each reach, robust to bank/deck spikes; end-point gradient from the 330 m running-median profile. "
            "Elevations: FABDEM, m above EGM2008 geoid (not GTS). Weir labels use structure-ID sequence numbers (e.g. 03→04 = KTW-xx-03 to KTW-xx-04).\n"
            "Panel (d) is a screening indicator only (category B — potential influence requiring investigation). It does not estimate backwater length or storage, which need crest levels, channel geometry, discharge and boundary conditions.")
    footer(fig, foot)
    save(fig, f"{D['ind']}/{r['folder']}/{r['stem']}_statistical_analysis")


if __name__ == '__main__':
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    ve_rows = []
    for r in RIVERS:
        if only and str(r['no']) not in only: continue
        ve_rows.append(profile_figure(r)); stats_figure(r)
        print('done', r['name'])
    if not only:
        pd.DataFrame(ve_rows).to_csv(f"{D['tab']}/T11_profile_scales_and_vertical_exaggeration.csv", index=False)
