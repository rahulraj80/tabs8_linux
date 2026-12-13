# Continuation

## ACTIVE_GOAL

Convert the attached **Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`, `samsung-gt58`, Qualcomm MSM8916)** from Android/LineageOS 18.1 to mainline `aarch64` Linux (Wayland / Phosh on `6.12.1-msm8916` via `lk2nd` + postmarketOS `v26.06`), built on a remote Linux host with heavy artifacts stored externally.

- **Status:** `PAUSED_HARD_GATE` (awaiting Windows USB NCM driver bind or Wi-Fi connection on tablet to open SSH channel)

## Completed Milestones

- **Phase 0 (Backup) — COMPLETE & VERIFIED:**
  - [`scripts/backup_device.py`](scripts/backup_device.py) completed Tiers 1, 2, and 3 verified backup (`33` files, `5.614 GB`) to external Drive storage.
- **Phase 2 (Remote Build & Hardening) — COMPLETE & CLEANED UP:**
  - Hardened `postmarketOS v26.06` (`6.12.1-msm8916`, Phosh Wayland, `systemd`) + `lk2nd v23.1` (`clean512k`) on remote ARM64 build host (`sup`), verified `e2fsck -fn` and sparse round-trip SHA-256, transferred artifacts to external Drive, and cleaned up both `sb` and `sup`.
  - Applied zero-lockout hardening: `sshd` + `unudhcpd` enabled, SSH pubkey injected for `root` and `user`, `panic=5`, systemd watchdog, factory `WCNSS_qcom_wlan_nv.bin`, memory sysctls, auto-brightness disabled, and `<= 65%` speaker volume safety cap.
- **Phase 3–4 (Flash & Boot) — COMPLETE & LIVE:**
  - Flashed via TWRP `3.5.2` using [`scripts/flash_from_twrp.py`](scripts/flash_from_twrp.py) with `dd` rehearsal and full device-side read-back verification (`userdata`, `boot` = `lk2nd`, `recovery` TWRP untouched).
  - Tablet booted cleanly into mainline Linux `6.12` (`USB\VID_04E8&PID_6860\POSTMARKETOS`, `REV_0612`).

## Current Gate (`[HANDS]`)

- Non-admin Windows shell hit **Problem Code 28 (`CM_PROB_FAILED_INSTALL`)** on `CDC Network Control Model (NCM)` (`USB\VID_04E8&PID_6860&NCMNET`) because Samsung's composite driver (`dg_ssudbus` / `oem75.inf`) intercepts `VID_04E8&PID_6860` without `USB\MS_COMP_WINNCM` required by `usbncm.inf`.
- **Unblock options:**
  1. In Windows Device Manager, bind `Microsoft` -> `UsbNcm Host Device` to `CDC Network Control Model (NCM)`, **or**
  2. Connect the tablet to Wi-Fi on screen (default PIN `147147` if locked) so SSH is reachable over LAN.

## Remaining Steps (Resume with `/goal Continue ACTIVE_GOAL in CONTINUATION.md`)

1. SSH into the live tablet and run full hardware/service audit (`uname -a`, `df -h` / rootfs resize check, `systemctl --failed`, Wi-Fi, BT, audio cap, GPU/DRM, touch, battery/charging).
2. Permanently update USB gadget VID/PID away from Samsung `04E8:6860` so Windows `usbncm.inf` binds automatically without `dg_ssudbus` interception.
3. Prove hands-free `reboot recovery` (TWRP) -> `adb reboot` -> mainline Linux round-trip.
4. Create `docs/guide.md`, finalize `docs/05-implementation-plan.md`, and mark `ACTIVE_GOAL` `COMPLETE`.
