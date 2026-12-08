"""
gislib.py - minimal, dependency-light GIS toolkit for the Panchganga River Basin Atlas.

Written because the processing environment has no GDAL/GeoPandas/Shapely/PyProj stack.
Only numpy, lxml, sqlite3 and Pillow are required.

Contents
  * WGS84 <-> UTM (Transverse Mercator, Krueger 6th-order series after Karney 2011);
    sub-millimetre agreement with PROJ for EPSG:32643 within the zone.
  * Readers: ESRI Shapefile (+DBF), OGC GeoPackage (GPB header + WKB), KML (2.2).
  * GeoTIFF (north-up, EPSG:4326) reader + bilinear / nearest sampling.
  * Polyline utilities: length, chainage, interpolate, point projection, segment intersection.
"""
from __future__ import annotations
import math, struct, sqlite3, json
import numpy as np

# ---------------------------------------------------------------------------
# 1. Transverse Mercator (UTM) - Karney (2011) Krueger series, n^6
# ---------------------------------------------------------------------------
_A = 6378137.0
_F = 1 / 298.257223563
_N = _F / (2 - _F)
_n = _N
_AA = _A / (1 + _n) * (1 + _n**2 / 4 + _n**4 / 64 + _n**6 / 256)
_alpha = [None,
          _n/2 - 2*_n**2/3 + 5*_n**3/16 + 41*_n**4/180 - 127*_n**5/288 + 7891*_n**6/37800,
          13*_n**2/48 - 3*_n**3/5 + 557*_n**4/1440 + 281*_n**5/630 - 1983433*_n**6/1935360,
          61*_n**3/240 - 103*_n**4/140 + 15061*_n**5/26880 + 167603*_n**6/181440,
          49561*_n**4/161280 - 179*_n**5/168 + 6601661*_n**6/7257600,
          34729*_n**5/80640 - 3418889*_n**6/1995840,
          212378941*_n**6/319334400]
_beta = [None,
         _n/2 - 2*_n**2/3 + 37*_n**3/96 - _n**4/360 - 81*_n**5/512 + 96199*_n**6/604800,
         _n**2/48 + _n**3/15 - 437*_n**4/1440 + 46*_n**5/105 - 1118711*_n**6/3870720,
         17*_n**3/480 - 37*_n**4/840 - 209*_n**5/4480 + 5569*_n**6/90720,
         4397*_n**4/161280 - 11*_n**5/504 - 830251*_n**6/7257600,
         4583*_n**5/161280 - 108847*_n**6/3991680,
         20648693*_n**6/638668800]
_E = math.sqrt(_F * (2 - _F))
K0, FE, FN = 0.9996, 500000.0, 0.0
LON0_Z43 = math.radians(75.0)


def ll_to_utm(lon, lat, lon0=LON0_Z43):
    lon = np.radians(np.asarray(lon, float)); lat = np.radians(np.asarray(lat, float))
    t = np.sinh(np.arctanh(np.sin(lat)) - _E * np.arctanh(_E * np.sin(lat)))
    dl = lon - lon0
    xi_p = np.arctan2(t, np.cos(dl)); eta_p = np.arctanh(np.sin(dl) / np.sqrt(1 + t**2))
    xi, eta = xi_p.copy(), eta_p.copy()
    for j in range(1, 7):
        xi += _alpha[j] * np.sin(2*j*xi_p) * np.cosh(2*j*eta_p)
        eta += _alpha[j] * np.cos(2*j*xi_p) * np.sinh(2*j*eta_p)
    return FE + K0 * _AA * eta, FN + K0 * _AA * xi


def utm_to_ll(x, y, lon0=LON0_Z43):
    x = np.asarray(x, float); y = np.asarray(y, float)
    xi = (y - FN) / (K0 * _AA); eta = (x - FE) / (K0 * _AA)
    xi_p, eta_p = xi.copy(), eta.copy()
    for j in range(1, 7):
        xi_p -= _beta[j] * np.sin(2*j*xi) * np.cosh(2*j*eta)
        eta_p -= _beta[j] * np.cos(2*j*xi) * np.sinh(2*j*eta)
    tau_p = np.sin(xi_p) / np.sqrt(np.sinh(eta_p)**2 + np.cos(xi_p)**2)
    lon = lon0 + np.arctan2(np.sinh(eta_p), np.cos(xi_p))
    tau = tau_p.copy()
    for _ in range(6):  # Newton iteration for conformal -> geodetic latitude
        s = np.sinh(_E * np.arctanh(_E * tau / np.sqrt(1 + tau**2)))
        tp = tau * np.sqrt(1 + s**2) - s * np.sqrt(1 + tau**2)
        dtau = (tau_p - tp) / np.sqrt(1 + tp**2) * (1 + (1 - _E**2) * tau**2) / ((1 - _E**2) * np.sqrt(1 + tau**2))
        tau += dtau
    return np.degrees(lon), np.degrees(np.arctan(tau))


