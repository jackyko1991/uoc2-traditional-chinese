from pathlib import Path

import pytest

from build import build, convert_strings
from common import (
    compile_phrases,
    load_yaml,
    make_converter,
    mask,
    placeholders,
    unmask,
)

MINI = Path(__file__).resolve().parent / "fixtures" / "mini"


@pytest.mark.parametrize("text", [
    "剩余{}个单位", "日期：{:%b %d, %Y}", "[{}，{}]", "完成%d项", "无占位符", "{}{}{}",
])
def test_mask_unmask_roundtrip(text):
    masked, tokens = mask(text)
    assert "{" not in masked and "%d" not in masked
    assert unmask(masked, tokens) == text


def test_unmask_detects_damage():
    masked, tokens = mask("a{}b{}")
    with pytest.raises(ValueError):
        unmask(masked.replace(masked[1], ""), tokens)


def test_mask_rejects_private_use_input():
    with pytest.raises(ValueError):
        mask("x")


def test_phrases_single_pass_no_chaining():
    f = compile_phrases({"A": "B", "B": "C"})
    assert f("A") == "B"
    assert f("AB") == "BC"


def test_phrases_longest_match():
    f = compile_phrases({"資訊": "X", "資訊科技": "Y"})
    assert f("資訊科技與資訊") == "Y與X"


def test_phrases_empty():
    assert compile_phrases({})("abc") == "abc"


def test_converter_s2t_and_placeholders():
    conv = make_converter({"軟件": "軟體"})
    assert conv("这个软件") == "這個軟體"
    out = conv("剩余{}个单位，日期{:%b %d, %Y}")
    assert placeholders(out) == placeholders("剩余{}个单位，日期{:%b %d, %Y}")
    assert "{:%b %d, %Y}" in out


def test_phrases_do_not_touch_placeholders():
    conv = make_converter({"b": "X", "{}": "BAD"})
    assert conv("{:%b}") == "{:%b}"


def test_convert_strings_overrides_and_plural():
    src = {
        "id_a": "这个软件",
        "id_b": "原始",
        "id_chi": "简体中文",
        "idp_x": {"1": "{}个回合", "default": "{}个回合"},
    }
    r = convert_strings(src, {"軟件": "軟體"}, {"id_b": "覆寫", "id_gone": "x"})
    assert r.data["id_a"] == "這個軟體"
    assert r.data["id_b"] == "覆寫"
    assert r.data["id_chi"] == "繁體中文"
    assert r.data["idp_x"] == {"1": "{}個回合", "default": "{}個回合"}
    assert r.overrides_applied == 1
    assert r.stale_overrides == ["id_gone"]
    assert list(r.data) == list(src)  # order preserved


@pytest.mark.parametrize("escape", [False, True])
def test_build_end_to_end(tmp_path, escape):
    out = tmp_path / "uoc2_tc"
    (out / "junk.txt").parent.mkdir(parents=True)
    (out / "junk.txt").write_text("old")
    r = build(MINI / "source", MINI / "glossary", out, escape=escape)
    assert not (out / "junk.txt").exists()  # cleaned
    strings = out / "localization" / "chi" / "strings.yml"
    raw = strings.read_text(encoding="utf-8")
    if escape:
        assert raw.isascii() and "\\u" in raw
    else:
        assert "繁體中文" in raw
    data = load_yaml(strings)
    assert data["id_chi"] == "繁體中文"
    assert data["id_software"] == "這個軟體很好"
    assert data["id_override_me"] == "手動修正"
    assert data["id_ascii"] == "OK"
    assert data["idp_turns"] == {"1": "{}個回合", "default": "{}個回合"}
    assert data["id_date"] == "日期：{:%b %d, %Y}"
    assert r.stale_overrides == ["id_no_such_key"]
    assert load_yaml(out / "localization" / "eng" / "menus.patch.yml") == {
        "id_chi": "Traditional Chinese"}
    # every value double-quoted
    for line in raw.splitlines():
        if ": " in line:
            assert line.split(": ", 1)[1].startswith('"')


def test_build_no_eng_label_and_thumb(tmp_path):
    thumb = tmp_path / "thumb.jpg"
    thumb.write_bytes(b"\xff\xd8fake")
    out = tmp_path / "uoc2_tc"
    build(MINI / "source", MINI / "glossary", out, eng_label=False, thumb=thumb)
    assert not (out / "localization" / "eng").exists()
    assert (out / "thumb.jpg").read_bytes() == b"\xff\xd8fake"


def test_build_missing_glossary(tmp_path):
    r = build(MINI / "source", tmp_path / "nope", tmp_path / "out")
    assert r.overrides_applied == 0
    assert r.data["id_software"] == "這個軟件很好"


def test_s2tw_config():
    assert make_converter({}, "s2tw")("这里为") == "這裡為"
    assert make_converter({}, "s2t")("这里为") == "這裏爲"
    assert make_converter({})("这里为") == "這裡為"  # default is s2tw


def test_tc_font_override(tmp_path):
    from build import FONT_LICENSE, FONT_OVERRIDES, copy_tc_fonts
    src = tmp_path / "source"
    out = tmp_path / "out"
    assert copy_tc_fonts(src, out) is False  # missing fonts -> skipped, no crash
    (src / "fonts").mkdir(parents=True)
    for name in set(FONT_OVERRIDES.values()) | {FONT_LICENSE}:
        (src / "fonts" / name).write_bytes(name.encode())
    assert copy_tc_fonts(src, out) is True
    for game_name, tc_name in FONT_OVERRIDES.items():
        assert (out / "assets" / "fonts" / game_name).read_bytes() == tc_name.encode()
    assert (out / "assets" / "fonts" / FONT_LICENSE).is_file()
