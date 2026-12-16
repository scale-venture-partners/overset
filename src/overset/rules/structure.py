"""Rules that need only the .pptx."""

from __future__ import annotations

import math

from overset import color as colour
from overset.deck import EMU_PER_PT, TITLE_PLACEHOLDERS
from overset.rules.base import clip, finding, rule


def _in_palette(color: str, palette: list[str], tolerance: float, delta_e: float | None = None) -> bool:
    if delta_e is not None:
        return any(colour.distance(color, p.lstrip("#")) <= delta_e for p in palette)
    return any(colour.rgb_distance(color, p.lstrip("#")) <= tolerance for p in palette)


def _family_allowed(font: str, allowed: set[str]) -> bool:
    """'Inter Medium' and 'Inter-Bold' are Inter: a weight is not another font."""
    name = font.lower()
    return any(name == a or name.startswith((a + " ", a + "-")) for a in allowed)


@rule(
    "OVS000",
    "invalid-package",
    "The file is not a well-formed PowerPoint package",
    "structure",
    severity="error",
    explanation="A part with no content type, a relationship to a part that isn't there, or XML that doesn't "
    "parse. PowerPoint offers to repair such a deck when it opens; python-pptx refuses to load it. "
    "Checked before anything else (overset.package), so the deck's other rules don't run when it "
    "can't be loaded.",
)
def invalid_package(ctx):
    return []  # computed by the engine before the deck loads; see engine._package_findings


@rule(
    "OVS004",
    "frame-off-slide",
    "A text frame extends past the slide edge",
    "structure",
    explanation="Measured from the file, not the render, so it holds even where a renderer clips. Only "
    "the part of the frame text can occupy counts -- the box less its inner margins -- so a frame "
    "whose padding hangs over the edge is fine. A frame entirely off the slide is said so: it is "
    "invisible in the slide show. Pictures are exempt: a full-bleed image is meant to reach the edge.",
)
def frame_off_slide(ctx):
    out, tol, slide_box = [], ctx.settings.tolerance_emu, ctx.deck.frame
    for slide in ctx.deck.slides:
        for shape in slide.shapes:
            area = shape.text_area or shape.box
            if shape.from_layout or shape.kind != "text" or not shape.text.strip() or area is None:
                continue
            if slide_box.contains(area, tol):
                continue
            where = "is entirely off the slide" if not slide_box.intersection(area) else "extends past the slide edge"
            out.append(
                finding(ctx, "OVS004", f"'{shape.label}' {where}", slide.number, clip(shape.text), shapes=[shape])
            )
    return out


LEGIBLE_ANGLE_DEG = 0.2  # x-height at which reading speed peaks
X_HEIGHT_EM = 0.46  # mean over 1049 roman typefaces; fonts range 0.28 to 0.58


def _angular_floor_pt(ctx) -> float:
    """Smallest size whose x-height subtends LEGIBLE_ANGLE_DEG at the configured viewing distance."""
    k = ctx.settings.viewing_distance
    if k <= 0:
        return 0.0
    slide_pt = ctx.deck.height / EMU_PER_PT
    return slide_pt * k * math.tan(math.radians(LEGIBLE_ANGLE_DEG)) / X_HEIGHT_EM


@rule(
    "OVS101",
    "text-too-small",
    "Text set below the minimum size",
    "structure",
    explanation="Uses the run's size -- stated, or inherited from the layout, master or presentation "
    "defaults -- times any shrink-on-overflow scale, so text PowerPoint shrank to fit is caught at the "
    "size it is actually shown. Table text that doesn't state a size is skipped. `min-font-pt` is a floor "
    "for reading at arm's length. Set `viewing-distance` to the farthest viewer's distance in slide "
    "heights (about 2.5 for a laptop, 4 to 6 for a meeting room) and the floor rises to the size whose "
    "x-height subtends 0.2 degrees there, where reading speed peaks (Legge & Bigelow 2011).",
)
def text_too_small(ctx):
    out = []
    floor = max(ctx.settings.min_font_pt, _angular_floor_pt(ctx))
    for slide in ctx.deck.slides:
        for shape in slide.shapes:
            if shape.from_layout:
                continue
            small = [r for r in shape.runs if r.size_pt is not None and r.size_pt < floor - 0.05]
            if small:
                size = min(r.size_pt for r in small)
                if floor > ctx.settings.min_font_pt:
                    msg = f"text at {size:.1f}pt, under {floor:.1f}pt for a viewer "
                    msg += f"{ctx.settings.viewing_distance:g} slide heights away"
                else:
                    msg = f"text at {size:.1f}pt, under {floor:g}pt"
                sizes = {"size_pt": round(size, 2), "min_size_pt": round(floor, 2), "font_scale": shape.font_scale}
                out.append(
                    finding(ctx, "OVS101", msg, slide.number, clip(small[0].text), shapes=[shape], measured=sizes)
                )
    return out


