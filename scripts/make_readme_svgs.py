"""Builds the two animated SVGs used in the repository README from the published data tables.

    python scripts/make_readme_svgs.py        (run from the repository root)

Outputs: assets/animated_longitudinal_profiles.svg, assets/animated_basin_flow.svg
Author: Satwik K Udupi (DST-SERB project). Licence: MIT (code); figures CC BY 4.0.
"""
import glob
import json
import math

import numpy as np
import pandas as pd

COL = {'Panchganga River': '#2a78d6', 'Kasari River': '#eb6834', 'Bhogavati River': '#1baf7a', 'Dhamani River': '#6250d6',
       'Kumbhi River': '#008300', 'Tulasi River': '#c98500', 'Jayanti Nala': '#e34948'}
FONT = 'Times New Roman, Times, serif'
ST = pd.read_csv('data/tables/T06_structure_to_river_assignment.csv')
DAMS = pd.read_csv('data/tables/T05_dam_inventory.csv')


def profiles_svg(path='assets/animated_longitudinal_profiles.svg'):
    P = {}
    for f in sorted(glob.glob('data/profiles/*_profile_30m_DEM.csv')):
        d = pd.read_csv(f)
        n = f.split('/')[-1][3:].split('_profile')[0].replace('_', ' ')
        P[n] = d[~d.flag_dam_embankment]
    W, H, ml, mr, mt, mb = 1200, 620, 80, 230, 70, 60
    xmax = max(d.chainage_km.max() for d in P.values()); ymin, ymax = 520, 600
    X = lambda k: ml + (k / xmax) * (W - ml - mr)
    Y = lambda z: mt + (ymax - z) / (ymax - ymin) * (H - mt - mb)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" font-family="{FONT}">',
         '<style>.bg{fill:#fbfaf6}.grid{stroke:#e2dfd6;stroke-width:1}.ax{fill:#444;font-size:13px}'
         '.t{fill:#1e1e1e;font-size:22px;font-weight:bold}.st{fill:#555;font-size:14px;font-style:italic}'
         '.p{fill:none;stroke-width:2.6;stroke-linecap:round;stroke-dasharray:1;stroke-dashoffset:0;animation:draw 3.2s ease-out both}'
         '.w{animation:fade .6s ease-out both}.lg{animation:fade .6s ease-out both;font-size:14px;fill:#222}'
         '@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes fade{from{opacity:0}to{opacity:1}}</style>',
         f'<rect class="bg" width="{W}" height="{H}" rx="10"/>',
         f'<text class="t" x="{ml}" y="34">Longitudinal profiles of the Panchganga River system</text>',
         f'<text class="st" x="{ml}" y="56">River-bed elevation (m above EGM2008) against chainage from each upstream limit; triangles = KT weirs</text>']
    for z in range(ymin, ymax + 1, 10):
        o.append(f'<line class="grid" x1="{ml}" x2="{W-mr}" y1="{Y(z):.1f}" y2="{Y(z):.1f}"/>'
                 f'<text class="ax" x="{ml-8}" y="{Y(z)+4:.1f}" text-anchor="end">{z}</text>')
    for k in range(0, int(xmax) + 1, 10):
        o.append(f'<text class="ax" x="{X(k):.1f}" y="{H-mb+20}" text-anchor="middle">{k}</text>')
    o.append(f'<text class="ax" x="{(ml+W-mr)/2}" y="{H-14}" text-anchor="middle">Chainage (km)</text>')
    o.append(f'<text class="ax" transform="translate(22,{(mt+H-mb)/2}) rotate(-90)" text-anchor="middle">Elevation (m)</text>')
    for i, (n, d) in enumerate(P.items()):
        dd = d.iloc[::8]; last = d.iloc[-1]
        pts = ' '.join(f'{X(a):.1f},{Y(b):.1f}' for a, b in zip(dd.chainage_km, dd.z_analysis_m))
        pts += f' {X(last.chainage_km):.1f},{Y(last.z_analysis_m):.1f}'
        delay = i * 0.45
        o.append(f'<polyline class="p" pathLength="1" points="{pts}" stroke="{COL[n]}" style="animation-delay:{delay:.2f}s"/>')
        for _, r in ST[(ST.river == n) & (ST.category == 'KT weir')].iterrows():
            x, y = X(r.chainage_km), Y(r.z_profile_m)
            o.append(f'<path class="w" d="M{x:.1f},{y-7:.1f} l4.5,7.5 h-9z" fill="#222" stroke="#fff" stroke-width=".8" '
                     f'style="animation-delay:{delay+3.0:.2f}s"/>')
        ly = mt + 20 + i * 26
        o.append(f'<g class="lg" style="animation-delay:{delay:.2f}s"><line x1="{W-mr+25}" x2="{W-mr+55}" y1="{ly}" y2="{ly}" '
                 f'stroke="{COL[n]}" stroke-width="3"/><text x="{W-mr+63}" y="{ly+5}">{n}</text></g>')
    yb = mt + 20 + 7 * 26 + 20
    o.append(f'<text x="{W-mr+25}" y="{yb}" style="font-size:12px;fill:#666">Data: FABDEM 30 m DEM</text>'
             f'<text x="{W-mr+25}" y="{yb+16}" style="font-size:12px;fill:#666">(CC BY-NC-SA 4.0), project KML</text>'
             f'<text x="{W-mr+25}" y="{yb+32}" style="font-size:12px;fill:#666">© Satwik K Udupi</text>')
    o.append('</svg>')
    open(path, 'w').write('\n'.join(o))


