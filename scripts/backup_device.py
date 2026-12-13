#!/usr/bin/env python3
"""Tiered, SHA-256 verified backup utility for rooted Android devices via ADB.

Streams partition images and userdata tarballs directly to the target output
directory without staging intermediate files in the workspace.
"""

from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import shlex
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

TIER1_RAW_PARTITIONS = [
    "sbl1",
    "aboot",
    "rpm",
    "qsee",
    "qhee",
    "ddr",
    "sec",
    "ssd",
    "pad",
    "param",
    "backup",
    "efs",
    "modemst1",
    "modemst2",
    "fsg",
    "fsc",
    "persist",
    "persdata",
    "persistent",
    "apnhlos",
    "modem",
    "boot",
    "recovery",
    "fota",
    "hidden",
]


def run_adb(adb: str, args: list[str], timeout: int = 120) -> str:
    """Run an ADB command and return decoded stdout."""
    res = subprocess.run(
        [adb, *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"adb {' '.join(args)} failed (rc={res.returncode}): {res.stderr.strip()}"
        )
    return res.stdout


def get_battery_pct(adb: str) -> int | None:
    """Return current battery percentage or None if unavailable."""
    out = run_adb(
        adb,
        ["shell", "cat /sys/class/power_supply/battery/capacity 2>/dev/null || echo -1"],
        timeout=15,
    ).strip()
    try:
        val = int(out.splitlines()[-1].strip())
        return val if val >= 0 else None
    except ValueError:
        return None


def get_free_gb(path: Path) -> float:
    """Return free gigabytes on the filesystem hosting path (or C:\\ fallback)."""
    anchor = path if path.exists() else path.parent
    while not anchor.exists() and anchor.parent != anchor:
        anchor = anchor.parent
    return shutil.disk_usage(anchor).free / 1e9


def check_guards(
    adb: str, out_dir: Path, min_battery: int, min_free_gb: float, label: str
) -> tuple[bool, int | None, float]:
    """Verify battery and host disk space meet thresholds before starting a tier."""
    bat = get_battery_pct(adb)
    free_gb = get_free_gb(out_dir)
    c_free_gb = get_free_gb(Path("C:\\")) if Path("C:\\").exists() else free_gb
    effective_free = min(free_gb, c_free_gb)
    if bat is not None and bat < min_battery:
        print(
            f"[GUARD] Stopping before {label}: battery {bat}% < {min_battery}%",
            file=sys.stderr,
        )
        return False, bat, effective_free
    if effective_free < min_free_gb:
        print(
            f"[GUARD] Stopping before {label}: free space {effective_free:.2f} GB < {min_free_gb:.2f} GB",
            file=sys.stderr,
        )
        return False, bat, effective_free
    return True, bat, effective_free


def device_sha256(adb: str, shell_cmd: str, timeout: int = 600) -> str:
    """Compute SHA-256 on the device via shell command and return hex digest."""
    out = run_adb(adb, ["shell", shell_cmd], timeout=timeout).strip()
    token = out.split()[0] if out else ""
    if len(token) != 64:
        raise RuntimeError(f"Unexpected device sha256sum output for '{shell_cmd}': {out!r}")
    return token.lower()


def stream_exec_out_to_file(
    adb: str,
    remote_cmd: str,
    dest_path: Path,
    compress_gz: bool = False,
) -> tuple[int, str, int]:
    """Stream binary stdout from adb exec-out directly to dest_path.

    Returns (raw_bytes, raw_sha256_hex, written_bytes).
    """
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [adb, "exec-out", remote_cmd],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdout is not None
    hasher = hashlib.sha256()
    raw_bytes = 0

    if compress_gz:
        with gzip.open(dest_path, "wb", compresslevel=1) as gz:
            while True:
                chunk = proc.stdout.read(1024 * 1024)
                if not chunk:
                    break
                gz.write(chunk)
                hasher.update(chunk)
                raw_bytes += len(chunk)
    else:
        with open(dest_path, "wb") as f:
            while True:
                chunk = proc.stdout.read(1024 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                hasher.update(chunk)
                raw_bytes += len(chunk)

    stderr_bytes = proc.stderr.read() if proc.stderr else b""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(
            f"adb exec-out '{remote_cmd}' failed (rc={rc}): "
            f"{stderr_bytes.decode('utf-8', 'replace').strip()}"
        )
    written_bytes = dest_path.stat().st_size
    return raw_bytes, hasher.hexdigest().lower(), written_bytes


def file_sha256(path: Path) -> str:
    """Compute SHA-256 of a local file on disk."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def capture_metadata(adb: str, out_dir: Path) -> Path:
    """Capture comprehensive read-only device state into device_info.txt."""
    cmd = """
echo "=== TIMESTAMP_UTC ==="
date -u
echo "=== UNAME ==="
uname -a
echo "=== GETPROP ==="
getprop
echo "=== CMDLINE ==="
cat /proc/cmdline
echo "=== MEMINFO ==="
cat /proc/meminfo
echo "=== PARTITIONS ==="
cat /proc/partitions
echo "=== BY_NAME ==="
for p in /dev/block/bootdevice/by-name/*; do
  n=$(basename "$p")
  r=$(readlink -f "$p")
  s=$(blockdev --getsize64 "$r" 2>/dev/null || echo 0)
  printf "%-14s %-22s %s\\n" "$n" "$r" "$s"
done
echo "=== MOUNT ==="
mount
echo "=== DF ==="
df -h
echo "=== INPUT_DEVICES ==="
cat /proc/bus/input/devices
echo "=== I2C_DEVICES ==="
for d in /sys/bus/i2c/devices/*; do
  [ -f "$d/name" ] && echo "$(basename "$d"): $(cat "$d/name")"
done
echo "=== FIRMWARE_IMAGE ==="
ls -la /firmware/image /firmware-modem/image 2>&1
echo "=== POWER_SUPPLY ==="
for ps in /sys/class/power_supply/*; do
  echo "--- $(basename "$ps") ---"
  for f in type status capacity voltage_now current_now charge_type health present online; do
    [ -f "$ps/$f" ] && echo "  $f=$(cat "$ps/$f" 2>/dev/null)"
  done
done
"""
    info = run_adb(adb, ["shell", cmd], timeout=60)
    dest = out_dir / "device_info.txt"
    dest.write_text(info, encoding="utf-8", newline="\n")
    return dest


def backup_partition(
    adb: str,
    name: str,
    dest: Path,
    compress_gz: bool = False,
) -> dict:
    """Back up a single named partition and verify byte count + device SHA-256."""
    dev_path = f"/dev/block/bootdevice/by-name/{name}"
    expected_bytes = int(
        run_adb(adb, ["shell", f"blockdev --getsize64 {dev_path}"], timeout=15).strip()
    )
    print(f"  -> {name} ({expected_bytes} bytes) -> {dest.name} ...", flush=True)
    raw_bytes, raw_sha, written_bytes = stream_exec_out_to_file(
        adb, f"dd if={dev_path} bs=1048576 2>/dev/null", dest, compress_gz=compress_gz
    )
    if raw_bytes != expected_bytes:
        raise RuntimeError(
            f"Size mismatch for {name}: got {raw_bytes}, expected {expected_bytes}"
        )
    dev_sha = device_sha256(adb, f"sha256sum {dev_path}", timeout=900)
    if raw_sha != dev_sha:
        raise RuntimeError(
            f"SHA-256 mismatch for {name}: host={raw_sha} device={dev_sha}"
        )
    disk_sha = file_sha256(dest) if compress_gz else raw_sha
    return {
        "name": name,
        "device_path": dev_path,
        "artifact": str(dest.relative_to(dest.parent.parent)) if dest.parent != dest.parent.parent else dest.name,
        "compressed": compress_gz,
        "raw_bytes": raw_bytes,
        "written_bytes": written_bytes,
        "raw_sha256": raw_sha,
        "device_sha256": dev_sha,
        "artifact_sha256": disk_sha,
        "verified": True,
    }


def backup_gpt_header(adb: str, dest: Path) -> dict:
    """Back up first 1 MiB of /dev/block/mmcblk0 (protective MBR + GPT header)."""
    print(f"  -> mmcblk0 GPT (1048576 bytes) -> {dest.name} ...", flush=True)
    raw_bytes, raw_sha, written_bytes = stream_exec_out_to_file(
        adb,
        "dd if=/dev/block/mmcblk0 bs=1048576 count=1 2>/dev/null",
        dest,
        compress_gz=False,
    )
    if raw_bytes != 1048576:
        raise RuntimeError(f"GPT header size mismatch: got {raw_bytes}, expected 1048576")
    dev_sha = device_sha256(
        adb, "dd if=/dev/block/mmcblk0 bs=1048576 count=1 2>/dev/null | sha256sum"
    )
    if raw_sha != dev_sha:
        raise RuntimeError(f"GPT SHA-256 mismatch: host={raw_sha} device={dev_sha}")
    return {
        "name": "gpt_first_1MiB",
        "device_path": "/dev/block/mmcblk0[0:1MiB]",
        "artifact": dest.name,
        "compressed": False,
        "raw_bytes": raw_bytes,
        "written_bytes": written_bytes,
        "raw_sha256": raw_sha,
        "device_sha256": dev_sha,
        "artifact_sha256": raw_sha,
        "verified": True,
    }


def verify_targz(path: Path) -> int:
    """Verify gzip+tar integrity by iterating members; return member count."""
    count = 0
    with tarfile.open(path, "r:gz") as tf:
        for _ in tf:
            count += 1
    return count


def backup_tar_dir(
    adb: str,
    label: str,
    base_dir: str,
    targets: list[str],
    dest: Path,
) -> dict:
    """Stream tar archive of targets under base_dir and compress to .tar.gz."""
    quoted = " ".join(shlex.quote(t) for t in targets)
    cmd = f"tar -cf - -C {base_dir} {quoted} 2>/dev/null"
    print(f"  -> {label} -> {dest.name} ...", flush=True)
    raw_bytes, raw_sha, written_bytes = stream_exec_out_to_file(
        adb, cmd, dest, compress_gz=True
    )
    if raw_bytes == 0 or written_bytes == 0:
        raise RuntimeError(f"Empty tarball produced for {label}")
    members = verify_targz(dest)
    disk_sha = file_sha256(dest)
    return {
        "name": label,
        "device_path": f"{base_dir}/{{{','.join(targets)}}}",
        "artifact": dest.name,
        "compressed": True,
        "raw_bytes": raw_bytes,
        "written_bytes": written_bytes,
        "tar_members": members,
        "raw_sha256": raw_sha,
        "artifact_sha256": disk_sha,
        "verified": members > 0,
    }


def write_manifest(out_dir: Path, manifest: dict) -> None:
    """Persist MANIFEST.json and SHA256SUMS.txt atomically after each tier."""
    (out_dir / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    lines = []
    for item in manifest.get("artifacts", []):
        sha = item.get("artifact_sha256")
        art = item.get("artifact")
        if sha and art:
            lines.append(f"{sha}  {art}")
    (out_dir / "SHA256SUMS.txt").write_text(
        "\n".join(lines) + ("\n" if lines else ""), encoding="utf-8", newline="\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Tiered verified Android device backup via ADB.")
    ap.add_argument("--adb", default="adb", help="Path to adb executable")
    ap.add_argument("--out", required=True, help="Output directory for backup artifacts")
    ap.add_argument("--min-battery", type=int, default=12, help="Pause below this battery %%")
    ap.add_argument("--min-free-gb", type=float, default=8.0, help="Pause below this free GB")
    ap.add_argument("--tiers", default="1,2,3", help="Comma-separated tiers to run (1,2,3)")
    args = ap.parse_args()

    tiers = {int(x.strip()) for x in args.tiers.split(",") if x.strip()}
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    part_dir = out_dir / "partitions"
    part_dir.mkdir(parents=True, exist_ok=True)

    run_adb(args.adb, ["start-server"], timeout=30)
    model = run_adb(args.adb, ["shell", "getprop ro.product.model"], timeout=15).strip()
    bootloader = run_adb(args.adb, ["shell", "getprop ro.boot.bootloader"], timeout=15).strip()
    start_bat = get_battery_pct(args.adb)
    start_free = get_free_gb(out_dir)

    manifest: dict = {
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "model": model,
        "bootloader": bootloader,
        "start_battery_pct": start_bat,
        "start_free_gb": round(start_free, 2),
        "tiers_requested": sorted(tiers),
        "tiers_completed": [],
        "paused_reason": None,
        "artifacts": [],
    }

    print(f"Capturing metadata for {model} (bootloader {bootloader}) ...")
    info_path = capture_metadata(args.adb, out_dir)
    manifest["artifacts"].append(
        {
            "name": "device_info",
            "artifact": info_path.name,
            "compressed": False,
            "raw_bytes": info_path.stat().st_size,
            "written_bytes": info_path.stat().st_size,
            "artifact_sha256": file_sha256(info_path),
            "verified": True,
        }
    )
    write_manifest(out_dir, manifest)

    if 1 in tiers:
        ok, bat, free_gb = check_guards(
            args.adb, out_dir, args.min_battery, args.min_free_gb, "Tier 1"
        )
        if not ok:
            manifest["paused_reason"] = f"Guard tripped before Tier 1 (bat={bat}%, free={free_gb:.2f}GB)"
            write_manifest(out_dir, manifest)
            return 2
        print("Running Tier 1 (GPT header + 25 critical/firmware partitions + cache.img.gz) ...")
        gpt_item = backup_gpt_header(args.adb, part_dir / "gpt_first_1MiB.bin")
        gpt_item["artifact"] = f"partitions/{gpt_item['artifact']}"
        manifest["artifacts"].append(gpt_item)
        for pname in TIER1_RAW_PARTITIONS:
            item = backup_partition(args.adb, pname, part_dir / f"{pname}.img", compress_gz=False)
            item["artifact"] = f"partitions/{Path(item['artifact']).name}"
            manifest["artifacts"].append(item)
            write_manifest(out_dir, manifest)
        cache_item = backup_partition(
            args.adb, "cache", part_dir / "cache.img.gz", compress_gz=True
        )
        cache_item["artifact"] = f"partitions/{Path(cache_item['artifact']).name}"
        manifest["artifacts"].append(cache_item)
        manifest["tiers_completed"].append(1)
        write_manifest(out_dir, manifest)

    if 2 in tiers:
        ok, bat, free_gb = check_guards(
            args.adb, out_dir, args.min_battery, args.min_free_gb, "Tier 2 (system)"
        )
        if not ok:
            manifest["paused_reason"] = f"Guard tripped before Tier 2 (bat={bat}%, free={free_gb:.2f}GB)"
            write_manifest(out_dir, manifest)
            return 2
        print("Running Tier 2 (system.img.gz) ...")
        sys_item = backup_partition(
            args.adb, "system", part_dir / "system.img.gz", compress_gz=True
        )
        sys_item["artifact"] = f"partitions/{Path(sys_item['artifact']).name}"
        manifest["artifacts"].append(sys_item)
        manifest["tiers_completed"].append(2)
        write_manifest(out_dir, manifest)

    if 3 in tiers:
        ok, bat, free_gb = check_guards(
            args.adb, out_dir, args.min_battery, args.min_free_gb, "Tier 3 (userdata_media)"
        )
        if not ok:
            manifest["paused_reason"] = f"Guard tripped before Tier 3 (bat={bat}%, free={free_gb:.2f}GB)"
            write_manifest(out_dir, manifest)
            return 2
        print("Running Tier 3 (userdata logical tarballs, skipping swapfile) ...")
        entries_raw = run_adb(args.adb, ["shell", "ls -1 /data/media/0"], timeout=30)
        media_entries = [
            e.strip() for e in entries_raw.splitlines() if e.strip() and e.strip() != "swapfile"
        ]
        if media_entries:
            m_item = backup_tar_dir(
                args.adb,
                "userdata_media",
                "/data/media/0",
                media_entries,
                out_dir / "userdata_media.tar.gz",
            )
            manifest["artifacts"].append(m_item)
            write_manifest(out_dir, manifest)

        ok, bat, free_gb = check_guards(
            args.adb, out_dir, args.min_battery, args.min_free_gb, "Tier 3 (userdata_apps_data)"
        )
        if not ok:
            manifest["paused_reason"] = (
                f"Guard tripped before userdata_apps_data (bat={bat}%, free={free_gb:.2f}GB)"
            )
            write_manifest(out_dir, manifest)
            return 2
        app_item = backup_tar_dir(
            args.adb,
            "userdata_apps_data",
            "/data",
            ["app", "data"],
            out_dir / "userdata_apps_data.tar.gz",
        )
        manifest["artifacts"].append(app_item)
        manifest["tiers_completed"].append(3)
        write_manifest(out_dir, manifest)

    manifest["end_battery_pct"] = get_battery_pct(args.adb)
    manifest["end_free_gb"] = round(get_free_gb(out_dir), 2)
    write_manifest(out_dir, manifest)
    print(
        f"Backup complete. Tiers: {manifest['tiers_completed']}, "
        f"battery: {manifest['end_battery_pct']}%, free: {manifest['end_free_gb']} GB"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