@rule(
    "OVS102",
    "off-brand-font",
    "A font outside the configured set",
    "structure",
    explanation="Only stated font names are checked, by family: 'Inter Medium' is Inter. Theme fonts "
    "(+mj-lt, +mn-lt) are the template's own and pass. Inactive until `fonts` is configured.",
)
def off_brand_font(ctx):
    allowed = {f.lower() for f in ctx.settings.fonts}
    if not allowed:
        return []
    out = []
    for slide in ctx.deck.slides:
        seen = set()
        for shape in slide.shapes:
            for r in shape.runs:
                if (
                    r.font
                    and not r.font.startswith("+")
                    and not _family_allowed(r.font, allowed)
                    and r.font not in seen
                ):
                    seen.add(r.font)
                    out.append(
                        finding(
                            ctx,
                            "OVS102",
                            f"font '{r.font}' is not in the brand set",
                            slide.number,
                            clip(r.text),
                            shapes=[s for s in slide.shapes if any(x.font == r.font for x in s.runs)],
                        )
                    )
    return out


@rule(
    "OVS103",
    "off-palette-color",
    "A colour outside the configured palette",
    "structure",
    explanation="Checks colours stated as RGB on text and solid fills; theme colours are the template's own "
    "and pass. A colour matches the palette within `palette-tolerance` (RGB distance, default 12), or within "
    "`palette-delta-e` (CIEDE2000, perceptual) when that is set: RGB distance is not perceptual, so one "
    "tolerance is too tight among some colours and too loose among others. Inactive until `palette` is "
    "configured.",
)
def off_palette_color(ctx):
    palette, tol, delta_e = ctx.settings.palette, ctx.settings.palette_tolerance, ctx.settings.palette_delta_e
    if not palette:
        return []
    out = []
    for slide in ctx.deck.slides:
        seen = set()
        for shape in slide.shapes:
            if shape.from_layout:
                continue
            colors = [(r.color, r.text) for r in shape.runs if r.color]
            if shape.fill:
                colors.append((shape.fill, f"fill of '{shape.label}'"))
            for color, where in colors:
                if color not in seen and not _in_palette(color, palette, tol, delta_e):
                    seen.add(color)
                    out.append(
                        finding(
                            ctx,
                            "OVS103",
                            f"#{color} is not in the brand palette",
                            slide.number,
                            clip(where),
                            shapes=[
                                s
                                for s in slide.shapes
                                if not s.from_layout and color in (s.fill, *(r.color for r in s.runs))
                            ],
                        )
                    )
    return out


@rule(
    "OVS201",
    "empty-placeholder",
    "A placeholder left empty",
    "structure",
    default=False,
    explanation="An empty placeholder shows 'Click to add text' to anyone who opens the deck to edit it. "
    "Footer, date and slide-number placeholders are exempt. Off by default: an empty placeholder is not "
    "drawn in a slideshow, so the audience sees nothing wrong.",
)
def empty_placeholder(ctx):
    out = []
    # An empty title is reported once, as a missing title, when that rule is on.
    titles_elsewhere = "OVS204" in ctx.settings.active_codes()
    for slide in ctx.deck.slides:
        for shape in slide.shapes:
            if titles_elsewhere and shape.placeholder in TITLE_PLACEHOLDERS:
                continue
            if shape.placeholder and not shape.quiet_placeholder and shape.kind == "text" and not shape.text.strip():
                out.append(
                    finding(
                        ctx,
                        "OVS201",
                        f"empty {shape.placeholder.lower()} placeholder '{shape.label}'",
                        slide.number,
                        shapes=[shape],
                    )
                )
    return out


SEVERE_DISTORTION = 0.10  # below this a stretch is near the limit of what viewers notice


