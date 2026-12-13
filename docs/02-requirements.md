# 02 — Engineering Requirements (`SM-T355Y` Linux Conversion)

## 1. Functional Requirements (`FR`)

- **FR-1 (Modern 64-bit Mainline Linux):** Replace Android/LineageOS 18.1 (`3.10.108` `armv7l`) with a modern, actively maintained `aarch64` mainline Linux distribution (kernel `6.12+`, e.g., postmarketOS `v26.06` or `edge`).
- **FR-2 (Graphical Desktop Environment):** Boot directly into a usable touch-friendly graphical desktop — **Wayland** (e.g., Phosh, GNOME Mobile, Plasma Mobile, or wlroots/Sway/Labwc) or **X11/XFCE4** — with hardware-accelerated rendering (Adreno 306 / Freedreno), proper 768×1024 scaling, and an on-screen keyboard (OSK).
- **FR-3 (Core Hardware Functionality):** Display + backlight control, single-touch input, Wi-Fi (`wlan0`), Bluetooth, audio output/microphones, battery telemetry, physical buttons (`Power`/`Vol+`/`Vol-`/`Home`), and auto-rotation (`lis2hh12`) must function reliably.
- **FR-4 (Remote Management & Recovery Access):** SSH over Wi-Fi and USB Ethernet gadget (`usb0`) must be enabled and pre-configured so the device can be administered even if the GUI fails to start.
- **FR-5 (Firmware & Cellular/Wireless Continuity):** Preserve all stock Qualcomm firmware partitions (`apnhlos`, `modem`, `persist`, `efs`, `fsg`, `modemst1`, `modemst2`) and ensure `wcnss` Wi-Fi/BT firmware (and optionally LTE/GPS via ModemManager) loads cleanly.
- **FR-6 (Clean Package Management):** System must use standard distro package repositories (`apk` on postmarketOS/Alpine) so software updates do not require full reflashing.
- **FR-7 (Reversibility / Restore Path):** A verified backup of the current Android/LineageOS state must exist before any write, enabling full restoration to Android if desired.

## 2. Host & Build Resource Requirements (`HR`)

- **HR-1 (Zero Heavy Compilation on Local Laptop):** All OS image generation, `pmbootstrap` chroots, cross-compilation, and package caching MUST execute on the remote `x86_64` build host (`sb`), NOT on the local Windows laptop.
- **HR-2 (Build Host CPU Discipline):** Remote builds on `sb` MUST serialize via the shared build lock and restrict CPU usage to at most **2 CPUs** (`sbo-cpu.sh`), leaving remaining cores free for interactive/service workloads.
- **HR-3 (Mandatory Build Host Cleanup):** Temporary `pmbootstrap` workdirs, chroots, downloaded caches, and intermediate unpacked images on `sb` MUST be cleaned up once final compressed artifacts are transferred off `sb`.
- **HR-4 (Local Disk & Workspace Hygiene):**
  - The local git repository (`TabS8_Linux`) MUST contain only lightweight source, scripts, and markdown documentation — **no `.img`, `.tar.gz`, `.xz`, or raw partition dumps**.
  - All heavy artifacts (backups, built images, downloaded archives) MUST be stored in the designated external Drive directory.
  - Because the external Drive client caches files locally, raw uncompressed multi-gigabyte images (e.g., raw 15.7 GB full eMMC dump) MUST NOT be materialized locally; streams must be compressed on the fly and guarded against low disk space.

## 3. Safety & Reversibility Requirements (`SR`)

- **SR-1 (Pre-Flash Verified Backup Gate):** No bootloader or OS partition write may occur until a tiered backup has completed with **100% byte-count and SHA-256 verification** against the live device.
- **SR-2 (Irreplaceable Partition Isolation):** Never erase, repartition, or overwrite `sbl1`, `ddr`, `aboot`, `rpm`, `qsee`, `qhee`, `fsg`, `sec`, `efs`, `modemst1`, `modemst2`, `persist`, `apnhlos`, `modem`, or `recovery`.
- **SR-3 (Battery Charge Gate):** No flash operation (`heimdall`, `odin`, `fastboot`, or `dd`) may start while tablet battery is below **70%** (current baseline is 21% discharging on PC USB; wall charging required before flashing).
- **SR-4 (Deterministic Recovery Doors):** Maintain at least two independent recovery paths at all times:
  1. Samsung Download Mode (`Vol- + Home + Power`) via untouched `aboot`, and
  2. Custom Recovery (`Vol+ + Home + Power`) on `recovery`, plus `lk2nd` `fastboot` (`Vol-`).
- **SR-5 (Explicit Approval Gates):** Flashing `lk2nd` to `boot` and flashing/formatting `userdata` (or microSD) require explicit operator sign-off after reviewing artifacts and hashes.

## 4. Usability & Hardware Protection Requirements (`UR`)

- **UR-1 (Speaker Amplifier Protection):** Software mixer / PipeWire maximum volume for the `nxp,tfa9895` speaker path MUST be capped (recommended `<= 75%`) to prevent audio distortion and physical speaker damage.
- **UR-2 (Display Artifact Prevention):** Auto-brightness MUST be disabled by default to avoid `s6d7aa0` DSI brightness-transition artifacts; manual brightness presets must be tested.
- **UR-3 (Memory Tuning for 2 GB RAM):** Configure `zram` compressed swap (e.g., 1 GiB `zstd`) so modern browser/GUI workloads do not OOM on 2 GB RAM.
- **UR-4 (Single-Touch Ergonomics):** UI layout, OSK toggle, and window controls MUST remain completely usable with **single-touch** input (do not depend on multi-finger gestures or capacitive Android buttons).
