# TabS8_Linux

Mainline Linux bring-up for the **Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`, `samsung-gt58`, Qualcomm MSM8916)** — transitioning from Android/LineageOS 18.1 (`3.10.108` 32-bit) to `aarch64` mainline Linux (Wayland / Phosh or X11 / XFCE4 via `lk2nd` + postmarketOS).

> **Note:** Although this repository is named `TabS8_Linux`, the actual target hardware is the `SM-T355Y` (`msm8916`, 2 GB RAM, 16 GB eMMC, `768×1024` display).

## Documentation

- [Field Guide (5 Tiers)](docs/guide.md)
- [01 — Device Research](docs/01-device-research.md)
- [02 — Engineering Requirements](docs/02-requirements.md)
- [03 — Critical Analysis](docs/03-critical-analysis.md)
- [04 — Technical Specifications](docs/04-specifications.md)
- [05 — Detailed Implementation Plan](docs/05-implementation-plan.md)

## Utilities

- [`scripts/backup_device.py`](scripts/backup_device.py) — Tiered, SHA-256 verified ADB partition & userdata backup tool (streams directly to external storage with battery and free-space guards).
- [`scripts/flash_from_twrp.py`](scripts/flash_from_twrp.py) — Streams sparse rootfs & `lk2nd` images over TWRP ADB with `dd` rehearsal and device-side read-back verification.
