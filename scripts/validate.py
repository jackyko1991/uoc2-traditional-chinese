"""Validate dist/uoc2_tc against source/chi. Exit 1 on any ERROR.

Errors: key set / plural shape, per-key placeholder multiset, YAML reload,
characters missing from the game font. Warnings: possible Simplified-Chinese
residue, eng keys missing from chi, stale override keys.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (  # noqa: E402
    MENU_LABEL_KEY,
    ROOT,
    iter_strings,
    is_sc_residue,
    load_allowlist,
    load_yaml,
    load_yaml_or_empty,
    placeholders,
    shape,
    stdout_utf8,
)

EXTRA_KEYS_ALLOWED = {MENU_LABEL_KEY}
MAX_LISTED = 20


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    residue: dict[str, list[str]] = field(default_factory=dict)  # char -> keys

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def check_structure(source: dict, out: dict, rep: Report) -> None:
    for key in source.keys() - out.keys():
        rep.error(f"missing key: {key}")
    for key in out.keys() - source.keys() - EXTRA_KEYS_ALLOWED:
        rep.error(f"extra key: {key}")
    for key, src in source.items():
        if key not in out:
            continue
        dst = out[key]
        if shape(src) != shape(dst):
            rep.error(f"shape mismatch: {key}: source {shape(src)} vs output {shape(dst)}")
            continue
        if isinstance(src, str):
            pairs = [(key, src, dst)]
        elif isinstance(src, dict):
            pairs = [(f"{key}[{f}]", src[f], dst[f]) for f in src]
        else:
            pairs = []
        for label, s, d in pairs:
            if not isinstance(d, str):
                rep.error(f"non-string value: {label}")
            elif placeholders(s) != placeholders(d):
                rep.error(f"placeholder mismatch: {label}: "
                          f"{dict(placeholders(s))} vs {dict(placeholders(d))}")


def check_font(out: dict, font_path: Path, rep: Report, source: dict | None = None) -> None:
    """Chars missing from the font are errors, unless the source already had
    them (pre-existing upstream issue -> warning)."""
    from fontTools.ttLib import TTFont

    src_chars = {c for _, t in iter_strings(source or {}) for c in t}

    cmap = TTFont(str(font_path), lazy=True).getBestCmap()
    missing: dict[str, list[str]] = defaultdict(list)
    for label, text in iter_strings(out):
        for c in set(text):
            if c.isspace() or ord(c) < 0x20:
                continue
            if ord(c) not in cmap:
                missing[c].append(label)
    for c, keys in sorted(missing.items()):
        if c in src_chars:
            rep.warn(f"char not in font (already in source): {c!r} U+{ord(c):04X} "
                     f"({len(keys)} keys, e.g. {keys[:3]})")
            continue
        rep.error(f"char not in font: {c!r} U+{ord(c):04X} ({len(keys)} keys, e.g. {keys[:3]})")


def check_residue(out: dict, allow: set[str], rep: Report) -> None:
    hits: dict[str, list[str]] = defaultdict(list)
    for label, text in iter_strings(out):
        for c in set(text):
            if ord(c) >= 0x2E80 and c not in allow and is_sc_residue(c):
                hits[c].append(label)
    rep.residue = dict(sorted(hits.items(), key=lambda kv: -len(kv[1])))


def check_eng(source_dir: Path, chi: dict, rep: Report) -> None:
    eng_dir = source_dir / "eng"
    if not eng_dir.is_dir():
        return
    eng_keys: set[str] = set()
    for f in sorted(eng_dir.glob("*.yml")):
        try:
            eng_keys.update((load_yaml(f) or {}).keys())
        except Exception as e:  # noqa: BLE001
            rep.warn(f"could not read {f.name}: {e}")
    for key in sorted(eng_keys - chi.keys()):
        rep.warn(f"eng key missing from chi: {key}")


def validate(source_dir: Path, dist_dir: Path, glossary_dir: Path,
             font_path: Path | None) -> Report:
    rep = Report()
    source = load_yaml(source_dir / "chi" / "strings.yml")
    out_path = dist_dir / "localization" / "chi" / "strings.yml"
    try:
        out = load_yaml(out_path)
        if not isinstance(out, dict):
            raise ValueError("top level is not a mapping")
    except Exception as e:  # noqa: BLE001
        rep.error(f"output YAML does not load: {out_path}: {e}")
        return rep
    patch = dist_dir / "localization" / "eng" / "menus.patch.yml"
    if patch.is_file():
        try:
            load_yaml(patch)
        except Exception as e:  # noqa: BLE001
            rep.error(f"eng patch YAML does not load: {e}")

    check_structure(source, out, rep)
    if font_path is not None:
        if font_path.is_file():
            check_font(out, font_path, rep, source)
        else:
            rep.warn(f"font not found, font check skipped: {font_path}")
    check_residue(out, load_allowlist(glossary_dir / "allowlist.txt"), rep)
    check_eng(source_dir, source, rep)
    overrides = load_yaml_or_empty(glossary_dir / "overrides.yml")
    for key in overrides:
        if key not in source:
            rep.warn(f"stale override key (not in source): {key}")
    return rep


def format_report(rep: Report, full: bool) -> str:
    lines = []
    errs = rep.errors if full else rep.errors[:MAX_LISTED]
    lines += [f"ERROR: {e}" for e in errs]
    if len(errs) < len(rep.errors):
        lines.append(f"... {len(rep.errors) - len(errs)} more errors")
    warns = rep.warnings if full else rep.warnings[:MAX_LISTED]
    lines += [f"WARNING: {w}" for w in warns]
    if len(warns) < len(rep.warnings):
        lines.append(f"... {len(rep.warnings) - len(warns)} more warnings")
    if rep.residue:
        lines.append(f"WARNING: possible SC residue: {len(rep.residue)} chars "
                     f"(add legit ones to glossary/allowlist.txt)")
        items = list(rep.residue.items())
        for c, keys in (items if full else items[:MAX_LISTED]):
            lines.append(f"  {c} U+{ord(c):04X} x{len(keys)}  e.g. {', '.join(keys[:3])}")
        if not full and len(items) > MAX_LISTED:
            lines.append(f"  ... {len(items) - MAX_LISTED} more chars")
    n_warn = len(rep.warnings) + len(rep.residue)
    lines.append(f"{len(rep.errors)} errors, {n_warn} warnings "
                 f"({len(rep.residue)} SC-residue chars)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    stdout_utf8()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=ROOT / "source")
    ap.add_argument("--dist", type=Path, default=ROOT / "dist" / "uoc2_tc")
    ap.add_argument("--glossary", type=Path, default=ROOT / "glossary")
    ap.add_argument("--font", type=Path, default=None,
                    help="font for cmap check (default: <source>/fonts/NotoSansCJKtc-Regular.otf, the font the mod ships)")
    ap.add_argument("--no-font-check", action="store_true")
    ap.add_argument("--report", type=Path, default=None,
                    help="full report path (default: <dist>/../validate_report.txt)")
    args = ap.parse_args(argv)

    font = None if args.no_font_check else (
        args.font or args.source / "fonts" / "NotoSansCJKtc-Regular.otf")
    rep = validate(args.source, args.dist, args.glossary, font)
    print(format_report(rep, full=False))
    report_path = args.report or args.dist.parent / "validate_report.txt"
    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(format_report(rep, full=True) + "\n", encoding="utf-8")
        print(f"full report: {report_path}")
    except OSError as e:
        print(f"could not write report: {e}")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
