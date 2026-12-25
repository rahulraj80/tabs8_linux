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

## Device Charging & UI Stack

- [`device/tabs8-charger`](device/tabs8-charger) — Userspace Maxim `MAX77849` charger & MUIC daemon (`I2C_SMBUS` ioctl, chip ID guard, BC1.2 detection retry, thermal limits, adaptive `25 mA` AICL with `10 s` sag hold and `15 s` upward probing up to `1800 mA` DCP, `cable_r_mohm` resistance telemetry, and automatic idle-charging `powersave` CPU governor at `200 MHz`).
- [`device/tabs8-charger.service`](device/tabs8-charger.service) — Systemd unit for `tabs8-charger daemon`.
- [`device/tabs8-charge-ui`](device/tabs8-charge-ui) — Pinned lockscreen charging notification (`mV · mA (W)` + telemetry) and pure-black breathing Dark Charging Screen (`GtkLayerShell` overlay, `5 s` dark / `2 s` ramp in / `1 s` bright / `2 s` ramp out, `Mutter.DisplayConfig` wake, `/proc/interrupts` idle monitor, `5 s` loose-cable grace warning).
- [`device/tabs8-charge-ui.service`](device/tabs8-charge-ui.service) — Systemd user unit for `tabs8-charge-ui daemon`.
- [`device/tabs8-charge-screen.desktop`](device/tabs8-charge-screen.desktop) — Phosh app-grid launcher (`"Charging Screen"`).
- [`device/90-tabs8-backlight.rules`](device/90-tabs8-backlight.rules) — Udev rule granting `video` group write access to backlight brightness for hardware breathing.
- [`device/i2c-dev.conf`](device/i2c-dev.conf) — `modules-load.d` config loading `i2c-dev` for `78b5000.i2c`.

## Kernel Patches

- [`patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch`](patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch) — Rounds `drm/msm/dsi` 6G byte clock rates to the PLL-achievable rate to prevent mid-frame PLL re-locks on DSI DCS transfers.
- [`patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch`](patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch) — Removes `s6d7aa0_bl_get_brightness` MIPI DSI BTA read-back in video mode so reading `actual_brightness` uses the cached backlight value without DSI FIFO/timeout errors (`status=5`).
- [`patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch`](patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch) — Skips `link_clk_set_rate()` inside `msm_dsi_host_xfer_prepare()` when `msm_host->power_on` is already true, preventing mid-frame 28nm DSI PHY PLL re-locks caused by `dsi_pll_28nm_clk_round_rate()` returning unquantized rates (`694884000 Hz` vs `694847460 Hz`).
- [`patches/0004-power-supply-max17042-infer-status-from-current.patch`](patches/0004-power-supply-max17042-infer-status-from-current.patch) — Infers `Charging` / `Full` / `Discharging` status from `MAX17042_Current` when `power_supply_am_i_supplied()` returns `-ENODEV`, enabling Phosh's native top-bar charging icon and `upower` time-to-full estimate without a kernel `max77849` power_supply driver.
