"""style.py - shared cartographic/graphic conventions for every atlas figure."""
import os, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Polygon as MPoly, FancyBboxPatch
from matplotlib.lines import Line2D
import matplotlib.patheffects as pe
from config import *
from gislib import *

# ---------- typography: Times New Roman if installed, else metric-identical Liberation Serif
_avail = {f.name for f in fm.fontManager.ttflist}
FONT = next((f for f in FONT_PREF if f in _avail), 'serif')
plt.rcParams.update({
    'font.family': 'serif', 'font.serif': [FONT] + FONT_PREF, 'mathtext.fontset': 'custom', 'mathtext.rm': FONT,
    'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none',
    'axes.edgecolor': INK2, 'axes.linewidth': 0.6, 'axes.labelcolor': INK, 'axes.titlesize': 11, 'axes.labelsize': 10.5,
    'xtick.color': INK2, 'ytick.color': INK2, 'xtick.labelsize': 9, 'ytick.labelsize': 9, 'xtick.major.width': 0.6, 'ytick.major.width': 0.6,
    'legend.fontsize': 9, 'legend.frameon': False, 'figure.facecolor': 'white', 'savefig.facecolor': 'white',
    'axes.grid': False, 'grid.color': GRID, 'grid.linewidth': 0.5, 'lines.solid_capstyle': 'round'})
A3 = (16.54, 11.69); A4 = (11.69, 8.27)
HALO = [pe.withStroke(linewidth=2.6, foreground='white')]


def title_block(fig, fig_no, title, subtitle, y=0.965, x=0.035):
    fig.text(x, y, f"{title}", fontsize=20, fontweight='bold', color=INK, va='top')
    fig.text(x, y - 0.038, subtitle, fontsize=12, style='italic', color=INK2, va='top')


def neatline(fig, pad=0.012):
    fig.add_artist(Rectangle((pad, pad), 1 - 2 * pad, 1 - 2 * pad, transform=fig.transFigure, fill=False, lw=0.9, ec=INK))


def footer(fig, text_left, text_right="Panchganga River Basin Longitudinal Profile & Hydraulic Structures Atlas", y=0.024, width=255):
    import textwrap
    lines = []
    for para in text_left.split('\n'):
        lines += textwrap.wrap(para, width=width)
    fig.text(0.035, y, "\n".join(lines), fontsize=7.5, color=INK2, va='bottom', ha='left', linespacing=1.35)
    fig.text(0.965, 0.975, text_right, fontsize=8, color=INK3, va='top', ha='right', style='italic')


def text_overlaps(fig, tol=1.5):
    """Return list of (text_a, text_b, overlap_px2) for visible, non-empty text artists whose rendered boxes intersect."""
    fig.canvas.draw(); rend = fig.canvas.get_renderer()
    items = []
    def add(t, kind):
        if t.get_visible() and t.get_text().strip() and t.get_alpha() != 0:
            try:
                bb = t.get_window_extent(rend)
            except Exception:
                return
            if bb.width > 0 and bb.height > 0: items.append((t.get_text().strip()[:40], kind, bb))
    for t in fig.texts: add(t, 'fig')
    for lg in fig.legends:
        for t in lg.get_texts(): add(t, 'legend')
        if lg.get_title(): add(lg.get_title(), 'legend')
    for ax in fig.axes:
        for t in ax.texts: add(t, 'ax')
        for axis in (ax.xaxis, ax.yaxis):
            lo, hi = sorted(axis.get_view_interval())
            for tk in axis.get_major_ticks():
                if lo - 1e-9 <= tk.get_loc() <= hi + 1e-9 and tk.label1.get_visible() and axis.get_visible() and ax.get_visible():
                    add(tk.label1, 'tick')
        for t in (ax.xaxis.label, ax.yaxis.label, ax.title, ax._left_title, ax._right_title): add(t, 'label')
        if ax.get_legend():
            for t in ax.get_legend().get_texts(): add(t, 'legend')
    out = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][2], items[j][2]
            w = min(a.x1, b.x1) - max(a.x0, b.x0) - tol; h = min(a.y1, b.y1) - max(a.y0, b.y0) - tol
            if w > 0 and h > 0:
                out.append((items[i][0], items[i][1], items[j][0], items[j][1], round(w * h, 1)))
    return out


