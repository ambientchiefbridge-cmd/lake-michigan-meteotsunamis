# Repository Guardrails (`lake-michigan-meteotsunamis`)

## Exploration Policy

Compute and attention are cheap. Tiny real gains, exhaustive latency or outage sweeps, and deep rabbit holes are welcome; do not drop an idea solely because it affects only a few events.

## Real-Gain Rules (Anti-Sycophancy)

The failure mode to avoid is performative progress: polishing thresholds, station subsets, or narrative framing on already-inspected cases to make results look stronger than they are. A crisp negative result or `"inconclusive / exhausted on current data"` is always preferred over a contrived gain.

- **Quarantine in-sample rescues.** Never treat a rescue of specific already-inspected swings (1997–2026 Ludington/Holland) as a validated gain. Label exploratory rescues `status: unvalidated-hypothesis` and keep them out of the `README.md` headline and reference baseline until they hold on an untouched evaluation unit (e.g., an independent transfer harbor or genuinely unseen future season).
- **Do not bump minor release tags for unvalidated tuning.** Do not ship a new `v0.x.0` release for an experiment that fails to beat the reference baseline (`v0.7`, unless superseded by an out-of-sample winner) on an untouched split. Put exploratory sweeps in a branch/PR or an `experiments/` note instead.
- **Do not hide behind disclaimers.** Writing "chosen after seeing both gains" does not authorize promoting a post-hoc result into the headline.
- **Report full search denominators and out-of-sample stability.** Whenever sweeping over N station subsets, latency schedules, or supplement rules, report the exact N searched, leave-one-year-out results, and a null/permutation expectation. Never highlight `"the only pair among 28"` without its multiple-testing context.
- **Always pair with the plain-gauge comparator.** Report the plain-gauge baseline on the exact same clock and split (e.g., `gauge_17` alongside `depth_17`), including false-alarm count, precision, and false messages per 30 days.
- **Distinguish the proxy from the phenomenon.** A 30 cm gauge swing with a 15 cm reversal is an unlabeled proxy mixing meteotsunamis with wind and seiche swings on inactive or storm-driven water. Before investing further in tuning pressure-feed latency against that mixed proxy, pair it with independent event attribution or a transfer harbor.
- **Do not confuse replay determinism with operational truth.** Replaying cached `.npz` inputs proves deterministic code, not physical causation or real-time delivery fidelity.
- **Keep `study/` maintainable.** Before adding another parallel `*_replay.py` / `*_report.py` / `*_inputs.py` triplet or standalone HTML template, check whether an existing module can be parameterized or a dead experiment retired.
- **Do not commit large binaries.** Never track new files over 5 MB directly in Git; use Git LFS or Release assets.

## Known Open Gaps

1. Nominal observation timestamps are not real-time receipt timestamps; simulated 0-minute delay is not operational performance.
2. `v0.10.0`'s winning 2-station pair breaks when 2024 is withheld and depends on 2 post-hoc `v0.9.0` gains.
3. Independent meteotsunami attribution (separating meteotsunamis from wind/seiche gauge swings) remains the main bottleneck for evaluating whether radar+depth improves true-meteotsunami precision.

## Verification

Before pushing, run from the repository root:

```bash
python .github/scripts/check_guardrails.py
python -m study.replay
python -m unittest discover -s tests -v
```

Confirm `git diff --exit-code` is clean across all regenerated `results/*.csv` and `reports/*.html` outputs.
