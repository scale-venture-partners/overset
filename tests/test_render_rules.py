"""Rules that measure a render. The render is constructed -- words at chosen
positions over a chosen image -- so each case pins one measurement without
LibreOffice; test_integration.py runs the real thing."""

import json

import pytest
from PIL import ImageDraw
from pptx.util import Pt

from conftest import word
from overset.engine import Context
from overset.render import parse_words
from overset.report import finding_dict
from overset.rules import load_rules
from overset.rules.base import REGISTRY
from overset.rules.render_rules import contrast_ratio, fits, ink
from overset.settings import Settings

load_rules()


def check(code, deck, render, settings=None):
    return REGISTRY[code].check(Context(deck, settings or Settings(), render=render))


def test_words_past_the_top_are_off_the_slide(builder, make_deck, fake_render):
    builder.text("Eight of our 24 portfolio companies", y=0.2)
    deck = make_deck(builder)
    render = fake_render(
        [[word("Eight", 1, -0.6, 1, 0.5), word("of", 2.1, -0.6, 0.3, 0.5), word("companies", 1, 0.3, 2, 0.5, block=1)]]
    )
    (f,) = check("OVS001", deck, render)
    assert f.message == "text runs off the top of the slide" and f.snippet == "Eight of"


def test_each_edge_is_named(builder, make_deck, fake_render):
    builder.text("x")
    deck = make_deck(builder)
    render = fake_render(
        [
            [
                word("right", 13, 3, 1, 0.3, block=0),
                word("bottom", 3, 7.4, 1, 0.3, block=1),
                word("left", -0.5, 3, 1, 0.3, block=2),
            ]
        ]
    )
    assert sorted(f.message.split()[4] for f in check("OVS001", deck, render)) == ["bottom", "left", "right"]


def test_a_display_type_ascender_is_not_an_overflow(builder, make_deck, fake_render):
    # pdftotext boxes run from ascender to descender; a big title's box pokes
    # above its frame by about a fifth of its height on correct slides.
    builder.text("Portfolio", x=1, y=1, w=6, h=1.5, size=80)
    deck = make_deck(builder)
    render = fake_render([[word("Portfolio", 1.1, 0.75, 4, 1.3)]])
    assert check("OVS002", deck, render) == []


def test_a_line_below_its_frame_is_an_overflow(builder, make_deck, fake_render):
    builder.text("Up 42% year over year", x=1, y=4, w=3, h=0.4, size=14)
    deck = make_deck(builder)
    render = fake_render([[word("Up", 1.05, 4.05, 0.3, 0.25), word("year", 1.05, 4.6, 0.5, 0.25, line=1)]])
    (f,) = check("OVS002", deck, render)
    assert f.message == "text spills out of 'TextBox 1'" and f.snippet == "year"
    assert f.shapes == [deck.slides[0].shapes[0]]


@pytest.mark.parametrize("y", [0.3, 4.6])
def test_growing_a_frame_by_its_overflow_clears_the_finding(builder, make_deck, fake_render, y):
    box = builder.text("Up 42% year over year", x=1, y=2, w=3, h=1, size=14)
    render = fake_render([[word("Up", 0.7, y, 0.3, 0.25), word("over", 3.9, y, 0.5, 0.31)]])
    (f,) = check("OVS002", make_deck(builder), render)
    past = {"top": 0, "bottom": 0, **f.measured["overflow_pt"]}
    assert past["top"] or past["bottom"]
    box.left, box.width = box.left - Pt(past["left"]), box.width + Pt(past["left"]) + Pt(past["right"])
    box.top, box.height = box.top - Pt(past["top"]), box.height + Pt(past["top"]) + Pt(past["bottom"])
    assert check("OVS002", make_deck(builder), render) == []


