# Continuation

## ACTIVE_GOAL

Convert the attached **Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`, `samsung-gt58`, Qualcomm MSM8916)** from Android/LineageOS 18.1 to mainline `aarch64` Linux (Wayland / Phosh on `6.12.1-msm8916` via `lk2nd` + postmarketOS `v26.06`), built on a remote Linux host with heavy artifacts stored externally.

- **Status:** `COMPLETE`

## Completed & Verified Milestones

- **Phase 0 (Backup) — COMPLETE & VERIFIED:**
  - [`scripts/backup_device.py`](scripts/backup_device.py) completed Tiers 1, 2, and 3 verified backup (`33` files, `5.614 GB`) to external Drive storage.
- **Phase 2 (Remote Hardening & Cleanup) — COMPLETE & CLEANED UP:**
  - Hardened `postmarketOS v26.06` (`20261211-1042-nura-v26.06-phosh-samsung-gt58`, `6.12.1-msm8916` `aarch64`, Phosh Wayland, `systemd`) + `lk2nd v23.1` (`clean512k`) on remote ARM64 build host (`sup`), verified `e2fsck -fn` and sparse round-trip SHA-256, transferred artifacts to external Drive, and cleaned up both `sb` and `sup`.
- **Phase 3–4 (Flash & Boot) — COMPLETE & LIVE:**
  - Flashed via TWRP `3.5.2` using [`scripts/flash_from_twrp.py`](scripts/flash_from_twrp.py) with `dd` rehearsal and full device-side read-back verification (`recovery` untouched).
- **Phase 5 (Post-Boot Tuning & Verification) — COMPLETE & PERSISTED ACROSS REBOOT:**
  - **Storage & Memory:** Online `resize2fs /dev/loop0p2` expanded `/` to `10.4G` (`8.0G` free, `20%` used); `2.7G zstd` `zram0` swap (`vm.swappiness=100`, `vm.page-cluster=0`).
  - **Power & Systemd:** Disabled GNOME idle auto-suspend, `ambient-enabled`, and `idle-dim` (`99-tabs8-power.gschema.override`), masked `sleep-inhibitor.service` (empty `/sys/power/state`), disabled Wi-Fi power-save (`wifi.powersave = 2`); `0` failed systemd units.
  - **Graphics & Audio:** Verified Freedreno `FD307` (`Mesa 26.1.6`) OpenGL ES 3.0 on GBM & Wayland and captured live `grim` framebuffer verification (`768×1024`, clean downstream of GPU); verified PulseAudio 17.0 sinks + persistent `65%` speaker cap (`/etc/systemd/user/tabs8-audio-cap.service`) for `tfa9895` protection.
  - **Modifiable Hardware & Capacitive Buttons (`tabs8-buttons`):** Bound physical Home to Phosh Overview (`toggle-overview=['XF86HomePage']`), remapped Zinitix `bt532` capacitive scan codes via hwdb (`f13`/`f14`), deployed non-grab `/dev/uinput` daemon (`tabs8-buttons.service`), `/etc/tabs8-buttons.conf`, CLI `tabs8-buttons`, and Phosh launcher `"Hardware Buttons"`.
  - **Recovery Note:** Mainline `6.12.1` `reboot recovery` does not trigger Samsung `aboot` to enumerate ADB TWRP automatically; TWRP (`recovery`) stays intact for physical `Vol+ + Home + Power` entry.
- **Phase 6 (Documentation & Custom Kernel Fix) — COMPLETE:**
  - Added 5-tier [`docs/guide.md`](docs/guide.md) and finalized [`docs/05-implementation-plan.md`](docs/05-implementation-plan.md).
  - Built, installed, and verified **`6.12.1-msm8916-dsifix`** (`/boot/vmlinuz-dsifix`, `/boot/msm8916-samsung-gt58-dsifix.dtb`, `/boot/initramfs-dsifix`, `/lib/modules/6.12.1-msm8916-dsifix/`) combining [`patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch`](patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch) (DSI 6G PLL byte clock rounding), [`patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch`](patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch) (drop `s6d7aa0` DSI BTA `.get_brightness` read in video mode), and [`patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch`](patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch) (skip `link_clk_set_rate()` in `msm_dsi_host_xfer_prepare()` while `msm_host->power_on` is true, bypassing the unquantized 28nm PHY `dsi_pll_28nm_clk_round_rate()`). Verified via live `clk:clk_set_rate` ftrace (`DRM_active=1`) across `[140, 200, 100, 220, 180]` writes + reads: `0` DSI/pixel/byte clock rate changes (`ZERO_DSI_CLK_SET_RATE`) and `0` DSI/EPROTO/MDP5 underrun errors in `dmesg`, with stock `6.12.1-msm8916` kept as fallback in `/boot/extlinux/extlinux.conf`.
- **Phase 7 (Live MAX77849 Charging, Breathing Dark Charging UI & Native Battery Icon) — COMPLETE & VERIFIED:**
  - Enabled `i2c@78b5000` (`blsp_i2c1`, `100 kHz`) in `/boot/msm8916-samsung-gt58-dsifix.dtb` (`.bak` saved) with [`device/i2c-dev.conf`](device/i2c-dev.conf) to expose `MAX77849` on `i2c-1` (`0x25` MUIC `ID=0x9d`, `0x66` Charger `ID=0x49/0x02`); confirmed no physical top-bezel charging LED exists on `SM-T355Y`.
  - Deployed [`device/tabs8-charger`](device/tabs8-charger) (`tabs8-charger.service`): direct `I2C_SMBUS` ioctls, chip ID guard, BC1.2 detection retry, thermal caps (`45°C` → `500 mA`/`4.20 V`, cutoff outside `[0, 55)°C`), `1800 mA` DCP target, resistance-aware `25 mA` adaptive AICL (`CHG_DTLS_02` `BYP_DTLS_CHGIN_REG=0x08`, `5`-tick / `~10 s` mild-sag hold, `15 s` upward probe, `cable_r_mohm` telemetry), and automatic idle-charging `powersave` CPU governor (`200 MHz` after `20 s` idle, restoring `schedutil` on touch/button IRQ, unplug, or exit).
  - Deployed [`device/tabs8-charge-ui`](device/tabs8-charge-ui) (`tabs8-charge-ui.service`, [`device/tabs8-charge-screen.desktop`](device/tabs8-charge-screen.desktop), [`device/90-tabs8-backlight.rules`](device/90-tabs8-backlight.rules)): pinned lockscreen notification (`mV · mA (W)` + telemetry), pure `#000000` `GtkLayerShell.Layer.OVERLAY` breathing Dark Charging Screen (`5 s` dark / `2 s` in / `1 s` bright / `2 s` out, `Mutter.DisplayConfig` `PowerSaveMode=0` wake, `/proc/interrupts` idle detection, `5 s` loose-cable amber warning).
  - Built and hot-reloaded `max17042_battery.ko.zst` with [`patches/0004-power-supply-max17042-infer-status-from-current.patch`](patches/0004-power-supply-max17042-infer-status-from-current.patch) so Phosh's native top-bar battery icon displays the charging lightning bolt and `upower` time-to-full without overlay hacks.

## Optional User Follow-Ups

1. Test pressing **Home** inside an app, **Right capacitive (Back)**, and **Left capacitive (Menu)** on the live tablet to confirm Zinitix capacitive touchkey interrupts match expectations.
2. Move the Quick Settings brightness slider on the tablet to visually confirm the bottom strip scanout corruption no longer appears under `6.12.1-msm8916-dsifix`.
