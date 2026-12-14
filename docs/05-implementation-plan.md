# 05 — Detailed Implementation Plan

> **Safety Gate Model:** Phases 0–2 are read-only or off-device (`[R0]`/`[R1]`). Phases 3–4 write to device flash (`[R3]`) and **MUST NOT execute without explicit operator approval and battery ≥ 70%**.

---

## Phase 0 — Verified Device Backup `[R1 — Read-Only]`
1. Run `scripts/backup_device.py` targeting the external Drive backup folder (`--min-battery 12 --min-free-gb 8.0`).
2. Verify `MANIFEST.json` and `SHA256SUMS.txt`:
   - `gpt_first_1MiB.bin` + all 25 Tier 1 partitions match `blockdev --getsize64` and device-side `sha256sum`.
   - `system.img.gz` (Tier 2) raw bytes and SHA-256 match device-side `sha256sum`.
   - `userdata_media.tar.gz` and `userdata_apps_data.tar.gz` (Tier 3) pass gzip/tar member verification.
3. Confirm tablet remains unmodified on Android and host `C:` free space remains safe (`>= 8 GB`).

---

## Phase 1 — Operator Decisions & Hardware Charge Gate `[HANDS]`
1. **Operator Decisions Required Before Building/Flashing:**
   - **UI Choice:** **Phosh (Wayland)** (recommended) vs. **XFCE4 (X11)**.
   - **pmOS Release:** **`v26.06` (`samsung-gt58`)** (recommended stable) vs. **`edge` (`qcom-msm8916`)**.
   - **Storage Target:** Insert a microSD card for non-destructive dual-boot trial, **OR** flash `userdata` (`mmcblk0p28`) directly (wipes Android userdata after verified backup).
   - **Modem / LTE:** Enable `ModemManager` LTE/SMS/GPS (`yes` / `no`).
2. **Charge Gate (`[HANDS]`):** Plug tablet into a **wall charger** until battery reaches **≥ 70%** (PC USB 2.0 discharges at `-70 mA`).
3. **Host Driver Check:** Verify Windows/Linux `heimdall` or `fastboot` USB drivers can see Download Mode (`VID_04E8`) and `lk2nd` Fastboot (`VID_18D1`).

---

## Phase 2 — Remote Image Build & Verification on `sb` `[R0 — Off-Device]`
1. On `sb`, verify free space and acquire `/home/ubuntu/.cache/sb-build.lock` + source `/home/ubuntu/.cache/sbo-cpu.sh` (max 2 CPUs).
2. Download `lk2nd-msm8916.img` (`v23.1`) from `msm8916-mainline/lk2nd` releases and verify against `sha256sums.txt`.
3. Install/run `pmbootstrap` inside an isolated workspace (e.g. `/tmp/tabs8-pmos`):
   - Configure target (`samsung-gt58` on `v26.06`, or `qcom-msm8916` on `edge`) and chosen UI (`phosh` or `xfce4`).
   - Add custom overlay/packages: `openssh`, `zram-init`, `iio-sensor-proxy`, `evtest`, `pavucontrol`, speaker volume ceiling (`<= 75%`), auto-brightness disabled, and extracted `WCNSS_qcom_wlan_nv.bin` (if needed).
   - Generate boot/rootfs images (`pmbootstrap install`), compress with `xz -T2 -6`, and compute SHA-256 sums.
4. Transfer compressed artifacts (`.img.xz`, `lk2nd-msm8916.img`, `.sha256`) directly to the external Drive artifacts directory (`scp` → Drive, never into the git repo).
5. **Clean up `sb`:** Run `pmbootstrap shutdown`, remove `/tmp/tabs8-pmos` and `~/.local/var/pmbootstrap` (or configured workdir), and verify `df -h` on `sb` returns to baseline.

---

## Phase 3 — Secondary Bootloader (`lk2nd` v23.1) Flash & Fastboot Check `[R3 — Requires Approval]`
1. Verify tablet battery **≥ 70%**.
2. Reboot tablet to Samsung Download Mode (`adb reboot download` or `Vol- + Home + Power`).
3. Flash `lk2nd-msm8916.img` ONLY to `BOOT` (`heimdall flash --BOOT lk2nd-msm8916.img` — never touch `ABOOT`, `SBL1`, `EFS`, `RECOVERY`, or `MODEM`).
4. Reboot holding `Vol-` to enter `lk2nd` Fastboot mode; confirm `fastboot devices` enumerates and `fastboot getvar all` identifies `gt58lte-aus` / `msm8916-samsung-gt58`.
   - **Rollback if `lk2nd` fails:** Hold `Vol- + Home + Power` to enter Download Mode and `heimdall flash --BOOT partitions/boot.img` from Tier 1 backup.