def test_shapes_sharing_a_name_and_id_are_told_apart(builder, make_deck, fake_render):
    boxes = [
        builder.text(text, x=x, y=y, w=3, h=0.5)
        for text, x, y in (("Revenue", 1, 1), ("Retention", 1, 1.1), ("Alpha", 1, 4), ("Beta", 6, 4))
    ]
    for box in boxes:
        box._element.nvSpPr.cNvPr.set("name", "Text")
        box._element.nvSpPr.cNvPr.set("id", "2")
    words = [
        word("Revenue", 1, 1, 1.5, 0.5, block=0),
        word("Retention", 1.1, 1.1, 1.5, 0.5, block=1),
        word("Alpha", 1, 5, 1, 0.3, block=2),
        word("Beta", 6, 5, 1, 0.3, block=3),
    ]
    deck, render = make_deck(builder), fake_render([words])
    found = check("OVS002", deck, render) + check("OVS003", deck, render)
    assert [(f.code, [s.text for s in f.shapes]) for f in found] == [
        ("OVS002", ["Alpha"]),
        ("OVS002", ["Beta"]),
        ("OVS003", ["Revenue", "Retention"]),
    ]


def test_json_for_an_overflow_carries_the_shape_and_how_far(builder, make_deck, fake_render):
    box = builder.text("Up 42% year over year", x=1, y=4, w=3, h=0.4, size=14)
    render = fake_render([[word("year", 1.05, 4.6, 0.5, 0.25)]])
    (f,) = check("OVS002", make_deck(builder), render)
    out = json.loads(json.dumps(finding_dict(f)))
    assert out["shapes"][0]["id"] == box.shape_id
    assert out["shapes"][0]["box_pt"] == {"x": 72, "y": 288, "w": 216, "h": 28.8}
    assert out["measured"] == {"overflow_pt": {"bottom": 27.2}}


def test_a_frame_that_grows_with_its_text_is_not_overflowing(builder, make_deck, fake_render):
    builder.text("A long paragraph", x=1, y=4, w=3, h=0.4, grow=True)
    deck = make_deck(builder)
    render = fake_render([[word("paragraph", 1.05, 5.5, 1, 0.3)]])
    assert check("OVS002", deck, render) == []


def test_words_no_frame_claims_are_left_alone(builder, make_deck, fake_render):
    builder.text("Title", x=1, y=1)
    deck = make_deck(builder)
    render = fake_render([[word("Q3", 9, 6, 0.4, 0.3)]])  # text drawn by a chart, say
    assert check("OVS002", deck, render) == []


def test_overlapping_ink_from_two_blocks_collides(builder, make_deck, fake_render):
    builder.text("Revenue", x=1, y=1)
    builder.text("Retention", x=1, y=1.1)
    deck = make_deck(builder)
    render = fake_render([[word("Revenue", 1, 1, 1.5, 0.5, block=0), word("Retention", 1.1, 1.1, 1.5, 0.5, block=1)]])
    (f,) = check("OVS003", deck, render)
    assert f.snippet == "Revenue / Retention"
    assert [s.name for s in f.shapes] == ["TextBox 1", "TextBox 2"]
    assert f.measured["first_overlap_pt"] == {"x": 79.2, "y": 89.28, "w": 100.8, "h": 16.92}


def test_text_no_frame_owns_collides_block_by_block(builder, make_deck, fake_render):
    builder.text("Revenue", x=1, y=1)
    words = [
        word("Revenue", 1, 1, 3, 0.5),
        word("Q4", 2.5, 1.1, 0.5, 0.5, block=2),
        word("Q3", 1.1, 1.1, 0.5, 0.5, block=1),
    ]
    found = check("OVS003", make_deck(builder), fake_render([words]))
    assert [(f.snippet, [s.text for s in f.shapes]) for f in found] == [
        ("Revenue / Q3", ["Revenue"]),
        ("Revenue / Q4", ["Revenue"]),
    ]


