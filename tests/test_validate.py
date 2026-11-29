from pathlib import Path

import pytest

from build import build
from common import dump_strings, load_yaml
from validate import main, validate

MINI = Path(__file__).resolve().parent / "fixtures" / "mini"


@pytest.fixture
def dist(tmp_path):
    out = tmp_path / "uoc2_tc"
    build(MINI / "source", MINI / "glossary", out)
    return out


def _strings(dist):
    return dist / "localization" / "chi" / "strings.yml"


def _edit(dist, fn):
    p = _strings(dist)
    data = load_yaml(p)
    fn(data)
    dump_strings(data, p)


def test_clean_build_passes(dist):
    rep = validate(MINI / "source", dist, MINI / "glossary", font_path=None)
    assert rep.errors == []
    assert any("id_only_in_eng" in w for w in rep.warnings)
    assert any("id_no_such_key" in w for w in rep.warnings)


def test_placeholder_mismatch(dist):
    _edit(dist, lambda d: d.update(id_count="剩餘個單位"))
    rep = validate(MINI / "source", dist, MINI / "glossary", None)
    assert any("placeholder mismatch: id_count" in e for e in rep.errors)


def test_plural_placeholder_mismatch(dist):
    _edit(dist, lambda d: d["idp_turns"].update(default="回合"))
    rep = validate(MINI / "source", dist, MINI / "glossary", None)
    assert any("idp_turns[default]" in e for e in rep.errors)


def test_missing_and_extra_key(dist):
    def f(d):
        del d["id_hello"]
        d["id_bogus"] = "x"
    _edit(dist, f)
    rep = validate(MINI / "source", dist, MINI / "glossary", None)
    assert any("missing key: id_hello" in e for e in rep.errors)
    assert any("extra key: id_bogus" in e for e in rep.errors)


def test_plural_shape_mismatch(dist):
    _edit(dist, lambda d: d.update(idp_turns="{}個回合"))
    rep = validate(MINI / "source", dist, MINI / "glossary", None)
    assert any("shape mismatch: idp_turns" in e for e in rep.errors)


def test_broken_yaml(dist):
    _strings(dist).write_text('id_x: "unterminated\n', encoding="utf-8")
    rep = validate(MINI / "source", dist, MINI / "glossary", None)
    assert any("does not load" in e for e in rep.errors)


def test_sc_residue_and_allowlist(dist):
    _edit(dist, lambda d: d.update(id_hello="这里后面"))
    rep = validate(MINI / "source", dist, MINI / "glossary", None)
    assert rep.errors == []
    assert "这" in rep.residue and "后" in rep.residue
    assert "里" not in rep.residue  # allowlisted
    assert rep.residue["这"] == ["id_hello"]


def test_missing_font_is_skipped(dist, tmp_path):
    rep = validate(MINI / "source", dist, MINI / "glossary", tmp_path / "none.otf")
    assert rep.errors == []
    assert any("font check skipped" in w for w in rep.warnings)


def test_cli_exit_codes(dist, tmp_path):
    args = ["--source", str(MINI / "source"), "--dist", str(dist),
            "--glossary", str(MINI / "glossary"), "--no-font-check",
            "--report", str(tmp_path / "r.txt")]
    assert main(args) == 0
    assert (tmp_path / "r.txt").is_file()
    _edit(dist, lambda d: d.update(id_count="無"))
    assert main(args) == 1
