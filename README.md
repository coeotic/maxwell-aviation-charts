# Maxwell Aviation chart tiles

Map tiles of the FAA **Seattle Terminal Area Chart** around Bremerton National Airport (KPWT), for the map on
the Maxwell Aviation contact page. **Not for navigation.**

- Built straight from the FAA's 300-dpi GeoTIFF (`tools/build_tac.py`): the chart's colours are expanded first,
  then each zoom level is resampled once, which keeps lines and lettering sharper than the FAA's own tile
  service (that one stops at zoom 12).
- Zoom 10–14, a 30 km square centred on Maxwell Aviation, as standard `{z}/{x}/{y}.webp` tiles, so they line up
  with OpenStreetMap, Google and Apple maps. Outside that square the site falls back to the FAA's tiles.
- `.github/workflows/tac.yml` checks daily and rebuilds when a new 56-day edition takes effect, then publishes
  to GitHub Pages. `tac/edition.json` says which edition is live.

Chart source: FAA Aeronautical Information Services, https://www.faa.gov/air_traffic/flight_info/aeronav/digital_products/vfr/
