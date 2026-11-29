"""Copy the game's localization strings and CJK font from a local install into source/.

Game text is copyrighted by 2x2 Games; source/ is gitignored and never committed.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "source"

CANDIDATES = [
    Path(r"E:\SteamLibrary\steamapps\common\Unity of Command 2"),
    Path(r"D:\SteamLibrary\steamapps\common\Unity of Command 2"),
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\Unity of Command 2"),
    Path.home() / ".steam/steam/steamapps/common/Unity of Command 2",
]


def find_game(explicit: str | None) -> Path:
    paths = [Path(explicit)] if explicit else []
    if os.environ.get("UOC2_DIR"):
        paths.insert(0, Path(os.environ["UOC2_DIR"]))
    paths += CANDIDATES
    for p in paths:
        if (p / "_packages" / "base" / "localization").is_dir():
            return p
    sys.exit("Game not found. Pass --game-dir or set UOC2_DIR.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game-dir")
    args = ap.parse_args()
    game = find_game(args.game_dir)
    base = game / "_packages" / "base"
    for lang in ("chi", "eng"):
        dst = SOURCE / lang
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(base / "localization" / lang, dst)
    (SOURCE / "fonts").mkdir(parents=True, exist_ok=True)
    # Game's SC font, kept for reference/comparison; the mod ships TC (scripts/fetch_fonts.py).
    shutil.copy2(base / "assets" / "fonts" / "NotoSansCJKsc-Regular.otf", SOURCE / "fonts")
    print(f"Copied strings + font from {game} -> {SOURCE}")


if __name__ == "__main__":
    main()