# ---------------------------------------------------------------------------
# 2. WKB / GeoPackage
# ---------------------------------------------------------------------------
def _wkb(buf, off=0):
    bo = '<' if buf[off] == 1 else '>'
    (gt,) = struct.unpack_from(bo + 'I', buf, off + 1); off += 5
    has_z = bool(gt & 0x80000000) or (1000 <= (gt & 0xFFFF) < 2000) or (3000 <= (gt & 0xFFFF) < 4000)
    has_m = bool(gt & 0x40000000) or (2000 <= (gt & 0xFFFF) < 4000)
    base = (gt & 0xFFFF) % 1000
    dim = 2 + has_z + has_m

    def pts(o):
        (n,) = struct.unpack_from(bo + 'I', buf, o); o += 4
        a = np.frombuffer(buf, dtype=bo + 'f8', count=n * dim, offset=o).reshape(n, dim)[:, :2].copy()
        return a, o + n * dim * 8
    if base == 1:
        a = np.frombuffer(buf, dtype=bo + 'f8', count=dim, offset=off)[:2].copy()
        return ('Point', a), off + dim * 8
    if base == 2:
        a, off = pts(off); return ('LineString', a), off
    if base == 3:
        (nr,) = struct.unpack_from(bo + 'I', buf, off); off += 4; rings = []
        for _ in range(nr):
            a, off = pts(off); rings.append(a)
        return ('Polygon', rings), off
    if base in (4, 5, 6, 7):
        (ng,) = struct.unpack_from(bo + 'I', buf, off); off += 4; parts = []
        for _ in range(ng):
            g, off = _wkb(buf, off); parts.append(g)
        name = {4: 'MultiPoint', 5: 'MultiLineString', 6: 'MultiPolygon', 7: 'GeometryCollection'}[base]
        return (name, parts), off
    raise ValueError(f'WKB type {gt} unsupported')


def gpb_to_geom(blob):
    if blob is None:
        return None
    b = bytes(blob)
    assert b[:2] == b'GP'
    flags = b[3]
    env = (flags >> 1) & 0x07
    elen = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[env]
    return _wkb(b, 8 + elen)[0]


def read_gpkg(path, table):
    con = sqlite3.connect(path)
    gcol = con.execute("select column_name from gpkg_geometry_columns where table_name=?", (table,)).fetchone()
    cols = [c[1] for c in con.execute(f'pragma table_info("{table}")')]
    rows = con.execute(f'select * from "{table}"').fetchall()
    con.close()
    out = []
    for r in rows:
        d = dict(zip(cols, r))
        if gcol:
            d['geometry'] = gpb_to_geom(d.pop(gcol[0]))
        out.append(d)
    return out


def gpkg_layers(path):
    con = sqlite3.connect(path)
    r = con.execute("select c.table_name, c.data_type, c.srs_id, g.geometry_type_name from gpkg_contents c "
                    "left join gpkg_geometry_columns g on c.table_name=g.table_name").fetchall()
    con.close()
    return r


# ---------------------------------------------------------------------------
# 3. Shapefile + DBF
# ---------------------------------------------------------------------------
def read_dbf(path):
    with open(path, 'rb') as f:
        b = f.read()
    n, hlen, rlen = struct.unpack_from('<IHH', b, 4)
    fields = []; o = 32
    while b[o] != 0x0D:
        name = b[o:o+11].split(b'\x00')[0].decode('latin1')
        ftype = chr(b[o+11]); flen = b[o+16]; fdec = b[o+17]
        fields.append((name, ftype, flen, fdec)); o += 32
    recs = []
    for i in range(n):
        s = hlen + i * rlen
        if b[s:s+1] == b'*':
            continue
        p = s + 1; rec = {}
        for name, ft, fl, fd in fields:
            raw = b[p:p+fl]; p += fl
            txt = raw.decode('utf-8', errors='replace').strip()
            if ft in 'NF':
                try:
                    rec[name] = float(txt) if (fd or '.' in txt) else int(txt)
                except ValueError:
                    rec[name] = None
            else:
                rec[name] = txt
        recs.append(rec)
    return fields, recs


