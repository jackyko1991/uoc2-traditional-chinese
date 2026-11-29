"""Build, validate, install locally and (optionally) publish uoc2_tc to the Steam Workshop.

Steps:
  1. python scripts/build.py      (-> dist/uoc2_tc)
  2. python scripts/validate.py
  3. copy dist/uoc2_tc -> %LOCALAPPDATA%\\.uoc2\\_packages\\uoc2_tc
     (plus workshop/published_file_id.txt, so prep.exe updates the existing item)
  4. unless --local-only: confirm, then run the game's own uploader:
       prep.exe steam_ws_upload uoc2_tc [--title ... --description ... --visibility N]
     (cwd = game dir, Steam must be running)

prep.exe facts (from the game's prep.exe/library.zip, tools/steam_ws_upload.pyc):
  * the package is looked up by name among installed packages (user packages live in
    %USERPROFILE%\\AppData\\Local\\.uoc2\\_packages); "Non existing package" otherwise.
  * if <package>/published_file_id.txt exists, its first line is the item id and the
    item is UPDATED; title/description/visibility are optional then.
  * otherwise a NEW item is created: title (<=128 chars), description (<=8000 chars) and
    --visibility 0|1|2 (public/friends/private) are required. On success the new id is
    written to <package>/published_file_id.txt.
  * tags are always set to "mod", preview = <package>/thumb.jpg, content = whole folder.
  * there is no change-note argument; add one on the item page if wanted.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
PACKAGE = "uoc2_tc"
DIST = ROOT / "dist" / PACKAGE
WORKSHOP = ROOT / "workshop"
REPO_ID_FILE = WORKSHOP / "published_file_id.txt"
ID_NAME = "published_file_id.txt"

TITLE_MAX = 128          # enforced by prep.exe (characters)
DESCRIPTION_MAX = 8000   # enforced by prep.exe (characters); Steam's limit is in bytes

sys.path.insert(0, str(SCRIPTS))


def user_packages_dir() -> Path:
    """Same location the game uses: %USERPROFILE%\\AppData\\Local\\.uoc2\\_packages."""
    # uoc2/paths.py builds this from USERPROFILE (== %LOCALAPPDATA% on normal setups).
    if os.environ.get("USERPROFILE"):
        base = Path(os.environ["USERPROFILE"]) / "AppData" / "Local"
    elif os.environ.get("LOCALAPPDATA"):
        base = Path(os.environ["LOCALAPPDATA"])
    else:
        base = Path.home() / "AppData" / "Local"
    return base / ".uoc2" / "_packages"


def info(msg: str) -> None:
    print(f"[release] {msg}", flush=True)


def warn(msg: str) -> None:
    print(f"[release] WARNING: {msg}", flush=True)


def die(msg: str) -> None:
    sys.exit(f"[release] ERROR: {msg}")


def read_id(path: Path) -> str | None:
    if not path.is_file():
        return None
    first = path.read_text(encoding="utf-8").strip().splitlines()
    return first[0].strip() if first else None


# ------------------------------------------------------------------ build / install
def run_step(script: str) -> None:
    path = SCRIPTS / script
    if not path.is_file():
        die(f"{path} not found")
    info(f"running {script} ...")
    r = subprocess.run([sys.executable, str(path)], cwd=ROOT)
    if r.returncode != 0:
        die(f"{script} failed (exit code {r.returncode}); aborting")


def install_local(dest_root: Path) -> Path:
    if not DIST.is_dir():
        die(f"{DIST} does not exist; run scripts/build.py first")
    dest = dest_root / PACKAGE
    kept_id: str | None = None
    if dest.exists():
        kept_id = read_id(dest / ID_NAME)
        shutil.rmtree(dest)
    dest_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(DIST, dest)

    repo_id = read_id(REPO_ID_FILE)
    if repo_id:
        if kept_id and kept_id != repo_id:
            warn(f"installed package had item id {kept_id}, repo has {repo_id}; using the repo id")
        shutil.copyfile(REPO_ID_FILE, dest / ID_NAME)
    elif kept_id:
        (dest / ID_NAME).write_text(kept_id + "\n", encoding="utf-8")
        warn(f"repo has no {REPO_ID_FILE.relative_to(ROOT)}, but the installed package "
             f"had item id {kept_id}; kept it. Consider committing it to the repo.")
    info(f"installed {DIST} -> {dest}")
    return dest


# ------------------------------------------------------------------ upload
def steam_running() -> bool | None:
    if os.name != "nt":
        return None
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq steam.exe", "/NH"],
                             capture_output=True, text=True, errors="replace").stdout
    except OSError:
        return None
    return "steam.exe" in out.lower()


def read_text(path: Path) -> str:
    if not path.is_file():
        die(f"{path} not found")
    return path.read_text(encoding="utf-8-sig").strip()


def check_text(name: str, text: str, limit: int) -> None:
    if not text:
        die(f"{name} is empty")
    if text.startswith("-"):
        die(f"{name} must not start with '-' (prep.exe's argparse would treat it as an option)")
    if len(text) > limit:
        die(f"{name} is {len(text)} characters; prep.exe allows at most {limit}")
    nbytes = len(text.encode("utf-8"))
    if nbytes > limit:
        warn(f"{name} is {len(text)} characters but {nbytes} UTF-8 bytes; Steam's limit "
             f"({limit}) is in bytes, so it may be truncated or rejected")


def build_command(prep: Path, item_id: str | None, title: str, description: str,
                  update_text: bool, visibility: int) -> list[str]:
    cmd = [str(prep), "steam_ws_upload", PACKAGE]
    if item_id is None or update_text:
        cmd += ["--title", title, "--description", description]
    if item_id is None:
        cmd += ["--visibility", str(visibility)]
    return cmd


def show_command(cmd: list[str]) -> str:
    shown = []
    for i, a in enumerate(cmd):
        if i > 0 and cmd[i - 1] == "--description":
            a = f"<{len(a)} chars from workshop/description.txt>"
        shown.append(subprocess.list2cmdline([a]) if a else '""')
    return " ".join(shown)


def sync_id_back(pkg: Path) -> None:
    pkg_id = read_id(pkg / ID_NAME)
    if not pkg_id:
        warn(f"no {ID_NAME} in {pkg}; the upload probably failed (see the prep.exe output above "
             f"and {user_packages_dir().parent / 'prep_log.txt'})")
        return
    if read_id(REPO_ID_FILE) == pkg_id:
        info(f"workshop item id {pkg_id} already recorded in the repo")
        return
    WORKSHOP.mkdir(parents=True, exist_ok=True)
    REPO_ID_FILE.write_text(pkg_id + "\n", encoding="utf-8")
    info(f"saved workshop item id {pkg_id} -> {REPO_ID_FILE}")
    print("\n  >>> Remember to commit workshop/published_file_id.txt <<<\n")


def upload(args: argparse.Namespace, pkg: Path | None) -> None:
    from fetch_local import find_game  # exits with a message if the game is not found

    game = find_game(args.game_dir)
    prep = game / "prep.exe"
    if not prep.is_file():
        die(f"{prep} not found")

    src = pkg if pkg is not None else DIST
    item_id = read_id(src / ID_NAME) if (src / ID_NAME).is_file() else read_id(REPO_ID_FILE)
    title = read_text(WORKSHOP / "title.txt")
    description = read_text(WORKSHOP / "description.txt")
    sends_text = item_id is None or args.update_text
    if sends_text:
        check_text("title", title, TITLE_MAX)
        check_text("description", description, DESCRIPTION_MAX)
    n_files = sum(1 for p in src.rglob("*") if p.is_file())
    thumb = src / "thumb.jpg"

    vis_name = {0: "public", 1: "friends only", 2: "private"}[args.visibility]
    print()
    print("=== Steam Workshop upload ===")
    print(f"  game dir     : {game}")
    print(f"  package      : {src}")
    print(f"  files        : {n_files}")
    print(f"  workshop item: {item_id or 'NEW ITEM (will be created)'}")
    print(f"  title        : {title}" + ("" if sends_text else "  (not sent; use --update-text)"))
    print(f"  description  : {len(description)} chars, {len(description.encode('utf-8'))} bytes"
          + ("" if sends_text else "  (not sent; use --update-text)"))
    if item_id is None:
        print(f"  visibility   : {args.visibility} ({vis_name})")
    print(f"  thumbnail    : {'thumb.jpg' if thumb.is_file() else 'MISSING (no preview image)'}")
    if not thumb.is_file():
        warn("thumb.jpg is missing from the package")

    cmd = build_command(prep, item_id, title, description, args.update_text, args.visibility)
    print(f"  command      : {show_command(cmd)}")
    print(f"  (run in {game})")
    print()

    running = steam_running()
    if running is False:
        warn("Steam does not appear to be running. Start Steam (logged in to the account that "
             "should own the item) before uploading.")
    elif running is None:
        warn("could not check whether Steam is running; make sure it is.")
    else:
        info("Steam is running. Make sure it is logged in to the account that should own the item.")
    if item_id is None:
        info("A NEW workshop item will be created. Afterwards accept the Steam Workshop Legal "
             "Agreement if prompted, or the item stays hidden.")

    if args.dry_run:
        info("dry run: not uploading")
        return
    if not args.yes:
        try:
            answer = input("Type 'yes' to upload to the Steam Workshop: ").strip()
        except EOFError:
            answer = ""
        if answer != "yes":
            die("upload cancelled")

    info("running prep.exe steam_ws_upload ...")
    rc = run_prep(cmd, game)
    if rc != 0:
        warn(f"prep.exe exited with code {rc}")
    sync_id_back(src)


# ------------------------------------------------------------------ prep.exe output
# prep.exe logs lines like "INF Update status: 93.20%" many times per second (and the
# percentage stalls while Steam commits the item). Show them as one tqdm bar instead.
STATUS_RE = re.compile(r"Update status:\s*([0-9.]+)\s*%")
LEVEL_RE = re.compile(r"^(INF|WAR|ERR|DBG|CRI)\s+")


def run_prep(cmd: list[str], cwd: Path) -> int:
    """Run prep.exe, turning its status spam into a progress bar. Returns the exit code."""
    from tqdm import tqdm

    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace", bufsize=1)
    bar = None
    last_pct = None
    last_change = time.monotonic()
    try:
        assert proc.stdout is not None
        for raw in proc.stdout:
            line = raw.rstrip()
            if not line:
                continue
            m = STATUS_RE.search(line)
            if m:
                pct = float(m.group(1))
                if bar is None:
                    bar = tqdm(total=100.0, unit="%", desc="Uploading", dynamic_ncols=True,
                               bar_format="{desc}: {percentage:5.1f}%|{bar}| "
                                          "[{elapsed}]{postfix}")
                now = time.monotonic()
                if pct != last_pct:
                    bar.update(max(0.0, pct - bar.n))
                    last_pct, last_change = pct, now
                    bar.set_postfix_str("")
                elif now - last_change > 5:
                    bar.set_postfix_str(f"waiting for Steam ({now - last_change:.0f}s)")
                continue
            level = LEVEL_RE.match(line)
            text = LEVEL_RE.sub("", line)
            if level and level.group(1) in ("WAR", "ERR", "CRI"):
                text = f"{level.group(1)}: {text}"
            (bar.write if bar else print)(f"  prep: {text}")
    except KeyboardInterrupt:
        proc.terminate()
        raise
    finally:
        rc = proc.wait()
        if bar is not None:
            if rc == 0 and last_pct is not None:
                bar.update(100.0 - bar.n)
            bar.close()
    return rc


# ------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser(
        description="Build, validate, install locally and publish uoc2_tc to the Steam Workshop.")
    ap.add_argument("--local-only", action="store_true",
                    help="build, validate and install to the user packages dir; no upload")
    ap.add_argument("--dry-run", action="store_true",
                    help="build and validate, then show what would be uploaded and the prep.exe "
                         "command; installs nothing and uploads nothing")
    ap.add_argument("--yes", action="store_true", help="skip the interactive confirmation")
    ap.add_argument("--update-text", action="store_true",
                    help="also send title/description when updating an existing item")
    ap.add_argument("--visibility", type=int, choices=(0, 1, 2), default=0,
                    help="visibility of a NEW item: 0 public (default), 1 friends, 2 private")
    ap.add_argument("--game-dir", help="game install dir (default: UOC2_DIR or auto-detect)")
    ap.add_argument("--skip-build", action="store_true",
                    help="debug: skip build.py/validate.py and use the existing dist/")
    args = ap.parse_args()
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    if not args.skip_build:
        run_step("build.py")
        run_step("validate.py")
    else:
        info("skipping build/validate (--skip-build)")

    if args.dry_run and not args.local_only:
        info(f"dry run: not installing to {user_packages_dir() / PACKAGE}")
        pkg = None
    else:
        pkg = install_local(user_packages_dir())

    if args.local_only:
        info("done (local only). In game: Options -> Language -> Traditional Chinese, restart.")
        return
    upload(args, pkg)


if __name__ == "__main__":
    main()
