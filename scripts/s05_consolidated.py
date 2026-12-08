"""s05_consolidated.py - Phase 5: consolidated profile comparison (Fig 2, Fig 3), river statistics (Fig 4), reach gradients (Fig 5)."""
import os, sys, pickle
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from style import *
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm

S = pickle.load(open(SCRATCH + '/state.pkl', 'rb'))
R, SUM, ST, REACH, J = S['R'], S['SUM'], S['ST'], S['REACH'], S['J']
FOOT = (f"Elevations: {DEM_CREDIT}; m above EGM2008 geoid (not GTS bench marks); DEM-derived terrain/water-surface profiles, not surveyed bed levels. "
        "Profiles fitted as continuously falling lines; tributaries meet the receiving river at the same level. Chainage along river centrelines, EPSG:32643.")


def fig2_aligned():
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, "", "Longitudinal Profiles of the Seven Study Rivers",
                "Each river on its own chainage from its upstream limit; identical horizontal and vertical scales in every panel")
    top, bot = 0.855, 0.10; h = (top - bot) / 7
    ylo, yhi = 520, 625
    Lmax = max(d['L'] for d in R.values()) / 1000
    for i, r in enumerate(RIVERS):
        d = R[r['name']]; sm = SUM[SUM.river == r['name']].iloc[0]
        ax = fig.add_axes([0.075, top - (i + 1) * h + 0.008, 0.80, h - 0.016])
        s = d['s'] / 1000
        ax.plot(s, np.where(d['dam'], np.nan, d['zm']), color=r['color'], lw=1.7, zorder=4)
        kt = ST[(ST.river == r['name']) & (ST.category == 'KT weir')]
        ax.scatter(kt.chainage_km, kt.z_profile_m, marker='^', s=22, c=INK, edgecolors='white', linewidths=0.5, zorder=5)
        ax.set_xlim(-0.5, Lmax + 1); ax.set_ylim(ylo, yhi)
        ax.set_yticks([530, 560, 590, 620]); ax.tick_params(labelsize=8)
        ax.grid(axis='y', color=GRID, lw=0.5); ax.set_axisbelow(True)
        for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
        if i < 6: ax.set_xticklabels([])
        ax.text(1.01, 0.62, f"{r['name']}", transform=ax.transAxes, fontsize=10, fontweight='bold', color=INK, va='center')
        ax.text(1.01, 0.30, f"{sm.length_km:.1f} km · fall {sm.total_fall_m:.1f} m\nmean gradient {sm.mean_gradient_m_per_km:.2f} m/km", transform=ax.transAxes, fontsize=8, color=INK2, va='center')
        ax.axvline(s[-1], color=INK3, lw=0.6, ls=(0, (2, 2)))
    fig.text(0.03, (top + bot) / 2, 'Elevation (m, EGM2008)', rotation=90, va='center', fontsize=10.5)
    fig.text(0.475, 0.072, 'Chainage from upstream limit of each centreline (km)', ha='center', fontsize=10.5)
    fig.canvas.draw()
    bb = fig.axes[-1].get_window_extent().transformed(fig.dpi_scale_trans.inverted())
    ve = ((Lmax + 1.5) * 1000 / (bb.width * 0.0254)) / ((yhi - ylo) / (bb.height * 0.0254))
    fig.legend(handles=[Line2D([], [], color=INK2, lw=1.7, label='Longitudinal profile (river colour)'),
                        Line2D([], [], ls='none', marker='^', ms=6, mfc=INK, mec='white', label='KT weir'), Line2D([], [], color=INK3, lw=0.6, ls=(0, (2, 2)), label='Downstream end of centreline')],
               loc='upper right', bbox_to_anchor=(0.965, 0.905), ncol=3, fontsize=8.5)
    footer(fig, FOOT + f" Common vertical scale 520–625 m in every panel; vertical exaggeration ≈ ×{ve:,.0f} on A3.")
    save(fig, f"{D['cons']}/All_river_profiles_aligned_panels")


def dist_to_mouth():
    """distance upstream of the Panchganga-Krishna confluence along the river network for each river's ch 0 and end."""
    Lkm = {n: d['L'] / 1000 for n, d in R.items()}
    jt = J.set_index('tributary')
    off = {'Panchganga River': 0.0}
    order = ['Kasari River', 'Bhogavati River', 'Jayanti Nala', 'Tulasi River', 'Dhamani River', 'Kumbhi River']
    for n in order:
        rec = jt.loc[n].receiving_channel; ch = jt.loc[n].junction_chainage_on_receiving_km
        off[n] = off[rec] + (Lkm[rec] - ch)          # distance of this river's END (junction) from the mouth
    return off, Lkm


