from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Iterable

from .checks import run_all_checks
from .reporting import render_markdown_report, render_report_json


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="portfolio_proof")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_validate = sub.add_parser("validate", help="Validate example inputs; exit non-zero on violations.")
    p_validate.add_argument("--examples", type=Path, required=True, help="Path to examples directory.")
    p_validate.add_argument("--strict", action="store_true", help="Fail on warnings too.")

    p_report = sub.add_parser("report", help="Generate artifacts/report.md from example inputs.")
    p_report.add_argument("--examples", type=Path, required=True, help="Path to examples directory.")
    p_report.add_argument("--out", type=Path, required=True, help="Output markdown report path.")

    return parser.parse_args(argv)


def _print_findings_summary(findings: Iterable[dict]) -> None:
    counts: dict[str, int] = {}
    for f in findings:
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    parts = [f"{k}={counts[k]}" for k in sorted(counts)]
    msg = "Findings: " + (", ".join(parts) if parts else "none")
    print(msg)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    report = run_all_checks(args.examples)
    findings = report["findings"]

    if args.cmd == "validate":
        _print_findings_summary(findings)
        severities = {f["severity"] for f in findings}
        if "error" in severities:
            return 2
        if args.strict and "warning" in severities:
            return 3
        return 0

    if args.cmd == "report":
        out_path: Path = args.out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_markdown_report(report), encoding="utf-8")
        json_path = out_path.with_suffix(".json")
        json_path.write_text(render_report_json(report), encoding="utf-8")
        _print_findings_summary(findings)
        print(f"Wrote: {out_path}")
        print(f"Wrote: {json_path}")
        return 0

    raise AssertionError(f"Unhandled cmd: {args.cmd}")

