"""Download Noto Sans CJK TC (Traditional Chinese glyph shapes) into source/fonts/.

The game only ships Noto CJK *SC* (Simplified Chinese glyph shapes). The mod replaces
those files with the TC version. Downloads are pinned to a release tag and verified by
sha256; already-downloaded files with the right hash are skipped.
Noto CJK is licensed under the SIL Open Font License 1.1 (redistribution allowed).
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "source" / "fonts"
TAG = "Sans2.004"
BASE = f"https://github.com/notofonts/noto-cjk/raw/{TAG}"
FILES = {
    "NotoSansCJKtc-Regular.otf": (
        f"{BASE}/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf",
        "dce08bd4fd91aa8aa76ed8fea4b694c2dfb8550f67871e326843212ddbeb88b4"),
    "NotoSansCJKtc-Bold.otf": (
        f"{BASE}/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Bold.otf",
        "3ee160e5015106e3ec1a394301df54fa9bbbf8a251519984aec5c0abc50840c0"),
    "OFL-LICENSE.txt": (f"{BASE}/LICENSE", None),
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    FONTS.mkdir(parents=True, exist_ok=True)
    for name, (url, digest) in FILES.items():
        dst = FONTS / name
        if dst.is_file() and (digest is None or sha256(dst) == digest):
            print(f"ok (cached): {name}")
            continue
        print(f"downloading {name} ...")
        tmp = dst.with_suffix(dst.suffix + ".part")
        urllib.request.urlretrieve(url, tmp)
        if digest is not None and sha256(tmp) != digest:
            tmp.unlink()
            print(f"ERROR: sha256 mismatch for {name}", file=sys.stderr)
            return 1
        tmp.replace(dst)
    print(f"fonts ready in {FONTS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