def fig3_network():
    off, Lkm = dist_to_mouth()
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, "", "Network Longitudinal Profile — Distance Upstream of the Krishna Confluence",
                "All seven profiles positioned by flow distance to the Panchganga–Krishna confluence at Kurundwad; tributaries attach at their mapped junctions")
    ax = fig.add_axes([0.07, 0.14, 0.70, 0.71])
    for r in RIVERS:
        n = r['name']; d = R[n]; s = d['s'] / 1000
        x = off[n] + (Lkm[n] - s)
        zl = np.where(d['dam'], np.nan, d['zm']); i0 = int(np.argmax(~d['dam']))
        ax.plot(x, zl, color='white', lw=3.6 if r['no'] == 1 else 3.0, zorder=3)
        ax.plot(x, zl, color=r['color'], lw=2.3 if r['no'] == 1 else 1.7, zorder=4)
        ax.plot(x[i0], d['zm'][i0], marker='o', ms=6, mfc='#2f7d32', mec='white', zorder=6)
        lx, ly = (x[i0], d['zm'][i0]) if r['no'] != 1 else (Lkm[n] * 0.55, float(np.nanmedian(d['zm'])) + 2.5)
        ax.text(lx + 1.2, ly + 1.0, f"{r['short']}", fontsize=10, fontweight='bold', color=INK, ha='left', va='bottom', path_effects=HALO, zorder=7)
    for _, j in J.iterrows():
        if j.tributary == 'Panchganga River': continue
        x = off[j.tributary]; z = R[j.tributary]['zm'][-1]
        ax.plot(x, z, marker='o', ms=5, mfc='white', mec=INK, zorder=6)
    ax.invert_xaxis()
    ax.set_xlabel('Flow distance upstream of the Panchganga–Krishna confluence (km)'); ax.set_ylabel('Elevation (m, EGM2008)')
    ax.grid(True, color=GRID, lw=0.5); ax.set_axisbelow(True)
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)
    ax.annotate('Prayag Sangam', xy=(off['Kasari River'], R['Kasari River']['zm'][-1]), xytext=(off['Kasari River'] + 6, 548), fontsize=9, ha='center',
                arrowprops=dict(arrowstyle='-', lw=0.6, color=INK2), path_effects=HALO)
    ax.annotate('Krishna confluence\n(Kurundwad)', xy=(0, R['Panchganga River']['zm'][-1]), xytext=(9, 545), fontsize=9, ha='center', arrowprops=dict(arrowstyle='-', lw=0.6, color=INK2), path_effects=HALO)
    x0 = 0.79
    fig.legend(handles=[Line2D([], [], color=r['color'], lw=2.2, label=f"{r['name']}") for r in RIVERS] +
               [Line2D([], [], ls='none', marker='o', ms=6, mfc='#2f7d32', mec='white', label='Upstream limit of centreline'),
                Line2D([], [], ls='none', marker='o', ms=5, mfc='white', mec=INK, label='Tributary junction')],
               loc='upper left', bbox_to_anchor=(x0, 0.86), fontsize=9, labelspacing=0.65)
    txt = ("Comparison basis. x = distance along the mapped network from each point to the Krishna confluence: "
           "Panchganga chainage reversed; each tributary offset by the distance from its junction to the mouth "
           "(e.g. Tulasi joins the Bhogavati at km 60.71, 16.97 km above Prayag Sangam, i.e. 98.35 km above the mouth). "
           "The Kumbhi joins the KML 'Dhamani' line at Dhamani km 35.13. This is a network distance, not a common origin.")
    import textwrap
    fig.text(x0, 0.52, "\n".join(textwrap.wrap(txt, 48)), fontsize=8.4, color=INK2, va='top', style='italic', linespacing=1.35)
    footer(fig, FOOT + " Dam-embankment head samples (Kasari, Bhogavati) excluded; hydro-flattened plateaus graded.")
    save(fig, f"{D['cons']}/Network_long_profile_distance_from_mouth")
    rows = [dict(river=n, end_junction_km_from_mouth=round(off[n], 3), start_km_from_mouth=round(off[n] + Lkm[n], 3)) for n in off]
    pd.DataFrame(rows).to_csv(f"{D['tab']}/T12_network_distance_from_Krishna_confluence.csv", index=False)


