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

## License

Copyright (C) 2026 Stellar Blue Aviation, LLC ([stellarblueaero.com](https://stellarblueaero.com)).

This code is free software: you can redistribute it and/or modify it under the terms of the GNU Lesser General
Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option)
any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See [COPYING.LESSER](COPYING.LESSER) and
[COPYING](COPYING) for the full terms.

The chart itself is the FAA's: a U.S. government work, not covered by this license.
