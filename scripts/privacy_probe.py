#!/usr/bin/env python3
"""Privacy probe: while you run the system, check that (1) no image/video/audio files are written
and (2) no process makes outbound (non-local) network connections.

Usage (start the pipeline and API in other terminals first, then run this):
    python scripts/privacy_probe.py --seconds 600 --process-filter python
Exit code 0 = PASS, 1 = FAIL. Keep the console output as evidence.

Limits (state them honestly): this polls once per second, so a file created and deleted within a second
could be missed, and it can only see connections of processes your user may inspect. It is a smoke test,
not a forensic proof.
"""
import argparse
import ipaddress
import os
import sys
import tempfile
import time
from pathlib import Path

MEDIA_EXT = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".jpg", ".jpeg", ".png", ".bmp", ".wav", ".mp3", ".flac", ".ogg"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", "site-packages"}


def snapshot(dirs, ignore):
    files = {}
    for d in dirs:
        for root, subdirs, names in os.walk(d, onerror=lambda e: None):
            subdirs[:] = [s for s in subdirs if s not in SKIP_DIRS]
            if any(str(Path(root)).startswith(i) for i in ignore):
                continue
            for n in names:
                if Path(n).suffix.lower() in MEDIA_EXT:
                    p = os.path.join(root, n)
                    try:
                        st = os.stat(p)
                        files[p] = (st.st_mtime, st.st_size)
                    except OSError:
                        pass
    return files


def is_local(ip):
    try:
        a = ipaddress.ip_address(ip)
        return a.is_loopback or a.is_private or a.is_link_local
    except ValueError:
        return True


def outbound(psutil, name_filter):
    found = set()
    try:
        conns = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError, RuntimeError, OSError):
        return None
    for c in conns:
        if c.status != psutil.CONN_ESTABLISHED or not c.raddr:
            continue
        if is_local(c.raddr.ip):
            continue
        pname = ""
        try:
            if c.pid:
                pname = psutil.Process(c.pid).name().lower()
        except Exception:
            pass
        if name_filter and name_filter.lower() not in pname:
            continue
        found.add((pname or "unknown", c.raddr.ip, c.raddr.port))
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=int, default=600)
    ap.add_argument("--watch", nargs="*", default=[".", tempfile.gettempdir()], help="directories to watch for new media files")
    ap.add_argument("--ignore", nargs="*", default=["data/clips", "docs/images"], help="path prefixes to ignore (existing assets)")
    ap.add_argument("--process-filter", default="python", help="only report connections from processes whose name contains this ('' for all)")
    args = ap.parse_args()

    try:
        import psutil
    except ImportError:
        sys.exit("Install psutil first: pip install psutil")

    ignore = [str(Path(i)) for i in args.ignore]
    base = snapshot(args.watch, ignore)
    print(f"Watching {len(base)} existing media files in {args.watch} for {args.seconds} s ...")
    new_files, bad_conns = {}, set()
    perm_warned = False
    end = time.time() + args.seconds
    while time.time() < end:
        time.sleep(1.0)
        now = snapshot(args.watch, ignore)
        for p, meta in now.items():
            if p not in base or base[p] != meta:
                new_files[p] = meta
        conns = outbound(psutil, args.process_filter)
        if conns is None:
            if not perm_warned:
                print("Warning: no permission to read connections. Run the terminal as administrator for a valid PT-02.")
                perm_warned = True
        else:
            bad_conns |= conns

    print("\n=== RESULT ===")
    print(f"New or changed media files: {len(new_files)}")
    for p, (m, s) in sorted(new_files.items()):
        print(f"  FILE  {p}  ({s} bytes)")
    print(f"Outbound non-local connections: {len(bad_conns)}")
    for n, ip, port in sorted(bad_conns):
        print(f"  CONN  {n} -> {ip}:{port}")
    ok = not new_files and not bad_conns and not perm_warned
    print("PT-01 (no media files):   ", "PASS" if not new_files else "FAIL")
    print("PT-02 (no outbound conns):", "PASS" if not bad_conns and not perm_warned else ("INCONCLUSIVE (permissions)" if perm_warned and not bad_conns else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
