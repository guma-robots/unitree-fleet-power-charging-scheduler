# Fleet Power & Battery Rotation Specification (ZH / EN)

Offline scheduling and breaker safety rules enforced by `unitree-fleet-charge` (`v1.0.0`).

## 1. Continuous Breaker Budget / 单回路持续防跳闸预算

1. Safe continuous circuit wattage is `line_voltage_v * breaker_amps * continuous_derate` (`0.80` default).
2. Maximum parallel chargers on one branch circuit is `floor(safe_circuit_watts / charger_watts)`. If `max_parallel_chargers < 1`, scheduling rejects immediately.
3. When owned chargers exceed `max_parallel_chargers`, active bays throttle to the safe limit with `WARN`; peak load `> 95%` of continuous limit emits `WARN`.

## 2. Spare Battery Sizing & Staggered Waves / 备电数量与错峰换电波次

1. Shifts `<= pack_runtime_min` require `0` spare packs.
2. Longer shifts evaluate both turnaround ratio `(charge_time_min + swap_overhead_min) / pack_runtime_min` and charging-bay throughput backlog when drain rate exceeds bay recovery rate.
3. Providing fewer packs than `min_spare_packs_required` triggers `REJECT` (`exit 1`).
