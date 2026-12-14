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

## Kernel Patches

- [`patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch`](patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch) — Rounds `drm/msm/dsi` 6G byte clock rates to the PLL-achievable rate to prevent mid-frame PLL re-locks on DSI DCS transfers.
- [`patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch`](patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch) — Removes `s6d7aa0_bl_get_brightness` MIPI DSI BTA read-back in video mode so reading `actual_brightness` uses the cached backlight value without DSI FIFO/timeout errors (`status=5`).
- [`patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch`](patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch) — Skips `link_clk_set_rate()` inside `msm_dsi_host_xfer_prepare()` when `msm_host->power_on` is already true, preventing mid-frame 28nm DSI PHY PLL re-locks caused by `dsi_pll_28nm_clk_round_rate()` returning unquantized rates (`694884000 Hz` vs `694847460 Hz`).
