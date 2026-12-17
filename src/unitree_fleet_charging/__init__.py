"""Public exports for unitree_fleet_charging."""

from typing import List, Optional

from .scheduler import (
    FLEET_POWER_PROFILES,
    ChargingSchedulePlan,
    build_demo_fleet_config_json,
    plan_fleet_charging,
    plan_fleet_file,
    plan_fleet_json_text,
)


def cli_main(argv: Optional[List[str]] = None) -> int:
    from .cli import main

    return main(argv)


__all__ = [
    "FLEET_POWER_PROFILES",
    "ChargingSchedulePlan",
    "build_demo_fleet_config_json",
    "cli_main",
    "plan_fleet_charging",
    "plan_fleet_file",
    "plan_fleet_json_text",
]
__version__ = "1.0.0"
