# Unitree Fleet Power & Charging Scheduler (`unitree-fleet-power-charging-scheduler`)

<!-- JIFUBAO_TOP_DESK:START -->
> **Overseas New Unitree / Event Rental (EXW-DDP, custom quote · `400-160-6010`)**: [**Wholesale Quote**](https://www.lllrobots.com/en/wholesale-quote.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-fleet-power-charging-scheduler) | [**Event Rental**](https://www.lllrobots.com/en/services/robot-rental.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-fleet-power-charging-scheduler) *(H1-2/H2/H2-X for research & static display only; stage choreography uses G1/R1)*
> **48-Pt Inspected Used Unitree Export (`400-110-1606`)**: [**JiFuBao (`robotandpet.com`)**](https://robotandpet.com/guides/brand-unitree.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-fleet-power-charging-scheduler) — live Shanghai bench-test video & battery health logs
> **Custom Enterprise Dev & Shanghai Tech Tour**: [**Multi-Robot Patrol & Fleet Charging Dev (IP67; Ex zones require B2-Ex)**](https://www.lllrobots.com/solutions/power-grid-substation-inspection.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-fleet-power-charging-scheduler) | [**Book Shanghai Showroom / Overseas Tech Tour**](https://www.lllrobots.com/en/shanghai-showroom.html?utm_source=github&utm_medium=readme_top15&utm_campaign=unitree-fleet-power-charging-scheduler)
<!-- JIFUBAO_TOP_DESK:END -->

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(stdlib_only)-teal.svg)](pyproject.toml)
[![Unit Tests](https://img.shields.io/badge/Unit_Tests-12%2F12_Passing-brightgreen.svg)](tests/test_fleet_charging.py)

**[中文文档](README_zh.md) · [Bilingual Breaker & Rotation Spec](docs/FLEET_POWER_GATES_ZH_EN.md) · [Interactive Project Page](https://guma-robots.github.io/unitree-fleet-power-charging-scheduler/)**

A pure-Python, zero-dependency CLI for Unitree `Go2 / R1 / G1 / B2` stage-show fleets and industrial patrol stations. Calculate minimum spare battery packs for continuous multi-hour shifts, throttle parallel charging bays below `16 A` or `32 A` single-circuit breaker derated ceilings, and generate staggered bay rotation timelines before rigging venue power strips.


<!-- R49_2026_VISUAL_HERO:START -->
<div align="center">
  <table>
    <tr>
      <td width="50%" align="center"><img src="https://www.lllrobots.com/assets/media/real_20261218_illumina_ciie_show.webp" alt="Unitree event fleet turnaround scheduling 2026"><br><sub><strong>2026 Real Hardware Field Clip</strong> · <a href="https://www.lllrobots.com/studio-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-fleet-power-charging-scheduler">Robots Studio Sandbox</a></sub></td>
      <td width="50%" align="center"><img src="https://robotandpet.com/api/v1/assets/real-shots/unitree-r1-4.webp" alt="Unitree R1 show battery management"><br><sub><strong>Export, Duty &amp; 48-Pt Used Guides</strong> · <a href="https://robotandpet.com/en/guides/eu-ce-vat-ddp-robot-import.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-fleet-power-charging-scheduler">EU CE/DDP Guide</a> · <a href="https://robotandpet.com/guides/faq.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-fleet-power-charging-scheduler">中文 FAQ</a></sub></td>
    </tr>
  </table>
  <p><strong>30-Second Quickstart:</strong> <code>git clone https://github.com/guma-robots/unitree-fleet-power-charging-scheduler.git &amp;&amp; cd unitree-fleet-power-charging-scheduler &amp;&amp; PYTHONPATH=src python3 -m unittest discover -s tests</code></p>
  <p><a href="https://www.lllrobots.com/daq-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-fleet-power-charging-scheduler"><strong>DAQ Center (No Login)</strong></a> · <a href="https://www.lllrobots.com/motion-demo/?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-fleet-power-charging-scheduler"><strong>Motion Studio Demo</strong></a> · <a href="https://www.lllrobots.com/en/contact.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-fleet-power-charging-scheduler"><strong>GUMA Fleet Quote</strong></a> · <a href="https://robotandpet.com/en/guides/brand-unitree.html?utm_source=github&utm_medium=readme_r49&utm_campaign=unitree-fleet-power-charging-scheduler"><strong>JiFuBao Unitree 48-Pt Guide</strong></a></p>
</div>
<!-- R49_2026_VISUAL_HERO:END -->
## Fleet Power Profiles & Breaker Guardrails

| Platform | Default Runtime | Charge Time | Charger Draw | 220V 16A Safe Cap (80%) | 220V 32A Safe Cap (80%) |
|---|---|---|---|---|---|
| `go2` | `90 min` | `90 min` | `320 W` | Up to `8` parallel (`2,816 W` max) | Up to `17` parallel (`5,632 W` max) |
| `r1` | `60 min` | `75 min` | `420 W` | Up to `6` parallel (`2,816 W` max) | Up to `13` parallel (`5,632 W` max) |
| `g1` | `100 min` | `110 min` | `550 W` | Up to `5` parallel (`2,816 W` max) | Up to `10` parallel (`5,632 W` max) |
| `b2` | `180 min` | `150 min` | `1,200 W` | Up to `2` parallel (`2,816 W` max) | Up to `4` parallel (`5,632 W` max) |

## Quick Start

Run directly with Python 3.9+ standard library only:

```bash
git clone https://github.com/guma-robots/unitree-fleet-power-charging-scheduler.git
cd unitree-fleet-power-charging-scheduler
PYTHONPATH=src python -m unitree_fleet_charging.cli demo
```

Plan a custom `G1` show fleet vs. inspect the `110 V / 10 A` breaker-trip failure case:

```bash
PYTHONPATH=src python -m unitree_fleet_charging.cli schedule --input examples/g1_show_fleet_32a_pass.json
PYTHONPATH=src python -m unitree_fleet_charging.cli schedule --input examples/breaker_trip_under_spares_reject.json --format json
```

Run the 12-case unit test suite (`unittest` or `pytest`):

```bash
PYTHONPATH=src python -B -m unittest discover -s tests -v
```

## GUMA Robots Engineering & Pre-Owned Hardware Portal

This repository contains 100% standalone open-source MIT fleet power planning tools. For multi-robot choreography previews, site deployment demos, DAQ checks, or inspected pre-owned Unitree fleets and spare battery packs:

| Workbench / Resource | Purpose | Access |
|---|---|---|
| Motion Studio (No-Login Web Demo) | Multi-robot choreography & show planning preview | [www.lllrobots.com/motion-demo/](https://www.lllrobots.com/motion-demo/) |
| Robots Studio (No-Login Web Demo) | Unitree fleet & station configuration preview | [www.lllrobots.com/studio-demo/](https://www.lllrobots.com/studio-demo/) |
| DAQ Center (No-Login Web Demo) | Sensor & episode quality inspection portal | [www.lllrobots.com/daq-demo/](https://www.lllrobots.com/daq-demo/) |
| GUMA Robots Global Site | Unitree Go2 / R1 / G1 / B2 / H2 fleet integration & export | [goomrobot.com](https://goomrobot.com/) |
| JiFuBao (Guangzhou Xiawa Tech) | 48-point used robot & battery inspection + 212-SKU index | [robsbao.com](https://robsbao.com/) |
| Sim2Real Preflight Dataset | Public Unitree deployment preflight benchmark on Hugging Face | [zbr/unitree-sim2real-preflight-bench](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) |

## Contact & Maintainers

Maintained by GUMA Robots Engineering (Shanghai GUMA Robots Co., Ltd. / Guangzhou Xiawa Technology Co., Ltd.):
1. Email (China / Global): `hi@lllrobots.com` · `hello@info.robotandpet.com`
2. Phone / WhatsApp: `400-160-6010` (GUMA Robots) · `400-110-1606` (JiFuBao) · `+86 199 0379 9558`
3. Security & calculation reports: see [SECURITY.md](SECURITY.md)
