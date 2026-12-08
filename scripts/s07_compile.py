"""s07_compile.py - compile the A3 atlas PDF (cover, contents, all figures in order) and rasterise pages for layout inspection."""
import os, sys, glob, subprocess, pickle
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from style import *
from pypdf import PdfWriter, PdfReader

O = D
ORDER = [(f"{O['cons']}/Basin_river_index_map.pdf", '', 'Panchganga River Basin — study rivers')]
ORDER += [(f"{O['cons']}/{f}.pdf", '', t) for f, t in [
    ('All_river_profiles_aligned_panels', 'Longitudinal profiles — all study rivers'),
    ('Network_long_profile_distance_from_mouth', 'Network longitudinal profile (distance from Krishna confluence)'),
    ('River_statistical_comparison', 'River-wise statistical comparison'),
    ('Reach_wise_gradient_matrix', 'Reach-wise longitudinal gradient')]]
for r in RIVERS:
    ORDER.append((f"{O['ind']}/{r['folder']}/{r['stem']}_longitudinal_profile.pdf", '', f"Longitudinal profile — {r['name']}"))
for r in RIVERS:
    ORDER.append((f"{O['ind']}/{r['folder']}/{r['stem']}_statistical_analysis.pdf", '', f"Statistical analysis — {r['name']}"))
ORDER += [(f"{O['atlas']}/KT_weir_distribution_map.pdf", '', 'Distribution of KT weirs'),
          (f"{O['atlas']}/Bridge_distribution_map.pdf", '', 'Distribution of bridges'),
          (f"{O['atlas']}/Dams_and_other_structures_map.pdf", '', 'Dams and other hydraulic structures'),
          (f"{O['atlas']}/Integrated_hydraulic_structures_map.pdf", '', 'Integrated hydraulic structure map')]
for r in RIVERS:
    ORDER.append((f"{O['atlas']}/{r['stem']}_structure_map.pdf", '', f"Hydraulic structures — {r['name']}"))


def cover_and_contents():
    fig = plt.figure(figsize=A3); neatline(fig)
    fig.text(0.07, 0.80, 'PANCHGANGA RIVER BASIN', fontsize=34, fontweight='bold', color=INK)
    fig.text(0.07, 0.73, 'Longitudinal Profile and Hydraulic Structures Atlas', fontsize=26, color=INK)
    fig.text(0.07, 0.685, 'Kolhapur District, Maharashtra — seven study rivers: Panchganga, Kasari, Bhogavati, Dhamani, Kumbhi, Tulasi, Jayanti Nala',
             fontsize=13, style='italic', color=INK2)
    for i, r in enumerate(RIVERS):
        fig.add_artist(Line2D([0.07, 0.11], [0.60 - i * 0.03] * 2, transform=fig.transFigure, color=r['color'], lw=3.5))
        fig.text(0.12, 0.60 - i * 0.03, f"{r['no']:02d}  {r['name']}", fontsize=12, va='center', color=INK)
    txt = ("DEM-derived longitudinal terrain profiles (FABDEM, EGM2008 vertical reference), verified structure-to-river assignment, "
           "KT weir, bridge and dam inventories, and cartographic atlas. Elevations are not surveyed bed levels; hydraulic effects "
           "(backwater, storage) are not modelled. See 01_DATA_AUDIT for the audit, validation register and Before-and-After QC Report.")
    import textwrap
    fig.text(0.07, 0.33, "\n".join(textwrap.wrap(txt, 120)), fontsize=11, color=INK2, va='top', linespacing=1.5)
    fig.text(0.07, 0.10, f"Prepared November 2026 · {CRS_TEXT} · Map data {OSM_CREDIT} · {DEM_CREDIT}", fontsize=8.5, color=INK3)
    fig.savefig(SCRATCH + '/cover.pdf'); plt.close(fig)
    fig = plt.figure(figsize=A3); neatline(fig)
    fig.text(0.07, 0.92, 'Contents', fontsize=22, fontweight='bold', color=INK)
    y = 0.86; col = 0
    for k, (_, n, t) in enumerate(ORDER):
        x = 0.07 + col * 0.45
        fig.text(x, y, t, fontsize=10.5, color=INK, va='top')
        fig.text(x + 0.40, y, f"p. {k + 3}", fontsize=10.5, color=INK2, va='top', ha='right')
        y -= 0.033
        if y < 0.12: y = 0.86; col += 1
    fig.savefig(SCRATCH + '/contents.pdf'); plt.close(fig)


if __name__ == '__main__':
    cover_and_contents()
    w = PdfWriter()
    for f in [SCRATCH + '/cover.pdf', SCRATCH + '/contents.pdf'] + [o[0] for o in ORDER]:
        assert os.path.exists(f), f
        for p in PdfReader(f).pages: w.add_page(p)
    w.add_metadata({'/Title': 'Panchganga River Basin Longitudinal Profile and Hydraulic Structures Atlas', '/Subject': 'DEM-derived L-sections and hydraulic structure atlas',
                    '/Keywords': 'Panchganga, Kolhapur, KT weir, longitudinal profile, FABDEM, OSM'})
    out = f"{D['exp']}/Panchganga_River_Basin_Atlas_A3.pdf"
    with open(out, 'wb') as fh: w.write(fh)
    n = len(PdfReader(out).pages)
    os.makedirs(SCRATCH + '/pages', exist_ok=True)
    for f in glob.glob(SCRATCH + '/pages/*'): os.remove(f)
    subprocess.run(['pdftoppm', '-r', '45', '-png', out, SCRATCH + '/pages/p'], check=True)
    # page-size and font embedding checks
    rd = PdfReader(out)
    sizes = {(round(float(p.mediabox.width) / 72 * 25.4), round(float(p.mediabox.height) / 72 * 25.4)) for p in rd.pages}
    fonts = set()
    for p in rd.pages:
        res = p.get('/Resources') or {}
        for fk, fo in (res.get('/Font') or {}).items():
            fo = fo.get_object(); fonts.add((str(fo.get('/BaseFont')), '/FontFile2' in str(fo.get('/FontDescriptor', {}).get_object() if fo.get('/FontDescriptor') else '')))
    print('pages', n, 'sizes(mm)', sizes); print('fonts', fonts)
    # contact sheets
    from PIL import Image
    ims = sorted(glob.glob(SCRATCH + '/pages/*.png'))
    th = [Image.open(i) for i in ims]; W_, H_ = th[0].size
    per = 12
    for s in range(0, len(th), per):
        sheet = Image.new('RGB', (4 * W_, 3 * H_), 'white')
        for k, im in enumerate(th[s:s + per]): sheet.paste(im, ((k % 4) * W_, (k // 4) * H_))
        sheet.save(f"{D['audit']}/QC_evidence/E07_atlas_pages_{s // per + 1}.png")
    print(len(th), 'page images')