def read_shp(path_noext):
    with open(path_noext + '.shp', 'rb') as f:
        b = f.read()
    (stype,) = struct.unpack_from('<i', b, 32)
    bbox = struct.unpack_from('<4d', b, 36)
    geoms = []; o = 100
    while o < len(b):
        _, clen = struct.unpack_from('>ii', b, o); o += 8
        rec = b[o:o + clen * 2]; o += clen * 2
        (t,) = struct.unpack_from('<i', rec, 0)
        if t == 0:
            geoms.append(None); continue
        base = t % 10
        if base == 1:
            geoms.append(('Point', np.array(struct.unpack_from('<2d', rec, 4))))
        elif base in (3, 5):
            nparts, npts = struct.unpack_from('<ii', rec, 36)
            parts = list(struct.unpack_from(f'<{nparts}i', rec, 44)) + [npts]
            xy = np.frombuffer(rec, '<f8', npts * 2, 44 + 4 * nparts).reshape(npts, 2).copy()
            segs = [xy[parts[k]:parts[k+1]] for k in range(nparts)]
            geoms.append(('Polygon' if base == 5 else 'MultiLineString', segs))
        elif base == 8:
            (npts,) = struct.unpack_from('<i', rec, 36)
            geoms.append(('MultiPoint', np.frombuffer(rec, '<f8', npts*2, 40).reshape(npts, 2).copy()))
    fields, recs = read_dbf(path_noext + '.dbf')
    prj = open(path_noext + '.prj').read() if __import__('os').path.exists(path_noext + '.prj') else ''
    return dict(shape_type=stype, bbox=bbox, geoms=geoms, fields=fields, records=recs, prj=prj)


# ---------------------------------------------------------------------------
# 4. KML
# ---------------------------------------------------------------------------
def read_kml(path):
    """Return list of dicts: name, folders (top->deep), geom_type, coords (lon,lat ndarray), ext_data."""
    from lxml import etree
    root = etree.parse(path).getroot()
    out = []

    def coords(el):
        c = el.find('{*}coordinates')
        if c is None or not c.text:
            return None
        pts = [tuple(map(float, t.split(',')[:2])) for t in c.text.split() if ',' in t]
        return np.array(pts)

    def walk(node, path):
        for ch in node:
            tag = etree.QName(ch).localname
            if tag in ('Document', 'Folder'):
                nm = ch.findtext('{*}name')
                walk(ch, path + ([nm.strip()] if nm else []))
            elif tag == 'Placemark':
                nm = (ch.findtext('{*}name') or '').strip()
                ext = {d.get('name'): (d.findtext('{*}value') or d.text or '').strip()
                       for d in ch.iter('{*}Data', '{*}SimpleData')}
                for g in ch.iter('{*}Point', '{*}LineString', '{*}Polygon'):
                    gt = etree.QName(g).localname
                    c = coords(g) if gt != 'Polygon' else coords(g.find('.//{*}outerBoundaryIs/{*}LinearRing'))
                    out.append(dict(name=nm, folders=path, geom_type=gt, coords=c, ext=ext))
    walk(root, [])
    return out