def save(fig, path_noext, dpi=300, svg=False):
    try:
        ov = text_overlaps(fig)
        import csv
        fn = SCRATCH + '/overlaps.csv'; new = not os.path.exists(fn)
        with open(fn, 'a', newline='') as f:
            w = csv.writer(f)
            if new: w.writerow(['figure', 'text_a', 'kind_a', 'text_b', 'kind_b', 'overlap_px2_at_100dpi'])
            for o in ov: w.writerow([os.path.basename(path_noext)] + list(o))
            if not ov: w.writerow([os.path.basename(path_noext), '', '', '', '', 0])
    except Exception as e:
        print('overlap check failed', e)
    fig.savefig(path_noext + '.pdf')
    fig.savefig(path_noext + '.png', dpi=dpi)
    if os.environ.get('ATLAS_EXPORT') == '1':
        b = os.path.basename(path_noext)
        os.makedirs(f"{D['exp']}/PNG_600dpi", exist_ok=True); os.makedirs(f"{D['exp']}/SVG_vector", exist_ok=True)
        fig.savefig(f"{D['exp']}/PNG_600dpi/{b}.png", dpi=600)
        fig.savefig(f"{D['exp']}/SVG_vector/{b}.svg")
    plt.close(fig)


# ---------- map furniture
def north_arrow(ax, x=0.955, y=0.90, size=0.055):
    """Minimal two-tone north arrow in axes fraction. Grid north = true north within 0.4 deg here (UTM convergence noted)."""
    t = ax.transAxes
    w = size * 0.38
    ax.add_patch(MPoly([[x, y], [x - w, y - size], [x, y - size * 0.72]], closed=True, transform=t, fc=INK, ec=INK, lw=0.6, zorder=30))
    ax.add_patch(MPoly([[x, y], [x + w, y - size], [x, y - size * 0.72]], closed=True, transform=t, fc='white', ec=INK, lw=0.6, zorder=30))
    ax.text(x, y + 0.012, 'N', transform=t, ha='center', va='bottom', fontsize=11, fontweight='bold', color=INK, zorder=30)


def scale_bar(ax, length_km, x0=0.04, y0=0.04, segments=4, height_frac=0.008, label_pad=0.012):
    """Alternating black/white scale bar computed from the projected axis limits (metres)."""
    xl = ax.get_xlim(); yl = ax.get_ylim()
    xspan = xl[1] - xl[0]; yspan = yl[1] - yl[0]
    X0 = xl[0] + x0 * xspan; Y0 = yl[0] + y0 * yspan
    seg = length_km * 1000 / segments; h = height_frac * yspan
    for i in range(segments):
        ax.add_patch(Rectangle((X0 + i * seg, Y0), seg, h, fc=INK if i % 2 == 0 else 'white', ec=INK, lw=0.6, zorder=30))
    for i in range(segments + 1):
        v = length_km * i / segments
        ax.text(X0 + i * seg, Y0 + h + label_pad * yspan, f"{v:g}", ha='center', va='bottom', fontsize=8, color=INK, zorder=30, path_effects=HALO)
    ax.text(X0 + segments * seg + 0.012 * xspan, Y0 + h / 2, 'km', ha='left', va='center', fontsize=8, color=INK, zorder=30, path_effects=HALO)


def map_scale_denominator(ax, fig):
    bb = ax.get_window_extent().transformed(fig.dpi_scale_trans.inverted())
    width_m = bb.width * 0.0254
    return (ax.get_xlim()[1] - ax.get_xlim()[0]) / width_m


