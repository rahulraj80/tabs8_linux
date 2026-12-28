# TabS8_Linux Field Guide (`SM-T355Y` / `samsung-gt58`)

Mainline Linux `6.12.1-msm8916` (`aarch64`) + postmarketOS `v26.06` (Phosh Wayland) guide for the **Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`, `gt58lte-aus`)**.

---

## Tier 1 — 30-Second Pitch

`TabS8_Linux` converts the `SM-T355Y` from an aging 32-bit Android build into an actively maintained **64-bit mainline Linux (`aarch64`, kernel `6.12.1-msm8916-dsifix`) Phosh Wayland tablet** using `lk2nd v23.1` + postmarketOS `v26.06`, with hardware-accelerated Freedreno `FD307` graphics (`Mesa 26.1.6`), `2.7 GiB zstd` zram swap, a `65%` speaker-protection cap for `tfa9895`, full-disk eMMC utilization (`10.4 GiB` rootfs), zero-lockout USB/Wi-Fi SSH + TWRP recovery safety, live `MAX77849` adaptive charging with a breathing Dark Charging Screen + native top-bar charging icon (`max17042` patch `0004`), and user-modifiable hardware & capacitive bezel buttons (`tabs8-buttons`).

---

## Tier 2 — 2-Minute Presentation

### Boot & Runtime Stack
```text
Samsung aboot (T355YDOU1CQJ2, untouched)
  ├── [Vol- + Home + Power] ──▶ Download Mode (Odin / Heimdall)
  ├── [Vol+ + Home + Power] ──▶ TWRP 3.5.2 (mmcblk0p17, untouched)
  └── [boot / mmcblk0p16]   ──▶ lk2nd v23.1 (512 KiB clean boot)
         └── [extlinux.conf on mmcblk0p28 subpartition p1]
                └── Linux 6.12.1-msm8916 aarch64
                       ├── Adreno 306 / Freedreno FD307 (Mesa 26.1.6)
                       ├── Phosh + phoc Wayland + Stevia OSK
                       ├── PulseAudio 17.0 (65% speaker cap via systemd user unit)
                       ├── NetworkManager (wlan0 + usb0 unudhcpd 172.16.42.1)
                       ├── tabs8-charger + tabs8-charge-ui (MAX77849 AICL + breathing overlay)
                       └── tabs8-buttons (hwdb f13/f14 + non-grab uinput + XF86HomePage)