# ---------------------------------------------------------------------------
# 5. GeoTIFF (north-up, geographic) reader + sampler
# ---------------------------------------------------------------------------
class DEM:
    def __init__(self, path):
        import tifffile
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        with tifffile.TiffFile(path) as t:
            p = t.pages[0]
            self.scale = p.tags['ModelPixelScaleTag'].value
            self.tie = p.tags['ModelTiepointTag'].value
            self.geokeys = p.tags['GeoKeyDirectoryTag'].value
            nd = p.tags.get('GDAL_NODATA')
            self.nodata = float(nd.value) if nd is not None else None
            self.dtype = str(p.dtype); self.compression = str(p.compression)
        self.a = np.array(Image.open(path), dtype='float64')
        if self.nodata is not None:
            self.a[self.a == self.nodata] = np.nan
        self.dx, self.dy = self.scale[0], self.scale[1]
        self.x0, self.y0 = self.tie[3], self.tie[4]  # upper-left corner of UL pixel
        self.nrows, self.ncols = self.a.shape
        # GeoKey 1025 (RasterType): 1 = PixelIsArea
        gk = self.geokeys
        keys = {gk[i]: gk[i+3] for i in range(4, len(gk), 4)}
        self.raster_type = keys.get(1025, 1)
        self.epsg = keys.get(2048) or keys.get(3072)

    @property
    def extent(self):
        return (self.x0, self.x0 + self.ncols * self.dx, self.y0 - self.nrows * self.dy, self.y0)

    def sample(self, lon, lat, method='bilinear'):
        lon = np.asarray(lon, float); lat = np.asarray(lat, float)
        c = (lon - self.x0) / self.dx - 0.5   # pixel-centre coordinates
        r = (self.y0 - lat) / self.dy - 0.5
        if method == 'nearest':
            ri = np.rint(r).astype(int); ci = np.rint(c).astype(int)
            ok = (ri >= 0) & (ri < self.nrows) & (ci >= 0) & (ci < self.ncols)
            out = np.full(lon.shape, np.nan); out[ok] = self.a[ri[ok], ci[ok]]
            return out
        r0 = np.floor(r).astype(int); c0 = np.floor(c).astype(int)
        fr = r - r0; fc = c - c0
        out = np.full(lon.shape, np.nan)
        ok = (r0 >= 0) & (r0 < self.nrows - 1) & (c0 >= 0) & (c0 < self.ncols - 1)
        R, C, FR, FC = r0[ok], c0[ok], fr[ok], fc[ok]
        a = self.a
        v = (a[R, C] * (1-FR) * (1-FC) + a[R, C+1] * (1-FR) * FC + a[R+1, C] * FR * (1-FC) + a[R+1, C+1] * FR * FC)
        out[ok] = v
        return out

    def window_min(self, lon, lat, radius_px=1):
        """Minimum DEM value in a (2r+1)^2 window around each point (thalweg proxy)."""
        lon = np.asarray(lon, float); lat = np.asarray(lat, float)
        ci = np.rint((lon - self.x0) / self.dx - 0.5).astype(int)
        ri = np.rint((self.y0 - lat) / self.dy - 0.5).astype(int)
        out = np.full(lon.shape, np.nan)
        for k in range(len(lon)):
            r0, r1 = max(ri[k]-radius_px, 0), min(ri[k]+radius_px+1, self.nrows)
            c0, c1 = max(ci[k]-radius_px, 0), min(ci[k]+radius_px+1, self.ncols)
            w = self.a[r0:r1, c0:c1]
            if w.size and np.isfinite(w).any():
                out[k] = np.nanmin(w)
        return out


# ---------------------------------------------------------------------------
# 6. Polyline utilities (projected metres)
# ---------------------------------------------------------------------------
def cumlen(xy):
    d = np.hypot(np.diff(xy[:, 0]), np.diff(xy[:, 1]))
    return np.concatenate([[0.0], np.cumsum(d)])


def interpolate(xy, cl, s):
    s = np.asarray(s, float)
    return np.column_stack([np.interp(s, cl, xy[:, 0]), np.interp(s, cl, xy[:, 1])])


def project_point(xy, cl, p):
    """Return (chainage_m, distance_m, foot_xy) of point p onto polyline xy."""
    a = xy[:-1]; b = xy[1:]; ab = b - a
    L2 = (ab**2).sum(1); L2[L2 == 0] = 1e-12
    t = np.clip(((p - a) * ab).sum(1) / L2, 0, 1)
    foot = a + ab * t[:, None]
    d = np.hypot(*(foot - p).T)
    k = int(np.argmin(d))
    return cl[k] + t[k] * math.sqrt(L2[k]), float(d[k]), foot[k]


def segment_intersections(xy, cl, p1, p2):
    """Intersections of segment p1-p2 with polyline xy. Returns list of (chainage_m, point_xy, t_on_segment)."""
    a = xy[:-1]; b = xy[1:]
    r = b - a; s = p2 - p1
    den = r[:, 0]*s[1] - r[:, 1]*s[0]
    qp = p1 - a
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (qp[:, 0]*s[1] - qp[:, 1]*s[0]) / den
        u = (qp[:, 0]*r[:, 1] - qp[:, 1]*r[:, 0]) / den
    ok = (den != 0) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
    res = []
    for k in np.where(ok)[0]:
        pt = a[k] + t[k]*r[k]
        res.append((cl[k] + t[k]*np.hypot(*r[k]), pt, float(u[k])))
    return res


def polygon_area(ring):
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def point_in_polygon(px, py, ring):
    x, y = ring[:, 0], ring[:, 1]
    inside = np.zeros(np.shape(px), bool)
    px = np.asarray(px); py = np.asarray(py)
    j = len(x) - 1
    for i in range(len(x)):
        cond = ((y[i] > py) != (y[j] > py)) & (px < (x[j]-x[i])*(py-y[i])/((y[j]-y[i]) + 1e-300) + x[i])
        inside ^= cond; j = i
    return inside