def test_tightly_set_lines_do_not_collide(builder, make_deck, fake_render):
    # Metric boxes of an eyebrow and a title below it overlap; their ink doesn't.
    builder.text("Q3 REVIEW", x=1, y=1)
    deck = make_deck(builder)
    eyebrow = word("Q3", 1, 1.0, 1, 0.3, block=0)
    title = word("Portfolio", 1, 1.22, 4, 1.2, block=1)
    assert eyebrow.box.intersection(title.box) > 0
    assert check("OVS003", deck, fake_render([[eyebrow, title]])) == []


def test_words_in_one_block_never_collide(builder, make_deck, fake_render):
    builder.text("x")
    render = fake_render([[word("a", 1, 1, 1, 0.5), word("b", 1, 1, 1, 0.5)]])
    assert check("OVS003", make_deck(builder), render) == []


def _paint(fg, rect):
    def draw(n, image, dpi):
        x, y, w, h = rect
        ImageDraw.Draw(image).rectangle([x * dpi, y * dpi, (x + w) * dpi, (y + h) * dpi], fill=fg)

    return draw


def test_faint_text_is_low_contrast_and_dark_text_is_not(builder, make_deck, fake_render):
    builder.text("Source line")
    deck = make_deck(builder)
    words = [[word("Source", 1, 1, 2, 0.5)]]
    # Ink covering a third of the box, the rest background -- as glyphs do.
    faint = fake_render(words, color=(245, 244, 240), dpi=60, draw=_paint((205, 200, 190), (1.2, 1.1, 0.6, 0.3)))
    (f,) = check("OVS104", deck, faint)
    assert f.message.startswith("contrast 1.") and f.snippet == "Source"
    dark = fake_render(words, color=(245, 244, 240), dpi=60, draw=_paint((30, 30, 27), (1.2, 1.1, 0.6, 0.3)))
    assert check("OVS104", deck, dark) == []


def test_dark_digits_on_a_dot_smaller_than_their_box_are_legible(builder, make_deck, fake_render):
    # The template's numbered markers: ink digits on a green dot, paper round the dot.
    def draw(n, image, dpi):
        d = ImageDraw.Draw(image)
        d.ellipse([1.05 * dpi, 1.0 * dpi, 1.45 * dpi, 1.4 * dpi], fill=(0, 199, 86))
        d.rectangle([1.17 * dpi, 1.1 * dpi, 1.33 * dpi, 1.3 * dpi], fill=(32, 33, 27))

    builder.text("01")
    render = fake_render([[word("01", 1.0, 1.0, 0.5, 0.4)]], color=(247, 245, 242), dpi=80, draw=draw)
    assert check("OVS104", make_deck(builder), render) == []


def test_contrast_ratio_matches_wcag():
    assert round(contrast_ratio((0, 0, 0), (255, 255, 255)), 1) == 21.0
    assert contrast_ratio((119, 119, 119), (255, 255, 255)) > 4.4


def test_fits_and_ink_scale_with_the_word(builder):
    from overset.deck import Box

    frame = Box(0, 1000, 10_000, 1000)
    tall = word("T", 0, 0, 0.001, 0.001)
    tall.box = Box(0, 800, 100, 1000)  # 200 above the frame, 30% slack of 1000 is 300
    assert fits(frame, tall, 0)
    assert ink(tall).y > tall.box.y and ink(tall).h < tall.box.h


XHTML = """<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><doc>
<page width="960" height="540"><flow><block><line>
<word xMin="72" yMin="-36" xMax="144" yMax="12">Eight</word></line></block>
<block><line><word xMin="0" yMin="0" xMax="960" yMax="540">whole</word></line></block></flow></page>
</doc></body></html>"""


def test_pdftotext_boxes_are_converted_to_slide_emu(builder, make_deck):
    builder.text("x")
    deck = make_deck(builder)
    (width, height, words) = parse_words(XHTML, deck)[1]
    assert (width, height) == (960, 540)
    eight, whole = words
    assert eight.text == "Eight" and (eight.block, whole.block) == (0, 1)
    assert eight.box.y < 0, "off-page words keep their negative coordinates"
    assert whole.box.w == deck.width and whole.box.h == deck.height