def graticule(ax, step=0.2, label=True, lw=0.35):
    xl, yl = ax.get_xlim(), ax.get_ylim()
    lo, la = utm_to_ll(np.array([xl[0], xl[1], xl[0], xl[1]]), np.array([yl[0], yl[0], yl[1], yl[1]]))
    lons = np.arange(np.floor(lo.min() / step) * step, lo.max() + step, step)
    lats = np.arange(np.floor(la.min() / step) * step, la.max() + step, step)
    tt = np.linspace(la.min() - 0.1, la.max() + 0.1, 100)
    for L in lons:
        x, y = ll_to_utm(np.full_like(tt, L), tt); ax.plot(x, y, color='#b9b7b0', lw=lw, zorder=2, alpha=0.8)
    tt2 = np.linspace(lo.min() - 0.1, lo.max() + 0.1, 100)
    for L in lats:
        x, y = ll_to_utm(tt2, np.full_like(tt2, L)); ax.plot(x, y, color='#b9b7b0', lw=lw, zorder=2, alpha=0.8)
    ax.set_xlim(xl); ax.set_ylim(yl)
    if label:
        xt, xl_ = [], []
        for L in lons:
            x, _ = ll_to_utm(L, utm_to_ll(np.mean(xl), yl[0])[1])
            if xl[0] < x < xl[1]: xt.append(float(x)); xl_.append(f"{L:.1f}°E")
        yt, yl_ = [], []
        for L in lats:
            _, y = ll_to_utm(utm_to_ll(xl[0], np.mean(yl))[0], L)
            if yl[0] < y < yl[1]: yt.append(float(y)); yl_.append(f"{L:.1f}°N")
        ax.set_xticks(xt); ax.set_xticklabels(xl_, fontsize=8); ax.set_yticks(yt); ax.set_yticklabels(yl_, fontsize=8, rotation=90, va='center')
        ax.tick_params(length=3, direction='out', top=True, right=True, labeltop=False, labelright=False)
    else:
        ax.set_xticks([]); ax.set_yticks([])


# ---------- basemap
# (1) Web tile providers (open/licensed shaded relief), used automatically when the network allows;
# (2) fallback: FABDEM multi-directional hillshade + restrained hypsometric tint, NOT clipped (context beyond the basin, subdued).
TILE_PROVIDERS = {
    'esri_world_hillshade': dict(url='https://server.arcgisonline.com/ArcGIS/rest/services/Elevation/World_Hillshade/MapServer/tile/{z}/{y}/{x}',
                                 credit='Hillshade: Esri, Airbus DS, USGS, NGA, NASA, CGIAR, N Robinson, NCEAS, NLS, OS, NMA, Geodatastyrelsen, Rijkswaterstaat, GSA, Geoland, FEMA, Intermap and the GIS user community'),
    'esri_world_shaded_relief': dict(url='https://server.arcgisonline.com/ArcGIS/rest/services/World_Shaded_Relief/MapServer/tile/{z}/{y}/{x}',
                                     credit='Shaded relief: Esri; sources: Esri'),
    'opentopomap': dict(url='https://tile.opentopomap.org/{z}/{x}/{y}.png',
                        credit='Map: (c) OpenTopoMap (CC-BY-SA); data (c) OpenStreetMap contributors, SRTM'),
}
BASEMAP_ORDER = [b for b in os.environ.get('ATLAS_BASEMAP', 'esri_world_hillshade,opentopomap,fabdem').split(',') if b]
TILE_CACHE = SCRATCH + '/tiles'
_BASEMAP_USED = {}


