#!/usr/bin/env python3
"""Build a read-only projector session manifest from FEL and saved evidence."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess


def describe_file(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        for data in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(data)
            size += len(data)
    return {"file": path.name, "bytes": size, "sha256": digest.hexdigest()}


def describe_value(value, source):
    return {"value": value, "source": source if value is not None else None}


def read_fel(tool):
    usb = subprocess.run(
        ["lsusb", "-d", "1f3a:efe8"], capture_output=True, text=True, timeout=10,
    )
    devices = [line for line in usb.stdout.splitlines() if line.strip()]
    if usb.returncode != 0 or len(devices) != 1:
        raise ValueError(f"Expected one Allwinner FEL device and saw {len(devices)}")
    response = subprocess.run(
        [str(tool.resolve()), "version"], capture_output=True, text=True,
        timeout=10, check=True,
    )
    return response.stdout


def describe_fel(tool, log):
    if tool is None and log is None:
        return None
    text = read_fel(tool) if tool else log.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"\bsoc=([0-9a-f]{8})(?:\(([A-Za-z0-9_-]+)\))?", text, re.I)
    if not match:
        raise ValueError("No SoC identification found in sunxi-fel version output")
    return {
        "soc_id": match[1].lower(),
        "soc_name": match[2],
        "source": describe_file(log) if log else "live sunxi-fel version",
    }


def build_report(args):
    boot_log = describe_file(args.boot_log) if args.boot_log else None
    emmc_log = describe_file(args.emmc_log) if args.emmc_log else None
    return {
        "schema_version": 1,
        "session": args.session,
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "hardware": {
            "pcb": describe_value(args.pcb, args.pcb_source),
            "panel": describe_value(args.panel, args.panel_source),
        },
        "fel": describe_fel(args.fel_tool, args.fel_log),
        "boot": {
            "observed_mode": args.boot_mode,
            "source": boot_log,
            "image_revision": describe_value(args.image_revision, "operator supplied"),
            "images": [describe_file(path) for path in args.image],
        },
        "emmc": {
            "observed_result": args.emmc_status,
            "controller": args.emmc_controller,
            "source": emmc_log or boot_log,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True, help="Short test label")
    parser.add_argument("--pcb", required=True, help="Physical PCB marking")
    parser.add_argument("--pcb-source", default="PCB silkscreen")
    parser.add_argument("--panel", help="Panel or flex marking")
    parser.add_argument("--panel-source", default="LCD flex marking")
    fel = parser.add_mutually_exclusive_group()
    fel.add_argument("--fel-tool", type=Path, help="Path to sunxi-fel on Linux")
    fel.add_argument("--fel-log", type=Path, help="Saved sunxi-fel version output")
    parser.add_argument("--boot-mode", choices=["unknown", "fel-only", "ram", "storage"],
                        default="unknown")
    parser.add_argument("--boot-log", type=Path)
    parser.add_argument("--image-revision", help="Tag, commit or local build name")
    parser.add_argument("--image", type=Path, action="append", default=[])
    parser.add_argument("--emmc-status", choices=["unknown", "ready", "busy-timeout",
                                                   "failed", "not-tested"],
                        default="unknown")
    parser.add_argument("--emmc-controller", help="Controller address or path")
    parser.add_argument("--emmc-log", type=Path)
    parser.add_argument("--output", type=Path, help="New JSON file. Default is stdout.")
    args = parser.parse_args()
    if args.boot_mode in ("ram", "storage") and not args.boot_log:
        parser.error("RAM or storage boot requires --boot-log")
    if args.emmc_status in ("ready", "busy-timeout", "failed") and not (
        args.emmc_log or args.boot_log
    ):
        parser.error("An eMMC result requires --emmc-log or --boot-log")
    try:
        result = json.dumps(build_report(args), indent=2, ensure_ascii=False) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as output:
                output.write(result)
        else:
            print(result, end="")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Could not build report: {error}\n")


if __name__ == "__main__":
    main()