# -- collisions by ownership --------------------------------------------------


def test_frames_overflowing_into_each_other_collide_even_when_the_renderer_merges_them(builder, make_deck, fake_render):
    # Two questions stacked in fixed boxes, both overflowing: pdftotext puts
    # their interleaved lines in one block, so only the deck can tell them apart.
    builder.text("when they conflict which wins", x=8, y=3, w=4, h=0.4)
    builder.text("overset caught clipped titles", x=8, y=3.4, w=4, h=0.4)
    deck = make_deck(builder)
    a = word("conflict", 8.1, 3.55, 1, 0.26, block=6, line=0)
    b = word("overset", 8.1, 3.70, 1, 0.26, block=6, line=1)
    (f,) = check("OVS003", deck, fake_render([[a, b]]))
    assert "'TextBox 1' and 'TextBox 2' are drawn over each other" == f.message


def test_lines_of_one_frame_never_collide_with_each_other(builder, make_deck, fake_render):
    builder.text("one two", x=1, y=1, w=6, h=1)
    deck = make_deck(builder)
    render = fake_render([[word("one", 1.1, 1.1, 1, 0.3, block=0), word("two", 1.1, 1.2, 1, 0.3, block=1)]])
    assert check("OVS003", deck, render) == []


def test_a_word_that_overflowed_into_a_frame_sharing_it_is_still_its_own_frames(builder, make_deck, fake_render):
    # "rules" ends the title, wraps past its frame and lands inside the body's
    # box -- whose text also says "rules". Reading order, not geometry, says
    # whose word it is, and that it collides with the body's first line.
    builder.text("Case is invisible to phrase rules", x=1, y=1, w=5, h=0.4)
    builder.text("Two rules removed rather than shipped.", x=1, y=1.45, w=5, h=0.4)
    deck = make_deck(builder)
    words = [word(t, 1 + i * 0.7, 1.05, 0.6, 0.3, block=0) for i, t in enumerate("Case is invisible to phrase".split())]
    words += [
        word("rules", 1.0, 1.42, 0.6, 0.3, block=0, line=1),
        word("Two", 1.0, 1.47, 0.4, 0.3, block=1),
        word("rules", 1.5, 1.47, 0.6, 0.3, block=1),
        word("removed", 2.2, 1.47, 0.8, 0.3, block=1),
    ]
    render = fake_render([words])
    (spill,) = check("OVS002", deck, render)
    assert spill.message == "text spills out of 'TextBox 1'" and spill.snippet == "rules"
    (hit,) = check("OVS003", deck, render)
    assert hit.message == "'TextBox 1' and 'TextBox 2' are drawn over each other"


def test_a_row_of_cards_read_across_the_columns_keeps_each_word_in_its_card(builder, make_deck, fake_render):
    # pdftotext emits card 1's first line, then card 2's: "Instructions on how" then "A".
    # Card 1's text has an "a" a few words on, but card 2's "A" is not in card 1's column.
    builder.text("Instructions on how to build a chart.", x=1, y=4, w=1.6, h=1.5)
    builder.text("A typed Python API.", x=3, y=4, w=1.6, h=1.5)
    deck = make_deck(builder)
    words = [
        word("Instructions", 1.0, 4.1, 0.9, 0.25),
        word("on", 1.95, 4.1, 0.2, 0.25),
        word("how", 2.2, 4.1, 0.3, 0.25),
        word("A", 3.0, 4.1, 0.1, 0.25, block=1),
        word("typed", 3.15, 4.1, 0.4, 0.25, block=1),
        word("to", 1.0, 4.4, 0.2, 0.25),
        word("build", 1.25, 4.4, 0.4, 0.25),
        word("a", 1.7, 4.4, 0.1, 0.25),
    ]
    assert check("OVS002", deck, fake_render([words])) == []


