#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
# Copyright (C) 2026 Stellar Blue Aviation, LLC (https://stellarblueaero.com)
"""Build Web Mercator map tiles of the FAA Seattle Terminal Area Chart around Bremerton National (KPWT).

Straight from the FAA's 300-dpi GeoTIFF: the chart's colour palette is expanded to RGB first, then each zoom
level is resampled once (Lanczos) from the original, which keeps lines and lettering crisp. Tiles are the usual
XYZ scheme ({z}/{x}/{y}.webp, 256 px), so they line up with OpenStreetMap, Google and Apple maps.

  python tools/build_tac.py                       # find the current edition on faa.gov, download it, build ./site
  python tools/build_tac.py --zip Seattle_TAC.zip # build from a zip you already have
  python tools/build_tac.py --check               # print the current edition and exit
Not for navigation.
"""
import argparse, datetime as dt, io, json, math, os, re, sys, urllib.request, zipfile
import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from PIL import Image

CENTER = (47.493467, -122.7657845)   # Maxwell Aviation, KPWT
HALF_KM = 15                         # tiles cover a 30 km square around it
ZOOMS = range(10, 15)                # zoom 10-14; the FAA's own tile service fills in everything else
QUALITY = 82
FAA_PAGE = 'https://www.faa.gov/air_traffic/flight_info/aeronav/digital_products/vfr/'
ZIP_URL = 'https://aeronav.faa.gov/visual/{}/tac-files/Seattle_TAC.zip'
ANCHOR = dt.date(2026, 10, 29)       # a known edition date; editions follow every 56 days
R = 6378137.0
UA = {'User-Agent': 'Maxwell Aviation chart tiles (maxwell-aviation.com)'}

def current_edition(today=None):
    """The newest Seattle TAC edition already in effect: read from the FAA page, else from the 56-day cycle."""
    today = today or dt.date.today()
    dates = []
    try:
        html = urllib.request.urlopen(urllib.request.Request(FAA_PAGE, headers=UA), timeout=60).read().decode('utf-8', 'replace')
        for m in re.finditer(r'visual/(\d\d)-(\d\d)-(\d{4})/tac-files/Seattle_TAC\.zip', html):
            dates.append(dt.date(int(m.group(3)), int(m.group(1)), int(m.group(2))))
    except Exception as e:
        print('FAA page not read, using the 56-day cycle:', e, file=sys.stderr)
    dates = [d for d in dates if d <= today]
    if dates:
        return max(dates)
    return ANCHOR + dt.timedelta(days=56 * ((today - ANCHOR).days // 56))

def merc(lat, lng):
    return math.radians(lng) * R, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * R

def tile_range(z):
    """Tiles at zoom z that cover the square around CENTER."""
    cx, cy = merc(*CENTER)
    d = HALF_KM * 1000 / math.cos(math.radians(CENTER[0]))   # ground km -> Mercator metres
    n, world = 2 ** z, 2 * math.pi * R
    tx = lambda x: int((x + math.pi * R) / world * n)
    ty = lambda y: int((math.pi * R - y) / world * n)
    return tx(cx - d), tx(cx + d), ty(cy + d), ty(cy - d)

def build(tif_bytes, out, edition):
    with MemoryFile(tif_bytes) as mf, mf.open() as r:
        idx = r.read(1)
        lut = np.zeros((256, 3), np.uint8)
        for k, v in r.colormap(1).items():
            lut[k] = v[:3]
        rgb = lut[idx].transpose(2, 0, 1)
        count = 0
        for z in ZOOMS:
            x0, x1, y0, y1 = tile_range(z)
            n, world = 2 ** z, 2 * math.pi * R
            res = world / n / 256
            w, h = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
            tr = from_origin(-math.pi * R + x0 * 256 * res, math.pi * R - y0 * 256 * res, res, res)
            dst = np.zeros((3, h, w), np.uint8)
            for b in range(3):
                reproject(rgb[b], dst[b], src_transform=r.transform, src_crs=r.crs, dst_transform=tr,
                          dst_crs='EPSG:3857', resampling=Resampling.lanczos)
            img = Image.fromarray(dst.transpose(1, 2, 0))
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    tile = img.crop(((x - x0) * 256, (y - y0) * 256, (x - x0 + 1) * 256, (y - y0 + 1) * 256))
                    p = os.path.join(out, 'tac', str(z), str(x))
                    os.makedirs(p, exist_ok=True)
                    tile.save(os.path.join(p, f'{y}.webp'), 'WEBP', quality=QUALITY, method=6)
                    count += 1
    lat0, lng0 = CENTER
    dlat = HALF_KM / 111.32
    dlng = HALF_KM / (111.32 * math.cos(math.radians(lat0)))
    meta = {'chart': 'Seattle TAC', 'edition': edition, 'built': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
            'zooms': [min(ZOOMS), max(ZOOMS)], 'tiles': count,
            'bounds': [[round(lat0 - dlat, 5), round(lng0 - dlng, 5)], [round(lat0 + dlat, 5), round(lng0 + dlng, 5)]],
            'source': ZIP_URL.format(edition and dt.date.fromisoformat(edition).strftime('%m-%d-%Y')),
            'note': 'FAA Seattle Terminal Area Chart. Not for navigation.'}
    with open(os.path.join(out, 'tac', 'edition.json'), 'w') as f:
        json.dump(meta, f, indent=1)
    open(os.path.join(out, '.nojekyll'), 'w').close()
    return meta

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--zip', help='a Seattle_TAC.zip you already have')
    ap.add_argument('--edition', help='edition date YYYY-MM-DD (default: the current one)')
    ap.add_argument('--out', default='site')
    ap.add_argument('--check', action='store_true', help='print the current edition and exit')
    a = ap.parse_args()
    ed = dt.date.fromisoformat(a.edition) if a.edition else current_edition()
    if a.check:
        print(ed.isoformat()); return
    if a.zip:
        data = open(a.zip, 'rb').read()
    else:
        url = ZIP_URL.format(ed.strftime('%m-%d-%Y'))
        print('downloading', url)
        data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600).read()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        name = next(n for n in zf.namelist() if n.lower().endswith('seattle tac.tif'))
        tif = zf.read(name)
    print(json.dumps(build(tif, a.out, ed.isoformat())))

if __name__ == '__main__':
    main()
