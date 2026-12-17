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

## Holland and atmospheric pressure inputs · v0.3.0

The [source archive](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.3.0/Propagation-inputs.zip) is optional. The main replay needs only the repository. Verify [checksums](PROPAGATION-SHA256SUMS), place the archive in a v0.3.0 checkout and run these commands from its root.

```sh
python -m zipfile -e Propagation-inputs.zip data
python -m study.port_inputs
python -m study.holland_radar
python -m study.replay
python -m unittest discover -s tests
```

- [Station manifest](../data/port_sources.csv) lists monthly URLs and SHA-256 hashes of decompressed responses. There are 145 [Holland](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087031) water requests, 135 local pressure requests and 135 network requests. The May 2025 airport response had only a header. It is marked unavailable. NOAA no-data responses are preserved. Previously retrieved station months were reused. The release archive has 414 compressed responses.
- [Iowa Environmental Mesonet ASOS archive](https://mesonet.agron.iastate.edu/ASOS/) provides station pressure from three instruments, sampled every five minutes. Require two readings in 24–32 inches Hg agreeing within 0.04. Use the median of all in-range readings and multiply by 33.86388667 for hPa. No interpolation. The station order is MKE, SBM, MSN, GRB, FLD, RAC and OSH. Each record's coordinates are checked against [the station list](../study/port_inputs.py). The archive is delayed. Replaying observation times assumes timely access to an equivalent feed.
- In `data/inputs/ports.npz` the keys wYYYY and pYYYY hold six-minute Holland levels and pressure, and asosYYYY holds the seven-row airport grid. Each starts on 1 May UTC. NaN marks missing observations. The first audit verifies every saved value. Ludington pressure from before 2006 is in earlier_pressure.npz.
- The [Holland radar manifest](../data/holland_frames.csv) records 1,670 N0R mosaic sources and hashes for 500 by 400 regional grids starting at 90° W, 45° N. The 0.01° grid moves one degree south of the Ludington archive to retain the full correlation window. The second audit checks every local file digest and rebuilds the 906 [gauge-active classifications](../data/holland_weather.csv) using the shared depth grid. Four classifications encountered a late image. No latest frame was missing for a borderline regional decision.
- `python -m study.archive_ports` rebuilds the source ZIP after extraction. Acquisition options `python -m study.port_inputs --download --write` and `python -m study.holland_radar --download` refresh inputs and manifests in place. Use a separate checkout for acquisition. Updated archive records can differ from the frozen study.

The [study guide](PROPAGATION.md) distinguishes water-level scoring from the later pressure checks. In the flag ledger, local_min is blank without a track or without complete pressure verification, zero for no qualifying jump, and positive for a matching jump that many minutes after issue. Columns starting with keep_ are the decisions made at the original issue time.

## April and October transfer test · v0.4.0

A regular clone contains the regional weather tables and every numerical input for scoring. To audit the new station and radar records download [Priority-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.4.0/Priority-inputs.zip), verify [the hashes](PRIORITY-SHA256SUMS) and run the following in a v0.4.0 checkout.

```sh
python -m zipfile -e Priority-inputs.zip data
python -m study.season_inputs
python -m study.season_radar
python -m study.season_radar --quiet
python -m study.replay
python -m unittest discover -s tests
```

The archive contains 169 compressed responses and 7,351 regional radar windows. Files are relative to `data/`. The three audits require no network. The prior release archives are needed only to audit the underlying summer measurements. `python -m study.archive_seasons` repackages the new inputs after extraction.

- [170 monthly requests](../data/season_sources.csv) cover air pressure and verified gauge levels at both stations plus seven-airport pressure over April and October 2010–26. The April 2025 airport archive returned only a header. The corresponding array is missing. The same [NOAA](https://api.tidesandcurrents.noaa.gov/api/prod/) flags and [airport pressure checks](../study/port_inputs.py) apply as in v0.3.0. Keys in `data/inputs/april_october.npz` use the file stem before the first dot. Each series starts on the first of its month UTC. We retain the original start and end buffers and do not join separate months.
- [Active hours](../data/season_weather.csv) use 5,435 [radar requests](../data/season_frames.csv) for 3,555 classifications. Ten Ludington requests on 1–2 April 2026 returned no file. One further classification had late metadata. [Quiet-gauge confirmation](../data/quiet_weather.csv) uses 1,928 [requests](../data/quiet_frames.csv) for 800 pressure-track hours across April–October. Two Holland requests were unavailable on 2 April 2026 and five classifications encountered late metadata. Each manifest identifies both the site-specific crop and the full mosaic digest. The same image time can be requested for different ports. Absent weather cannot generate a radar confirmation. When a regional decision needs an unavailable latest image, the original 17 cm fallback remains.
- [Frozen score parameters](../results/priority_models.csv) are part of the numerical input. Normal replay refits for verification and then applies the committed parameters. [Flag details](../results/priority_flags.csv) give the input values, decision scores, cutoffs applied and lead for each regional flag. Blank airport features indicate inadequate coverage. Blank scores identify the separate group with a preceding 30 cm movement. Use [the event table](../results/priority_events.csv) to include misses. The quiet candidate ledger keeps every qualifying start below 15 cm and every hour with an unordered cluster or delayed track. Its denominators come from the full clock.
- For an independent refresh use a separate checkout. `python -m study.season_inputs --download --write` and `python -m study.season_radar --download` retrieve the seasonal inputs. Run `python -m study.quiet` before `python -m study.season_radar --quiet --download`. Archive revisions may differ from the frozen results.

Read the [priority experiment](PRIORITY.md) for the scoring design, selection history and limitations.

## Seasonal calibration and local spectra · v0.5.0

The [new input archive](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.5.0/Resonance-inputs.zip) covers the first replay of April and October 2000–09 at both harbors. It contains 100 compressed station responses and 2,552 radar crops. Its SHA-256 digest is `91eeb4b3b8f22c550b1cc1cd846c106cb8d1b3b3bc49f878737784d28601459e`. All normal replay inputs are already in the repository.

- The [source manifest](../data/early_sources.csv) gives original [NOAA CO-OPS](https://api.tidesandcurrents.noaa.gov/api/prod/) and [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/ASOS/) requests and decompressed hashes. `data/inputs/early_seasons.npz` uses the same grid, data checks and naming convention as the v0.4 April and October file. Successful requests can return no observations. Holland has no usable local pressure in these months, and Ludington has partial coverage. The fixed training mean replaces missing pressure features.
- The [radar manifest](../data/early_frames.csv) has 2,564 requests. Twelve were unavailable in October 2003. Files under `radar/season/<port>` hold the original indexed crops. The [classifications](../data/early_weather.csv) include 1,898 complete and 12 missing radar checks. Where needed, the existing regional fallback and the score’s training-mean substitution apply.
- [Frozen parameters](../results/resonance_models.csv) are numerical inputs. Replay refits for comparison and then scores with the published parameters. In [the flag ledger](../results/resonance_flags.csv), `all` is the primary cutoff, `margin` is conservative, `p95` is the 95% comparison and a blank score marks prior movement of at least 30 cm. The [event ledger](../results/resonance_events.csv) includes parent misses. The suffix `_two` means that a flag must also pass the two-hour check. Panels overlap in 2022–26. Use `panel,port,utc` to identify a flag.

To audit the new observations, put the downloaded ZIP at the repository root and run

```sh
python -m zipfile -e Resonance-inputs.zip data
python -m study.season_inputs --early
python -m study.season_radar --early
python -m study.archive_seasons --early
```

The last command recreates the archive. To refresh from the providers in a separate checkout use `python -m study.season_inputs --early --download --write` followed by `python -m study.season_radar --early --download`. Provider revisions may change these results. [Full experiment and limitations](RESONANCE.md).
## Changing periods and continuing oscillations · v0.6.0

[Dynamic-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.6.0/Dynamic-inputs.zip) contains 170 station responses and 3,107 indexed radar crops from March and November 2010–26. SHA-256 is `8c8c8729fe93cf7a9290a6f5b71c825833a59eee60a69962930db535a4258324`. The ZIP is optional for normal replay.

- The [monthly requests](../data/outer_sources.csv) and `data/inputs/march_november.npz` follow the same grid and quality rules as the April and October records. Each month has its own start and end buffers. We reused the [NOAA CO-OPS](https://api.tidesandcurrents.noaa.gov/api/prod/) gauge and pressure products and [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/ASOS/) airport series.
- [Radar sources](../data/outer_frames.csv) cover [2,277 checks](../data/outer_weather.csv). At Ludington on 24 March 2023 the 15:00 and 16:00 UTC checks encountered late radar metadata. They retain the existing missing-weather handling. Aimed radar headings are measured in degrees counterclockwise from east. The continuation rule does not suppress flags when a weather check is missing.
- `dynamic_drivers.csv` and `dynamic_models.csv` in `results/` are the committed parameters. `python -m study.dynamic` verifies them using the earlier records. `python -m study.dynamic --fit` rewrites them in a separate research checkout. [The full experiment](DYNAMIC.md) includes a separate 1998–99 replay of existing water and radar records. Absent airport tracks are treated as missing.
- In the [flag ledger](../results/dynamic_flags.csv), `panel,port,utc` identifies a check. `_margin`, `_all` and `_p95` include the two-hour filter and refer to the same training policies as v0.5. `_bin` expresses frequency in cycles per 12 hours. `wave_moving` adds continuation to the fixed score. `wave_alone` applies only that screen to regional flags. `guard_wave` and `guard_alone` restore original watch starts to those respective decisions. `opening` is determined from previous regional issue hours. The [event ledger](../results/dynamic_events.csv) covers hourly misses and [watch leads](../results/dynamic_watch_leads.csv) use blank fields for undetected swings.

To check the original sources from the repository root, run

```sh
python -m zipfile -e Dynamic-inputs.zip data
python -m study.season_inputs --outer
python -m study.season_radar --outer
python -m study.archive_seasons --outer
```

To download current provider responses instead, use a separate checkout with `python -m study.season_inputs --outer --download --write` and `python -m study.season_radar --outer --download`. Archived observations may be revised.

## Cross-lake observations · v0.7.0

[Crossing-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.7.0/Crossing-inputs.zip) contains 546 monthly NOAA responses and 2,370 available indexed IEM radar windows. Its SHA-256 is `f62145f031f5f3d721fd5ce6543454df4bf81de5e12f64534ee644da409e53bd`. The [interactive report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.7.0/Crossing.html) has SHA-256 `f3f225381b468fc59c3d53348f493aaf868e58e2663d532a37e902fd748636a4`. Neither download is required for the numerical replay.

- The first [466 station-months](../data/crossing_sources.csv) cover [Milwaukee 9087057](https://tidesandcurrents.noaa.gov/waterlevels.html?id=9087057) and [Kewaunee 9087068](https://tidesandcurrents.noaa.gov/waterlevels.html?id=9087068). The compiled arrays in `data/inputs/wisconsin.npz` follow the original six-minute IGLD rules. Data gaps and no-data responses stay missing. The seasonal periods match the Michigan archive. Each May–September period is processed as a unit. Other months use their own clock buffers.
- The [additional 80 station-months](../data/crossing_check_sources.csv) include the same Wisconsin gauges plus [Ludington 9087023](https://tidesandcurrents.noaa.gov/waterlevels.html?id=9087023) and [Holland 9087031](https://tidesandcurrents.noaa.gov/waterlevels.html?id=9087031) in March and November 2000–09. Only these months enter `data/inputs/crossing_check.npz`. The [radar manifest](../data/crossing_check_frames.csv) records 2,408 requests including 38 unavailable. The [weather table](../data/crossing_check_weather.csv) covers all 1,854 active Michigan hours. A blank strong-echo field is distinct from a measured zero. The western targets use a gauge-only reference.
- See [all methods and limitations](CROSSING.md) and the [NOAA station list](https://tidesandcurrents.noaa.gov/stations.html?type=Water+Levels). The model uses nominal measurement times. No arrival times or interpolation are inferred.

To verify the source archive from the repository root, run

```sh
python -m zipfile -e Crossing-inputs.zip data
python -m study.crossing_inputs
python -m study.crossing_inputs --check
python -m study.crossing_check --radar
python -m study.crossing_check --bundle
```

The last command rebuilds the ZIP. To refresh against providers in a clean research checkout, run `python -m study.crossing_inputs --download --write`, `python -m study.crossing_inputs --check --download --write` and `python -m study.crossing_check --radar --download`. Provider updates can alter the archived results.

## Pressure and gauge recovery · v0.8.0

[Recovery-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.8.0/Recovery-inputs.zip) contains 1,469 files. The SHA-256 is `6812dbe22e147e3576e314c0e3d2733ece323b5b69a854eb8e60bc09330ffa34`. The [interactive report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.8.0/Recovery.html) has SHA-256 `c70749a166ce9584c447bc23bae896ae9b3e7325b09d995ab537ecb7a635b9e3`. Both downloads are optional for the standard replay.

- The [IEM airport manifest](../data/recovery_sources.csv) adds 20 March and November files from 2000–09. `data/inputs/recovery.npz` contains the seven five-minute pressure series on the prior grid. The archive also carries five earlier IEM monthly source files for the [example audit](../study/recovery_evidence.py), with checksums in the original summer, season and outer manifests.
- The [NOAA pressure manifest](../data/shore_pressure_sources.csv) records 253 monthly responses at [Kewaunee MET 9087069](https://www.ndbc.noaa.gov/station_page.php?station=KWNW3), near the water gauge 9087068. Of those months, 193 contain usable pressure beginning in August 2005. `data/inputs/shore_pressure.npz` holds these six-minute readings. Blank histories stay missing. Milwaukee water station 9087057 has no paired pressure stream in this test. The MKE airport is a spatial proxy for Milwaukee. The NOAA meteorological station [inventory](https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=met) and [IEM airport archive](https://mesonet.agron.iastate.edu/request/asos/1min.phtml) describe the different networks.
- The [IEM frame manifest](../data/recovery_frames.csv) covers 1,193 requests with 1,191 regional grids. Of [481 radar checks](../data/recovery_weather.csv), two were late and two unavailable. The archived windows overlap some earlier quiet-water checks. Individual measurements and geographic information remain under the original source terms.

From a clean checkout with the ZIP at the root, verify the additional inputs, the five successful examples including calibration, and the radar checks with

```sh
python -m zipfile -e Recovery-inputs.zip data
python -m study.recovery_inputs
python -m study.shore_inputs
python -m study.recovery_evidence
python -m study.recovery_inputs --radar
python -m study.recovery_inputs --bundle
```

The last command rebuilds the archive. To request current provider data instead, use a separate research checkout and run `python -m study.recovery_inputs --download --write`, `python -m study.shore_inputs --download --write` and `python -m study.recovery_inputs --radar --download`. Earlier airport records are documented under the v0.3–0.6 input audits. Provider revisions can change outcomes. [Comparison and limitations](RECOVERY.md).

## Expanded pressure network · v0.9.0

The [new pressure grid](../data/inputs/network.npz) is included in the ordinary checkout. The [monthly manifest](../data/network_sources.csv) records 243 [Iowa Environmental Mesonet ASOS](https://mesonet.agron.iastate.edu/request/asos/1min.phtml) responses, March–November 2000–26. Five-minute samples include three pressure fields. Require two valid readings agreeing within 0.04 inHg, take the median of valid fields and convert to hPa without reducing numerical precision. Each monthly array uses the order in [NEW](../study/network_inputs.py). The [tracker](../study/network.py) explicitly reorders columns into the six early additions followed by the rest. Times are UTC and missing data remain missing. May 2025 and [ten earlier months](../data/network_legacy.csv) returned only headers.

[Network-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.9.0/Network-inputs.zip) has SHA-256 `1c39f7dd325e68bba2c6cf3374117e33a87eb58f6d77837a15fd23d816c910a1`. Its 258 files include the 243 monthly responses, ten empty legacy responses and five source files from earlier studies to check both additional starts. These five cover the original airports and Ludington gauge in April 2003 and November 2024 and Kewaunee MET in November 2024. Manifests hash decompressed responses. The archive also preserves gzip encoding for byte-identical repackaging.

For a full audit, download the ZIP to the repository root and run the following commands in a clean checkout.

```sh
python -m zipfile -e Network-inputs.zip data
python -m study.network_legacy
python -m study.network_inputs --verify
python -m study.network_evidence
python -m study.network_inputs --bundle
```

For a separate download of current provider responses, use a fresh research checkout and run `python -m study.network_legacy --download` and `python -m study.network_inputs --download --write`. This replaces the local manifest and grid. Provider revisions can change the results. Earlier source archives are needed for the original stations in a fresh acquisition. The ordinary offline replay uses only the checked-in grids. [Results, timing and limitations](NETWORK.md).

## Pressure reporting times · v0.10.0

The [timing study](TIMING.md) reuses the existing v0.9 inputs and requires no new observations for normal replay. It simulates observation cutoffs and does not measure transmission times. The optional [Timing-inputs.zip](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.10.0/Timing-inputs.zip) contains 14 [Iowa Environmental Mesonet airport](https://mesonet.agron.iastate.edu/request/asos/1min.phtml) responses for seven months and the [Ludington NOAA gauge](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087023) water-level response for April 2001. Its SHA-256 is `2a155118ce91ccff3074525260bc1918ef545ce973aea066ff82fabc5206f3a9`.

The [audit](../study/timing_audit.py) checks decompressed responses against the [original airport](../data/port_sources.csv), [early](../data/early_sources.csv), [outer](../data/outer_sources.csv) and [expanded](../data/network_sources.csv) manifests. It rebuilds pressure changes from individual readings and verifies the [predictions](../results/timing_audit.csv) after withholding the latest interval. With the archive at the root of a clean checkout, run

```sh
python -m zipfile -e Timing-inputs.zip data
python -m study.timing_audit --bundle
```

The second command compares all eight issues and rebuilds the archive. To reproduce only this release's experiments and interactive report from the repository grids, run `python -m study.timing_replay` followed by `python -m study.timing_report`. The full offline replay also includes both steps.

## Continuous airport comparison and Port Inland

[Frozen plan](../experiments/altimeter-plan.md) · [Experiment](../experiments/altimeter.md) · [Download manifest](../data/altimeter_sources.csv)

The 2022–26 comparison uses [Iowa Environmental Mesonet, Iowa State University](https://mesonet.agron.iastate.edu/request/download.phtml?network=WI_ASOS) airport data. Select just MADIS HFMETAR (report type 1) and altimeter setting. Use [NOAA CO-OPS station 9087096](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087096) for the Port Inland transfer. The manifest records SHA-256 over the uncompressed public responses, 45 per service. See the [IEM usage notice](https://mesonet.agron.iastate.edu/disclaimer.php) and [NOAA reuse guidance](https://www.noaa.gov/office-education/outreach-communication/faq). The project licenses cover original work.

The five annual `data/inputs/altimeter_YYYY.npz` grids store water levels in metres IGLD and five-minute airport settings as integer hundredths of an inch of mercury in [station order](../study/network.py). Zero denotes unavailable pressure. Use the original gauge quality flags. For airports reject duplicate or off-grid timestamps, retain reported settings between 800 and 1,100 hPa and multiply inches by 33.86388667. Neither missing nor suppressed reports are reconstructed. The source product has no per-observation download times. The [receipt audit](#madis-receipt-audit) uses different files.

Run `python -m experiments.altimeter` after the main replay to regenerate the experiment offline. Run `python -m experiments.altimeter_data --download` to check public sources against all hashes and grids or omit `--download` to verify an existing local cache. Historical providers can revise or reorder records.

## MADIS receipt audit

The [NOAA MADIS one-minute ASOS product](https://madis.ncep.noaa.gov/madis_OMO.shtml) describes public, unrestricted access, five-minute storage intervals and reprocessing. The [historical archive](https://madis.ncep.noaa.gov/faq_historicaldata.shtml) supplies the HF-METAR files. This project includes a subset of US airport observations. Source observations retain their original terms.

The [manifest](../data/madis_sources.csv) lists 140 distinct hourly paths for 39 pressure flags, including shared hours. SHA-256 covers each uncompressed NetCDF file. Nine requested hours were absent in the [5 April 2023](https://madis-data.ncep.noaa.gov/madisPublic/data/archive/2023/04/05/LDAD/hfmetar/netCDF/) and [17 April 2024](https://madis-data.ncep.noaa.gov/madisPublic/data/archive/2024/04/17/LDAD/hfmetar/netCDF/) directories. Those gaps remain explicit and affect four flags.

The [extractor](../study/madis_inputs.py) checks airport identifiers, coordinates, valid times and units. Each available UTC hour in [madis.npz](../data/inputs/madis.npz) has three layers for 20 stations in the [network order](../study/network.py), with 12 five-minute slots each. They store altimeter settings converted from Pa to hPa, seconds from observationTime to receivedTime, and an indicator for the V code in altimeterDD. Missing fields remain NaN. The published early cutoffs in [the audit](AVAILABILITY.md) are simulations using those fields. These records contain no first-publication or local download log.

Run `python -m study.madis_inputs --download` to retrieve the 131 available public files and verify every hash and grid against the committed snapshot. Rerun without arguments to verify the cache offline. The full replay uses the small tracked grid and needs no network connection. The local pressure analysis reuses the original NOAA CO-OPS inputs.
