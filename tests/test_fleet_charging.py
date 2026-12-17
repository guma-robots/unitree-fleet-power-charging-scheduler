import json
from pathlib import Path
import tempfile
import unittest

from unitree_fleet_charging import (
    build_demo_fleet_config_json,
    cli_main,
    plan_fleet_charging,
    plan_fleet_json_text,
)


class TestFleetCharging(unittest.TestCase):
    def test_01_demo_g1_6_robots_32a_passes(self) -> None:
        plan = plan_fleet_json_text(build_demo_fleet_config_json())
        self.assertEqual(plan.status, "PASS")
        self.assertEqual(plan.fleet_size, 6)
        self.assertEqual(plan.max_parallel_chargers, 10)  # 220*32*0.8=5632W / 550W = 10
        self.assertEqual(plan.active_chargers_used, 8)
        self.assertLessEqual(plan.peak_power_watts, plan.safe_circuit_watts)
        self.assertGreater(len(plan.swap_windows), 0)

    def test_02_insufficient_spares_rejected(self) -> None:
        plan = plan_fleet_charging(
            4,
            platform_profile="g1",
            shift_hours=6.0,
            line_voltage_v=220.0,
            breaker_amps=32.0,
            provided_spare_packs=2,
        )
        self.assertEqual(plan.status, "REJECT")
        self.assertTrue(any("Insufficient spare" in r for r in plan.reject_reasons))

    def test_03_single_charger_exceeding_breaker_rejected(self) -> None:
        # 110V 10A * 0.8 = 880W < B2 1200W charger -> 0 parallel bays fit safely
        plan = plan_fleet_charging(
            2,
            platform_profile="b2",
            shift_hours=8.0,
            line_voltage_v=110.0,
            breaker_amps=10.0,
        )
        self.assertEqual(plan.status, "REJECT")
        self.assertEqual(plan.max_parallel_chargers, 0)
        self.assertTrue(any("exceeds continuous safe breaker budget" in r for r in plan.reject_reasons))

    def test_04_owned_chargers_throttled_to_16a_breaker_warns(self) -> None:
        # 220V 16A * 0.8 = 2816W -> G1 550W fits max 5 chargers; owning 7 triggers throttle WARN
        plan = plan_fleet_charging(
            4,
            platform_profile="g1",
            shift_hours=4.0,
            line_voltage_v=220.0,
            breaker_amps=16.0,
            available_chargers=7,
            provided_spare_packs=6,
        )
        self.assertEqual(plan.max_parallel_chargers, 5)
        self.assertEqual(plan.active_chargers_used, 5)
        self.assertLessEqual(plan.peak_power_watts, plan.safe_circuit_watts)
        self.assertEqual(plan.status, "WARN")
        self.assertTrue(any("throttling parallel slots" in w for w in plan.warnings))

    def test_05_short_shift_within_one_pack_requires_zero_spares(self) -> None:
        plan = plan_fleet_charging(5, platform_profile="b2", shift_hours=2.5, provided_spare_packs=0)
        self.assertEqual(plan.status, "PASS")
        self.assertEqual(plan.min_spare_packs_required, 0)
        self.assertEqual(plan.total_swaps_in_shift, 0)

    def test_06_go2_r1_profiles_and_staggered_bays(self) -> None:
        p_go2 = plan_fleet_charging(4, platform_profile="go2", shift_hours=5.0, breaker_amps=16.0, available_chargers=5)
        p_r1 = plan_fleet_charging(6, platform_profile="r1", shift_hours=4.0, breaker_amps=32.0, available_chargers=9)
        self.assertEqual(p_go2.status, "PASS")
        self.assertEqual(p_r1.status, "PASS")
        self.assertGreater(p_r1.total_swaps_in_shift, 0)

    def test_07_charger_throughput_backlog_increases_min_spares(self) -> None:
        # 8x G1 robots on 16A breaker (max 5 chargers) for 8h -> drain faster than 5 bays charge -> backlog buffer
        plan = plan_fleet_charging(
            8,
            platform_profile="g1",
            shift_hours=8.0,
            line_voltage_v=220.0,
            breaker_amps=16.0,
            available_chargers=2,
        )
        self.assertGreater(plan.min_spare_packs_required, 8)
        self.assertTrue(any("backlog" in w or "buffer pack" in w for w in plan.warnings))

    def test_08_near_limit_breaker_load_warns(self) -> None:
        # 220V 16A * 0.8 = 2816W; 5 * 550W = 2750W -> 97.66% (> 95%)
        plan = plan_fleet_charging(
            3,
            platform_profile="g1",
            shift_hours=4.0,
            line_voltage_v=220.0,
            breaker_amps=16.0,
            available_chargers=5,
            provided_spare_packs=5,
        )
        self.assertGreater(plan.circuit_load_pct, 95.0)
        self.assertEqual(plan.status, "WARN")

    def test_09_invalid_profile_and_zero_fleet_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            plan_fleet_charging(4, platform_profile="unknown_dog")
        with self.assertRaises(ValueError):
            plan_fleet_charging(0, platform_profile="g1")

    def test_10_nan_and_negative_inputs_fail_closed(self) -> None:
        with self.assertRaises(ValueError):
            plan_fleet_charging(4, shift_hours=float("nan"))
        with self.assertRaises(ValueError):
            plan_fleet_charging(4, breaker_amps=-16.0)

    def test_11_zero_owned_chargers_rejected(self) -> None:
        plan = plan_fleet_charging(2, platform_profile="go2", shift_hours=4.0, available_chargers=0, provided_spare_packs=20)
        self.assertEqual(plan.status, "REJECT")
        self.assertTrue(any("available_chargers must be >= 1" in r for r in plan.reject_reasons))

    def test_12_cli_demo_schedule_strict_and_json_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "warn_fleet.json"
            out_json = Path(tmp) / "plan.json"
            cfg.write_text(
                json.dumps(
                    {
                        "fleet_name": "tight_breaker",
                        "platform_profile": "g1",
                        "fleet_size": 3,
                        "shift_hours": 4.0,
                        "line_voltage_v": 220.0,
                        "breaker_amps": 16.0,
                        "available_chargers": 7,
                        "provided_spare_packs": 6,
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(cli_main(["demo"]), 0)
            self.assertEqual(cli_main(["schedule", "--input", str(cfg), "--format", "json", "--out", str(out_json)]), 0)
            payload = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(payload["status"], "WARN")
            self.assertEqual(cli_main(["schedule", "--input", str(cfg), "--strict"]), 1)


if __name__ == "__main__":
    unittest.main()
