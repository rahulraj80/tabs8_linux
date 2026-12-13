# 03 — Critical Analysis of Requirements & Trade-Offs

Before committing to a concrete specification, every assumption and requirement is challenged below against verified hardware and host constraints.

---

## 1. Repository Name vs. Actual Hardware (`TabS8_Linux` vs `SM-T355Y`)

- **Finding:** The repository is named `TabS8_Linux`, but the attached device is a **Samsung Galaxy Tab A 8.0 (2015) LTE (`SM-T355Y`, Snapdragon 410 `msm8916`)**, not a Galaxy Tab S8 (`SM-X700/X706`, Snapdragon 8 Gen 1).
- **Impact:** Any assumption about Tab S8 specs (8–16 GB RAM, 2560×1600 AMOLED, S-Pen, UFS, modern Android dynamic partitions) would be completely wrong and dangerous. All specs, DTS targets (`samsung-gt58`), and bootloaders (`lk2nd-msm8916`) must strictly target **`SM-T355Y` / `msm8916`**.
- **Action taken:** Documented clearly in `README.md`, `01-device-research.md`, and project knowledge base while keeping the repository/folder name intact per user setup.

---

## 2. Google Drive Storage (`H:`) vs. Local Disk Budget (`C:`)

- **Critical catch:** On Windows, Google Drive File Stream (`DriveFS`) caches uploaded/synced files inside `%LOCALAPPDATA%\Google\DriveFS` on `C:`. At baseline, `C:` had only **18.61 GB free** (`H:` mirrors `17.68 GB` free).
- **Why a naive full-disk `dd` fails:** Dumping `/dev/block/mmcblk0` raw (15.76 GB) directly to `H:` would consume ~15.8 GB of `C:` cache immediately and risk exhausting `C:` completely (dropping below 2 GB free and breaking Windows/DriveFS).
- **Resolution:**
  1. **Tiered + Compressed Streaming Backup:** Stream raw images only for critical small partitions (~168 MB total), stream `cache` and `system` (3.14 GB raw → ~0.7–1.2 GB gzipped) directly through host `gzip` without temporary files, and back up `userdata` as logical tarballs excluding the 1.9 GB throwaway `/data/media/0/swapfile`.
  2. **Pre-tier Free-Space Guard:** Abort cleanly if host `C:` free space drops below `8.0 GB`.
  3. **Build on `sb`:** `sb` has **187 GB free**; all `pmbootstrap` chroots and image generation run on `sb` and only the final `.img.xz` (~500–900 MB) is transferred to Drive.

---

## 3. Power & Charging Reality (Critical Operational Constraint)

- **Finding:** While booted in Android over PC USB 2.0, the tablet pulls `500 mA` and discharges at `-70 mA` (currently **21%**). Furthermore, upstream mainline Linux for `samsung-gt58` lists `status_battery = P` and **no mainline `max77849` MUIC/charger hotplug driver**:
  - Fuel gauge reads battery `%` and voltage accurately.
  - Live hotplug fast-charging while booted in Linux may be limited or non-functional; the documented pmOS workaround is **powering off the tablet and plugging into a wall charger** (where `lk2nd`/offline charger or hardware charger charges the cell).
- **Critical implication:**
  1. Never attempt `heimdall`/`fastboot` flashing at 21% on PC USB — charge to **≥ 70%** on a wall adapter first.
  2. Test offline charging behavior and USB current draw immediately after first Linux boot so the tablet cannot be stranded unchargeable.

---

## 4. Desktop Environment Selection: Wayland vs. XFCE4

The user requested *"the latest linux device with wayland or xfce4 or something."* Let's evaluate all viable options on `768×1024` (4:3), Adreno 306 (Freedreno), 2 GB RAM, and **single-touch** (`bt532` multi-touch WIP):