def fig4_stats():
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, "", "River-wise Statistical Comparison", "Length, elevation fall, longitudinal gradient and assigned hydraulic structures for the seven study rivers")
    gs = fig.add_gridspec(1, 4, left=0.12, right=0.965, top=0.83, bottom=0.17, wspace=0.28)
    sm = SUM.sort_values('no', ascending=False)
    ylab = [f"{n:02d}  {r}" for n, r in zip(sm.no, sm.river)]
    cols = [BY_NAME[r]['color'] for r in sm.river]
    y = np.arange(len(sm))
    panels = [('length_km', 'River length (km)', '{:.1f}'), ('total_fall_m', 'Total elevation fall (m)', '{:.1f}'), ('theil_sen_gradient_m_per_km', 'Robust mean gradient (m/km)', '{:.2f}')]
    for k, (c, t, f) in enumerate(panels):
        a = fig.add_subplot(gs[0, k])
        a.barh(y, sm[c], color=cols, height=0.62, edgecolor='white', linewidth=1.5, zorder=3)
        for yy, v in zip(y, sm[c]): a.text(v, yy, ' ' + f.format(v), va='center', fontsize=8.5, color=INK)
        if c == 'theil_sen_gradient_m_per_km':
            a.scatter(sm.mean_gradient_m_per_km, y, marker='|', s=120, c=INK, zorder=4, label='End-point gradient')
            a.legend(loc='lower right', fontsize=8)
        a.set_yticks(y); a.set_yticklabels(ylab if k == 0 else [], fontsize=9.5)
        a.set_title(t, fontsize=10.5, loc='left'); a.grid(axis='x'); a.set_axisbelow(True)
        a.set_xlim(0, sm[c].max() * 1.22)
        for sp in ('top', 'right'): a.spines[sp].set_visible(False)
    a = fig.add_subplot(gs[0, 3])
    cats = [('n_kt_weir', 'KT weirs', INK), ('n_bridges_total', 'Bridges (all)', '#9b9993'), ('n_dam', 'Dams', SYM['Dam']['face'])]
    hgt = 0.26
    for j, (c, lab, col) in enumerate(cats):
        a.barh(y + (1 - j) * hgt, sm[c], height=hgt, color=col, edgecolor='white', linewidth=0.8, label=lab, zorder=3)
        for yy, v in zip(y + (1 - j) * hgt, sm[c]):
            if v: a.text(v, yy, f" {v}", va='center', fontsize=7.5, color=INK)
    a.set_yticks(y); a.set_yticklabels([]); a.set_title('Assigned structures (count)', fontsize=10.5, loc='left')
    a.legend(loc='lower right', fontsize=8); a.grid(axis='x'); a.set_axisbelow(True)
    for sp in ('top', 'right'): a.spines[sp].set_visible(False)
    footer(fig, "Robust gradient: Theil–Sen slope of all raw 30 m DEM samples along the centreline (tick = end-point gradient from the analysis profile; end-point values are inflated where the "
           "centreline begins on a dam/embankment toe, e.g. Kasari). Bridge counts include crossings flagged as probable KT-weir decks. Lengths are of the supplied centrelines "
           "(upstream limits at/near dams, not sources). " + FOOT)
    save(fig, f"{D['cons']}/River_statistical_comparison")


def fig5_reach():
    fig = plt.figure(figsize=A3); neatline(fig)
    title_block(fig, "", "Reach-wise Longitudinal Gradient — All Study Rivers",
                f"Theil–Sen gradient of raw DEM samples in consecutive {REACH_KM:g} km reaches from each upstream limit (sequential scale, darker = steeper)")
    ax = fig.add_axes([0.13, 0.20, 0.80, 0.62])
    bounds = [-0.5, 0, 0.1, 0.25, 0.5, 1, 2, 4, 8]
    cm = LinearSegmentedColormap.from_list('seqblue', ['#f0efec', '#cde2fb', '#9ec5f4', '#6da7ec', '#3987e5', '#256abf', '#184f95', '#0d366b'])
    norm = BoundaryNorm(bounds, cm.N)
    for i, r in enumerate(RIVERS):
        g = REACH[REACH.river == r['name']]
        for _, q in g.iterrows():
            v = q.gradient_theil_sen_m_per_km
            ax.add_patch(Rectangle((q.from_km, i - 0.38), q.length_km, 0.76, fc=cm(norm(v)), ec='white', lw=1.5))
            dark = norm(v) >= 5
            ax.text((q.from_km + q.to_km) / 2, i, f"{v:.2f}", ha='center', va='center', fontsize=7.2, color='white' if dark else INK)
    ax.set_xlim(0, max(d['L'] for d in R.values()) / 1000 + 0.5); ax.set_ylim(len(RIVERS) - 0.5, -0.5)
    ax.set_yticks(range(len(RIVERS))); ax.set_yticklabels([f"{r['name']}" for r in RIVERS], fontsize=10)
    ax.set_xlabel('Chainage from upstream limit of centreline (km)'); ax.set_xticks(np.arange(0, 85, 5))
    for sp in ('top', 'right', 'left'): ax.spines[sp].set_visible(False)
    ax.tick_params(axis='y', length=0)
    cax = fig.add_axes([0.13, 0.115, 0.42, 0.018])
    cb = plt.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cm), cax=cax, orientation='horizontal', ticks=bounds, spacing='uniform')
    cb.set_label('Reach gradient (m/km); values < 0 indicate DEM rise (artefact / pool surface)', fontsize=9); cb.outline.set_linewidth(0.5); cax.tick_params(labelsize=8)
    footer(fig, "Cell value = Theil–Sen slope (m/km) of raw 30 m DEM samples in the reach; last reach may be shorter. Plateau reaches below ~0.25 m/km are dominated by "
           "hydro-flattened water-surface steps in the DEM and should be read as indicative only. " + FOOT)
    save(fig, f"{D['cons']}/Reach_wise_gradient_matrix")


if __name__ == '__main__':
    fig2_aligned(); fig3_network(); fig4_stats(); fig5_reach(); print('ok')
