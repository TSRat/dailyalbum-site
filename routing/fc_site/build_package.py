"""Package the checked website and FC handler without publishing it."""

from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAGE_ROOTS = ("cn", "en", "global", "privacy", "sources", "support")
ROOT_FILES = ("index.html", "styles.css", "app-icon.png", "favicon.svg", "favicon-16.png", "favicon-32.png")
ASSET_ROOT = ROOT / "assets"


def main() -> Path:
    if not (HERE / "cn_ranges.json").is_file():
        raise SystemExit("Build cn_ranges.json first")
    files = [HERE / "index.py", HERE / "cn_ranges.json", HERE / "LICENSE.ip2region"]
    files.extend(ROOT / name for name in ROOT_FILES)
    for name in PAGE_ROOTS:
        files.extend(path for path in (ROOT / name).rglob("*") if path.is_file())
    files.extend(path for path in ASSET_ROOT.rglob("*") if path.is_file())
    for path in files:
        if not path.is_file():
            raise SystemExit(f"Missing package file: {path}")
    with NamedTemporaryFile(prefix="dailyalbum-site-fc-", suffix=".zip", delete=False) as temporary:
        output = Path(temporary.name)

    try:
        with ZipFile(output, "w", ZIP_DEFLATED) as archive:
            for path in files:
                if path.parent == HERE:
                    name = path.name if path.name != "LICENSE.ip2region" else "third_party_licenses/ip2region.LICENSE"
                else:
                    name = "site/" + str(path.relative_to(ROOT))
                archive.write(path, name)
    except BaseException:
        output.unlink(missing_ok=True)
        raise

    print(f"Wrote {output} ({output.stat().st_size} bytes, {len(files)} files)")
    return output


if __name__ == "__main__":
    main()
