"""Overlay the four verified international notices on an immediately exported FC code package."""

import argparse
from copy import copy
from pathlib import Path
from zipfile import ZipFile

PAGES = {f"site/{edition}/{page}/index.html" for edition in ("global", "global/zh") for page in ("privacy", "analytics")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("live_export", type=Path)
    parser.add_argument("off_baseline", type=Path)
    parser.add_argument("enabled_pages", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Output already exists.")
    with ZipFile(args.live_export) as live, ZipFile(args.off_baseline) as baseline:
        expected = {name: (args.enabled_pages / name.removeprefix("site/")).read_bytes() for name in PAGES}
        if any(b"Neon" not in page for page in expected.values()):
            raise SystemExit("A Frankfurt disclosure is missing.")
        if len(live.namelist()) != len(set(live.namelist())):
            raise SystemExit("The export contains duplicate paths; inspect it before packaging.")
        for name in PAGES:
            if live.read(name) not in (baseline.read(name), expected[name]):
                raise SystemExit("This page changed on the live website; merge its changes first: " + name)
        with ZipFile(args.output, "x") as out:
            for info in live.infolist():
                data = expected[info.filename] if info.filename in PAGES else live.read(info)
                out.writestr(copy(info), data)
        with ZipFile(args.output) as out:
            assert out.testzip() is None and out.namelist() == live.namelist()
            for name in out.namelist():
                assert out.read(name) == (expected[name] if name in PAGES else live.read(name))


if __name__ == "__main__":
    main()
