# Data provenance and verification

All times are UTC. The [release](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.1.0) includes an interactive HTML file, two optional input archives, two earlier study bundles and [SHA-256 checksums](SHA256SUMS). The main numerical replay works from the clone without these downloads.

## Sources

- [NOAA CO-OPS](https://api.tidesandcurrents.noaa.gov/api/prod/) station [9087023](https://tidesandcurrents.noaa.gov/waterlevels.html?id=9087023) provides six-minute levels in metres (IGLD), pressure in hPa and wind speed in m/s. See [response fields and flags](https://api.tidesandcurrents.noaa.gov/api/prod/responseHelp.html). The 2006–26 [gauge manifest](../data/gauge_sources.csv), earlier [water](../data/earlier_sources.csv) and [pressure](../data/pressure_sources.csv) files and [wind manifest](../data/wind_sources.csv) record URLs and hashes of decompressed responses. Preserve no-data records as missing. In particular, May–September 2019 returned no usable wind readings.
- [Iowa Environmental Mesonet, Iowa State University](https://mesonet.agron.iastate.edu/docs/nexrad_mosaic/) supplies five-minute N0R radar composites. The archived regional windows retain the native [palette indices](https://mesonet.agron.iastate.edu/GIS/rasters.php?rid=1) from 500 columns by 400 rows, starting at 90° W and 46° N, with 0.01° spacing. Reflectivity processing varied over the study years. An absent return cannot distinguish all kinds of missing radar coverage.
- [NOAA Great Lakes bathymetry](https://www.ncei.noaa.gov/products/great-lakes-bathymetry) supplies depth. The grid uses every third cell of the 3 arcsecond Michigan binary float file. The first center is at 88° W, 46.09° N. Positive depths are stored in decimetres, with zero for land and invalid cells. The [input manifest](../data/radar_manifest.csv) gives the original file URL and hash, plus hashes for regional radar grids and source mosaics.

The original observations and federal information are outside the project's copyright claim. See [NOAA reuse guidance](https://www.noaa.gov/office-education/outreach-communication/faq) and the [IEM public domain notice](https://mesonet.agron.iastate.edu/disclaimer.php). The data providers have not reviewed or endorsed these calculations.

## Directory guide

- `data/inputs/YYYY.npz` contains arrays `w` and `p` on a six-minute grid beginning May 1 at midnight. For years before 2006, earlier pressure is held separately in `earlier_pressure.npz`. The wind grid keys are four-digit year strings. Missing measurements use NaN.
- `data/weather.csv` contains radar results at 2006–26 active hours, all swing cases and a random sample of quiet non-events. `earlier_weather.csv` and `earlier_quiet_cases.csv` cover earlier active hours and the remaining swing cases. A blank field may reflect an earlier failed test. `status` distinguishes missing or late inputs. `match` is the final radar and depth decision.
- `results/` contains regenerated tables. `window=1` is the primary hourly experiment. `window=3` is the distinct watch option. In `performance.csv` the `gate` is the type of supporting evidence, `cm` the fallback threshold, and `lead60` the number of detections with at least an hour of nominal lead. The `main` period spans 2006–26. The `archive` period has eligible hours in 1998–2005.

## Optional full audits

Download [Gauge-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.1.0/Gauge-inputs.zip) and [Radar-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.1.0/Radar-inputs.zip). Compare their hashes with SHA256SUMS. From the repository root, extract both into `data/`. The radar archive also carries copies of the depth grid and input manifest. The manifest's line endings can differ after Git normalization.

```sh
python -m zipfile -e Gauge-inputs.zip data
python -m zipfile -e Radar-inputs.zip data
python -m study.audit_gauges
python -m study.audit_radar --all
```

The first audit rebuilds all 410 station-month responses from archived JSON and compares the individual values. The other verifies input hashes and reprocesses all 12,960 radar classifications. Omit `--all` to check every target and every hundredth additional record. The radar archive stores numerical regional grids, not the full US composites.

## Earlier work

[The pressure experiment](../reports/Lake-Michigan.html) compared Wisconsin airport and shore gauges. [The depth experiment](../reports/Wave-study.html) added radar, paired controls and a second harbor. Their source scripts, data and historical instructions are in `Lake-Michigan-research.zip` and `Wave-study-evidence.zip` respectively. Extract each into a separate directory. Their samples overlap the present benchmark. Do not pool them as independent studies.

## Additional offshore inputs · v0.2.0

Download [Offshore-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.2.0/Offshore-inputs.zip) and the [v0.1.0 radar archive](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.1.0/Radar-inputs.zip). Check [the offshore hashes](OFFSHORE-SHA256SUMS) and [the original radar hash](SHA256SUMS). Extract both under data/ in the v0.2.0 checkout. These downloads are optional for the numerical replay.

```sh
python -m zipfile -e Radar-inputs.zip data
python -m zipfile -e Offshore-inputs.zip data
python -m study.replay
python -m study.buoys
python -m study.lake_echo
python -m study.compare_locations
```

The [buoy manifest](../data/offshore_sources.csv) lists 88 NOAA National Data Buoy Center standard meteorology files and seven unserved monthly requests. We used yearly files for 2012–25 and monthly files for 2026. The archive includes all 88 compressed station files and 1,749 additional regional radar grids. See the [NDBC measurement guide](https://www.ndbc.noaa.gov/faq/measdes.shtml) and [station links](OFFSHORE.md). A missing station, stale record or unusable sample is never treated as observed calm.

The versioned offshore.npz arrays have year, station, ten-minute tick and field axes, starting May 1 UTC of each summer. Divide nonnegative observations by 10 to recover pressure in hPa, wind speed in m/s and direction in degrees. The station axis is stored in the same file. A value of -1 means missing. The standard replay uses the versioned grids and [lake echo](../data/lake_echo.csv) and [location comparison](../data/offshore_pairs.csv) tables. The source audits recompute both from the archived inputs. [Additional radar URLs](../data/extra_frames.csv) include frames already held in the original archive. The separate download scripts contact external servers and are unnecessary for these checks.