def geom_coords(g):
    """Flatten any geometry tuple to an (n,2) array."""
    t, c = g
    if t == 'Point':
        return np.atleast_2d(c)
    if t in ('LineString', 'MultiPoint'):
        return np.asarray(c)
    if t in ('Polygon', 'MultiLineString', 'MultiPolygon', 'GeometryCollection'):
        return np.vstack([geom_coords(p) if isinstance(p, tuple) else np.asarray(p) for p in c])
    raise ValueError(t)


# ---------------------------------------------------------------------------
# 7. Writers: GeoPackage (OGC 1.2) and GeoJSON
# ---------------------------------------------------------------------------
_WKT = {
    4326: 'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4326"]]',
    32643: 'PROJCS["WGS 84 / UTM zone 43N",GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563,AUTHORITY["EPSG","7030"]],AUTHORITY["EPSG","6326"]],PRIMEM["Greenwich",0,AUTHORITY["EPSG","8901"]],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","4326"]],PROJECTION["Transverse_Mercator"],PARAMETER["latitude_of_origin",0],PARAMETER["central_meridian",75],PARAMETER["scale_factor",0.9996],PARAMETER["false_easting",500000],PARAMETER["false_northing",0],UNIT["metre",1,AUTHORITY["EPSG","9001"]],AXIS["Easting",EAST],AXIS["Northing",NORTH],AUTHORITY["EPSG","32643"]]'}


def _to_wkb(gtype, c):
    if gtype == 'Point':
        return struct.pack('<BI2d', 1, 1, *np.asarray(c, float)[:2])
    if gtype == 'LineString':
        a = np.asarray(c, float)
        return struct.pack('<BII', 1, 2, len(a)) + a[:, :2].astype('<f8').tobytes()
    if gtype == 'Polygon':
        out = struct.pack('<BII', 1, 3, len(c))
        for r in c:
            r = np.asarray(r, float); out += struct.pack('<I', len(r)) + r[:, :2].astype('<f8').tobytes()
        return out
    if gtype == 'MultiLineString':
        return struct.pack('<BII', 1, 5, len(c)) + b''.join(_to_wkb('LineString', p) for p in c)
    raise ValueError(gtype)


def _gpb(gtype, c, srs):
    xy = np.atleast_2d(np.vstack([np.atleast_2d(np.asarray(p, float)) for p in c]) if gtype in ('Polygon', 'MultiLineString') else np.atleast_2d(np.asarray(c, float)))
    env = struct.pack('<4d', xy[:, 0].min(), xy[:, 0].max(), xy[:, 1].min(), xy[:, 1].max())
    return b'GP' + bytes([0, 0b00000011]) + struct.pack('<i', srs) + env + _to_wkb(gtype, c)


