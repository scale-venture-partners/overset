"""Chart rules (OVS215-OVS220): how a chart's axes and dimensions can mislead. Read from the chart XML."""

from __future__ import annotations

from overset import color as colour
from overset.rules.base import finding, rule
from overset.rules.render_rules import contrast_ratio


def _charts(ctx):
    for slide in ctx.deck.slides:
        for shape in slide.shapes:
            if shape.chart is not None and not shape.from_layout:
                yield slide, shape


@rule(
    "OVS215",
    "truncated-value-axis",
    "A bar or column chart whose value axis does not start at zero",
    "structure",
    explanation="Bars encode value by length, so an axis that starts above zero exaggerates differences; "
    "in Pandey et al. (CHI 2015) readers rated the difference between two truncated bars as larger "
    "(2.77 against 1.45 on a 1-5 scale). Reported when a bar or "
    "column chart states an axis minimum above zero. Line and scatter charts are exempt, and an automatic "
    "minimum is not checked.",
)
def truncated_value_axis(ctx):
    return [
        finding(
            ctx,
            "OVS215",
            f"{shape.graphic} '{shape.label}' starts its value axis at {c.value_axis_min:g}",
            slide.number,
            shapes=[shape],
        )
        for slide, shape in _charts(ctx)
        if (c := shape.chart).value_axis_min and c.value_axis_min > 0 and "bar" in c.plots
    ]


@rule(
    "OVS216",
    "inverted-value-axis",
    "A chart whose value axis runs downward",
    "structure",
    explanation="With the axis reversed, a rising line means a falling value. In Pandey et al. (CHI 2015) "
    "79% of 38 readers took the trend backwards, against 2.5% of 40 with a normal axis.",
)
def inverted_value_axis(ctx):
    return [
        finding(
            ctx, "OVS216", f"{shape.graphic} '{shape.label}' has its value axis reversed", slide.number, shapes=[shape]
        )
        for slide, shape in _charts(ctx)
        if shape.chart.value_axis_inverted
    ]


@rule(
    "OVS217",
    "three-d-chart",
    "A chart drawn in three dimensions",
    "structure",
    default=False,
    explanation="Perspective depth cues lowered the accuracy of bar-height judgements in Zacks et al. "
    "(1998), though the penalty shrank with a short delay before answering. Off by default: one study, "
    "and a slight tilt may cost little.",
)
def three_d_chart(ctx):
    return [
        finding(ctx, "OVS217", f"{shape.graphic} '{shape.label}' is drawn in 3D", slide.number, shapes=[shape])
        for slide, shape in _charts(ctx)
        if shape.chart.three_d
    ]


@rule(
    "OVS218",
    "bubble-size-by-width",
    "A bubble chart that scales bubbles by width instead of area",
    "structure",
    default=False,
    explanation="Readers judge a bubble by its area, so scaling width makes a value twice another look four "
    "times as large. Pandey et al. (CHI 2015) found charts that encode quantity by area-as-width more "
    "deceptive than controls. Off by default: one study, about 40 readers per condition.",
)
def bubble_size_by_width(ctx):
    return [
        finding(
            ctx, "OVS218", f"{shape.graphic} '{shape.label}' sizes its bubbles by width", slide.number, shapes=[shape]
        )
        for slide, shape in _charts(ctx)
        if shape.chart.bubble_size_by_width
    ]


@rule(
    "OVS219",
    "low-contrast-graphic",
    "A chart colour too close to the background to see",
    "structure",
    explanation="WCAG 2.2 SC 1.4.11 asks for at least 3:1 between a graphical object that is needed to "
    "understand the content, such as a chart's bars or lines, and the colours next to it. Compares each "
    "series and point colour stated as RGB with the chart's own fill or, failing that, the slide's "
    "background stated as RGB. Colours and backgrounds that come from the theme are not resolved, so a "
    "chart in a themed deck is not checked. Limit: `min-graphic-contrast` (default 3).",
)
def low_contrast_graphic(ctx):
    out, floor = [], ctx.settings.min_graphic_contrast
    for slide, shape in _charts(ctx):
        background = shape.chart.background or slide.background
        if not background:
            continue
        ratios = {c: contrast_ratio(colour.rgb(c), colour.rgb(background)) for c in shape.chart.series_colors}
        weak = {c: r for c, r in ratios.items() if r < floor}
        if weak:
            worst, ratio = min(weak.items(), key=lambda kv: kv[1])
            message = f"{shape.graphic} '{shape.label}': #{worst} is {ratio:.1f}:1 on #{background}, under {floor:g}:1"
            out.append(finding(ctx, "OVS219", message, slide.number, shapes=[shape]))
    return out


@rule(
    "OVS220",
    "colour-only-series",
    "Chart series told apart by colour alone",
    "structure",
    explanation="WCAG 2.2 SC 1.4.1 (Level A) says colour must not be the only visual means of distinguishing "
    "a visual element. Reports a line or scatter chart with two or more series that state no markers, "
    "share one line style and have no data labels. Bar and column charts are not checked, since a legend "
    "and position tell their series apart.",
)
def colour_only_series(ctx):
    return [
        finding(
            ctx,
            "OVS220",
            f"{shape.graphic} '{shape.label}' separates its series by colour alone",
            slide.number,
            shapes=[shape],
        )
        for slide, shape in _charts(ctx)
        if shape.chart.colour_only
    ]
