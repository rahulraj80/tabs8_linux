# 01 — Device Research: Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`)

> **Scope note:** Although this repository is named `TabS8_Linux`, live hardware inspection confirmed the attached target tablet is a **Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`)**, codename `gt58lte` / `gt58lte-aus` (postmarketOS unified target `samsung-gt58`).

---

## 1. Verified Hardware Identity

| Attribute | Live-Observed Value |
|---|---|
| Marketing Model | Samsung Galaxy Tab A 8.0 (2015) LTE |
| Hardware Variant / Codename | `SM-T355Y` (`gt58lte-aus`), running `lineage_gt58ltebmc` (`SM-T357W`) userdebug build |
| Primary Bootloader (`aboot` / `ro.boot.bootloader`) | `T355YDOU1CQJ2` (`androidboot.revision=4`, `warranty_bit=1`) |
| SoC | Qualcomm Snapdragon 410 (`msm8916`), 4× ARM Cortex-A53 |
| GPU | Qualcomm Adreno 306 |
| TrustZone / Hypervisor Architecture | **64-bit (`ELF64`)** verified on `qsee` and `qhee` partitions (`sbl1`/`aboot`/`rpm` are 32-bit `ELF32`) |
| RAM | 2 GB (`MemTotal: 1,930,216 kB`) |
| Internal Storage | 16 GB eMMC (`mmcblk0`, `15,758,000,128` bytes, 28 GPT partitions) |
| External Storage | microSD slot (`sdhc_2`, `gpio38` card-detect) — currently empty |
| Display Panel | 8.0" `768×1024` (XGA, 4:3) `samsung,lsl080al03` (`s6d7aa0` DSI controller, `lcd_id=0x5d8810`) |
| Backlight IC | TI `lp8556` on I2C (`2-0060`), DSI PWM brightness control |
| Touchscreen | Zinitix `bt532` (`5-0020`, IRQ `gpio13`, capacitive `AppSelect` + `Back` keys) |
| Audio | Qualcomm `msm8x16-snd-card` (`q6afedai` / `lpass`) + NXP `tfa9895` speaker amp (`0x34` bit-banged I2C) |
| PMIC / Fuel Gauge / Charger | Qualcomm `pm8916` + Maxim `max77849` charger (`13-0066` / `max77849-charger`) & fuel gauge (`max77849-fuelgauge`) |
| Wireless (Wi-Fi / BT) | Qualcomm `wcn3660b` (WCNSS) with NV calibration in `/system/etc/firmware/wlan/prima` and `/persist` |
| Cellular Modem / GPS | Qualcomm MSM8916 QDSP6 (`apnhlos` + `modem` partitions, LTE + GPS) |
| Sensors & Peripherals | STMicroelectronics `lis2hh12` / `k2hh` accelerometer (`3-001d`), Capella `cm3323` ambient light (`3-0010`), Semtech `sx9500` SAR grip/proximity (`6-0028`, `6-002b`), GPIO Hall lid sensor (`gpio52`), GPIO vibrator (`gpio76`), GPIO keys (`Vol+`, `Vol-`, `Home`, `Power`) |
| Cameras | Siliconfile `SR200PC20` (front) & `SR544` (rear) |

---

## 2. Current Software & Partition Layout

- **Installed OS:** LineageOS 18.1 (Android 11, `RQ3A.211001.001`), running a 32-bit `armv7l` downstream kernel (`3.10.108`), with root ADB enabled.
- **Recovery:** Custom recovery present on `recovery` (`mmcblk0p17`, 15 MiB; TWRP/Lineage artifacts present on internal storage).
- **USB & Power baseline:** On PC USB 2.0, `max77849-charger` reports `500 mA` input, while net battery current is `-70 mA` (`Discharging`). Flashing MUST NOT occur on low battery.

### Complete eMMC GPT Partition Map (`mmcblk0` = `15,758,000,128` bytes)

| # | Name | Device | Size (bytes) | Size (approx) | Role / Preservation Status |
|---|---|---|---|---|---|
| 1 | `apnhlos` | `mmcblk0p1` | 15,728,640 | 15 MiB | Qualcomm firmware (`venus`, `wcnss`, etc.) — **DO NOT OVERWRITE** |
| 2 | `modem` | `mmcblk0p2` | 60,227,584 | 57.4 MiB | Modem DSP firmware — **DO NOT OVERWRITE** |
| 3 | `sbl1` | `mmcblk0p3` | 524,288 | 512 KiB | Secondary Bootloader 1 — **CRITICAL / DO NOT TOUCH** |
| 4 | `ddr` | `mmcblk0p4` | 32,768 | 32 KiB | DDR training parameters — **CRITICAL / DO NOT TOUCH** |
| 5 | `aboot` | `mmcblk0p5` | 2,097,152 | 2 MiB | Samsung primary LK bootloader (`T355YDOU1CQJ2`) — **DO NOT TOUCH** |
| 6 | `rpm` | `mmcblk0p6` | 524,288 | 512 KiB | Resource Power Manager — **CRITICAL / DO NOT TOUCH** |
| 7 | `qsee` | `mmcblk0p7` | 524,288 | 512 KiB | TrustZone (ELF64) — **CRITICAL / DO NOT TOUCH** |
| 8 | `qhee` | `mmcblk0p8` | 524,288 | 512 KiB | Hypervisor (ELF64) — **CRITICAL / DO NOT TOUCH** |
| 9 | `fsg` | `mmcblk0p9` | 3,145,728 | 3 MiB | Modem golden NV backup — **IRREPLACEABLE / DO NOT TOUCH** |
| 10 | `sec` | `mmcblk0p10` | 16,384 | 16 KiB | Security config — **DO NOT TOUCH** |
| 11 | `pad` | `mmcblk0p11` | 11,026,432 | 10.5 MiB | Partition alignment padding — **DO NOT TOUCH** |
| 12 | `param` | `mmcblk0p12` | 10,485,760 | 10 MiB | Samsung bootloader parameters — **DO NOT TOUCH** |
| 13 | `efs` | `mmcblk0p13` | 14,680,064 | 14 MiB | IMEI, MACs, calibration — **IRREPLACEABLE / DO NOT TOUCH** |
| 14 | `modemst1` | `mmcblk0p14` | 3,145,728 | 3 MiB | Modem EFS NV1 — **IRREPLACEABLE / DO NOT TOUCH** |
| 15 | `modemst2` | `mmcblk0p15` | 3,145,728 | 3 MiB | Modem EFS NV2 — **IRREPLACEABLE / DO NOT TOUCH** |
| 16 | `boot` | `mmcblk0p16` | 13,631,488 | 13 MiB | **Target for `lk2nd` secondary bootloader** |
| 17 | `recovery` | `mmcblk0p17` | 15,728,640 | 15 MiB | Custom recovery (preserve as Android rescue path) |
| 18 | `fota` | `mmcblk0p18` | 12,583,936 | 12 MiB | FOTA scratch |
| 19 | `backup` | `mmcblk0p19` | 7,330,816 | 7 MiB | Samsung bootloader backup |
| 20 | `fsc` | `mmcblk0p20` | 3,145,728 | 3 MiB | Modem cookie |
| 21 | `ssd` | `mmcblk0p21` | 8,192 | 8 KiB | Secure software download |
| 22 | `persist` | `mmcblk0p22` | 8,388,608 | 8 MiB | Wi-Fi/BT/sensor calibration — **IRREPLACEABLE / DO NOT TOUCH** |
| 23 | `persistent` | `mmcblk0p23` | 1,048,576 | 1 MiB | FRP / persistent state |
| 24 | `persdata` | `mmcblk0p24` | 9,437,184 | 9 MiB | Samsung persistent data |
| 25 | `system` | `mmcblk0p25` | 3,145,728,000 | 3,000 MiB | Android system image |
| 26 | `cache` | `mmcblk0p26` | 209,715,200 | 200 MiB | Android cache |
| 27 | `hidden` | `mmcblk0p27` | 62,914,560 | 60 MiB | Samsung carrier/preload |
| 28 | `userdata` | `mmcblk0p28` | 12,138,295,296 | 11,576 MiB (~11.3 GiB) | **Primary eMMC target for Linux rootfs** (if not booting from microSD) |

---

## 3. Mainline Linux, `lk2nd`, and postmarketOS Ecosystem Research

1. **64-bit (`aarch64`) Mainline Kernel Support:**
   - Although Samsung shipped 32-bit Android userspace/kernels on `SM-T355Y`, `qsee` and `qhee` are **ELF64** — confirming the device boots **64-bit `aarch64` mainline Linux** cleanly.
   - Upstream Linux (`torvalds/linux`) carries full board definitions in `arch/arm64/boot/dts/qcom/msm8916-samsung-gt58.dts` and `msm8916-samsung-gt5-common.dtsi` matching our exact verified panel (`samsung,lsl080al03` / `s6d7aa0`), touch (`zinitix,bt532`), speaker amp (`nxp,tfa9895`), accelerometer (`st,lis2hh12`), light sensor (`capella,cm3323`), fuel gauge (`maxim,max77849-battery`), Wi-Fi/BT (`qcom,wcn3660b`), video codec (`venus`), and modem (`mpss_mem`).

2. **`lk2nd` Secondary Bootloader:**
   - Samsung `aboot` only speaks Odin/Download mode (`Vol- + Home + Power`) and rejects standard Android/Linux fastboot workflows.
   - `msm8916-mainline/lk2nd` (latest release **`v23.1`**, published 2026-07-14, binary `lk2nd-msm8916.img`) explicitly defines `gt58lte-aus` in `lk2nd/device/dts/msm8916/msm8916-samsung.dts`:
     - `lk2nd,match-bootloader = "T355Y*";`
     - `lk2nd,dtb-files = "msm8916-samsung-gt58";`
   - Once flashed to `boot` (`mmcblk0p16`), `lk2nd` provides:
     - Standard `fastboot` interface (`Vol-` on boot),
     - `extlinux.conf` booting from MBR-partitioned subpartitions inside `userdata` (`mmcblk0p28`) or a microSD card (`mmcblk1`),
     - Fallback ability to still enter Samsung Download mode (`Vol- + Home + Power`) or TWRP recovery (`Vol+ + Home + Power`).

3. **postmarketOS Support Status:**
   - **postmarketOS `v26.06` (stable branch, BPO builds dated `2026-12-11`):** Dedicated `samsung-gt58` target with prebuilt images for `phosh`, `gnome-mobile`, `plasma-mobile`, and `sxmo-de-sway`.
   - **postmarketOS `main` / `v26.12` / `edge`:** Genericized into `device/testing/device-qcom-msm8916` paired with `linux-postmarketos-qcom-msm8916` (`6.12.1-r7`), `msm-firmware-loader` (automatically mounts `apnhlos`/`modem`/`persist` firmware), and MBR (`msdos`) partition layout (`lk2nd` does not support GPT for subpartitions/SD cards).

---

## 4. Mainline Hardware Support Matrix & Known Caveats

| Subsystem | Mainline Status | Notes & Workarounds |
|---|---|---|
| Boot (`lk2nd` + `extlinux`) | **Working** | Flash `lk2nd-msm8916.img` to `boot`; MBR (`msdos`) partition table required inside target storage |
| Display (`s6d7aa0` / `lsl080al03`) & Backlight | **Working (caveat)** | Known brightness-change visual artifacts on some kernels; **disable auto-brightness** and lock/unlock screen if triggered (upstream kernel patch exists for DSI byte-clock PLL rounding) |
| 3D / GPU (`Adreno 306` / Freedreno) | **Working** | Full Wayland & X11 OpenGL ES hardware acceleration via Mesa Freedreno |
| Touchscreen (`zinitix,bt532`) | **Partial** | Single-touch works reliably; multi-touch & capacitive `Back`/`Recents` keys have upstream driver limitations (`status_touch = Y`, multi-touch WIP) |
| Physical Buttons & Lid Hall Sensor | **Working** | `Power`, `Vol+`, `Vol-`, `Home`, and Hall cover switch mapped in mainline DTS |
| Wi-Fi & Bluetooth (`wcn3660b`) | **Working** | Requires firmware blobs from `apnhlos` (`wcnss.*`) + NV file (`WCNSS_qcom_wlan_nv.bin` from `/system` or `db410c` fallback) |
| Audio (Speaker `tfa9895` + Jack + Mics) | **Working (WARNING)** | **Speaker amp can distort and physically damage speakers at 100% volume** — enforce software cap `<= 75%`. Headset auto-switch may require manual output selection |
| Accelerometer & Ambient Light | **Working** | `st,lis2hh12` (`mount-matrix` configured) and `capella,cm3323` supported |
| Battery Fuel Gauge (`max77849`) | **Working** | Capacity/voltage/current reporting works via `max77849-battery` |
| Battery Charging & USB OTG | **Partial / Missing** | Upstream lacks `max77849` MUIC/charger hotplug driver (`status_battery = P`, `status_otg = N`). **Workaround:** power off tablet and plug into wall charger (boots into charging mode) |
| USB Gadget Networking (SSH/RNDIS) | **Working** | `dr_mode = "peripheral"` works for USB Ethernet (`172.16.42.1`) |
| LTE Modem / SMS / Calls / GPS | **Working (with modem fw)** | Supported on LTE variants (`msm8916-modem-qdsp6.dtsi` + `modem` partition + ModemManager) |
| Cameras (`SR200PC20` / `SR544`) | **Not Working** | No mainline sensor drivers/pipeline enabled |
