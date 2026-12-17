# 宇树多机电池充电轮换与配电功率预算工具 (`unitree-fleet-power-charging-scheduler`)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-0_(stdlib_only)-teal.svg)](pyproject.toml)
[![Unit Tests](https://img.shields.io/badge/Unit_Tests-12%2F12_Passing-brightgreen.svg)](tests/test_fleet_charging.py)

**[English README](README.md) · [中英双语配电与换电规范](docs/FLEET_POWER_GATES_ZH_EN.md) · [在线项目页](https://guma-robots.github.io/unitree-fleet-power-charging-scheduler/)**

零第三方依赖的纯 Python 命令行工具，面向宇树 `Go2 / R1 / G1 / B2` 商演车队与工业巡检站运维团队。离线核算连续作业所需的最低备用电池数量、按 `16 A` / `32 A` 单回路空开 `80%` 持续降额阈值限制并发充电器路数防止跳闸，并自动排出错峰换电与回充时间表。

## 机型默认功耗与单回路防跳闸上限

| 机型配置 | 单电续航 | 充满耗时 | 单充功率 | `220V 16A` 并发上限（`2,816 W`） | `220V 32A` 并发上限（`5,632 W`） |
|---|---|---|---|---|---|
| `go2` | `90 分钟` | `90 分钟` | `320 W` | 最多 `8` 台同充 | 最多 `17` 台同充 |
| `r1` | `60 分钟` | `75 分钟` | `420 W` | 最多 `6` 台同充 | 最多 `13` 台同充 |
| `g1` | `100 分钟` | `110 分钟` | `550 W` | 最多 `5` 台同充 | 最多 `10` 台同充 |
| `b2` | `180 分钟` | `150 分钟` | `1,200 W` | 最多 `2` 台同充 | 最多 `4` 台同充 |

## 快速上手

只需 Python 3.9+ 标准库即可直接运行：

```bash
git clone https://github.com/guma-robots/unitree-fleet-power-charging-scheduler.git
cd unitree-fleet-power-charging-scheduler
PYTHONPATH=src python -m unitree_fleet_charging.cli demo
```

分别实测仓库自带的 6 台 G1 `32A` 合格排程与 `110V 10A` 跳闸拦截案例：

```bash
PYTHONPATH=src python -m unitree_fleet_charging.cli schedule --input examples/g1_show_fleet_32a_pass.json
PYTHONPATH=src python -m unitree_fleet_charging.cli schedule --input examples/breaker_trip_under_spares_reject.json --format json
```

运行 12 项单元测试：

```bash
PYTHONPATH=src python -B -m unittest discover -s tests -v
```

## 工程平台与二手机型核验入口

本仓库全部代码均为 MIT 开源离线配电与换电核算工具。如需体验多机编舞预览、数采质检或评估二手机型与备用电池包，可访问以下官方公开站点：

| 平台入口 | 用途说明 | 链接 |
|---|---|---|
| Motion Studio 免登录演示 | 商演多机编舞与动作预览 | [www.lllrobots.com/motion-demo/](https://www.lllrobots.com/motion-demo/) |
| Robots Studio 免登录演示 | 宇树整机与站点离线配置预览 | [www.lllrobots.com/studio-demo/](https://www.lllrobots.com/studio-demo/) |
| DAQ Center 免登录演示 | 遥操与数采回合质检工作台 | [www.lllrobots.com/daq-demo/](https://www.lllrobots.com/daq-demo/) |
| 鼓马机器人出海站 | Unitree Go2 / R1 / G1 / B2 / H2 整机出口与集采 | [goomrobot.com](https://goomrobot.com/) |
| 机复宝（广州夏蛙科技） | 48 项二手具身/电池 SOH 验机与 212 款行情 | [robsbao.com](https://robsbao.com/) |
| Hugging Face 基准数据集 | 公开 Unitree Sim2Real 预检数据集卡 | [zbr/unitree-sim2real-preflight-bench](https://huggingface.co/datasets/zbr/unitree-sim2real-preflight-bench) |

## 联系与维护团队

由上海鼓马机器人有限公司 / 广州夏蛙科技有限公司工程团队维护：
1. 官方邮箱：`hi@lllrobots.com` · `hello@info.robotandpet.com`
2. 咨询热线：`400-160-6010`（鼓马机器人） · `400-110-1606`（机复宝） · WhatsApp `+86 199 0379 9558`
3. 安全与排程问题反馈：见 [SECURITY.md](SECURITY.md)
