"""CLI entrypoint for Unitree Fleet Power & Charging Scheduler."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional

from .scheduler import (
    FLEET_POWER_PROFILES,
    build_demo_fleet_config_json,
    plan_fleet_charging,
    plan_fleet_file,
    plan_fleet_json_text,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="unitree-fleet-charge",
        description="Zero-dependency Unitree Go2/R1/G1/B2 battery rotation & 16A/32A single-circuit anti-trip charging scheduler.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("schedule", help="Plan fleet battery rotation from JSON config or CLI flags.")
    p_plan.add_argument("--input", "-i", help="Optional fleet config JSON file.")
    p_plan.add_argument("--profile", choices=sorted(FLEET_POWER_PROFILES), default="g1")
    p_plan.add_argument("--fleet-size", type=int, default=4)
    p_plan.add_argument("--shift-hours", type=float, default=8.0)
    p_plan.add_argument("--voltage", type=float, default=220.0)
    p_plan.add_argument("--breaker-amps", type=float, default=16.0)
    p_plan.add_argument("--chargers", type=int, help="Number of physical chargers available.")
    p_plan.add_argument("--spares", type=int, help="Number of spare batteries owned.")
    p_plan.add_argument("--strict", action="store_true", help="Exit non-zero on WARN as well as REJECT.")
    p_plan.add_argument("--format", choices=["text", "json"], default="text")
    p_plan.add_argument("--out", help="Optional output file path.")

    p_demo = sub.add_parser("demo", help="Run built-in 6x Unitree G1 220V 32A show fleet schedule demo.")
    p_demo.add_argument("--format", choices=["text", "json"], default="text")
    p_demo.add_argument("--out", help="Optional output file path.")
    return parser


def _emit(payload: str, out_path: Optional[str]) -> None:
    if out_path:
        dest = Path(out_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "demo":
            plan = plan_fleet_json_text(build_demo_fleet_config_json())
            strict_fail = False
        elif args.input:
            plan = plan_fleet_file(args.input)
            strict_fail = bool(args.strict and plan.status == "WARN")
        else:
            plan = plan_fleet_charging(
                args.fleet_size,
                platform_profile=args.profile,
                shift_hours=args.shift_hours,
                line_voltage_v=args.voltage,
                breaker_amps=args.breaker_amps,
                available_chargers=args.chargers,
                provided_spare_packs=args.spares,
            )
            strict_fail = bool(args.strict and plan.status == "WARN")
    except (OSError, TypeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    output = json.dumps(plan.to_dict(), indent=2, ensure_ascii=False) if args.format == "json" else plan.to_text()
    _emit(output, getattr(args, "out", None))

    if plan.status == "REJECT" or strict_fail:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
