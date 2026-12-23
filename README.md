# Santa Cruz Loam Report

A map of how wet the trail surface is, and how it should ride, for mountain bike
trails around Santa Cruz, California: Wilder Ranch, UCSC upper campus, Pogonip,
Empire Grade, Bonny Doon and Cotoni-Coast Dairies. It covers the last few days and
the next nine, hour by hour.

The whole app is one static file, `index.html`. There is no server, no account, no
API key and no tracking. Open the file in a browser, or host it anywhere that serves
static files (GitHub Pages works as is).

**This is a hobby model, not a trail-conditions report.** It has not been calibrated
against soil sensors. Check current conditions and closures with the land manager,
and stay off trails that are muddy when you get there, whatever the map says.

## What it shows

- **Map:** an 80 m grid colored by surface moisture or by ride quality (dusty, firm,
  hero dirt, soft and slick, muddy). Click anywhere for that spot's forecast.
- **Timeline:** drag or play through the past few days and the nine-day forecast.
- **Trails:** named trails, each sampled about every 40 m and shown as a colored
  bar from one end to the other, sorted with the best riding first.
- **Areas:** the same ranking for whole riding areas.

On a phone the map stays fixed and the lists sit in a panel that drags up and down.

## How it works

1. **Weather.** Hourly rain, temperature and evapotranspiration for eight points
   come from Open-Meteo: 60 days of history and a nine-day forecast.
2. **Rain gauges.** Daily totals from nearby CoCoRaHS and NOAA co-op gauges pull the
   model's past rain toward what was measured. Forecast rain is model output only.
3. **Terrain.** Elevation tiles give each cell its slope, aspect, winter sun, whether
   it sits in a hollow, and how much hillside drains through it.
4. **Soil and trees.** Each cell has its surveyed soil (USDA SSURGO) and tree canopy
   cover (NLCD). Both are embedded in the file.
5. **Water balance.** A two-layer model runs hourly per cell: rain soaks in, drains,
   evaporates and is taken up by roots. Sandy soils drain fast; clay loams stay wet.
6. **Named trails.** Each sample point on a named trail runs the model on its own.
   It starts from the grid cell under it, then its drainage is set from 3 m elevation
   data measured along the trail: how much hillside drains across that stretch, and
   whether the trail dips into a low spot. This picks out draws and run-outs that an
   80 m cell averages away, so a trail bar can be wetter than the map under it.
7. **Rating.** Moisture is turned into a ride rating using thresholds that depend on
   the soil. Wilder's gravel coastal terraces are treated as hardpack.

The "How this is modeled" section in the app says more, including the limits.

If the weather service cannot be reached, the app says so and offers a clearly
labelled demo with invented weather.

## Data sources and credit

| Data | Source | Loaded |
|---|---|---|
| Weather and forecast | [Open-Meteo](https://open-meteo.com/) (free for non-commercial use) | live |
| Rain gauges | [CoCoRaHS](https://www.cocorahs.org/), [NOAA RCC-ACIS](https://www.rcc-acis.org/) | live |
| Elevation | Mapzen terrain tiles on AWS | live |
| Fine elevation along named trails | [USGS 3DEP](https://www.usgs.gov/3d-elevation-program) elevation service, about 3 m | embedded |
| Basemap | USGS The National Map | live |
| Soil | USDA NRCS SSURGO, survey area CA087, via Soil Data Access | embedded |
| Tree canopy | NLCD 2021 Tree Canopy Cover (USFS), via MRLC | embedded |
| Trails | © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, ODbL | embedded |

Map drawing uses [Leaflet](https://leafletjs.com/). Fonts are Barlow, from Google Fonts.

Trail lines come from OpenStreetMap as mapped. Being listed here does not mean a
trail is legal or open to bikes.

## Rebuilding the embedded data

You only need this to add a trail or refresh the soil, canopy or trail data. The
scripts need Python 3 (plus `requests` for the soil download and `Pillow` for the
canopy image) and are run from the repository root.

### Add or change a named trail

1. Edit `DEFS` in `build/build_named.py`. Each entry is
   `(display name, area, [OpenStreetMap way names or way ids])`.
2. Run `python3 build/build_named.py`. It rewrites the `TRAILS` list in `index.html`
   and prints the length and sample count of each trail. It downloads 3 m elevation
   around each trail from the USGS (a few minutes the first time; cached in
   `build/data/dem/`, which is not committed) and measures the terrain along it with
   `build/terrain.py`.

To find a trail's OpenStreetMap name or id, tick "Every mapped trail" in the app's
map settings, zoom in, and click a line. The popup shows the name, the way id and a
ready-made `DEFS` line to copy. That overlay's data is `all-trails.js`, rebuilt with
`python3 build/build_all.py`.

The script joins the matching ways end to end and drops pieces more than 150 m from
the rest, so check the printed length against the real trail.

### Refresh the OpenStreetMap snapshot

`build/data/osm_trails.json.gz` holds every path and track in the map box. To
refresh it, run this Overpass query and gzip the result to that path:

```
[out:json][timeout:60];
way["highway"~"^(path|track|cycleway|bridleway)$"](36.945,-122.235,37.135,-122.02);
out geom qt;
```

Then run `build/build_named.py`. `build/build_trails.py` rebuilds the optional
"all bike-legal trails" overlay into `build/out/trails_embed.js`; paste its two
constants over `TRAILS_SINGLE` and `TRAILS_TRACK` in `index.html`.

### Refresh soil and canopy

1. `python3 build/fetch_soil.py` downloads the soil polygons and tables into
   `build/data/` (about 6 MB, not kept in git).
2. `build/data/tcc.tif` is the canopy image, from the MRLC WCS service: coverage
   `mrlc_download:nlcd_tcc_conus_2021_v2021-4`, box
   `-122.235,36.945,-122.02,37.135`, EPSG:4326, 720 × 792 pixels, GeoTIFF.
3. `python3 build/build_embed.py` writes `build/out/soil_embed.js`; paste its
   constants over `SOILS`, `SOIL_RLE` and `CANOPY_B64` in `index.html`.

## Known limits

- Each 80 m cell stands alone. Water is not routed from cell to cell, so seeps and
  springs are missed.
- Ruts, blocked drains and other trail-scale features are far smaller than a cell.
- The drying rates and rating thresholds are judgment, tuned against a handful of
  local observations. The thresholds for the fine trail terrain come from two ride
  reports.
- Mapped trail lines can be several metres off, so the fine terrain along a trail is
  approximate. Low spots are only counted on gentle ground for that reason.
- Forecast rain gets less reliable past two or three days.
