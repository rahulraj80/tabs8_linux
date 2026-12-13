#!/usr/bin/env python3
"""Stream an Android sparse rootfs image and lk2nd bootloader to an unmounted
device in TWRP recovery over ADB, with TabDomo dd rehearsal and full
device-side read-back SHA-256 verification.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

SLICE_BYTES = 32 * 1024 * 1024  # 32 MiB max window (multiple of 4096)
LARGE_ZERO_THRESHOLD = 1 * 1024 * 1024  # Skip USB push for zero runs > 1 MiB


def adb_run(adb: str, args: list[str], timeout: int = 300) -> str:
    """Run an ADB command and return decoded stdout, raising on failure."""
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
            f"adb {' '.join(args)} failed (rc={res.returncode}): "
            f"{res.stdout.strip()} {res.stderr.strip()}"
        )
    return res.stdout


def device_sha1(adb: str, cmd: str, timeout: int = 900) -> str:
    """Run a device shell command yielding '<sha1>  ...' and return lowercase hex."""
    out = adb_run(adb, ["shell", cmd], timeout=timeout).strip()
    token = out.split()[0] if out else ""
    if len(token) != 40:
        raise RuntimeError(f"Unexpected sha1sum output for '{cmd}': {out!r}")
    return token.lower()


def exec_out_sha256(adb: str, cmd: str, expected_bytes: int, timeout: int = 180) -> str:
    """Stream binary output from adb exec-out, verify byte count, return SHA-256."""
    proc = subprocess.Popen([adb, "exec-out", cmd], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdout is not None
    h = hashlib.sha256()
    got = 0
    while True:
        buf = proc.stdout.read(1024 * 1024)
        if not buf:
            break
        h.update(buf)
        got += len(buf)
    err = proc.stderr.read().decode("utf-8", "replace").strip() if proc.stderr else ""
    rc = proc.wait(timeout=timeout)
    if rc != 0:
        raise RuntimeError(f"exec-out '{cmd}' failed (rc={rc}): {err}")
    if got != expected_bytes:
        raise RuntimeError(f"exec-out '{cmd}' size {got} != expected {expected_bytes}")
    return h.hexdigest().lower()


def file_hashes(path: Path) -> tuple[str, str]:
    """Return (sha256_hex, sha1_hex) of a local file."""
    h256 = hashlib.sha256()
    h1 = hashlib.sha1()
    with open(path, "rb") as f:
        while True:
            buf = f.read(4 * 1024 * 1024)
            if not buf:
                break
            h256.update(buf)
            h1.update(buf)
    return h256.hexdigest().lower(), h1.hexdigest().lower()


def main() -> int:
    ap = argparse.ArgumentParser(description="Flash sparse rootfs + lk2nd via TWRP root ADB.")
    ap.add_argument("--adb", default="adb", help="Path to adb executable")
    ap.add_argument("--simg", required=True, help="Path to Android sparse rootfs (.simg)")
    ap.add_argument("--raw-sha256", required=True, help="Expected SHA-256 of unsparsed rootfs")
    ap.add_argument("--lk2nd", required=True, help="Path to lk2nd-msm8916-clean512k.img")
    ap.add_argument("--lk2nd-sha256", required=True, help="Expected SHA-256 of lk2nd image")
    ap.add_argument("--recovery-sha256", required=True, help="Expected SHA-256 of recovery.img")
    ap.add_argument("--recovery-bytes", type=int, required=True, help="Exact bytes of recovery.img")
    ap.add_argument("--userdata-dev", default="/dev/block/mmcblk0p28")
    ap.add_argument("--boot-dev", default="/dev/block/mmcblk0p16")
    ap.add_argument("--recovery-dev", default="/dev/block/mmcblk0p17")
    args = ap.parse_args()

    simg_path = Path(args.simg).resolve()
    lk2nd_path = Path(args.lk2nd).resolve()
    expected_raw_sha = args.raw_sha256.lower()
    expected_lk2nd_sha = args.lk2nd_sha256.lower()
    expected_rec_sha = args.recovery_sha256.lower()

    lk2nd_sha256, lk2nd_sha1 = file_hashes(lk2nd_path)
    if lk2nd_sha256 != expected_lk2nd_sha:
        raise RuntimeError(f"Host SHA-256 mismatch on {lk2nd_path}")
    lk2nd_size = lk2nd_path.stat().st_size
    if lk2nd_size % 4096 != 0:
        raise RuntimeError(f"lk2nd size {lk2nd_size} is not 4096-aligned")

    # 1. Verify TWRP root ADB and unmount userdata completely
    uid = adb_run(args.adb, ["shell", "id -u"], timeout=15).strip()
    if uid != "0":
        raise RuntimeError(f"Expected root ADB (uid=0) in TWRP, got uid={uid}")
    adb_run(
        args.adb,
        [
            "shell",
            "twrp unmount data >/dev/null 2>&1 || true; "
            "umount /sdcard >/dev/null 2>&1 || true; "
            "umount /data >/dev/null 2>&1 || true",
        ],
        timeout=30,
    )
    mounts = adb_run(args.adb, ["shell", f"mount | grep {Path(args.userdata_dev).name} || true"])
    if mounts.strip():
        raise RuntimeError(f"{args.userdata_dev} is still mounted: {mounts.strip()}")
    print(f"[OK] TWRP root verified and {args.userdata_dev} is unmounted.", flush=True)

    # 2. TabDomo rehearsal gate: dd lk2nd to /tmp/fake_boot.img and verify sha1 + exec-out sha256
    adb_run(args.adb, ["push", str(lk2nd_path), "/tmp/lk2nd.img"], timeout=60)
    adb_run(
        args.adb,
        ["shell", "toybox dd if=/tmp/lk2nd.img of=/tmp/fake_boot.img bs=4096 conv=fsync"],
        timeout=60,
    )
    rehearsal_sha1 = device_sha1(args.adb, "sha1sum /tmp/fake_boot.img", timeout=60)
    rehearsal_sha256 = exec_out_sha256(args.adb, "cat /tmp/fake_boot.img", lk2nd_size, timeout=60)
    if rehearsal_sha1 != lk2nd_sha1 or rehearsal_sha256 != expected_lk2nd_sha:
        raise RuntimeError(
            f"Rehearsal hash mismatch: sha1={rehearsal_sha1} sha256={rehearsal_sha256}"
        )
    print(
        f"[OK] Rehearsal dd passed ({lk2nd_size} bytes, sha256={rehearsal_sha256}).",
        flush=True,
    )

    # 3. Parse sparse image and stream chunks to userdata_dev
    with tempfile.NamedTemporaryFile(prefix="tabs8_chunk_", suffix=".bin", delete=False) as tf:
        tmp_chunk = Path(tf.name)

    try:
        with open(simg_path, "rb") as sf:
            hdr = sf.read(28)
            magic, maj, min_, hdr_sz, chk_hdr_sz, blk_sz, tot_blks, tot_chks, _ = struct.unpack(
                "<IHHHHIIII", hdr
            )
            if magic != 0xED26FF3A or blk_sz != 4096:
                raise RuntimeError(f"Unsupported sparse header: magic={magic:#x} blk_sz={blk_sz}")
            if hdr_sz > 28:
                sf.read(hdr_sz - 28)

            dev_sz = int(
                adb_run(args.adb, ["shell", f"blockdev --getsize64 {args.userdata_dev}"]).strip()
            )
            raw_bytes = tot_blks * blk_sz
            if raw_bytes > dev_sz:
                raise RuntimeError(f"Image ({raw_bytes} B) exceeds {args.userdata_dev} ({dev_sz} B)")

            print(
                f"[FLASH] Writing {tot_chks} sparse chunks ({raw_bytes} B raw) to {args.userdata_dev} ...",
                flush=True,
            )

            def flush_window(win_start_blk: int, buf: bytearray) -> None:
                if not buf:
                    return
                tmp_chunk.write_bytes(buf)
                adb_run(args.adb, ["push", str(tmp_chunk), "/tmp/chunk.bin"], timeout=180)
                adb_run(
                    args.adb,
                    [
                        "shell",
                        f"toybox dd if=/tmp/chunk.bin of={args.userdata_dev} "
                        f"bs=4096 seek={win_start_blk} conv=notrunc 2>/dev/null && rm -f /tmp/chunk.bin",
                    ],
                    timeout=180,
                )

            cur_blk = 0
            win_start_blk = 0
            win_buf = bytearray()
            raw_h256 = hashlib.sha256()
            raw_h1 = hashlib.sha1()
            zero_blk = b"\x00" * blk_sz
            for idx in range(tot_chks):
                ctype, _, cblks, csz = struct.unpack("<HHII", sf.read(12))
                if chk_hdr_sz > 12:
                    sf.read(chk_hdr_sz - 12)
                payload = csz - chk_hdr_sz

                if ctype == 0xCAC3:  # DONT_CARE -> zeroes
                    if payload > 0:
                        sf.read(payload)
                    for _ in range(cblks):
                        raw_h256.update(zero_blk)
                        raw_h1.update(zero_blk)
                    zbytes = cblks * blk_sz
                    if zbytes <= LARGE_ZERO_THRESHOLD and len(win_buf) + zbytes <= SLICE_BYTES:
                        if not win_buf:
                            win_start_blk = cur_blk
                        win_buf.extend(b"\x00" * zbytes)
                    else:
                        flush_window(win_start_blk, win_buf)
                        win_buf.clear()
                        adb_run(
                            args.adb,
                            [
                                "shell",
                                f"toybox dd if=/dev/zero of={args.userdata_dev} "
                                f"bs=4096 seek={cur_blk} count={cblks} conv=notrunc 2>/dev/null",
                            ],
                            timeout=300,
                        )
                    cur_blk += cblks
                elif ctype == 0xCAC1:  # RAW
                    rem = payload
                    if rem != cblks * blk_sz:
                        raise RuntimeError(f"Chunk {idx} payload {rem} != {cblks * blk_sz}")
                    while rem > 0:
                        if not win_buf:
                            win_start_blk = cur_blk
                        space = SLICE_BYTES - len(win_buf)
                        if space == 0:
                            flush_window(win_start_blk, win_buf)
                            win_buf.clear()
                            win_start_blk = cur_blk
                            space = SLICE_BYTES
                        take = min(rem, space)
                        data = sf.read(take)
                        if len(data) != take:
                            raise RuntimeError(f"Short read from {simg_path}")
                        raw_h256.update(data)
                        raw_h1.update(data)
                        win_buf.extend(data)
                        cur_blk += take // blk_sz
                        rem -= take
                else:
                    raise RuntimeError(f"Unsupported sparse chunk type {ctype:#x} at {idx}")

                if (idx + 1) % 500 == 0 or (idx + 1) == tot_chks:
                    pct = (cur_blk * 100.0) / tot_blks
                    print(f"  progress: chunk {idx + 1}/{tot_chks} ({pct:.1f}%)", flush=True)

            flush_window(win_start_blk, win_buf)
            win_buf.clear()

        if raw_h256.hexdigest().lower() != expected_raw_sha:
            raise RuntimeError(
                f"Source sparse raw SHA-256 mismatch: {raw_h256.hexdigest()} != {expected_raw_sha}"
            )
        expected_raw_sha1 = raw_h1.hexdigest().lower()

        adb_run(args.adb, ["shell", "sync"], timeout=120)
        print("[VERIFY] Computing device-side read-back SHA-1 of userdata image ...", flush=True)
        readback_sha1 = device_sha1(
            args.adb,
            f"toybox dd if={args.userdata_dev} bs=4096 count={tot_blks} 2>/dev/null | sha1sum",
            timeout=900,
        )
        if readback_sha1 != expected_raw_sha1:
            raise RuntimeError(
                f"CRITICAL: {args.userdata_dev} readback SHA-1 mismatch! "
                f"got={readback_sha1} expected={expected_raw_sha1} (boot NOT modified!)"
            )
        print(f"[OK] {args.userdata_dev} readback SHA-1 verified: {readback_sha1}", flush=True)

        # 4. Flash lk2nd-msm8916-clean512k.img to boot_dev and verify readback (SHA-1 + exec-out SHA-256)
        print(f"[FLASH] Writing lk2nd ({lk2nd_size} B) to {args.boot_dev} ...", flush=True)
        adb_run(
            args.adb,
            [
                "shell",
                f"toybox dd if=/tmp/lk2nd.img of={args.boot_dev} bs=4096 conv=notrunc,fsync && sync",
            ],
            timeout=60,
        )
        boot_blks = lk2nd_size // 4096
        boot_sha1 = device_sha1(
            args.adb,
            f"toybox dd if={args.boot_dev} bs=4096 count={boot_blks} 2>/dev/null | sha1sum",
            timeout=60,
        )
        boot_sha256 = exec_out_sha256(
            args.adb,
            f"toybox dd if={args.boot_dev} bs=4096 count={boot_blks} 2>/dev/null",
            lk2nd_size,
            timeout=60,
        )
        if boot_sha1 != lk2nd_sha1 or boot_sha256 != expected_lk2nd_sha:
            raise RuntimeError(
                f"{args.boot_dev} readback mismatch: sha1={boot_sha1} sha256={boot_sha256}"
            )
        print(f"[OK] {args.boot_dev} lk2nd readback SHA-256 verified: {boot_sha256}", flush=True)

        # 5. Verify recovery partition untouched via exec-out SHA-256
        rec_sha256 = exec_out_sha256(
            args.adb,
            f"toybox dd if={args.recovery_dev} bs={args.recovery_bytes} count=1 2>/dev/null",
            args.recovery_bytes,
            timeout=120,
        )
        if rec_sha256 != expected_rec_sha:
            raise RuntimeError(
                f"{args.recovery_dev} SHA-256 changed! got={rec_sha256} expected={expected_rec_sha}"
            )
        print(f"[OK] {args.recovery_dev} (TWRP) untouched and verified: {rec_sha256}", flush=True)
        adb_run(args.adb, ["shell", "rm -f /tmp/lk2nd.img /tmp/fake_boot.img /tmp/chunk.bin"], timeout=30)
        return 0
    finally:
        if tmp_chunk.exists():
            tmp_chunk.unlink()


if __name__ == "__main__":
    sys.exit(main())