def test_soffice_profile_is_an_absolute_file_uri_for_a_relative_workdir(tmp_path, monkeypatch):
    # A relative --keep-render once produced "file://out/lo-profile", which
    # LibreOffice reads as host "out"; it hung until the 180s timeout.
    from overset import render as render_mod

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(render_mod, "find_soffice", lambda: "soffice")
    calls = []

    def fake_run(cmd, env=None, timeout=180):
        calls.append(cmd)
        (tmp_path / "out" / "deck.pdf").write_bytes(b"%PDF")

    monkeypatch.setattr(render_mod, "_run", fake_run)
    (tmp_path / "out").mkdir()
    render_mod.to_pdf(tmp_path / "deck.pptx", render_mod.Path("out"))

    (flag,) = [a for a in calls[0] if a.startswith("-env:UserInstallation=")]
    uri = flag.split("=", 1)[1]
    assert uri == (tmp_path / "out" / "lo-profile").resolve().as_uri()
    assert uri.startswith("file:///")


def test_text_spilling_out_of_a_frame_inside_a_group_is_an_overflow(builder, make_deck, fake_render):
    # Before groups were flattened, the group's whole box was the frame, so a
    # card's text running into the card below it went unreported.
    card = builder.group()
    builder.text("Quarterly revenue grew", x=1, y=1, w=4, h=0.5, into=card)
    builder.text("Churn", x=1, y=3, w=4, h=0.5, into=card)
    card.name = "Card"
    deck = make_deck(builder)
    render = fake_render(
        [
            [
                word("Quarterly", 1, 1, 1.5, 0.4),
                word("revenue", 1, 1.6, 1.3, 0.4),
                word("grew", 1, 2.2, 0.8, 0.4),
                word("Churn", 1, 3, 1, 0.4, block=1),
            ]
        ]
    )
    (f,) = check("OVS002", deck, render)
    assert f.message == "text spills out of 'Card > TextBox 2'" and f.snippet == "revenue grew"


GREY = (138, 138, 138)  # about 3.4:1 on white: enough for large text, not for body text


def _grey_text(builder, make_deck, fake_render, size, bold=False):
    box = builder.text("Caption", size=size)
    box.text_frame.paragraphs[0].runs[0].font.bold = bold
    words = [[word("Caption", 1, 1, 2, 0.5)]]
    render = fake_render(words, color="white", dpi=60, draw=_paint(GREY, (1.2, 1.1, 0.6, 0.3)))
    return check("OVS104", make_deck(builder), render)


def test_the_grey_sits_between_the_two_wcag_thresholds():
    ratio = contrast_ratio(GREY, (255, 255, 255))
    assert 3.0 < ratio < 4.5


def test_body_text_needs_4_5_to_1(builder, make_deck, fake_render):
    (f,) = _grey_text(builder, make_deck, fake_render, size=16)
    assert f.message.endswith("under 4.5:1") and f.snippet == "Caption"


def test_large_text_needs_only_3_to_1(builder, make_deck, fake_render):
    assert _grey_text(builder, make_deck, fake_render, size=20) == []


def test_14pt_bold_is_large_text(builder, make_deck, fake_render):
    assert _grey_text(builder, make_deck, fake_render, size=14, bold=True) == []


def test_14pt_regular_is_body_text(builder, make_deck, fake_render):
    (f,) = _grey_text(builder, make_deck, fake_render, size=14)
    assert f.message.endswith("under 4.5:1")