```

### Key Design Pillars
1. **Verified Backup First:** `scripts/backup_device.py` backs up GPT, all 25 critical partitions, `system`, `cache`, and `userdata` with device-vs-host SHA-256 verification before any write.
2. **Non-Destructive Recovery Doors:** `aboot` and TWRP (`recovery`) stay untouched, and `lk2nd` replaces only `boot`. `flash_from_twrp.py` streams sparse images over TWRP ADB with `dd` rehearsal and read-back hashes.
3. **Zero-Lockout Remote Admin:** Key-based SSH on both `usb0` (`172.16.42.1`) and LAN Wi-Fi (`nftables` port 22 open, Wi-Fi power-save disabled, auto-suspend disabled, `panic=5`).
4. **Hardware-Safe Defaults:** Auto-brightness disabled (`s6d7aa0` glitch mitigation), `65%` speaker cap (`nxp,tfa9895`), `vm.swappiness=100` on `zram0`, and modifiable Home/capacitive buttons.

---

## Tier 3 — 5-Minute Quick Start

### 1. Host Utilities
- **Tiered Android Backup (offline to external storage):**
  ```bash
  python scripts/backup_device.py --adb <path-to-adb> --out <external-backup-dir> --min-battery 12 --min-free-gb 8.0
  ```
- **Stream Sparse Rootfs & `lk2nd` via TWRP ADB:**
  ```bash
  python scripts/flash_from_twrp.py --adb <path-to-adb> --rootfs <hardened.simg> --boot <lk2nd-clean512k.img>
  ```

### 2. Connect Over SSH
- **USB Ethernet (NCM gadget):** `ssh root@172.16.42.1` (Windows: bind `Microsoft -> UsbNcm Host Device` if Samsung's composite driver leaves `NCMNET` unbound).
- **Wi-Fi LAN:** Connect to your Wi-Fi SSID in Phosh Settings, then `ssh root@<tablet-lan-ip>`.

### 3. Configure Hardware & Capacitive Buttons
- **On tablet:** Open **"Hardware Buttons"** from the Phosh app grid, or edit `/etc/tabs8-buttons.conf`.
- **Via SSH / Terminal (`user` has passwordless `sudo` for `/usr/local/bin/tabs8-buttons`):**
  ```bash
  sudo tabs8-buttons show
  sudo tabs8-buttons presets
  sudo tabs8-buttons set left apps
  sudo tabs8-buttons set right back
  sudo tabs8-buttons set home overview
  ```
- **Available presets:** `back` (`Alt+Left`), `menu` (`F10`), `overview` (`XF86HomePage`), `apps` (`Super+a`), `quick-settings` (`Super+s`), `notifications` (`Super+v`), `switch-app` (`Alt+Tab`), `close-app` (`Alt+F4`), `escape`, `xf86back`, `osk`, `disabled`, or `key:<mod>+<key>`.

---

## Tier 4 — 15-Minute Deep Dive

### Verified Hardware & Kernel Matrix (`Linux 6.12.1-msm8916` on `SM-T355Y`)

| Subsystem | Driver / Stack | Status & Tuning |
|---|---|---|
| CPU / Boot | 4× Cortex-A53 (`aarch64`), `lk2nd v23.1` | Verified `6.12.1-msm8916` via `extlinux.conf` (`panic=5`) |
| GPU / Display | `msm_mdp`, Adreno 306, `s6d7aa0` DSI, `lp8556` | Freedreno `FD307` (`Mesa 26.1.6`), GLES 3.0; `ambient-enabled=false` |
| Audio | `samsung-a2015` ALSA UCM + `tfa9895` + PulseAudio 17.0 | WirePlumber audio disabled (`51-pulseaudio.conf`); `tabs8-audio-cap.service` caps `HiFi__Speaker__sink` at `65%` |
| Memory / Storage | 1.8 GiB RAM, `zram0` `2.7 GiB zstd`, `loop0p2` ext4 | Rootfs expanded online to `10.4 GiB` (`7.9–8.0 GiB` free, `20%` used) |
| Wi-Fi / BT / LTE | `wcn3660b` (stock NV), `hci0`, `wwan0qmi0` | `wifi.powersave = 2`; `wlan0` & `usb0` SSH active; BT unblocked |
| Touch & Buttons | `zinitix,bt532` (`event4`), `gpio-keys` (`event2`) | `KEYBOARD_KEY_00=f13`, `KEYBOARD_KEY_01=f14` via hwdb + non-grab `tabs8-buttons-daemon`; `Home` -> `toggle-overview` |
| Sensors / Power | `lis2hh12`, `gpio-hall-sensor`, `max170xx_battery` + `tabs8-charger` | `iio-sensor-proxy` active; `sleep-inhibitor.service` masked (empty `/sys/power/state`); `schedutil/rate_limit_us = 4000` (fixing 6.44 s lag); live `max77849` (`i2c-1`: `0x25`/`0x66`) adaptive AICL + `max17042` patch `0004` native icon |

### Audio Architecture Discovery (`PulseAudio` vs `PipeWire`)
postmarketOS `v26.06` (`samsung-gt58` Phosh) ships `postmarketos-base-ui-audio-backend-pulseaudio` with `/usr/share/wireplumber/wireplumber.conf.d/51-pulseaudio.conf` disabling WirePlumber's audio/Bluetooth monitors (`PipeWire` serves `libcamera`/`xdg-desktop-portal-wlr` only). Volume capping MUST therefore target PulseAudio (`pactl set-sink-volume alsa_output.platform-7702000.sound.HiFi__Speaker__sink 65%`), enforced automatically on user session login by `/etc/systemd/user/tabs8-audio-cap.service`.

### Button Mapping Architecture (`tabs8-buttons`)
1. `/etc/udev/hwdb.d/99-tabs8-capacitive-keys.hwdb` remaps Zinitix capacitive scan codes (`KEYBOARD_KEY_00`/`01`) to neutral `f13`/`f14` so Firefox/GTK apps never double-fire raw `KEY_BACK`. Touchscreen `EV_ABS` (`265800000000003`) stays untouched.
2. `/usr/local/bin/tabs8-buttons-daemon` opens `platform-78b9000.i2c-event` and `platform-gpio-keys-event` read-only (never calls `EVIOCGRAB`), watches `/etc/tabs8-buttons.conf` for live reloads, and emits key combos through a persistent `/dev/uinput` virtual keyboard (`tabs8-virtual-keys`) or toggles Phosh's OSK via DBus (`sm.puri.OSK0`).
3. Phosh's native `org.gnome.shell.keybindings toggle-overview=['XF86HomePage']` handles `Home -> Overview`, while `tabs8-buttons set home <preset>` clears/restores it cleanly if overridden.

### Live Charging & Dark Charging UI (`max77849` + `max17042`)
- **I2C bus enablement:** Enabling `i2c@78b5000` (`blsp_i2c1`, `100 kHz`) in `/boot/msm8916-samsung-gt58-dsifix.dtb` and loading `i2c-dev` (`device/i2c-dev.conf`) exposes the Maxim `MAX77849` on `i2c-1` (`0x25` MUIC `ID=0x9d`, `0x66` Charger `ID=0x49/0x02`). Verified there is **no physical top-bezel charging LED** on `SM-T355Y` (the apertures near the speaker are `cm3323` ALS and the front camera).
- **Adaptive charger daemon (`device/tabs8-charger`):** Talks directly via Linux `I2C_SMBUS` ioctls with chip ID guards, Samsung `max77849_charger_initialize()` register defaults (`CHG_CNFG_01=0x30` disabling `FCHGTIME`/`CHG_RSTRT`, `CHG_CNFG_03=0x38` setting `TO_ITH=100 mA` and `TO_TIME=70 min`, `CHG_CNFG_12=0x27` setting `CHGINSEL=1` and `B2SOVRC=6 A`, re-applied on PMIC reset), false-full/timer restart recovery below `95%`, BC1.2 `CDETCTRL1.CHGTYPM` retry, thermal limits (`45°C` → `500 mA`/`4.20 V`, cutoff outside `[0, 55)°C`), `ILIM=1800 mA` / Samsung `CC=1200 mA` DCP target, `3.35 V` low-voltage over-discharge auto-shutdown guard (`3.20 V` fast-path, preventing Android-avoided `2.46 V` drains), and a `60 s` `MAX17047` fuel-gauge guard (`78b8000.i2c`, `0x36`, `Version==0x00AC`: sets `ICHGTerm=60 mA` / `0x0180` below charger `TO_ITH` and restores corrupted `FullCAP`/`RepCap`/`RepSOC` from `FullCAPNom`/`MixCap`). Uses fine `25 mA` adaptive AICL monitoring `CHG_DTLS_00` (`CHGIN<MBAT`) and `CHG_DTLS_02` (`BYP_DTLS_CHGIN_REG=0x08`, gated on `chgin_dtls < 3` or `USBIN < 4.20 V` matching Samsung's driver): holds mild sags for `5` ticks (`~10 s`) before stepping down `-25 mA` (`-50 mA` on dropout/`<4.30 V`, `-100 mA` on hard UVLO), probes upward every `15 s` across `chg_dtls` `0–3` (`+25 mA` or `+50 mA` when `USBIN − V_batt ≥ 350 mV`, instant revert on sag), publishes `cable_r_mohm`, `capacity_health_pct`, `ocv_mv`, and `batt_esr_mohm` in `/run/tabs8-charger/state.json`, ensures `schedutil/rate_limit_us = 4000`, and backs off to `5 s` polling when unplugged.
- **Dark Charging Screen minimize/expand (`device/tabs8-charge-ui`):** Auto-expands on plug-in with a pure `#000000` `GtkLayerShell.Layer.OVERLAY` screen (`device/90-tabs8-backlight.rules` grants `video` group write access), single-shot `Mutter.DisplayConfig` `PowerSaveMode=0` wake, `5 s` loose-cable amber warning, and cosine hardware backlight breathing (`5 s` dark `bl=15` → `2 s` in → `1 s` bright `bl=60` → `2 s` out; tapping the dark background pulses bright for `3 s`). The **`—  Minimize to Notification Bar`** button (or `Esc`) hides the overlay, releases idle inhibit, and switches to a quiet `urgency=0` resident notification in Phosh's bar — clicking it in the expanded notification shade (`ActionInvoked` `"default"`/`"expand"`) re-expands the charging screen and keeps it expanded until minimized again. Supports `tabs8-charge-ui [daemon|preview|open|expand|minimize]` (`SIGUSR1`/`SIGUSR2`); `"Charging Screen"` ([`device/tabs8-charge-screen.desktop`](../device/tabs8-charge-screen.desktop)) calls `open`.
- **Performance, Battery & Tablet OSK (`device/99-tabs8-schedutil.conf`, `99-tabs8-power.gschema.override`, `squeekboard`):**
  - On MSM8916 mainline `6.12.1`, `cpuinfo_transition_latency` reports `CPUFREQ_ETERNAL` (`4294967295`), causing `schedutil/rate_limit_us` to default to **`6,442,450 µs` (6.44 seconds)** — causing both severe UI lag and wasted battery staying stuck at `998 MHz`. Setting `rate_limit_us = 4000` (`4 ms`) fixes both ramp-up and idle drop-down by 1,600×.
  - `device/99-tabs8-power.gschema.override` holds **only** global power/idle defaults (`sleep-inactive-*-type='nothing'`, `power-button-action='nothing'`, `ambient-enabled=false`, `idle-dim=false`, `idle-delay=180`). Personal UX keys (`lock-delay=900`, `require-unlock=false`, `enable-animations=false`, `toolkit-accessibility=false`, `osk-unfold-delay=0.5`, `scale-to-fit=true`) are applied in `user`'s `dconf` only — never globally, because `phrog` (`greetd` greeter, `uid=113`) segfaults in `libhandy` (`hdy_swipeable_emit_child_switched`) when `require-unlock=false` / `enable-animations=false` are set system-wide.
  - Unused phone/background services (`ModemManager`, `calls-daemon`, `cellbroadcastd`, `mmsd-tng`, `evolution-*`, `gvfs-afc/gphoto2`, `at-spi-dbus-bus`) are disabled/masked (reversible).
  - Installed `squeekboard` (`squeekboard-systemd` cleanly replaces `stevia` and purges `anthy`/`hunspell`/`presage`/`uim`, freeing `89 MiB` on disk) with a custom one-shot `Ctrl` build (`/usr/local/bin/squeekboard` via [`device/squeekboard-oneshot-override.conf`](../device/squeekboard-oneshot-override.conf), built from [`patches/squeekboard-0001-oneshot-ctrl.patch`](../patches/squeekboard-0001-oneshot-ctrl.patch) on Alpine `3.24` `aarch64`; stock `/usr/bin/squeekboard` kept for rollback) so `Ctrl` stays lit across view switches (e.g. `Ctrl` → `123` → `]`) and auto-deactivates immediately after the next key release (never before). All 4 SSH-optimized ASCII-only layouts ([`device/squeekboard/us.yaml`](../device/squeekboard/us.yaml) `768 px` portrait, [`device/squeekboard/us_wide.yaml`](../device/squeekboard/us_wide.yaml) `1024 px` landscape, [`device/squeekboard/terminal/us.yaml`](../device/squeekboard/terminal/us.yaml), [`device/squeekboard/terminal/us_wide.yaml`](../device/squeekboard/terminal/us_wide.yaml)) place `Shift` on Row 4 left, `123` on Row 5 left, and `Ctrl` on Row 6 bottom-left, with a persistent top utility row (`Hm`, `End`, `pUp`, `pDn`, `Del`, icon-only `Cut`/`Copy`/`Paste` sending `XF86Cut`/`XF86Copy`/`XF86Paste`, `F1–F5`, `F10`, `Fn` in landscape; `Esc`, `Tab`, `Ctrl`, `Alt`, `Hm`, `End`, `pUp`, `pDn`, `Del`, icon-only `Cut`/`Copy`/`Paste`, `Fn` + bottom 4-way arrows in portrait), a 1-tap `fn` view (`F1–F12`, `Ins`, `Search`/`XF86Search` keeping `XF86Paste` strictly below GTK3's `max_keycode` off-by-one `<` loop bound, nav keys, ASCII symbols), dedicated `1–0` row, no globe key on `base`, and zero accidental long-press special-character popovers. Paired with [`device/gtk3-clipboard.css`](../device/gtk3-clipboard.css) (`~/.config/gtk-3.0/gtk.css` `@binding-set`) so `GtkEntry`/`GtkTextView` also handle `XF86Cut`/`XF86Copy`/`XF86Paste`.
  - **Wi-Fi SSH service trim & lightweight terminals:** Disabled/masked non-SSH bloat (`tuned`, `tuned-ppd`, `colord`, `q6voiced`, `avahi-daemon`, `apk-polkit-server`, duplicate `udiskie`, `chatty`, `pipewire`/`wireplumber`, `gvfs-mtp`/`udisks2`, unused `gsd-*`, global `mmsd-tng`/`cellbroadcastd` wants) and set `xwayland=false` ([`device/phoc.ini`](../device/phoc.ini)), while **keeping** cloud accounts (`goa-*`, `gvfs-goa`), Bluetooth (`bluetoothd`, `obexd`), `iio-sensor-proxy`, `tabs8-charge-ui`, and `rmtfs` (required for `wcn3660b` Wi-Fi). Installed `foot` (`1.27.0`, [`device/foot.ini`](../device/foot.ini), `term=xterm-256color`, native `XF86Copy`/`XF86Paste`) and `sakura` (`3.8.9`, [`device/sakura.conf`](../device/sakura.conf), GTK3/Wayland tabbed terminal for multiple remote `tmux` sessions, wired with `copy_accelerator=0`, `copy_key=XF86Copy`, `paste_key=XF86Paste` for 1-tap clipboard keys) pinned in Phosh favorites.
  - **Editable Delta Chat TUI (`arcanechat-tui`):** Lean `36.8 MB` install (`~/.local/share/arcanechat-tui` editable clone + `--system-site-packages` venv using Alpine `py3-urwid`/`py3-pillow` and static `aarch64` `musl` `deltachat-rpc-server 2.39.0` at `~7.2 MiB` RSS). Patched via [`device/patches/arcanechat-tui-touch.patch`](../device/patches/arcanechat-tui-touch.patch) with inline `PreviewDialog` (ANSI half-block images, scrollable text, binary metadata), detached `xdg-open` to Loupe/Papers/Firefox, clickable `👁 Preview` / `↗ Open` / `🌐` link buttons, top touch toolbar (`☰ Chats`, `↑ Older`, `↓ Latest`, `📎 Attach` file picker, `✕ Quit`), and `arcanechat link "DCBACKUP:..."` / `"dcaccount:..."`. Launch via `arcanechat` or **"Delta Chat (TUI)"** ([`device/arcanechat-tui.desktop`](../device/arcanechat-tui.desktop)).
- **Native Phosh top-bar icon & cycle-count scaling (`patches/0004`, `patches/0005`):** [`patches/0004-power-supply-max17042-infer-status-from-current.patch`](../patches/0004-power-supply-max17042-infer-status-from-current.patch) infers `Charging`/`Full`/`Discharging` from `MAX17042_Current`/`MAX17042_AvgCurrent` when `power_supply_am_i_supplied()` returns `-ENODEV` — with a **`±25 mA` (`-160` LSB) deadband** at `>= 98%` full so `±1 mA` float jitter never flaps `Full ↔ Discharging` or triggers `gsd-power` plug/unplug chimes — enabling Phosh's native charging lightning bolt and `upower` time-to-full without overlay hacks. [`patches/0005-power-supply-max17042-scale-cycle-count.patch`](../patches/0005-power-supply-max17042-scale-cycle-count.patch) scales `MAX17042_Cycles` (`0x17`, `1%`/LSB) by `/ 100` (`* 16 / 100` for `MAX17055`) so sysfs and `upower` report integer full cycles (register `0x17` resets on fuel-gauge POR; `charge_full / charge_full_design` = `~92%` is the real wear metric). `tabs8-charge-ui` displays `Good · 92% (1 cyc)`.

### Known Mainline Caveats
- **`sudo halt` vs `sudo poweroff` / `sudo reboot`:** On `systemd` + `PM8916`, running `sudo halt` triggers `systemd-halt.service`, which stops the kernel **without powering off the PMIC**, leaving the tablet frozen until a 10 s `Power + Vol-` hardware reset. Always use `sudo poweroff` or `sudo reboot`.
- **Journald, MLD Log Spam & `/boot` `ext2` Maintenance:** [`device/99-tabs8-journald.conf`](../device/99-tabs8-journald.conf) caps journals (`64M` persistent / `16M` runtime / `14day`) to limit eMMC wear; [`device/99-tabs8-mld.conf`](../device/99-tabs8-mld.conf) (`force_mld_version=1`) stops 6 s `IPv6: MLD: clamping QRV from 1 to 2!` kernel warnings from routers sending MLDv2 `QRV=1`; [`device/99-tabs8-a11y.conf`](../device/99-tabs8-a11y.conf) (`NO_AT_BRIDGE=1`) silences AT-SPI D-Bus errors when `at-spi-dbus-bus` is masked. Keep `/etc/fstab` fsck pass columns at `0` because the RTC resets to `1970-03-03` on cold boot before `swclock-offset` runs; clean `/boot` (`ext2`) manually only while unmounted with `e2fsck -p -f /dev/loop0p1`.
- **Persistent `~3.0 Ω` battery-path resistance & over-discharge guard (`MAX77849` / `MAX17047`):** `MAX77849` is buck-only (no 9 V QC/AFC negotiation). Live zero-current step testing (`CHG_EN=0`, `BUCK_EN=1`) proved an instant `4339.4 → 3853.1 mV` drop at `I = 0 mA` (`~3.06 Ω`) that persisted unchanged after a `3 min` cooldown (`V_rest=3848.8 mV`) even at `CC=480 mA` (`+163.8 mA`, `R=2.98–3.07 Ω`), matching Samsung stock `1000/1200 mA` identically. An earlier deep discharge down to `2.46 V` (mainline Linux lacks Android's `3.4 V` early shutdown) can stress an aged 2015 pack's cell/protection FET/PTC; `tabs8-charger` now enforces a `3.35 V` auto-shutdown guard and keeps `MAX17047` `ICHGTerm=60 mA` + `FullCAP` sane. Raising CV above `4.35 V` is unsafe; testing powered-off stock LPM charging vs reseating `J_BAT` / replacing the `EB-BT355ABE` pack is the diagnostic/hardware fix.
- **Mainline `reboot recovery` vs Physical Recovery Keys:** `sync && reboot recovery` from mainline `6.12.1` does not reliably signal Samsung `T355YDOU1CQJ2` `aboot` to bring up ADB-enabled TWRP hands-free; TWRP (`/dev/mmcblk0p17`) remains intact and is entered physically via **Vol+ + Home + Power** (and Download Mode via **Vol- + Home + Power**).
- **Cameras:** Front/rear sensors (`SR200PC20`/`SR544`) remain unsupported on mainline.
- **Brightness Scanout Shift & Horizontal Lines (`s6d7aa0` DSI — Fixed in `6.12.1-msm8916-dsifix`):** Stock `6.12.1-msm8916` suffered from three compounding DSI issues during runtime brightness changes: (1) `drm/msm/dsi` called `link_clk_set_rate()` on every runtime DCS transfer; (2) on MSM8916's 28nm PHY (`dsi_phy_28nm.c`), `dsi_pll_28nm_clk_round_rate()` returns the requested rate verbatim without quantizing to the fractional-N PLL step (`694884000 Hz` / `byte_clk=43430250 Hz` requested vs `694847460 Hz` / `43427966 Hz` actual), so even with Patch `0001` rounding byte clocks, every brightness update reprogrammed 20 PLL registers with a `1 ms` delay mid-frame — producing horizontal scanout lines, bottom wrapping, and lockscreen shudder; and (3) `panel-samsung-s6d7aa0` issued a MIPI DSI BTA read via `.get_brightness` during active video mode, causing `dsi_err_worker: status=5` (`EPROTO`). All three are permanently resolved by [`patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch`](../patches/0001-drm-msm-dsi-round-6g-byte-clock-rate.patch), [`patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch`](../patches/0002-drm-panel-s6d7aa0-drop-dsi-bta-get-brightness.patch), and [`patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch`](../patches/0003-drm-msm-dsi-skip-link-clk-set-rate-when-powered-on.patch) in the installed `6.12.1-msm8916-dsifix` kernel/initramfs/module stack (verified with live `clk:clk_set_rate` ftrace while `active=1`: **zero** `dsi0*`/`pclk0*`/`byte0*` rate changes and **zero** `dsi_err_worker`/`EPROTO`/`mdp5_irq_error_handler` errors across spaced brightness writes/reads), with stock `6.12.1-msm8916` preserved as fallback in `/boot/extlinux/extlinux.conf`. `idle-dim=false` also remains set in `99-tabs8-power.gschema.override` for consistent screen readability.

---

## Tier 5 — 1-Hour Deep Tour (Repository & Operations Map)

- [`docs/01-device-research.md`](01-device-research.md) — Hardware teardown, TrustZone `ELF64` verification, full 28-partition GPT table, I2C buses, input/display/audio/power findings.
- [`docs/02-requirements.md`](02-requirements.md) — Functional, host resource, safety/reversibility, and usability/protection requirements (`FR`/`HR`/`SR`/`UR`).
- [`docs/03-critical-analysis.md`](03-critical-analysis.md) — Critical evaluation of bootloader risks, `s6d7aa0`/`tfa9895`/`max77849` hazards, and storage/remote-build constraints.
- [`docs/04-specifications.md`](04-specifications.md) — Partition contract, software hardening specs, backup manifest spec, and hardware acceptance matrix.
- [`docs/05-implementation-plan.md`](05-implementation-plan.md) — Phased execution plan (Phases 0–6) plus final live verification record.
- [`scripts/backup_device.py`](../scripts/backup_device.py) — Tiered ADB backup tool with battery/disk guards and SHA-256 verification.
- [`scripts/flash_from_twrp.py`](../scripts/flash_from_twrp.py) — Sparse image + `lk2nd` TWRP streamer with `dd` rehearsal (`toybox dd` workaround) and device read-back verification.
- [`device/`](../device/) — On-device `tabs8-charger` (MAX77849 adaptive AICL + idle `powersave` governor), `tabs8-charge-ui` (lockscreen card + breathing Dark Charging Screen), systemd units, desktop launcher, udev backlight rule, and `i2c-dev.conf`.
- [`patches/0004-power-supply-max17042-infer-status-from-current.patch`](../patches/0004-power-supply-max17042-infer-status-from-current.patch) — Native `max17042` charging status inference patch for Phosh's top-bar battery icon.
- [`CONTINUATION.md`](../CONTINUATION.md) — Session ledger & final milestone summary.

### Restoring to Stock / LineageOS Android
1. Boot into TWRP (`Vol+ + Home + Power`) or Download Mode (`Vol- + Home + Power`).
2. Restore `partitions/boot.img` to `mmcblk0p16` (`heimdall flash --BOOT boot.img` or TWRP `dd`).
3. Restore `system.img.gz` + `cache.img.gz` to `mmcblk0p25`/`p26`, recreate ext4 on `userdata` (`mmcblk0p28`), and unpack `userdata_media.tar.gz` / `userdata_apps_data.tar.gz` from external backup storage.