| Desktop | Stack | RAM Idle | Touch & OSK | 768×1024 Fit | Multi-Touch Dependency | Verdict |
|---|---|---|---|---|---|---|
| **Phosh** | Wayland (`phoc`/wlroots) | ~350–450 MB | Native `squeekboard` OSK, large touch targets | **Excellent** (portrait/landscape auto-rotate) | **Low** (1-tap controls + swipe-from-bottom) | **Recommended Primary** |
| **XFCE4** | X11 (`xorg` + `xfwm4`) | ~280–380 MB | Needs `onboard`/`matchbox-keyboard`; small menus/close buttons | Good with HiDPI/panel tuning | **Very Low** (click-only) | **Best Desktop/Keyboard Fallback** |
| **Plasma Mobile** | Wayland (`kwin_wayland`) | ~500–700 MB | Native OSK, rich settings | Good | Medium (gestures) | Heavy for 2 GB RAM + Adreno 306 |
| **GNOME Mobile** | Wayland (`mutter`) | ~550–750 MB | Native OSK | Good | High (3-finger/edge gestures) | Too RAM-heavy for 2 GB |
| **Sxmo (Sway)** | Wayland (`sway`) | ~150–220 MB | Gesture/button-driven | Fast | **Problematic** if multi-touch/menu relies on specific gestures | Niche; steep UX |

- **Recommendation:** Deploy **Phosh (Wayland)** as the primary target (modern Wayland stack, native `squeekboard` OSK, `iio-sensor-proxy` auto-rotation, low single-touch friction, ~400 MB idle leaves ~1.5 GB + 1 GB zram for apps), with a documented **XFCE4 (X11)** variant easily selectable via `pmbootstrap` if traditional desktop windows/panels are preferred.

---

## 5. Distribution & Build Strategy: `v26.06` (`samsung-gt58`) vs. `edge` (`qcom-msm8916`)

- **Observation from upstream:**
  - postmarketOS **`v26.06`** has dedicated prebuilt BPO images (`2026-12-11`) for `samsung-gt58` (`phosh`, `gnome-mobile`, `plasma-mobile`, `sxmo-de-sway`).
  - postmarketOS **`main`/`v26.12`/`edge`** consolidated `samsung-gt58` into the generic **`device-qcom-msm8916`** (`testing`, kernel `6.12.1-r7`, `msm-firmware-loader`).
- **Why building via `pmbootstrap` on `sb` beats blindly flashing a generic image:**
  1. `pmbootstrap` on `sb` lets us target **`v26.06` (`samsung-gt58`)** (most stable, community-tested device package) OR **`edge` (`qcom-msm8916`)**, AND build either **Phosh (Wayland)** or **XFCE4 (X11)**.
  2. We can bake safety defaults directly into the rootfs/overlay before flashing:
     - SSH public key + USB Ethernet access from boot 1,
     - `zram` swap (1 GB `zstd`),
     - Speaker volume cap (`<= 75%` for `tfa9895`),
     - Auto-brightness disabled (`s6d7aa0` artifact mitigation),
     - `WCNSS_qcom_wlan_nv.bin` extracted from the tablet's own backed-up `system` partition (exact hardware RF calibration instead of generic `db410c` fallback).
  3. We still cross-check against the official `v26.06` BPO image as a known-good reference baseline.

---

## 6. Storage Target: microSD Trial vs. eMMC `userdata`

- **Option A — microSD card (`mmcblk1`, MBR):**
  - **Pros:** Zero modification to Android `system`/`userdata` (`mmcblk0p25`/`p28`); can revert by powering off, popping out SD card (or flashing backed-up `boot.img` back to `mmcblk0p16`).
  - **Cons:** Currently **no microSD card is inserted**; slower I/O than eMMC.
- **Option B — Internal eMMC `userdata` (`mmcblk0p28`, 11.3 GiB):**
  - **Pros:** Immediately available today (no extra hardware needed), faster eMMC I/O, clean standalone Linux tablet.
  - **Cons:** Wipes Android `userdata` (only safe **after** Tier 1–3 backup is verified and approved).
- **Recommendation:** Design the specification to support **both** identically (MBR image flashed via `lk2nd` `fastboot flash userdata ...` OR written to microSD), and ask the operator whether to insert a microSD card for non-destructive dual-boot trial first or flash straight to `userdata` after backup.

---

## 7. Accepted Hardware Limitations (Explicit Scope Boundaries)

To avoid chasing non-viable workarounds:
1. **Cameras (`SR200PC20`, `SR544`)** will not work on mainline Linux.
2. **USB OTG host mode** is out of scope for initial bring-up (requires out-of-tree `extcon-max77843` patch that breaks `max77843` and disables IRQs).
3. **Capacitive keys (`Back` / `Recents`)** may remain inactive until upstream `zinitix` touchkey support lands; Phosh's bottom bar / XFCE panel buttons replace them completely.
4. **Multi-touch (pinch-to-zoom)** may not work; single-touch + on-screen zoom controls / OSK handle all interaction.