def test_text_of_unknown_size_is_judged_by_its_rendered_size(builder, make_deck, fake_render):
    # No frame owns these words, so the file gives no size: the render does. A 0.2in-tall word box is
    # about 11pt (body text, 4.5:1); a 0.5in one about 28pt (large text, 3:1).
    builder.text("Something else")
    deck = make_deck(builder)
    small = fake_render(
        [[word("Caption", 1, 1, 2, 0.2)]], color="white", dpi=60, draw=_paint(GREY, (1.2, 1.03, 0.6, 0.12))
    )
    (f,) = check("OVS104", deck, small)
    assert f.message.endswith("under 4.5:1")
    big = fake_render([[word("Caption", 1, 1, 2, 0.5)]], color="white", dpi=60, draw=_paint(GREY, (1.2, 1.1, 0.6, 0.3)))
    assert check("OVS104", deck, big) == []


def test_many_low_contrast_blocks_on_a_slide_are_one_finding(builder, make_deck, fake_render):
    builder.text("Cells")
    words = [[word(f"Cell{i}", 1, 1 + 0.6 * i, 2, 0.2, block=i) for i in range(5)]]

    def draw(n, image, dpi):
        for i in range(5):
            _paint(GREY, (1.2, 1.03 + 0.6 * i, 0.6, 0.12))(n, image, dpi)

    (f,) = check("OVS104", make_deck(builder), fake_render(words, color="white", dpi=60, draw=draw))
    assert f.message.startswith("5 text blocks under 4.5:1, the lowest ")
    assert f.snippet.startswith("Cell0 / Cell1 / Cell2")


def test_each_low_contrast_shape_carries_its_own_ratio(builder, make_deck, fake_render):
    builder.text("Faint", x=1, y=1, size=12)
    builder.text("Fainter", x=1, y=3, size=12)

    def draw(n, image, dpi):
        _paint((150, 150, 150), (1.2, 1.1, 0.6, 0.3))(n, image, dpi)
        _paint((200, 200, 200), (1.2, 3.1, 0.6, 0.3))(n, image, dpi)
        _paint((200, 200, 200), (9.2, 3.1, 0.6, 0.3))(n, image, dpi)
        _paint((130, 130, 130), (1.2, 2.1, 0.6, 0.3))(n, image, dpi)

    words = [
        word("Faint", 1, 1, 2, 0.5),
        word("Fainter", 1, 3, 2, 0.5, block=1),
        word("Axis", 9, 3, 2, 0.5, block=2),
        word("Faint", 1, 2, 2, 0.5, block=3),
    ]
    deck = make_deck(builder)
    (f,) = check("OVS104", deck, fake_render([words], dpi=60, draw=draw), Settings(min_contrast_large=4.5))
    faint, fainter = (m["contrast"] for m in f.shape_measured)
    assert [s.text for s in f.shapes] == ["Faint", "Fainter"], "no shape owns a chart's text"
    assert 4.5 == f.measured["min_contrast"] > faint > fainter == f.measured["contrast"]

    (alone,) = check("OVS104", deck, fake_render([words[:1]], dpi=60, draw=draw), Settings(min_contrast_large=4.5))
    assert faint == alone.measured["contrast"], "its lowest block, not the darker one below"
    (chart,) = check("OVS104", deck, fake_render([words[2:3]], dpi=60, draw=draw), Settings(min_contrast_large=4.5))
    assert chart.shapes == [] and chart.measured["contrast"] == fainter


def test_the_large_text_threshold_is_configurable(builder, make_deck, fake_render):
    builder.text("Caption", size=20)
    words = [[word("Caption", 1, 1, 2, 0.5)]]
    render = fake_render(words, color="white", dpi=60, draw=_paint(GREY, (1.2, 1.1, 0.6, 0.3)))
    (f,) = check("OVS104", make_deck(builder), render, Settings(min_contrast_large=4.0))
    assert f.message.endswith("under 4:1")


def _all_pairs(inks, owners):
    """The original O(n^2) scan, as the reference colliding_pairs must match."""
    hits = {}
    for i in range(len(inks)):
        for j in range(i + 1, len(inks)):
            if owners[i] == owners[j]:
                continue
            overlap = inks[i].intersection(inks[j])
            if overlap and overlap > 0.05 * min(inks[i].area, inks[j].area):
                hits.setdefault(tuple(sorted((owners[i], owners[j]))), (i, j))
    return hits