def _merc_xy(lon, lat):
    R = 6378137.0
    return R * np.radians(lon), R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def fetch_tile_mosaic(provider, ext_utm, zoom, timeout=8):
    """Download (or read cached) XYZ tiles covering ext_utm and return (rgb_array_utm, ext) warped to EPSG:32643, or None."""
    import urllib.request, io
    from PIL import Image
    x0, x1, y0, y1 = ext_utm
    lo, la = utm_to_ll(np.array([x0, x1, x0, x1]), np.array([y0, y0, y1, y1]))
    n = 2 ** zoom
    tx0 = int(np.floor((lo.min() + 180) / 360 * n)); tx1 = int(np.floor((lo.max() + 180) / 360 * n))
    def ty(lat): return int(np.floor((1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / np.pi) / 2 * n))
    ty0, ty1 = ty(la.max()), ty(la.min())
    url = TILE_PROVIDERS[provider]['url']; os.makedirs(f"{TILE_CACHE}/{provider}/{zoom}", exist_ok=True)
    W, H = (tx1 - tx0 + 1) * 256, (ty1 - ty0 + 1) * 256
    mosaic = np.zeros((H, W, 3), np.uint8)
    for tx in range(tx0, tx1 + 1):
        for tyy in range(ty0, ty1 + 1):
            fn = f"{TILE_CACHE}/{provider}/{zoom}/{tx}_{tyy}.png"
            if not os.path.exists(fn):
                try:
                    req = urllib.request.Request(url.format(z=zoom, x=tx, y=tyy), headers={'User-Agent': 'PanchgangaAtlas/1.0 (research use)'})
                    data = urllib.request.urlopen(req, timeout=timeout).read()
                    Image.open(io.BytesIO(data)).convert('RGB').save(fn)
                except Exception:
                    return None
            mosaic[(tyy - ty0) * 256:(tyy - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = np.array(Image.open(fn).convert('RGB'))
    # warp: for every output UTM pixel find mosaic pixel (nearest)
    res = 50.0
    xs = np.arange(x0, x1, res); ys = np.arange(y1, y0, -res); X, Y = np.meshgrid(xs, ys)
    LO, LA = utm_to_ll(X.ravel(), Y.ravel())
    px = ((LO + 180) / 360 * n - tx0) * 256
    py = ((1 - np.log(np.tan(np.radians(LA)) + 1 / np.cos(np.radians(LA))) / np.pi) / 2 * n - ty0) * 256
    px = np.clip(px.astype(int), 0, W - 1); py = np.clip(py.astype(int), 0, H - 1)
    out = mosaic[py, px].reshape(X.shape + (3,))
    return out, (x0 - res / 2, x0 - res / 2 + len(xs) * res, y1 + res / 2 - len(ys) * res, y1 + res / 2)


_HS = SCRATCH + '/hillshade_utm_v2.npz'
def basemap_arrays(res=50.0):
    if os.path.exists(_HS):
        d = np.load(_HS); return d['hs'], d['z'], tuple(d['ext'])
    dem = DEM(F_DEM)
    x0, x1, y0, y1 = 352000., 472000., 1795000., 1880000.
    xs = np.arange(x0, x1, res); ys = np.arange(y1, y0, -res)
    X, Y = np.meshgrid(xs, ys)
    lo, la = utm_to_ll(X.ravel(), Y.ravel())
    Z = dem.sample(lo, la).reshape(X.shape)
    Zf = np.where(np.isfinite(Z), Z, np.nanmean(Z))
    dzdx = np.gradient(Zf, res, axis=1); dzdy = -np.gradient(Zf, res, axis=0)
    zf = 1.8
    slope = np.arctan(np.hypot(dzdx, dzdy) * zf); aspect = np.arctan2(-dzdx, dzdy)
    alt = np.radians(45)
    hs = np.zeros_like(Zf)
    for az, w in [(225, 0.10), (270, 0.20), (315, 0.50), (360, 0.20)]:     # multi-directional hillshade
        hs += w * (np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(np.radians(az) - aspect))
    hs = np.clip(hs, 0, 1); hs[~np.isfinite(Z)] = np.nan
    ext = (x0 - res / 2, x1 - res / 2, y0 + res / 2, y1 + res / 2)
    np.savez_compressed(_HS, hs=hs.astype('float32'), z=Z.astype('float32'), ext=np.array(ext))
    return hs, Z, ext


_MASK = None
def _basin_mask_grid():
    """Boolean mask of basemap-grid cells whose centres fall inside the basin polygon."""
    global _MASK
    if _MASK is None:
        from matplotlib.path import Path as MPath
        hs, Z, ext = basemap_arrays()
        ny, nx = hs.shape; res = (ext[1] - ext[0]) / nx
        xs = ext[0] + (np.arange(nx) + 0.5) * res; ys = ext[3] - (np.arange(ny) + 0.5) * res
        X, Y = np.meshgrid(xs, ys)
        _MASK = MPath(basin_ring()).contains_points(np.column_stack([X.ravel(), Y.ravel()])).reshape(hs.shape)
    return _MASK


def _fabdem_rgb():
    from matplotlib.colors import LinearSegmentedColormap
    hs, Z, ext = basemap_arrays()
    cm = LinearSegmentedColormap.from_list('hyps', [(0.0, '#dfe6d3'), (0.25, '#e9e8d4'), (0.5, '#ece2c8'), (0.75, '#e0cfae'), (1.0, '#d3bf9c')])
    tint = cm(np.clip((np.nan_to_num(Z, nan=520) - 520) / 480, 0, 1))[..., :3]
    shade = np.nan_to_num(hs, nan=0.75)[..., None]
    rgb = tint * (0.52 + 0.62 * shade)                          # soft-light style blend
    rgb = np.clip(rgb, 0, 1)
    inside = _basin_mask_grid()[..., None]
    rgb = np.where(inside, rgb, 0.55 * rgb + 0.45)              # surrounding context retained but subdued
    rgb[~np.isfinite(Z)] = 1.0                                  # outside DEM coverage
    return rgb, ext


def draw_basemap(ax, **kw):
    """Draw the best available shaded relief and remember which source (for credits)."""
    xl, yl = ax.get_xlim(), ax.get_ylim()
    for b in BASEMAP_ORDER:
        if b == 'fabdem':
            rgb, ext = _fabdem_rgb()
            ax.imshow(rgb, extent=ext, interpolation='bilinear', zorder=0)
            _BASEMAP_USED[id(ax.figure)] = f"Shaded relief: multi-directional hillshade and hypsometric tint from {DEM_CREDIT} (web tile services unreachable from the processing environment)"
            break
        if _BASEMAP_USED.get(('fail', b)):
            continue
        span = (xl[1] - xl[0]); z = int(np.clip(np.round(np.log2(40075016 * 0.9 / span * 4)), 8, 14))
        r = fetch_tile_mosaic(b, (xl[0], xl[1], yl[0], yl[1]), z)
        if r is None:
            _BASEMAP_USED[('fail', b)] = True; continue
        ax.imshow(r[0], extent=r[1], interpolation='bilinear', zorder=0, alpha=0.9)
        _BASEMAP_USED[id(ax.figure)] = TILE_PROVIDERS[b]['credit']
        break
    ax.set_xlim(xl); ax.set_ylim(yl)


def basemap_credit(fig):
    return _BASEMAP_USED.get(id(fig), '')


def basin_ring():
    return read_shp(F_BASIN)['geoms'][1][1][0]


OSM_WW = None
def osm_waterways():
    global OSM_WW
    if OSM_WW is None:
        OSM_WW = [(w['name'], [p[1] for p in w['geometry'][1]]) for w in read_gpkg(F_GPKG, 'waterways')]
    return OSM_WW


def struct_handles(cats, ms=7):
    hs = []
    for c in cats:
        s = SYM[c]
        hs.append(Line2D([], [], ls='none', marker=s['marker'], mfc=s['face'], mec=s['edge'] if s['edge'] != 'white' else INK, mew=0.8 if s['edge'] != 'white' else 0.4,
                         ms=ms, label=s['label']))
    return hs


def plot_struct(ax, x, y, cat, zorder=20, s=None, **kw):
    st = SYM[cat]
    ax.scatter(x, y, marker=st['marker'], s=s or st['size'], c=st['face'], edgecolors=st['edge'], linewidths=0.9 if st['edge'] != 'white' else 0.7, zorder=zorder, **kw)


def place_labels(ax, xs, ys, texts, fs=7.5, color=None, offsets=None, avoid_existing=True, **kw):
    """Greedy label placement: for each point try candidate offsets (points) and keep the first whose box
    does not intersect boxes already placed (and, optionally, existing axes texts/legend)."""
    import matplotlib.transforms as mtrans
    fig = ax.figure; fig.canvas.draw(); rend = fig.canvas.get_renderer()
    offsets = offsets or [(6, 5), (6, -11), (-6, 5), (-6, -11), (10, 14), (10, -20), (-10, 14), (-10, -20), (14, 0), (-14, 0)]
    placed = []
    if avoid_existing:
        for t in ax.texts:
            if t.get_text().strip(): placed.append(t.get_window_extent(rend))
        if ax.get_legend(): placed.append(ax.get_legend().get_window_extent(rend))
    out = []
    for x, y, t in zip(xs, ys, texts):
        best = None
        for dx, dy in offsets:
            ha = 'left' if dx >= 0 else 'right'; va = 'bottom' if dy >= 0 else 'top'
            tt = ax.annotate(t, (x, y), xytext=(dx, dy), textcoords='offset points', fontsize=fs, color=color or INK2, ha=ha, va=va, **kw)
            bb = tt.get_window_extent(rend).expanded(1.05, 1.1)
            if not any(bb.overlaps(p) for p in placed):
                best = tt; placed.append(bb); break
            tt.remove()
        if best is None:
            dx, dy = offsets[0]
            best = ax.annotate(t, (x, y), xytext=(dx, dy), textcoords='offset points', fontsize=fs, color=color or INK2, ha='left', va='bottom', **kw)
            placed.append(best.get_window_extent(rend))
        out.append(best)
    return out
