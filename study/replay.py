"""Rebuild the study tables and HTML from the versioned inputs without network calls."""

from .audit import audit
from .availability import run as availability
from .cohort import records, save
from .compare_locations import compare
from .context import context
from .crossing_check import run as check_crossing
from .crossing_replay import run as crossing
from .crossing_report import build_crossing
from .diagnostics import diagnostic
from .dynamic_replay import run as dynamic
from .dynamic_report import build_dynamic
from .dynamic_watches import run as dynamic_watches
from .exploratory import estimate
from .fading import run as fading
from .network_replay import run as network
from .network_report import build_network
from .offshore import evaluate
from .offshore_report import build_offshore
from .priority_report import build_priority
from .propagation import run as propagation
from .propagation_report import build_propagation
from .publish import build
from .quiet import run as quiet
from .quiet_radar import run as confirm
from .recovery import run as recovery
from .recovery_report import build_recovery
from .resonance_metrics import run as resonance
from .resonance_report import build_resonance
from .resonance_watches import run as watches
from .score import Set, data, summarize
from .tier_replay import run as priority
from .timing_replay import run as timing
from .timing_report import build_timing
from .wind import evaluate_wind


def run():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    save("hourly.csv", records())
    save("earlier_hours.csv", records(range(1997, 2006)))
    sample = Set(data())
    audit(sample)
    summarize(sample)
    diagnostic(sample)
    estimate(sample)
    context(sample)
    evaluate_wind(sample)
    evaluate(sample)
    compare(sample)
    propagation()
    priority()
    quiet()
    confirm()
    resonance()
    watches()
    dynamic()
    dynamic_watches()
    crossing()
    fading()
    check_crossing()
    recovery()
    network()
    timing()
    availability()
    build_timing()
    build_network()
    build_recovery()
    build_crossing()
    build_dynamic()
    build_resonance()
    build_priority()
    build()
    build_offshore()
    build_propagation()
    print(f"Scored {len(sample.r):,} hourly checks and {sample.event.sum()} swings.")


if __name__ == "__main__":
    run()