def test_the_collision_sweep_finds_exactly_what_comparing_every_pair_finds():
    import random

    from overset.deck import Box
    from overset.rules.render_rules import colliding_pairs

    rng = random.Random(7)
    for _ in range(200):
        n = rng.randint(0, 60)
        # Small slide, big words: plenty of overlaps, ties in y, and touching edges.
        inks = [Box(rng.randint(0, 40), rng.randint(0, 40), rng.randint(1, 15), rng.randint(1, 8)) for _ in range(n)]
        owners = [rng.choice("ABCD") for _ in range(n)]
        assert colliding_pairs(inks, owners) == _all_pairs(inks, owners)


def test_a_bullet_rendered_on_three_lines_is_too_long(builder, make_deck, fake_render):
    builder.bullets([("Revenue grew in every region this year", 0), ("Churn fell", 0)])
    deck = make_deck(builder)
    # The first bullet wraps onto three lines, the second fits on one.
    words = [
        word("Revenue", 1, 2.0, 1.2, 0.4), word("grew", 2.3, 2.0, 0.6, 0.4),
        word("in", 1, 2.5, 0.3, 0.4), word("every", 1.4, 2.5, 0.8, 0.4),
        word("region", 1, 3.0, 1.0, 0.4), word("this", 2.1, 3.0, 0.6, 0.4), word("year", 2.8, 3.0, 0.6, 0.4),
        word("Churn", 1, 3.6, 0.9, 0.4), word("fell", 2.0, 3.6, 0.6, 0.4),
    ]  # fmt: skip
    (f,) = check("OVS210", deck, fake_render([words]))
    assert f.message == "a bullet in 'Content Placeholder 2' runs to 3 lines, over 2"
    assert f.snippet == "Revenue grew in every region this year"
    assert check("OVS210", deck, fake_render([words]), Settings(max_bullet_lines=3)) == []


def test_a_long_bullet_names_its_paragraph_counting_empty_ones(builder, make_deck, fake_render):
    builder.bullets([("", 0), ("Revenue grew everywhere", 0)])
    words = [word(w, 1, 2 + 0.5 * n, 1, 0.4) for n, w in enumerate(("Revenue", "grew", "everywhere"))]
    (f,) = check("OVS210", make_deck(builder), fake_render([words]))
    assert f.measured == {"paragraph": 1, "lines": 3, "max_lines": 2}


def test_text_off_the_slide_names_its_shapes_by_source(builder, make_deck, fake_render):
    for text, x in (("Slide", 1), ("Layout", 5), ("Master", 9)):
        builder.text(text, x=x, y=7, w=3, h=0.5)
    layout = builder.slide.slide_layout
    _, *inherited = builder.slide.shapes
    for shape, part in zip(inherited, (layout, layout.slide_master), strict=True):
        part.shapes._spTree.append(shape._element)
    words = [word("Slide", 1, 7.2, 1, 0.6), word("Layout", 5, 7.2, 1, 0.6), word("Master", 9, 7.2, 1, 0.9)]
    (f,) = check("OVS001", make_deck(builder), fake_render([words]))
    out = finding_dict(f)
    assert [(s["name"], s["source"]) for s in out["shapes"]] == [
        ("TextBox 1", "slide"),
        ("TextBox 2", "layout"),
        ("TextBox 3", "master"),
    ]
    for s, part in zip(out["shapes"], (builder.slide, layout, layout.slide_master), strict=True):
        assert part.shapes[s["path"][0]].name == s["name"], "placeholders are skipped but still counted"
    past = [s["measured"]["overflow_pt"]["bottom"] for s in out["shapes"]]
    assert past[0] == past[1] < past[2] == out["measured"]["overflow_pt"]["bottom"]
