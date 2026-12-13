# 04 — Technical Specifications (`SM-T355Y` / `samsung-gt58`)

---

## 1. Target Operating System & Bootloader Specification

| Component | Specification |
|---|---|
| Target Hardware | Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`, `gt58lte-aus`) |
| Architecture | `aarch64` (64-bit ARMv8 Cortex-A53) |
| Secondary Bootloader | `msm8916-mainline/lk2nd` **`v23.1`** (`lk2nd-msm8916.img`), flashed to `boot` (`mmcblk0p16`) |
| Bootloader Match Rule | `lk2nd,match-bootloader = "T355Y*"` → selects `msm8916-samsung-gt58.dtb` |
| Linux Distribution | **postmarketOS `v26.06`** (device `samsung-gt58`, stable BPO baseline) built via `pmbootstrap` on `sb` (optional upgrade/test track: `edge` `qcom-msm8916`) |
| Kernel | Mainline `linux-postmarketos-qcom-msm8916` (`6.12+`, DTB `qcom/msm8916-samsung-gt58.dtb`) |
| Primary UI (Default) | **Phosh (Wayland)** (`phoc` + `squeekboard` OSK + `phosh-osk-stub`) |
| Alternative UI (Configurable) | **XFCE4 (X11)** (`xorg-server` + `xfce4` + `onboard` OSK, single `pmbootstrap` flag swap) |
| Boot Mechanism | `extlinux.conf` on `ext2` boot subpartition inside MBR (`msdos`) image |

---

## 2. Storage & Partition Contract

### 2.1 Untouched / Protected eMMC Partitions (`mmcblk0`)
The following partitions MUST remain completely unmodified:
- `apnhlos` (`p1`), `modem` (`p2`), `sbl1` (`p3`), `ddr` (`p4`), `aboot` (`p5`), `rpm` (`p6`), `qsee` (`p7`), `qhee` (`p8`), `fsg` (`p9`), `sec` (`p10`), `pad` (`p11`), `param` (`p12`), `efs` (`p13`), `modemst1` (`p14`), `modemst2` (`p15`), `recovery` (`p17` — TWRP preserved), `fota` (`p18`), `backup` (`p19`), `fsc` (`p20`), `ssd` (`p21`), `persist` (`p22`), `persistent` (`p23`), `persdata` (`p24`).

### 2.2 Modified / Target Partitions
- **`boot` (`mmcblk0p16`, 13 MiB):** Replaced with `lk2nd-msm8916.img` (~1–2 MiB). Original `boot.img` is backed up in Tier 1.
- **Rootfs Target (Operator Choice at Phase 4):**
  - **Target Option A (microSD trial, non-destructive):** External microSD card (`mmcblk1`, MBR/msdos: `p1` ext2 `/boot` ~256 MiB, `p2` ext4 `/`). Android `system`/`userdata` remain intact.
  - **Target Option B (Internal eMMC, standalone):** `userdata` (`mmcblk0p28`, 11.3 GiB) flashed via `lk2nd` `fastboot flash userdata <rootfs>.img` with MBR subpartitions (`p1` ext2 `/boot`, `p2` ext4 `/`).

---

## 3. Software, Hardware Enablement & Safety Configuration Specification

1. **Graphics & Display:**
   - Freedreno (`mesa-dri-gallium`) hardware OpenGL ES on Adreno 306 (`drm` / `msm`).
   - Disable automatic brightness (`gsettings set org.gnome.settings-daemon.plugins.power ambient-enabled false` / disable `iio-sensor-proxy` ALS auto-brightness) to mitigate `s6d7aa0` DSI brightness-change artifacts.
2. **Audio Safety (`nxp,tfa9895`):**
   - PipeWire / WirePlumber + ALSA UCM (`samsung-a2015`).
   - Enforce default speaker output volume `<= 70%` and software volume ceiling `<= 75%` via systemd/user service (`wpctl set-volume @DEFAULT_AUDIO_SINK@ 0.65` + ceiling rule) to protect speaker cones from `tfa9895` 100% distortion.
3. **Memory & Swap (`2 GB RAM`):**
   - Enable `zram` swap: `1024 MiB` with `zstd` compression, `vm.swappiness=100`, `vm.page-cluster=0`.
4. **Connectivity & Remote Management:**
   - `NetworkManager` managing `wlan0` (`wcn3660b`), Bluetooth (`bluez`), and optional LTE/GPS (`ModemManager`).
   - Extract exact `WCNSS_qcom_wlan_nv.bin` from the backed-up `system` image (fallback: `firmware-qcom-db410c-wcnss-nv` if needed) and verify `msm-firmware-loader` mounts `apnhlos`/`modem`/`persist` firmware cleanly.
   - USB peripheral networking (`usb0` at `172.16.42.1`) and `sshd` enabled on boot with key-based auth.
5. **Input & Sensors:**
   - `zinitix,bt532` single-touch input verified via `libinput`.
   - `st,lis2hh12` accelerometer integrated with `iio-sensor-proxy` for automatic portrait/landscape rotation.
   - Hardware `Power`, `Vol+`, `Vol-`, `Home`, and Hall cover (`SW_LID`) keys verified via `evtest`.

---

## 4. Remote Build Host (`sb`) & Local Storage Specification

1. **Build Execution on `sb`:**
   - All `pmbootstrap` work (`init`, `build`, `install --split` / image export) runs on `sb` inside an isolated workspace (e.g., `/tmp/tabs8-pmos` or `~/tabs8-pmos`).
   - Every CPU-intensive step MUST acquire `/home/ubuntu/.cache/sb-build.lock` and source `/home/ubuntu/.cache/sbo-cpu.sh` (`<= 2` CPUs).
2. **Artifact Transfer & Compression:**
   - Compress final images on `sb` (`xz -T2 -6`) before `scp` to the external Drive backup/artifacts directory.
   - Verify SHA-256 checksums on both `sb` and the destination Drive directory.
   - **Never** unpack multi-gigabyte raw `.img` files onto local `C:` or `TabS8_Linux/`.
3. **Mandatory Cleanup on `sb`:**
   - Immediately after verified transfer of `.img.xz` + `.sha256` to Drive, run `pmbootstrap shutdown` and `rm -rf` on the `sb` build workspace and `pmbootstrap` chroots/caches so zero leftover disk bloat remains on `sb`.

---

## 5. Backup & Restore Specification

### 5.1 Backup Layout (`<EXTERNAL_DRIVE>/TabS8_Linux/backups/<MODEL>_<DATE>/`)
- `device_info.txt`: full `getprop`, `/proc/cmdline`, `by-name` table, I2C/input/power/firmware state.
- `partitions/gpt_first_1MiB.bin`: raw protective MBR + GPT header (`1,048,576` bytes).
- `partitions/<name>.img`: raw images for all 25 critical/small partitions (`sbl1`, `aboot`, `rpm`, `qsee`, `qhee`, `ddr`, `sec`, `ssd`, `pad`, `param`, `backup`, `efs`, `modemst1`, `modemst2`, `fsg`, `fsc`, `persist`, `persdata`, `persistent`, `apnhlos`, `modem`, `boot`, `recovery`, `fota`, `hidden`).
- `partitions/cache.img.gz`, `partitions/system.img.gz`: gzip-compressed raw partition streams.
- `userdata_media.tar.gz`: logical tar of `/data/media/0` (excluding `swapfile`).
- `userdata_apps_data.tar.gz`: logical tar of `/data/app` and `/data/data`.
- `MANIFEST.json` & `SHA256SUMS.txt`: exact raw & compressed sizes + device-vs-host SHA-256 verification records.

### 5.2 Restore Paths
1. **Restore Android Boot Only (keep Android intact):**
   - `fastboot flash boot partitions/boot.img` (via `lk2nd`) OR Odin/Heimdall `heimdall flash --BOOT partitions/boot.img`.
2. **Full Restore to LineageOS 18.1:**
   - Boot TWRP (`Vol+ + Home + Power`) or Download Mode (`Vol- + Home + Power`).
   - Restore `boot.img`, decompress and restore `system.img.gz` + `cache.img.gz` to `mmcblk0p25`/`p26`, format `userdata` ext4, and restore `userdata_media.tar.gz` / `userdata_apps_data.tar.gz` (or flash the backed-up LineageOS zip already archived in `userdata_media.tar.gz`).

---

## 6. Hardware & System Acceptance Matrix

| Check | Command / Verification Method | Pass Criteria |
|---|---|---|
| Boot & Kernel | `uname -a` over SSH (`usb0` or `wlan0`) | `aarch64`, Linux `6.12+`, zero kernel panic |
| Display & GPU | `phosh`/`xfce4` on screen + `glxinfo`/`eglinfo` | Crisp `768×1024`, Freedreno Adreno 306 active, no brightness glitch |
| Touch & Buttons | Tap UI elements + `evtest` on `bt532` & `gpio-keys` | Accurate single-touch across screen; `Power`/`Vol+`/`Vol-`/`Home` respond |
| Wi-Fi & BT | `nmcli dev wifi` + `bluetoothctl` | Connects to Wi-Fi with `wlan0` IP; BT adapter `UP` |
| Audio + Cap | `wpctl status` + test chime | Speaker clean at `<= 75%` cap; headset jack + mic functional |
| Memory & ZRAM | `free -h` + `zramctl` | ~2 GB RAM visible, `1G` zram active (`zstd`) |
| Battery & Offline Charge | Read `/sys/class/power_supply/max77849-battery/*`; power-off charge test | Accurate `%`/mV; battery `%` rises after 10 min on wall charger while powered off |
| `sb` & Local Cleanliness | `ssh sb` workspace check; `git status`; `C:` free check | Build workspace removed on `sb`; git repo clean of heavy binaries |
