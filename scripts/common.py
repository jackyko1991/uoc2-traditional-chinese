"""Shared helpers for build.py and validate.py (importable by tests)."""
from __future__ import annotations

import re
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Iterator

from ruamel.yaml import YAML
from ruamel.yaml.scalarstring import DoubleQuotedScalarString

ROOT = Path(__file__).resolve().parent.parent

# Python format fields ({}, {0}, {:%b %d, %Y}) and printf-style tokens.
PLACEHOLDER_RE = re.compile(r"\{[^{}]*\}|%[sdif]")
SENTINEL_BASE = 0xE000  # Unicode private use area
SENTINEL_RE = re.compile("[-]")

MENU_LABEL_KEY = "id_chi"
MENU_LABEL_TC = "繁體中文"
MENU_LABEL_ENG = "Traditional Chinese"


# --------------------------------------------------------------------- YAML IO
def load_yaml(path: Path) -> Any:
    """Load YAML into plain Python containers (dicts keep file order)."""
    with open(path, encoding="utf-8") as f:
        return YAML(typ="safe", pure=True).load(f)


def load_yaml_or_empty(path: Path) -> Any:
    if not Path(path).is_file():
        return {}
    return load_yaml(path) or {}


def _quoted(value: Any) -> Any:
    if isinstance(value, str):
        return DoubleQuotedScalarString(value)
    if isinstance(value, dict):
        return {k: _quoted(v) for k, v in value.items()}
    return value


def dump_strings(data: dict, path: Path, escape: bool = False) -> None:
    """Write a strings mapping with every string value double-quoted.

    escape=False: readable UTF-8. escape=True: non-ASCII as \\uXXXX (like the
    game's original file).
    """
    y = YAML(typ="rt", pure=True)
    y.allow_unicode = not escape
    y.width = 1_000_000  # never fold lines
    y.indent(mapping=2, sequence=4, offset=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        y.dump(_quoted(data), f)


# ------------------------------------------------------------------- iteration
def iter_strings(data: dict) -> Iterator[tuple[str, str]]:
    """Yield (label, text) for every string, incl. plural forms ("key[form]")."""
    for key, value in data.items():
        if isinstance(value, str):
            yield key, value
        elif isinstance(value, dict):
            for form, text in value.items():
                if isinstance(text, str):
                    yield f"{key}[{form}]", text


def map_value(value: Any, fn: Callable[[str], str]) -> Any:
    if isinstance(value, str):
        return fn(value)
    if isinstance(value, dict):
        return {k: map_value(v, fn) for k, v in value.items()}
    return value


def shape(value: Any) -> Any:
    """Structural shape of a value: 'str', a tuple of plural forms, or a type."""
    if isinstance(value, str):
        return "str"
    if isinstance(value, dict):
        return tuple(str(k) for k in value.keys())
    return type(value).__name__


# ---------------------------------------------------------------- placeholders
def placeholders(text: str) -> Counter:
    return Counter(PLACEHOLDER_RE.findall(text))


def mask(text: str) -> tuple[str, list[str]]:
    """Replace placeholders with private-use sentinels; return (masked, tokens)."""
    if SENTINEL_RE.search(text):
        raise ValueError(f"source text already contains private-use chars: {text!r}")
    tokens: list[str] = []

    def repl(m: re.Match) -> str:
        tokens.append(m.group(0))
        return chr(SENTINEL_BASE + len(tokens) - 1)

    return PLACEHOLDER_RE.sub(repl, text), tokens


def unmask(text: str, tokens: list[str]) -> str:
    found = [ord(c) - SENTINEL_BASE for c in SENTINEL_RE.findall(text)]
    if sorted(found) != list(range(len(tokens))):
        raise ValueError(f"placeholder sentinels damaged: {text!r} tokens={tokens}")
    return SENTINEL_RE.sub(lambda m: tokens[ord(m.group(0)) - SENTINEL_BASE], text)


# --------------------------------------------------------------------- OpenCC
@lru_cache(maxsize=None)
def _opencc(config: str):
    import opencc

    try:
        return opencc.OpenCC(config)
    except Exception:  # some builds want the .json suffix
        return opencc.OpenCC(config + ".json")


def s2t(text: str) -> str:
    return _opencc("s2t").convert(text)


def t2s(text: str) -> str:
    return _opencc("t2s").convert(text)


@lru_cache(maxsize=None)
def is_sc_residue(c: str) -> bool:
    """True if c looks Simplified-only: s2tw changes it and t2s keeps it."""
    return _opencc("s2tw").convert(c) != c and t2s(c) == c


# --------------------------------------------------------------------- phrases
def compile_phrases(phrases: dict[str, str]) -> Callable[[str], str]:
    """Single-pass, longest-match replacement (no chained re-replacement)."""
    table = {str(k): str(v) for k, v in (phrases or {}).items() if str(k)}
    if not table:
        return lambda s: s
    keys = sorted(table, key=len, reverse=True)
    rx = re.compile("|".join(re.escape(k) for k in keys))
    return lambda s: rx.sub(lambda m: table[m.group(0)], s)


def make_converter(phrases: dict[str, str] | None = None,
                   config: str = "s2tw") -> Callable[[str], str]:
    apply_phrases = compile_phrases(phrases or {})
    cc = _opencc(config)

    def convert(text: str) -> str:
        masked, tokens = mask(text)
        out = unmask(apply_phrases(cc.convert(masked)), tokens)
        if placeholders(out) != placeholders(text):
            raise ValueError(f"placeholder mismatch after conversion: {text!r} -> {out!r}")
        return out

    return convert


# -------------------------------------------------------------------- glossary
def load_allowlist(path: Path) -> set[str]:
    chars: set[str] = set()
    p = Path(path)
    if not p.is_file():
        return chars
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0]
        chars.update(c for c in line if not c.isspace())
    return chars


def load_glossary(glossary_dir: Path) -> tuple[dict, dict]:
    g = Path(glossary_dir)
    return load_yaml_or_empty(g / "phrases.yml"), load_yaml_or_empty(g / "overrides.yml")


def stdout_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
