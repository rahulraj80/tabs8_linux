# Continuation

## ACTIVE_GOAL

Convert the attached **Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`, `samsung-gt58`, Qualcomm MSM8916)** from Android/LineageOS 18.1 to mainline `aarch64` Linux (Wayland / Phosh or X11 / XFCE4 via `lk2nd` + postmarketOS), built on the remote x86_64 host with heavy artifacts stored externally.

## Current State

- **Phase 0 (Backup) — COMPLETE & VERIFIED:**
  - Created [`scripts/backup_device.py`](scripts/backup_device.py) and completed Tiers 1, 2, and 3 verified backup (`33` files, `5.614 GB`) to the external Drive backup directory (device-vs-host SHA-256 matched on all raw/gzip partitions; `userdata` media & app/data tarballs verified readable).
- **Research & Engineering Docs — COMPLETE:**
  - [01 — Device Research](docs/01-device-research.md)
  - [02 — Engineering Requirements](docs/02-requirements.md)
  - [03 — Critical Analysis](docs/03-critical-analysis.md)
  - [04 — Technical Specifications](docs/04-specifications.md)
  - [05 — Detailed Implementation Plan](docs/05-implementation-plan.md)
- **Device State:** Untouched on LineageOS 18.1 (zero flash writes performed).

## Next (Paused at Phase 1 Gate)

Awaiting operator decisions and wall-charge gate (`>= 70%` battery) before starting Phase 2 remote build:
1. UI choice: **Phosh (Wayland)** vs **XFCE4 (X11)**.
2. Branch choice: **postmarketOS `v26.06` (`samsung-gt58`)** vs **`edge` (`qcom-msm8916`)**.
3. Rootfs target: **microSD card** (non-destructive trial) vs **internal eMMC `userdata`**.
4. Modem / LTE (`ModemManager`): enable or omit.