---

## Phase 4 — Linux Image Deployment & First Boot `[R3 — Requires Approval]`
1. Verify tablet battery **≥ 65%** and SHA-256 of the image to flash.
2. **If Option A (microSD):** Write decompressed rootfs image to microSD (`mmcblk1`) cleanly (`dd` / `balena` / `pmbootstrap` stream), insert microSD, and boot via `lk2nd`.
3. **If Option B (`userdata` eMMC):** From `lk2nd` Fastboot, flash the image to `userdata` (`fastboot flash userdata <rootfs>.img` — stream/decompress without leaving permanent bloat on `C:`), then `fastboot reboot`.
4. Confirm tablet boots via `lk2nd` → `extlinux.conf` → Linux kernel `6.12+` → Phosh/XFCE4 login screen and brings up USB Ethernet (`172.16.42.1`).
   - **Rollback if boot hangs:** Hold `Vol-` for `lk2nd` fastboot (or `Vol+ + Home + Power` for TWRP / `Vol- + Home + Power` for Download Mode) and inspect `lk2nd` / kernel logs or restore `boot.img`.

---

## Phase 5 — Post-Boot Configuration & Hardware Acceptance `[R1/R2]`
1. SSH in via `usb0` (`172.16.42.1`), connect Wi-Fi (`nmcli`), and verify `ssh` over `wlan0`.
2. Run every check in `docs/04-specifications.md` §6 (Acceptance Matrix):
   - Verify `aarch64` kernel, Freedreno GPU, display & backlight (verify auto-brightness OFF and test manual brightness steps for any `s6d7aa0` artifact).
   - Verify speaker volume ceiling (`<= 75%`), microphone, and headset jack.
   - Verify `zram` 1 GiB `zstd`, `lis2hh12` auto-rotation, `bt532` touch accuracy, and `max77849-battery` telemetry.
3. **Offline Charging Test (`[HANDS]`):** Power off the tablet (`sudo poweroff`), plug into wall charger for 10–15 minutes, boot back into Linux, and verify battery `%` increased.

---

## Phase 6 — Final Documentation, Knowledge Sync & Cleanup
1. Record final kernel version, rootfs build parameters, acceptance test results, and restore notes in `CONTINUATION.md` and `docs/`.
2. Sync durable project knowledge and dev calendar to the central knowledge repository.
3. Verify `sb` has zero leftover build files/chroots and `TabS8_Linux` git working tree is clean.

---

## Execution Status & Post-Boot Verification Summary

- **Phase 0 (Backup):** Complete (`scripts/backup_device.py`, Tiers 1–3, `33` files verified byte-for-byte & SHA-256 on external storage; stock `WCNSS_qcom_wlan_nv.bin` extracted).
- **Phase 2 (Remote Hardening & Cleanup):** Executed on ARM64 remote build host (`sup`, because `sb` was overloaded; both hosts cleaned up afterward). Prepared `lk2nd v23.1` (`clean512k`) + `postmarketOS v26.06` Phosh (`20261211-1042-nura-v26.06-phosh-samsung-gt58`, `6.12.1-msm8916` `aarch64`, `systemd`), verified `e2fsck -fn` and sparse round-trip SHA-256.
- **Phases 3–4 (Flash & Boot):** Flashed via TWRP `3.5.2` using `scripts/flash_from_twrp.py` with `dd` rehearsal and read-back verification (`recovery` untouched). Booted cleanly into Phosh Wayland.
- **Phase 5 (Post-Boot Tuning & Verification):**
  - Expanded `/` online via `resize2fs /dev/loop0p2` (`2.2G` → `10.4G`, `8.0G` free).
  - Disabled GNOME auto-suspend, masked `sleep-inhibitor.service` (`0` failed systemd units), disabled Wi-Fi power-save (`wifi.powersave = 2`).
  - Verified PulseAudio 17.0 audio sinks + persistent `65%` speaker cap (`tabs8-audio-cap.service`) and Freedreno `FD307` (`Mesa 26.1.6`) hardware OpenGL ES 3.0.
  - Deployed `tabs8-buttons` (native `XF86HomePage` Overview + hwdb `f13`/`f14` capacitive remap + non-grab `/dev/uinput` daemon + CLI + `Hardware Buttons` app).
  - Captured live `768×1024` Wayland screenshot and verified settings survive reboot cleanly (`mainline reboot recovery` does not auto-enter ADB TWRP on `T355Y` `aboot`; use `Vol+ + Home + Power` when physical TWRP is needed).
- **Phase 6 (Docs & Sync):** Added [`docs/guide.md`](guide.md), updated `README.md` / `CONTINUATION.md`, and synced project knowledge.
