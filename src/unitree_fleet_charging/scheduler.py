"""Zero-dependency fleet battery rotation & 16A/32A circuit breaker charging scheduler."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional


FLEET_POWER_PROFILES: Dict[str, Dict[str, float]] = {
    "go2": {"pack_runtime_min": 90.0, "charge_time_min": 90.0, "charger_watts": 320.0, "swap_overhead_min": 5.0},
    "r1": {"pack_runtime_min": 60.0, "charge_time_min": 75.0, "charger_watts": 420.0, "swap_overhead_min": 6.0},
    "g1": {"pack_runtime_min": 100.0, "charge_time_min": 110.0, "charger_watts": 550.0, "swap_overhead_min": 6.0},
    "b2": {"pack_runtime_min": 180.0, "charge_time_min": 150.0, "charger_watts": 1200.0, "swap_overhead_min": 8.0},
}


@dataclass
class ChargingSchedulePlan:
    fleet_name: str
    platform_profile: str
    fleet_size: int
    shift_hours: float
    line_voltage_v: float
    breaker_amps: float
    continuous_derate: float
    safe_circuit_watts: float
    charger_watts: float
    max_parallel_chargers: int
    available_chargers: int
    active_chargers_used: int
    peak_power_watts: float
    circuit_load_pct: float
    min_spare_packs_required: int
    provided_spare_packs: int
    total_swaps_in_shift: int
    status: str  # PASS | WARN | REJECT
    swap_windows: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    reject_reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_text(self) -> str:
        lines = [
            f"Unitree Fleet Power & Charging Schedule [{self.status}]",
            f"  Fleet / Model    : {self.fleet_name} | profile={self.platform_profile} | robots={self.fleet_size} | shift={self.shift_hours:.1f} h",
            f"  Circuit Budget   : {self.line_voltage_v:.0f}V x {self.breaker_amps:.0f}A x {self.continuous_derate:.2f} = {self.safe_circuit_watts:.0f} W safe | charger={self.charger_watts:.0f} W",
            f"  Parallel Charge  : used={self.active_chargers_used} (breaker_cap={self.max_parallel_chargers}, owned={self.available_chargers}) | peak={self.peak_power_watts:.0f} W ({self.circuit_load_pct:.1f}% of safe limit)",
            f"  Battery Rotation : min_spares={self.min_spare_packs_required} vs provided={self.provided_spare_packs} | total_swaps={self.total_swaps_in_shift}",
        ]
        for w in self.warnings:
            lines.append(f"  [WARN]   {w}")
        for r in self.reject_reasons:
            lines.append(f"  [REJECT] {r}")
        return "\n".join(lines)


def _pos_float(val: Any, context: str) -> float:
    try:
        f = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context}: expected finite number, got '{val}'.") from exc
    if not math.isfinite(f) or f <= 0.0:
        raise ValueError(f"{context}: must be finite and > 0, got '{val}'.")
    return f


def _nonneg_int(val: Any, context: str) -> int:
    try:
        f = float(val)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{context}: expected integer, got '{val}'.") from exc
    if not math.isfinite(f) or not f.is_integer() or int(f) < 0:
        raise ValueError(f"{context}: must be integer >= 0, got '{val}'.")
    return int(f)


def plan_fleet_charging(
    fleet_size: int,
    *,
    fleet_name: str = "unitree_fleet",
    platform_profile: str = "g1",
    shift_hours: float = 8.0,
    line_voltage_v: float = 220.0,
    breaker_amps: float = 16.0,
    continuous_derate: float = 0.80,
    available_chargers: Optional[int] = None,
    provided_spare_packs: Optional[int] = None,
    pack_runtime_min: Optional[float] = None,
    charge_time_min: Optional[float] = None,
    charger_watts: Optional[float] = None,
    swap_overhead_min: Optional[float] = None,
) -> ChargingSchedulePlan:
    prof = platform_profile.strip().lower()
    if prof not in FLEET_POWER_PROFILES:
        raise ValueError(f"Unsupported platform_profile '{platform_profile}'. Expected {sorted(FLEET_POWER_PROFILES)}.")

    n_robots = _nonneg_int(fleet_size, "fleet_size")
    if n_robots < 1:
        raise ValueError("fleet_size must be >= 1.")

    spec = FLEET_POWER_PROFILES[prof]
    shift_h = _pos_float(shift_hours, "shift_hours")
    volts = _pos_float(line_voltage_v, "line_voltage_v")
    amps = _pos_float(breaker_amps, "breaker_amps")
    derate = _pos_float(continuous_derate, "continuous_derate")
    if derate > 1.0:
        raise ValueError(f"continuous_derate cannot exceed 1.0, got {derate}.")

    runtime_m = _pos_float(pack_runtime_min if pack_runtime_min is not None else spec["pack_runtime_min"], "pack_runtime_min")
    charge_m = _pos_float(charge_time_min if charge_time_min is not None else spec["charge_time_min"], "charge_time_min")
    c_watts = _pos_float(charger_watts if charger_watts is not None else spec["charger_watts"], "charger_watts")
    swap_m = _pos_float(swap_overhead_min if swap_overhead_min is not None else spec["swap_overhead_min"], "swap_overhead_min")

    safe_watts = volts * amps * derate
    breaker_max_chargers = int(math.floor(safe_watts / c_watts))
    owned_chargers = _nonneg_int(available_chargers, "available_chargers") if available_chargers is not None else max(1, breaker_max_chargers)

    warnings: List[str] = []
    rejects: List[str] = []

    if breaker_max_chargers < 1:
        rejects.append(
            f"Single charger ({c_watts:.0f} W) exceeds continuous safe breaker budget ({safe_watts:.0f} W at {volts:.0f}V/{amps:.0f}A)."
        )
    if owned_chargers < 1:
        rejects.append("available_chargers must be >= 1 to rotate packs.")

    usable_chargers = min(breaker_max_chargers, owned_chargers)
    if owned_chargers > breaker_max_chargers and breaker_max_chargers >= 1:
        warnings.append(
            f"Owned chargers ({owned_chargers}) exceed safe breaker cap ({breaker_max_chargers}); throttling parallel slots to {usable_chargers} to prevent tripping."
        )

    shift_min = shift_h * 60.0
    # Compute minimum spare packs needed if shift exceeds 1 pack runtime:
    # Each robot produces depleted packs every runtime_m; with usable_chargers, effective bay turnaround limits queue backlog.
    if shift_min <= runtime_m:
        min_spares = 0
        swaps_per_robot = 0
    else:
        swaps_per_robot = int(math.ceil(shift_min / runtime_m)) - 1
        # Baseline parallel-bay buffering requirement: enough spares to cover charging time + swap overhead across fleet
        cycle_ratio = (charge_m + swap_m) / runtime_m
        demand_spares = int(math.ceil(n_robots * cycle_ratio))
        # If charger bays throttle below fleet swap demand, extra spares accumulate per shift
        if usable_chargers > 0:
            drain_rate = n_robots / runtime_m
            charge_rate = usable_chargers / (charge_m + swap_m)
            if charge_rate < drain_rate:
                backlog = int(math.ceil((drain_rate - charge_rate) * max(0.0, shift_min - runtime_m)))
                min_spares = max(demand_spares, n_robots + backlog)
                warnings.append(
                    f"Charger throughput ({charge_rate*60:.2f} packs/h) < fleet drain ({drain_rate*60:.2f} packs/h); shift relies on +{backlog} pre-charged buffer pack(s)."
                )
            else:
                min_spares = max(1, demand_spares)
        else:
            min_spares = max(1, n_robots * swaps_per_robot)

    spares_owned = _nonneg_int(provided_spare_packs, "provided_spare_packs") if provided_spare_packs is not None else min_spares
    if spares_owned < min_spares:
        rejects.append(
            f"Insufficient spare battery packs: provided={spares_owned} < minimum required={min_spares} for {n_robots}x {prof} over {shift_h:.1f} h."
        )

    peak_watts = usable_chargers * c_watts
    load_pct = (100.0 * peak_watts / safe_watts) if safe_watts > 0.0 else 999.0
    if load_pct > 95.0 and usable_chargers > 0:
        warnings.append(f"Breaker utilization {load_pct:.1f}% is near continuous derated limit; avoid sharing outlet with auxiliary gear.")

    # Build deterministic staggered swap/charge timeline waves
    total_swaps = n_robots * swaps_per_robot
    swap_windows: List[Dict[str, Any]] = []
    if total_swaps > 0 and usable_chargers > 0:
        for w in range(swaps_per_robot):
            base_t = (w + 1) * runtime_m
            if base_t >= shift_min:
                break
            stagger = runtime_m / max(1, n_robots)
            for r_idx in range(n_robots):
                swap_at = round(base_t - (n_robots - 1 - r_idx) * min(stagger, 6.0), 1)
                if swap_at <= 0.0:
                    swap_at = round(base_t, 1)
                bay_slot = ((w * n_robots + r_idx) % usable_chargers) + 1
                swap_windows.append(
                    {
                        "wave": w + 1,
                        "robot_id": f"{prof}_{r_idx + 1:02d}",
                        "swap_at_min": swap_at,
                        "charger_bay": f"bay_{bay_slot}",
                        "charge_finish_min": round(swap_at + charge_m, 1),
                    }
                )

    status = "REJECT" if rejects else ("WARN" if warnings else "PASS")
    return ChargingSchedulePlan(
        fleet_name=fleet_name,
        platform_profile=prof,
        fleet_size=n_robots,
        shift_hours=round(shift_h, 2),
        line_voltage_v=round(volts, 1),
        breaker_amps=round(amps, 1),
        continuous_derate=round(derate, 3),
        safe_circuit_watts=round(safe_watts, 1),
        charger_watts=round(c_watts, 1),
        max_parallel_chargers=breaker_max_chargers,
        available_chargers=owned_chargers,
        active_chargers_used=usable_chargers,
        peak_power_watts=round(peak_watts, 1),
        circuit_load_pct=round(load_pct, 2),
        min_spare_packs_required=min_spares,
        provided_spare_packs=spares_owned,
        total_swaps_in_shift=total_swaps,
        status=status,
        swap_windows=swap_windows,
        warnings=warnings,
        reject_reasons=rejects,
    )


def plan_fleet_json_text(text: str) -> ChargingSchedulePlan:
    try:
        obj = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed fleet config JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise ValueError("Root JSON must be an object.")
    return plan_fleet_charging(**obj)


def plan_fleet_file(path: str | Path) -> ChargingSchedulePlan:
    return plan_fleet_json_text(Path(path).read_text(encoding="utf-8"))


def build_demo_fleet_config_json() -> str:
    """Return a clean 6-robot Unitree G1 6-hour show fleet on a 220V 32A circuit."""
    demo = {
        "fleet_name": "g1_stage_show_6pack_32a_demo",
        "platform_profile": "g1",
        "fleet_size": 6,
        "shift_hours": 6.0,
        "line_voltage_v": 220.0,
        "breaker_amps": 32.0,
        "continuous_derate": 0.80,
        "available_chargers": 8,
        "provided_spare_packs": 7,
    }
    return json.dumps(demo, indent=2) + "\n"
