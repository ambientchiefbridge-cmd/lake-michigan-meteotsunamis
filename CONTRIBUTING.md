# Contributing

Start by running `python -m study.replay` and `python -m unittest discover -s tests -v`. The standard tests need only the inputs tracked in Git. Open a GitHub issue or pull request describing the question, observations, code and assumptions.

The most useful next tests are:

- Review candidate swings against independent weather records, adjacent gauges and documented impacts. Include quiet hours and storms without a swing.
- Transfer a fixed rule to another harbor. Record the station, eligibility mask and thresholds before inspecting outcomes.
- Measure real data arrival delays separately from nominal observation times. Preserve both timestamps.

Keep baseline results reproducible. Put new experiments in separate tables, report missing values and distinguish tests chosen after seeing outcomes. For forecast changes, compare on the same clocks and report false flags, lead distributions, retained and missed swings. Avoid making claims about public safety from this benchmark.

Keep generated caches and private information out of Git. Include source URLs, redistribution terms and checksums when contributing data. Original code is MIT licensed. Original writing and research compilations are shared under CC BY 4.0.