def basin_svg(path='assets/animated_basin_flow.svg'):
    g = json.load(open('data/gis/river_centreline_cartographic_EPSG4326.geojson'))
    allc = np.vstack([np.array(f['geometry']['coordinates']) for f in g['features']])
    lo0 = min(allc[:, 0].min(), DAMS.lon.min()) - 0.02; lo1 = max(allc[:, 0].max(), DAMS.lon.max()) + 0.02
    la0 = min(allc[:, 1].min(), DAMS.lat.min()) - 0.02; la1 = max(allc[:, 1].max(), DAMS.lat.max()) + 0.02
    k = math.cos(math.radians(16.6)); W, H, m, top, legw = 1200, 720, 40, 80, 290
    s = min((W - 2 * m - legw) / ((lo1 - lo0) * k), (H - top - m) / (la1 - la0))
    P = lambda lo, la: (m + (lo - lo0) * k * s, top + (la1 - la) * s)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" font-family="{FONT}">',
         '<style>.bg{fill:#fbfaf6}.t{fill:#1e1e1e;font-size:22px;font-weight:bold}.st{fill:#555;font-size:14px;font-style:italic}'
         '.base{fill:none;stroke-linecap:round;stroke-linejoin:round;opacity:.35}'
         '.flow{fill:none;stroke-linecap:round;stroke-dasharray:7 14;animation:flow 1.6s linear infinite}'
         '.dam{animation:pulse 2.4s ease-in-out infinite}'
         '.kt{fill:#222;stroke:#fff;stroke-width:.6}.lb{font-size:13px;fill:#222}.lg{font-size:14px;fill:#222}'
         '@keyframes flow{to{stroke-dashoffset:-21}}@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}</style>',
         f'<rect class="bg" width="{W}" height="{H}" rx="10"/>',
         f'<text class="t" x="{m}" y="36">Panchganga River system: from the Sahyadri dams to the Krishna</text>',
         f'<text class="st" x="{m}" y="58">Animated dashes run downstream along the study rivers; diamonds = dams, triangles = KT weirs</text>']
    for f in sorted(g['features'], key=lambda f: -f['properties']['river_no']):
        c = np.array(f['geometry']['coordinates'])[::3]
        pts = ' '.join('%.1f,%.1f' % P(a, b) for a, b in c)
        col = f['properties']['color']; w = 4.2 if f['properties']['river_no'] == 1 else 2.8
        o.append(f'<polyline class="base" points="{pts}" stroke="{col}" stroke-width="{w+2}"/>')
        o.append(f'<polyline class="flow" points="{pts}" stroke="{col}" stroke-width="{w}"/>')
    for _, r in ST[ST.category == 'KT weir'].iterrows():
        x, y = P(r.lon, r.lat); o.append(f'<path class="kt" d="M{x:.1f},{y-5:.1f} l3.5,6 h-7z"/>')
    for _, r in DAMS.iterrows():
        x, y = P(r.lon, r.lat); named = not r['name'].startswith('Unnamed')
        o.append(f'<rect class="dam" x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10" transform="rotate(45 {x:.1f} {y:.1f})" '
                 f'fill="{"#7a3b10" if named else "#fff"}" stroke="#7a3b10" stroke-width="1.4"/>')
        if named and not r['name'].startswith('Radhanagari Dam,'):
            o.append(f'<text class="lb" x="{x+9:.1f}" y="{y+4:.1f}" stroke="#fbfaf6" stroke-width="3" paint-order="stroke">'
                     f'{r["name"].split(" (")[0]}</text>')
    for nm, lo, la, dx, dy, anc in [('Kolhapur', 74.2333, 16.6917, 6, 14, 'start'), ('Prayag Sangam', 74.17583, 16.73444, -6, -8, 'end'),
                                    ('Ichalkaranji', 74.47, 16.70, 6, -6, 'start'), ('Kurundwad (Krishna)', 74.5918, 16.6916, 0, 22, 'middle')]:
        x, y = P(lo, la)
        o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#444"/><text class="lb" x="{x+dx:.1f}" y="{y+dy:.1f}" '
                 f'text-anchor="{anc}" font-style="italic" stroke="#fbfaf6" stroke-width="3" paint-order="stroke">{nm}</text>')
    lx = W - legw + 20
    for i, f in enumerate(sorted(g['features'], key=lambda f: f['properties']['river_no'])):
        p = f['properties']; y = top + 30 + i * 26
        o.append(f'<line x1="{lx}" x2="{lx+30}" y1="{y}" y2="{y}" stroke="{p["color"]}" stroke-width="3.5"/>'
                 f'<text class="lg" x="{lx+38}" y="{y+5}">{p["river"]} ({p["length_km"]:.1f} km)</text>')
    y = top + 30 + 7 * 26 + 20
    o.append(f'<rect x="{lx+10}" y="{y-6}" width="10" height="10" transform="rotate(45 {lx+15} {y-1})" fill="#7a3b10"/>'
             f'<text class="lg" x="{lx+38}" y="{y+4}">Dam (named)</text>')
    o.append(f'<rect x="{lx+10}" y="{y+20}" width="10" height="10" transform="rotate(45 {lx+15} {y+25})" fill="#fff" stroke="#7a3b10" '
             f'stroke-width="1.4"/><text class="lg" x="{lx+38}" y="{y+30}">Dam (name under review)</text>')
    o.append(f'<path class="kt" d="M{lx+15},{y+46} l4,7 h-8z"/><text class="lg" x="{lx+38}" y="{y+56}">KT weir</text>')
    o.append(f'<text x="{lx}" y="{H-40}" style="font-size:12px;fill:#666">Rivers: project KML · OSM © contributors</text>'
             f'<text x="{lx}" y="{H-24}" style="font-size:12px;fill:#666">© Satwik K Udupi · DST–SERB project</text>')
    o.append('</svg>')
    open(path, 'w').write('\n'.join(o))


if __name__ == '__main__':
    profiles_svg(); basin_svg(); print('SVGs written to assets/')