def write_gpkg(path, layers):
    """layers: list of dict(name, gtype, srs, features=[dict(props..., _geom=coords)])"""
    import os
    if os.path.exists(path):
        os.remove(path)
    con = sqlite3.connect(path)
    con.execute("PRAGMA application_id = 1196444487"); con.execute("PRAGMA user_version = 10200")
    con.execute("CREATE TABLE gpkg_spatial_ref_sys (srs_name TEXT NOT NULL, srs_id INTEGER PRIMARY KEY, organization TEXT NOT NULL, organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT)")
    con.executemany("INSERT INTO gpkg_spatial_ref_sys VALUES (?,?,?,?,?,?)", [
        ('Undefined cartesian SRS', -1, 'NONE', -1, 'undefined', None), ('Undefined geographic SRS', 0, 'NONE', 0, 'undefined', None),
        ('WGS 84 geodetic', 4326, 'EPSG', 4326, _WKT[4326], None), ('WGS 84 / UTM zone 43N', 32643, 'EPSG', 32643, _WKT[32643], None)])
    con.execute("CREATE TABLE gpkg_contents (table_name TEXT NOT NULL PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT DEFAULT '', last_change DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')), min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER)")
    con.execute("CREATE TABLE gpkg_geometry_columns (table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, CONSTRAINT pk_geom_cols PRIMARY KEY (table_name, column_name))")
    for L in layers:
        feats = L['features']
        keys = [k for k in feats[0] if k != '_geom'] if feats else []
        def sqltype(k):
            vals = [f[k] for f in feats if f.get(k) is not None]
            if vals and all(isinstance(v, (bool, np.bool_)) for v in vals): return 'BOOLEAN'
            if vals and all(isinstance(v, (int, np.integer)) and not isinstance(v, bool) for v in vals): return 'INTEGER'
            if vals and all(isinstance(v, (int, float, np.integer, np.floating)) for v in vals): return 'REAL'
            return 'TEXT'
        cols = ", ".join(f'"{k}" {sqltype(k)}' for k in keys)
        con.execute(f'CREATE TABLE "{L["name"]}" (fid INTEGER PRIMARY KEY AUTOINCREMENT, geom {L["gtype"].upper()}{", " + cols if cols else ""})')
        allxy = []
        for f in feats:
            g = f['_geom']
            allxy.append(np.vstack(g) if L['gtype'] in ('Polygon', 'MultiLineString') else np.atleast_2d(g))
            vals = []
            for k in keys:
                v = f.get(k)
                if isinstance(v, (np.floating,)): v = None if np.isnan(v) else float(v)
                elif isinstance(v, float) and np.isnan(v): v = None
                elif isinstance(v, np.integer): v = int(v)
                elif isinstance(v, np.bool_): v = bool(v)
                vals.append(v)
            con.execute(f'INSERT INTO "{L["name"]}" (geom{"".join(", " + chr(34) + k + chr(34) for k in keys)}) VALUES (?{", ?" * len(keys)})',
                        [_gpb(L['gtype'], g, L['srs'])] + vals)
        a = np.vstack(allxy) if allxy else np.zeros((1, 2))
        con.execute("INSERT INTO gpkg_contents (table_name, data_type, identifier, description, min_x, min_y, max_x, max_y, srs_id) VALUES (?,?,?,?,?,?,?,?,?)",
                    (L['name'], 'features', L['name'], L.get('description', ''), *a.min(0), *a.max(0), L['srs']))
        con.execute("INSERT INTO gpkg_geometry_columns VALUES (?,?,?,?,0,0)", (L['name'], 'geom', L['gtype'].upper(), L['srs']))
    con.commit(); con.close()


def write_geojson(path, features, gtype, name=None):
    """features in EPSG:4326 lon/lat."""
    def geo(c):
        if gtype == 'Point': return dict(type='Point', coordinates=[round(float(c[0]), 7), round(float(c[1]), 7)])
        if gtype == 'LineString': return dict(type='LineString', coordinates=np.round(np.asarray(c), 7).tolist())
        if gtype == 'Polygon': return dict(type='Polygon', coordinates=[np.round(np.asarray(r), 7).tolist() for r in c])
    def clean(v):
        if isinstance(v, (np.floating, float)): return None if np.isnan(v) else round(float(v), 4)
        if isinstance(v, np.integer): return int(v)
        if isinstance(v, np.bool_): return bool(v)
        return v
    fc = dict(type='FeatureCollection', name=name, features=[dict(type='Feature', properties={k: clean(v) for k, v in f.items() if k != '_geom'}, geometry=geo(f['_geom'])) for f in features])
    json.dump(fc, open(path, 'w'), ensure_ascii=False)


def chaikin(xy, n=2):
    a = np.asarray(xy, float)
    for _ in range(n):
        q = 0.75 * a[:-1] + 0.25 * a[1:]; r = 0.25 * a[:-1] + 0.75 * a[1:]
        b = np.empty((2 * len(q), 2)); b[0::2] = q; b[1::2] = r
        a = np.vstack([a[:1], b, a[-1:]])
    return a


def douglas_peucker(xy, tol):
    xy = np.asarray(xy, float); keep = np.zeros(len(xy), bool); keep[[0, -1]] = True
    stack = [(0, len(xy) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1: continue
        a, b = xy[i], xy[j]; ab = b - a; L = np.hypot(*ab)
        seg = xy[i+1:j]
        d = np.abs(ab[0]*(seg[:, 1]-a[1]) - ab[1]*(seg[:, 0]-a[0])) / L if L > 0 else np.hypot(*(seg - a).T)
        k = int(np.argmax(d))
        if d[k] > tol:
            m = i + 1 + k; keep[m] = True; stack += [(i, m), (m, j)]
    return xy[keep]


def max_offset(a, b, step=20.0):
    """Approximate directed Hausdorff distance from line a to line b (metres)."""
    cl = cumlen(a); s = np.arange(0, cl[-1], step); pts = interpolate(a, cl, s)
    clb = cumlen(b)
    return max(project_point(b, clb, p)[1] for p in pts[::max(1, len(pts)//2000)])
