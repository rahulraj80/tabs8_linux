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

## Device Charging, Performance & UI Stack

- [`device/tabs8-charger`](device/tabs8-charger) — Userspace Maxim `MAX77849` charger & MUIC daemon (`I2C_SMBUS` ioctl, chip ID guard, Samsung `CHG_CNFG_01=0x30`/`03=0x38`/`12=0x27` init & reset recovery, BC1.2 detection retry, thermal limits, false-full/timer restart recovery below `95%`, adaptive `25 mA` AICL with `10 s` sag hold, Samsung `BYP_REG_LOOP` guard, and `15 s` upward probing up to `ILIM=1800 mA` / Samsung `CC=1200 mA` DCP, `MAX17047` `ICHGTerm=60 mA` + `FullCAP`/`RepSOC` corruption guard, `3.35 V` over-discharge auto-shutdown, `cable_r_mohm` / `capacity_health_pct` / `ocv_mv` / `batt_esr_mohm` telemetry, `schedutil/rate_limit_us = 4000` guard, and `5 s` unplugged / `2 s` charging adaptive polling).
- [`device/tabs8-charger.service`](device/tabs8-charger.service) — Systemd unit for `tabs8-charger daemon`.
- [`device/tabs8-charge-ui`](device/tabs8-charge-ui) — Pinned lockscreen charging notification (throttled `≥ 15 s`, skipped when overlay active) and pure-black breathing Dark Charging Screen (`GtkLayerShell` overlay, `BREATHE_FLOOR=15`, `180 s` unlocked idle timeout, single auto-wake per plug-in, preserves dim user brightness, displays `health · capacity% (cycles)` wear metric).
- [`device/tabs8-charge-ui.service`](device/tabs8-charge-ui.service) — Systemd user unit (`ConditionUser=!root`) for `tabs8-charge-ui daemon`.
- [`device/tabs8-audio-cap.service`](device/tabs8-audio-cap.service) — Systemd user unit (`ConditionUser=!root`) enforcing `<= 65%` speaker cap on `tfa9895`.
- [`device/tabs8-charge-screen.desktop`](device/tabs8-charge-screen.desktop) — Phosh app-grid launcher (`"Charging Screen"`).
- [`device/90-tabs8-backlight.rules`](device/90-tabs8-backlight.rules) — Udev rule granting `video` group write access to backlight brightness for hardware breathing.
- [`device/99-tabs8-schedutil.conf`](device/99-tabs8-schedutil.conf) — `tmpfiles.d` rule setting `schedutil/rate_limit_us = 4000` (fixing the `msm8916` `CPUFREQ_ETERNAL` `6.44 s` scaling lag default).
- [`device/99-tabs8-power.gschema.override`](device/99-tabs8-power.gschema.override) — Safe global power/idle defaults only (`sleep-inactive-*-type='nothing'`, `idle-dim=false`, `idle-delay=180`). Personal UX tweaks (`require-unlock=false`, `enable-animations=false`, `toolkit-accessibility=false`, `scale-to-fit=true`) MUST stay in `user` `dconf` only — setting them globally crashes the `phrog` greeter (`uid=113`) inside `libhandy`.
- [`device/squeekboard/`](device/squeekboard/) — SSH-optimized ASCII-only Squeekboard YAML layouts (`us.yaml`, `us_wide.yaml`, `terminal/us.yaml`, `terminal/us_wide.yaml`) with `Shift` on Row 4 left, `123` on Row 5 left, `Ctrl` bottom-left, top utility row (`Hm`/`End`/`pUp`/`pDn`/`Del`, icon-only `Cut`/`Copy`/`Paste` sending `XF86Cut`/`XF86Copy`/`XF86Paste`, `F1–F5`/`F10`/`Fn`), 1-tap `fn` view (including `Search`/`XF86Search` to avoid GTK3's `< max_keycode` off-by-one bug skipping `XF86Paste`), dedicated `1–0` number row, `Esc`/`Tab`/`Ctrl`/`Alt`/`|`/`/`/`-`/`~`/arrows, no globe key on main rows, and zero accidental long-press special-character popovers (`squeekboard-systemd` replaces Stevia natively).
- [`device/squeekboard-oneshot-override.conf`](device/squeekboard-oneshot-override.conf) — Systemd user drop-in (`/etc/systemd/user/mobi.phosh.OSK.service.d/override.conf`) running `/usr/local/bin/squeekboard` built with [`patches/squeekboard-0001-oneshot-ctrl.patch`](patches/squeekboard-0001-oneshot-ctrl.patch) for one-shot auto-unlatching `Ctrl` (stock `/usr/bin/squeekboard` kept for rollback).
- [`device/gtk3-clipboard.css`](device/gtk3-clipboard.css) — GTK3 `@binding-set` (`~/.config/gtk-3.0/gtk.css`) binding `XF86Cut`/`XF86Copy`/`XF86Paste` on `entry` and `textview`.
- [`device/phoc.ini`](device/phoc.ini) — Wayland compositor config with `xwayland=false` for pure-Wayland RAM/battery savings.
- [`device/foot.ini`](device/foot.ini) — Lightweight Wayland terminal (`foot`) config for SSH/`tmux` (`term=xterm-256color`, `Adwaita Mono:size=12`, dark high-contrast palette, 5,000-line scrollback).
- [`device/sakura.conf`](device/sakura.conf) — Lightweight GTK3/Wayland tabbed terminal (`sakura`) config for multi-server remote `tmux` sessions without nesting `tmux` (dark theme, `Adwaita Mono 12`, always-visible top tab bar, close buttons, `XF86Copy`/`XF86Paste` 1-tap bindings with `copy_accelerator=0`, no scrollbar, 5,000-line scrollback).
- [`device/i2c-dev.conf`](device/i2c-dev.conf) — `modules-load.d` config loading `i2c-dev` for `78b5000.i2c`.

## Kernel Patches

- [`patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch`](patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch) — Rounds `drm/msm/dsi` 6G byte clock rates to the PLL-achievable rate to prevent mid-frame PLL re-locks on DSI DCS transfers.
- [`patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch`](patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch) — Removes `s6d7aa0_bl_get_brightness` MIPI DSI BTA read-back in video mode so reading `actual_brightness` uses the cached backlight value without DSI FIFO/timeout errors (`status=5`).
- [`patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch`](patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch) — Skips `link_clk_set_rate()` inside `msm_dsi_host_xfer_prepare()` when `msm_host->power_on` is already true, preventing mid-frame 28nm DSI PHY PLL re-locks caused by `dsi_pll_28nm_clk_round_rate()` returning unquantized rates (`694884000 Hz` vs `694847460 Hz`).
- [`patches/0004-power-supply-max17042-infer-status-from-current.patch`](patches/0004-power-supply-max17042-infer-status-from-current.patch) — Infers `Charging` / `Full` / `Discharging` status from `MAX17042_Current` when `power_supply_am_i_supplied()` returns `-ENODEV`, enabling Phosh's native top-bar charging icon and `upower` time-to-full estimate without a kernel `max77849` power_supply driver.
- [`patches/0005-power-supply-max17042-scale-cycle-count.patch`](patches/0005-power-supply-max17042-scale-cycle-count.patch) — Scales `MAX17042_Cycles` (`0x17`, `1%` per LSB) by `/ 100` (`* 16 / 100` for `MAX17055`) so `cycle_count` and `upower` report integer full charge cycles instead of raw percentages (note: register `0x17` resets on fuel-gauge POR).
