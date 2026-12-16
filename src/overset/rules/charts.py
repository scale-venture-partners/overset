"""Chart rules (OVS215-OVS218): how a chart's axes and dimensions can mislead. Read from the chart XML."""

from __future__ import annotations

from overset.rules.base import finding, rule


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
        finding(ctx, "OVS216", f"{shape.graphic} '{shape.label}' has its value axis reversed", slide.number)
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
        finding(ctx, "OVS217", f"{shape.graphic} '{shape.label}' is drawn in 3D", slide.number)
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
        finding(ctx, "OVS218", f"{shape.graphic} '{shape.label}' sizes its bubbles by width", slide.number)
        for slide, shape in _charts(ctx)
        if shape.chart.bubble_size_by_width
    ]
