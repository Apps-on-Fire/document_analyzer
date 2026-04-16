"""Main evaluation runner for the legal document analysis system.

Loads eval cases from YAML, executes them against the query API, scores
retrieval and grounding quality, and outputs a formatted report.

Usage::

    python -m src.run_eval [--api-url http://localhost:8000] [--cases data/eval_cases.yaml]
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from src.score_grounding import evaluate_grounding
from src.score_retrieval import evaluate_retrieval

logger = logging.getLogger(__name__)

THRESHOLDS: dict[str, float] = {
    "mean_recall_at_5": 0.60,
    "mean_mrr": 0.50,
    "status_accuracy": 0.75,
    "mean_keyword_coverage": 0.50,
}


def load_eval_cases(path: str) -> list[dict]:
    """Load eval cases from a YAML file.

    Parameters
    ----------
    path:
        Path to the YAML file containing eval cases under the
        top-level ``eval_cases`` key.

    Returns
    -------
    list[dict]
        Parsed list of eval case dictionaries.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Eval cases file not found: {path}")

    with open(file_path, "r", encoding="utf-8") as fh:
        parsed_yaml = yaml.safe_load(fh)

    if not isinstance(parsed_yaml, dict) or "eval_cases" not in parsed_yaml:
        raise ValueError(f"YAML file must contain a top-level 'eval_cases' key: {path}")
    return parsed_yaml["eval_cases"]


def run_single_case(case: dict, api_url: str) -> dict:
    """Run a single eval case and return merged retrieval+grounding scores."""
    retrieval = evaluate_retrieval([case], api_url)
    grounding = evaluate_grounding([case], api_url)
    r_case = retrieval["per_case"][0] if retrieval["per_case"] else {}
    g_case = grounding["per_case"][0] if grounding["per_case"] else {}
    return {**r_case, **g_case, "id": case["id"]}


def _merge_per_case(retrieval_results: dict, grounding_results: dict) -> list[dict]:
    """Merge retrieval and grounding per-case results by case id."""
    grounding_by_id = {r["id"]: r for r in grounding_results["per_case"]}
    merged: list[dict] = []
    for r_case in retrieval_results["per_case"]:
        g_case = grounding_by_id.get(r_case["id"], {})
        merged.append({**r_case, **g_case})
    return merged


def _check_thresholds(aggregates: dict) -> list[str]:
    """Return failure messages for metrics below their thresholds."""
    failures: list[str] = []
    for metric, threshold in THRESHOLDS.items():
        value = aggregates.get(metric, 0.0)
        if value < threshold:
            failures.append(f"  {metric}: {value:.3f} < {threshold:.3f} (FAIL)")
    return failures


def run_full_eval(cases_path: str, api_url: str) -> dict:
    """Run all eval cases, compute metrics, and return structured results."""
    cases = load_eval_cases(cases_path)
    logger.info("Loaded %d eval cases from %s", len(cases), cases_path)
    logger.info("Target API: %s", api_url)

    retrieval_results = evaluate_retrieval(cases, api_url)
    grounding_results = evaluate_grounding(cases, api_url)
    merged = _merge_per_case(retrieval_results, grounding_results)

    combined_agg = {**retrieval_results["aggregate"], **grounding_results["aggregate"]}
    failures = _check_thresholds(combined_agg)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_url": api_url,
        "per_case": merged,
        "retrieval_aggregate": retrieval_results["aggregate"],
        "grounding_aggregate": grounding_results["aggregate"],
        "threshold_failures": failures,
        "passed": len(failures) == 0,
    }


def _format_case_line(case: dict) -> str:
    """Format a single per-case result into a report line."""
    case_id = case.get("id", "?")
    if "error" in case:
        return f"{case_id:<12} ERROR: {case['error']}"
    status_label = "OK" if case.get("status_correct", False) else "FAIL"
    return (
        f"{case_id:<12} {case.get('recall_at_5', 0.0):>9.3f}"
        f" {case.get('recall_at_10', 0.0):>10.3f}"
        f" {case.get('mrr', 0.0):>6.3f}"
        f" {case.get('citation_precision', 0.0):>8.3f}"
        f" {case.get('keyword_coverage', 0.0):>6.3f}"
        f" {status_label:>8}"
    )


def _format_aggregate_section(label: str, aggregates: dict) -> list[str]:
    """Format aggregate metrics into labelled report lines."""
    lines = [label, "-" * 72]
    for key, metric_value in aggregates.items():
        if isinstance(metric_value, float):
            lines.append(f"  {key:<25} {metric_value:.4f}")
        else:
            lines.append(f"  {key:<25} {metric_value}")
    return lines


def build_report(results: dict) -> str:
    """Build a human-readable eval report as a single string."""
    header_fmt = (
        f"{'ID':<12} {'Recall@5':>9} {'Recall@10':>10} {'MRR':>6} "
        f"{'CitPrec':>8} {'KwCov':>6} {'Status':>8}"
    )
    sections: list[str] = [
        "=" * 72,
        "  EVALUATION REPORT",
        f"  Timestamp : {results['timestamp']}",
        f"  API URL   : {results['api_url']}",
        "=" * 72,
        "",
        "PER-CASE RESULTS",
        "-" * 72,
        header_fmt,
        "-" * 72,
    ]
    for case in results["per_case"]:
        sections.append(_format_case_line(case))

    sections.append("")
    sections.extend(
        _format_aggregate_section("RETRIEVAL AGGREGATE", results["retrieval_aggregate"])
    )
    sections.append("")
    sections.extend(
        _format_aggregate_section("GROUNDING AGGREGATE", results["grounding_aggregate"])
    )
    sections.append("")

    if results["passed"]:
        sections.append("ALL THRESHOLDS PASSED")
    else:
        sections.append("THRESHOLD FAILURES:")
        sections.extend(results["threshold_failures"])

    sections.append("=" * 72)
    return "\n".join(sections)


def main() -> None:
    """CLI entry point."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    arg_parser = argparse.ArgumentParser(
        description="Run the NextLex evaluation harness.",
    )
    arg_parser.add_argument(
        "--api-url",
        default="http://localhost:8000",
        help="Base URL of the query API (default: http://localhost:8000)",
    )
    arg_parser.add_argument(
        "--cases",
        default="data/eval_cases.yaml",
        help="Path to eval cases YAML file (default: data/eval_cases.yaml)",
    )
    args = arg_parser.parse_args()

    results = run_full_eval(args.cases, args.api_url)
    report = build_report(results)
    logger.info("\n%s", report)

    if not results["passed"]:
        logger.error("Exiting with code 1 due to threshold failures.")
        sys.exit(1)


if __name__ == "__main__":
    main()
