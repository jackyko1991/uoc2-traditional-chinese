"""Build the Traditional Chinese package: source/chi -> dist/uoc2_tc/.

Pipeline per string: mask placeholders -> OpenCC s2tw -> glossary/phrases.yml
(single pass, longest match) -> unmask; then glossary/overrides.yml by key.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    MENU_LABEL_ENG,
    MENU_LABEL_KEY,
    MENU_LABEL_TC,
    ROOT,
    dump_strings,
    load_glossary,
    load_yaml,
    make_converter,
    map_value,
    stdout_utf8,
)


@dataclass
class BuildResult:
    data: dict
    changed: int = 0
    overrides_applied: int = 0
    stale_overrides: list[str] = field(default_factory=list)


def convert_strings(source: dict, phrases: dict | None = None,
                    overrides: dict | None = None, config: str = "s2tw") -> BuildResult:
    convert = make_converter(phrases, config)
    out: dict = {}
    changed = 0
    for key, value in source.items():
        try:
            new = map_value(value, convert)
        except ValueError as e:
            raise ValueError(f"{key}: {e}") from None
        changed += new != value
        out[key] = new

    applied, stale = 0, []
    for key, value in (overrides or {}).items():
        if key in out:
            out[key] = value
            applied += 1
        else:
            stale.append(key)

    out[MENU_LABEL_KEY] = MENU_LABEL_TC
    return BuildResult(out, changed, applied, stale)


# For CJK languages the game substitutes LiberationSerif -> NotoSerifCJKsc and
# LiberationSans -> NotoSansCJKsc; most UI text is styled serif. The game only ships the
# SC (Simplified glyph shapes) fonts, so we ship Noto Sans CJK TC (Traditional glyph
# shapes, downloaded by scripts/fetch_fonts.py) under both file names: Chinese text then
# renders sans-serif with Traditional glyphs. Only CJK languages load these files, so
# other languages are unaffected. Noto CJK is licensed under the SIL OFL 1.1.
FONT_OVERRIDES = {
    "NotoSerifCJKsc-Regular.otf": "NotoSansCJKtc-Regular.otf",
    "NotoSerifCJKsc-Bold.otf": "NotoSansCJKtc-Bold.otf",
    "NotoSansCJKsc-Regular.otf": "NotoSansCJKtc-Regular.otf",
    "NotoSansCJKsc-Bold.otf": "NotoSansCJKtc-Bold.otf",
}
FONT_LICENSE = "OFL-LICENSE.txt"
FONT_NOTICE = """The .otf files in this folder are Noto Sans CJK TC (https://github.com/notofonts/noto-cjk,
tag Sans2.004), renamed so that the game uses them in place of its Noto Serif/Sans CJK SC fonts.
The font data is unmodified. Licensed under the SIL Open Font License 1.1 (see OFL-LICENSE.txt).
"""


def copy_tc_fonts(source_dir: Path, out_dir: Path) -> bool:
    fonts = source_dir / "fonts"
    needed = set(FONT_OVERRIDES.values()) | {FONT_LICENSE}
    if not all((fonts / n).is_file() for n in needed):
        print("WARNING: Noto Sans CJK TC fonts missing in source/fonts; "
              "run `pixi run fetch` (skipping font override)")
        return False
    dst = out_dir / "assets" / "fonts"
    dst.mkdir(parents=True, exist_ok=True)
    for name, src in FONT_OVERRIDES.items():
        shutil.copyfile(fonts / src, dst / name)
    shutil.copyfile(fonts / FONT_LICENSE, dst / FONT_LICENSE)
    (dst / "FONTS_README.txt").write_text(FONT_NOTICE, encoding="utf-8")
    return True


def build(source_dir: Path, glossary_dir: Path, out_dir: Path, escape: bool = False,
          eng_label: bool = True, thumb: Path | None = None,
          config: str = "s2tw", fonts: bool = True) -> BuildResult:
    source = load_yaml(source_dir / "chi" / "strings.yml")
    phrases, overrides = load_glossary(glossary_dir)
    result = convert_strings(source, phrases, overrides, config)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    dump_strings(result.data, out_dir / "localization" / "chi" / "strings.yml", escape=escape)
    if eng_label:
        dump_strings({MENU_LABEL_KEY: MENU_LABEL_ENG},
                     out_dir / "localization" / "eng" / "menus.patch.yml", escape=escape)
    if thumb and thumb.is_file():
        shutil.copyfile(thumb, out_dir / "thumb.jpg")
    if fonts:
        copy_tc_fonts(source_dir, out_dir)
    return result


def main(argv: list[str] | None = None) -> int:
    stdout_utf8()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=ROOT / "source")
    ap.add_argument("--glossary", type=Path, default=ROOT / "glossary")
    ap.add_argument("--out", type=Path, default=ROOT / "dist" / "uoc2_tc")
    ap.add_argument("--escape", action="store_true",
                    help="write non-ASCII as \\uXXXX escapes (like the original file)")
    ap.add_argument("--no-eng-label", dest="eng_label", action="store_false",
                    help="do not write localization/eng/menus.patch.yml")
    ap.add_argument("--thumb", type=Path, default=ROOT / "workshop" / "thumb.jpg")
    ap.add_argument("--opencc", default="s2tw",
                    help="OpenCC config: s2tw (common character variants, no vocabulary change; "
                         "default) or s2t (OpenCC standard forms)")
    ap.add_argument("--no-fonts", dest="fonts", action="store_false",
                    help="do not ship the Noto Sans CJK TC font override (game's SC serif font is used)")
    args = ap.parse_args(argv)

    r = build(args.source, args.glossary, args.out, args.escape, args.eng_label, args.thumb,
              args.opencc, args.fonts)
    for key in r.stale_overrides:
        print(f"WARNING: stale override key (not in source): {key}")
    print(f"keys: {len(r.data)}")
    print(f"changed values: {r.changed}")
    print(f"overrides applied: {r.overrides_applied}")
    print(f"output: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
