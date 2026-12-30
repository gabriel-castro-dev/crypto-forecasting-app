"""One research cycle: compare the candidates, choose, and open the final period once.

    python -m app.ml.b3.research develop   # folds only; reuses earlier results
    python -m app.ml.b3.research final     # judges the chosen ones; runs once

``final`` writes ``cycle.yml``, read by the daily job. Running it again is refused:
a final period that is opened twice becomes one more development set.
"""

import argparse
import logging
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from app.ml.b3.dataset import build_dataset
from app.ml.b3.evaluation import Report, evaluate, failures, split_periods
from app.ml.b3.history import load_research_history
from app.ml.b3.models import CANDIDATES
from app.ml.b3.protocol import HORIZONS
from app.ml.b3.targets import Target

logger = logging.getLogger(__name__)

_CACHE = Path(".ml-cache")
_DEVELOPMENT_FILE = _CACHE / "development.yml"
CYCLE_FILE = Path(__file__).with_name("cycle.yml")


def develop(dataset: pd.DataFrame, known: list[dict]) -> list[dict]:
    """Score every candidate on the development folds.

    Args:
        dataset: Output of ``build_dataset``.
        known: Results of an earlier round, reused instead of trained again. The
            gate is applied afresh, because more candidates make it stricter.
    """
    done = {(row["target"], row["horizon"], row["model"]): row for row in known}
    results = []
    for target, candidates in CANDIDATES.items():
        for horizon in HORIZONS:
            _, folds = split_periods(dataset, target, horizon)
            for name, build in candidates.items():
                started = time.monotonic()
                earlier = done.get((target, horizon, name))
                if earlier:
                    fields = {k: v for k, v in earlier.items() if k != "failures"}
                    report = Report(**fields)
                else:
                    report = evaluate(target, horizon, name, build, folds)
                reasons = failures(report, tests=len(candidates))
                logger.info(
                    "%s h=%s %s: ganho %+.4f, folds %s, p %.4f, cobertura %s (%.0f s) %s",
                    target,
                    horizon,
                    name,
                    report.gain,
                    " ".join(f"{gain:+.3f}" for gain in report.fold_gains),
                    report.p_value,
                    report.coverage and f"{report.coverage:.3f}",
                    time.monotonic() - started,
                    "; ".join(reasons) or "PASSOU",
                )
                results.append({**_plain(report), "failures": reasons})
    return results


def choose(results: list[dict]) -> dict[tuple[str, int], dict]:
    """Best candidate that passed the folds, for each target and horizon."""
    chosen: dict[tuple[str, int], dict] = {}
    for result in results:
        key = (result["target"], result["horizon"])
        if not result["failures"] and result["gain"] > chosen.get(key, {"gain": 0})["gain"]:
            chosen[key] = result
    return chosen


def confirm(dataset: pd.DataFrame, results: list[dict]) -> dict:
    """Judge the chosen candidates on the final period."""
    chosen = choose(results)
    decisions = []
    for target in Target:
        for horizon in HORIZONS:
            development = chosen.get((target, horizon))
            decision = {"target": str(target), "horizon": horizon, "model": None}
            if development:
                name = development["model"]
                final_split, _ = split_periods(dataset, target, horizon)
                report = evaluate(target, horizon, name, CANDIDATES[target][name], [final_split])
                reasons = failures(report, tests=0)
                decision |= {
                    "model": None if reasons else name,
                    "candidate": name,
                    "development": development,
                    "final": {**_plain(report), "failures": reasons},
                }
                logger.info(
                    "%s h=%s %s no período final: ganho %+.4f, cobertura %s: %s",
                    target,
                    horizon,
                    name,
                    report.gain,
                    report.coverage,
                    "; ".join(reasons) or "APROVADO",
                )
            decisions.append(decision)
    return {
        "cycle": date.today().isoformat(),
        "last_session": str(dataset["trade_date"].max().date()),
        "decisions": decisions,
    }


def _plain(report: Report) -> dict:
    """Report with numbers short enough to read in a file."""
    values = report.as_dict()
    values["target"] = str(report.target)
    values["fold_gains"] = [round(gain, 4) for gain in report.fold_gains]
    for name in ("gain", "p_value", "coverage", "baseline_coverage"):
        values[name] = None if values[name] is None else round(float(values[name]), 4)
    return values


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("develop", "final"))
    step = parser.parse_args().step
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if step == "final" and CYCLE_FILE.exists():
        logger.error("O período final deste ciclo já foi aberto: %s.", CYCLE_FILE)
        return 1

    dataset = build_dataset(load_research_history(_CACHE))
    if step == "develop":
        known = []
        if _DEVELOPMENT_FILE.exists():
            known = yaml.safe_load(_DEVELOPMENT_FILE.read_text(encoding="utf-8"))
        results = develop(dataset, known)
        _DEVELOPMENT_FILE.write_text(yaml.safe_dump(results, sort_keys=False), encoding="utf-8")
        return 0
    results = yaml.safe_load(_DEVELOPMENT_FILE.read_text(encoding="utf-8"))
    cycle = confirm(dataset, results)
    CYCLE_FILE.write_text(yaml.safe_dump(cycle, sort_keys=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
