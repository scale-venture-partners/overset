"""Build the demo deck behind the README's example images, lint it, and write what the images need.

    uv run scripts/readme_examples.py OUT_DIR

The deck is made here, from a fictional company, so the slides are ours to publish. Each slide carries
a few real defects. overset runs on it with its default rules and the render rules on, and this script
writes to OUT_DIR:

    demo.pptx          the deck
    slide-N.png        each slide as LibreOffice renders it
    findings.json      every finding overset reports, with the boxes of the shapes it names

Nothing is hand-marked: the boxes come from the findings' own shape names and text.
"""

from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.text import MSO_AUTO_SIZE
from pptx.util import Inches, Pt

from overset import deck as deck_mod
from overset.engine import lint
from overset.rules import load_rules
from overset.rules.base import REGISTRY
from overset.settings import Settings

WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _slide(prs, title):
    slide = prs.slides.add_slide(prs.slide_layouts[5])  # title only
    slide.shapes.title.text = title
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = WHITE
    return slide


def _text(slide, name, text, x, y, w, h, size, color="1F2A44", grow=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = name
    frame = box.text_frame
    frame.word_wrap = True
    frame.auto_size = MSO_AUTO_SIZE.SHAPE_TO_FIT_TEXT if grow else MSO_AUTO_SIZE.NONE
    frame.text = text
    for run in frame.paragraphs[0].runs:
        run.font.size = Pt(size)
        run.font.color.rgb = RGBColor.from_string(color)
    return box


def _picture(slide, name, size, x, y, w, h, alt=None):
    buf = io.BytesIO()
    image = Image.new("RGB", size, (0, 122, 94))
    for i in range(0, size[0], 40):  # a few stripes, so a stretch shows
        for j in range(size[1]):
            image.putpixel((i, j), (255, 255, 255))
    image.save(buf, format="PNG")
    buf.seek(0)
    pic = slide.shapes.add_picture(buf, Inches(x), Inches(y), Inches(w), Inches(h))
    pic.name = name
    if alt:
        pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


def build(path: Path) -> None:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    prs.core_properties.title = "Acme Robotics: Q3 update"

    s = _slide(prs, "Q3 update: where the quarter landed")
    summary = (
        "Revenue grew across every region this quarter, led by the Americas, where the new warehouse "
        "automation line closed eleven enterprise accounts and expanded three more. Europe grew more "
        "slowly as two large pilots moved into the next fiscal year, while Asia-Pacific benefited from "
        "the distributor programme launched in the spring. Gross margin held at 61 percent despite "
        "component price increases, and operating expense came in under plan because hiring for the "
        "service organisation lagged. We expect the pilots to convert in the first half of next year."
    )
    _text(s, "Summary", summary, 0.8, 1.7, 11.7, 4.2, 18, color="BDBDBD")
    _text(s, "Footnote", "Unaudited. Figures in USD millions, rounded.", 0.8, 6.7, 8, 0.4, 8)

    s = _slide(prs, "Revenue by region")
    data = CategoryChartData()
    data.categories = ["Americas", "Europe", "Asia-Pacific"]
    data.add_series("Q2", (96, 92, 90))
    data.add_series("Q3", (104, 95, 99))
    frame = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.8), Inches(1.6), Inches(7.6), Inches(5.2), data)
    frame.name = "Revenue chart"
    chart = frame.chart
    chart.value_axis.minimum_scale = 85
    for series, color in zip(chart.plots[0].series, ("EFEFEF", "00A67E"), strict=True):
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = RGBColor.from_string(color)
    _picture(s, "Team photo", (800, 400), 8.9, 1.9, 3.8, 3.8, alt=None)

    s = _slide(prs, "Roadmap")
    _text(
        s,
        "Priorities",
        "Ship the second-generation picker arm to all enterprise customers before the holiday peak, "
        "retire the legacy controller, and move the fleet dashboard onto the new telemetry service.",
        0.8,
        1.7,
        5.2,
        1.0,
        20,
    )
    _text(
        s,
        "Owners",
        "Owner: operations, with product and field engineering sharing the cutover plan.",
        0.8,
        3.4,
        5.2,
        1.0,
        20,
    )
    _text(
        s,
        "Callout",
        "Cutover freeze begins the first week of November and runs through the end of the year",
        9.6,
        2.0,
        5.0,
        1.0,
        24,
    )
    _text(s, "Overlap A", "Pilot sites", 6.6, 4.4, 3.5, 0.8, 28)
    _text(s, "Overlap B", "Warehouse partners", 7.4, 4.7, 4.5, 0.8, 28)
    prs.save(str(path))


def every_rule() -> Settings:
    """Every rule except the vision rules, which need a model."""
    return Settings(extend_select=[c for c, r in REGISTRY.items() if r.kind != "vision"])


def _boxes_of(deck, finding):
    """The boxes of the shapes a finding names: by each quoted label; else a slide's wordiest shape for a
    word count; else the shape whose text holds the finding's last word."""
    slide = deck.slides[finding.slide - 1] if finding.slide else None
    if slide is None:
        return []
    found = []
    for label in re.findall(r"(?<!\w)'([^']+)'(?!\w)", finding.message):
        found += [s.box for s in slide.shapes if s.label == label and s.box]
    if not found and finding.code == "OVS203":
        wordiest = max((s for s in slide.shapes if s.box), key=lambda s: len(s.text.split()))
        found = [wordiest.box]
    if not found and finding.snippet.split():
        word = finding.snippet.split()[-1]
        found = [s.box for s in slide.shapes if s.box and word in s.text.split()][:1]
    if not found:
        snippet = finding.snippet.rstrip("…").strip()
        found = [s.box for s in slide.shapes if snippet and s.box and snippet[:30] in s.text][:1]
    return found


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    pptx = out / "demo.pptx"
    build(pptx)
    load_rules()
    result = lint(pptx, every_rule(), workdir=out / "render")
    deck = deck_mod.load(pptx)
    rows = []
    for f in result.sorted():
        boxes = _boxes_of(deck, f)
        rows.append(
            {
                "code": f.code,
                "slide": f.slide,
                "message": f.message,
                "snippet": f.snippet,
                "boxes": [[b.x / deck.width, b.y / deck.height, b.w / deck.width, b.h / deck.height] for b in boxes],
            }
        )
    (out / "findings.json").write_text(json.dumps({"slides": result.slides, "findings": rows}, indent=2))
    print(f"{len(rows)} findings; renders in {out / 'render'}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