@rule(
    "OVS202",
    "image-distorted",
    "A picture stretched out of its aspect ratio",
    "structure",
    explanation="Compares the frame's aspect with the visible (cropped) source image's. A small image's "
    "own aspect is only known to the nearest pixel -- a 20-pixel icon's to about 5% -- so distortion "
    "within that rounding is not counted. `max-aspect-distortion` (default 2%) is about the smallest stretch "
    "a viewer can detect in a simple shape (Regan et al. 2006), not a harm threshold; a stretch of 10% or "
    "more is a warning, a smaller one is info.",
)
def image_distorted(ctx):
    out, limit = [], ctx.settings.max_aspect_distortion
    for slide in ctx.deck.slides:
        for shape in slide.shapes:
            if shape.kind != "picture" or not shape.image_size or not shape.box or shape.box.h <= 0:
                continue
            w, h = shape.image_size
            shown = shape.box.w / shape.box.h
            distortion = abs(shown * h / w - 1)
            # The source's true aspect lies anywhere within half a pixel each way; only distortion
            # beyond that range is the frame's.
            low, high = max(w - 0.5, 1e-9) / (h + 0.5), (w + 0.5) / max(h - 0.5, 1e-9)
            beyond = abs(shown / min(max(shown, low), high) - 1)
            if beyond > limit:
                severity = "warning" if beyond >= SEVERE_DISTORTION else "info"
                msg = f"'{shape.label}' is stretched {distortion:.0%} out of shape"
                out.append(finding(ctx, "OVS202", msg, slide.number, severity=severity, shapes=[shape]))
    return out


@rule(
    "OVS203",
    "too-many-words",
    "More words on a slide than an audience will read",
    "structure",
    explanation="A heuristic, not a finding: no study identifies a word count, and 90 words is about 23 "
    "seconds of silent reading at 238 words a minute. Limit: `max-words` (default 90).",
)
def too_many_words(ctx):
    out, limit = [], ctx.settings.max_words
    for slide in ctx.deck.slides:
        if slide.words > limit:
            out.append(finding(ctx, "OVS203", f"{slide.words} words, over {limit}", slide.number))
    return out


def _lists(paragraphs):
    """Each run of sibling bullets -- items at one level under one parent -- as
    (level, items). A paragraph without a bullet ends every open list; a return to
    a shallower level ends the deeper ones."""
    open_lists: dict[int, list] = {}
    for p in paragraphs:
        if not p.bulleted:
            yield from ((lvl, items) for lvl, items in sorted(open_lists.items()))
            open_lists = {}
            continue
        for deeper in sorted(lvl for lvl in open_lists if lvl > p.level):
            yield deeper, open_lists.pop(deeper)
        open_lists.setdefault(p.level, []).append(p)
    yield from ((lvl, items) for lvl, items in sorted(open_lists.items()))


@rule(
    "OVS209",
    "too-many-bullets",
    "A list with more items than an audience will hold",
    "structure",
    explanation="Counts sibling bullets: items at one level under one parent. Kosslyn et al. (2012) found "
    "lists of more than four items in 91% of 140 sampled decks, counting a deck if any slide had one; "
    "the four is a working-memory heuristic the paper does not test. Paragraphs count as bullets when they show "
    "a bullet or a number, stated or inherited from the layout. Limit: `max-bullets` (default 4).",
)
def too_many_bullets(ctx):
    out, limit = [], ctx.settings.max_bullets
    for slide in ctx.deck.slides:
        for shape in slide.shapes:
            if shape.from_layout:
                continue
            for _, items in _lists(shape.paragraphs):
                if len(items) > limit:
                    message = f"{len(items)} bullets in one list in '{shape.label}', over {limit}"
                    out.append(finding(ctx, "OVS209", message, slide.number, clip(items[0].text), shapes=[shape]))
    return out


@rule(
    "OVS211",
    "bullet-depth",
    "Bullets nested deeper than an audience can follow",
    "structure",
    default=False,
    explanation="Kosslyn et al. (2012) found long lists without a hierarchy of at most four items per level in "
    "86% of sampled decks; the paper does not test a depth limit. "
    "Reported once per text frame, at its deepest bullet. Limit: `max-bullet-depth` levels (default 2). "
    "Off by default: no study tests a depth limit.",
)
def bullet_depth(ctx):
    out, limit = [], ctx.settings.max_bullet_depth
    for slide in ctx.deck.slides:
        for shape in slide.shapes:
            if shape.from_layout:
                continue
            deep = [p for p in shape.paragraphs if p.bulleted and p.level + 1 > limit]
            if deep:
                deepest = max(deep, key=lambda p: p.level)
                message = f"bullets nested {deepest.level + 1} levels deep in '{shape.label}', over {limit}"
                out.append(finding(ctx, "OVS211", message, slide.number, clip(deepest.text), shapes=[shape]))
    return out


@rule(
    "OVS301",
    "repeated-layout",
    "Two consecutive slides use the same layout",
    "structure",
    default=False,
    explanation="Off by default: many templates build every slide on one layout. Turn it on for templates "
    "where each slide type has its own.",
)
def repeated_layout(ctx):
    out = []
    slides = ctx.deck.slides
    for prev, cur in zip(slides, slides[1:], strict=False):
        if prev.layout == cur.layout:
            out.append(finding(ctx, "OVS301", f"same layout as slide {prev.number} ('{cur.layout}')", cur.number))
    return out
