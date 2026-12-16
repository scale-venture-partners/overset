"""Render results as human text or JSON."""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

from overset.deck import EMU_PER_PT, Shape
from overset.engine import Result
from overset.rules.base import Finding

_COLOR = {"error": "\033[31m", "warning": "\033[33m", "info": "\033[36m"}
_DIM, _BOLD, _RESET = "\033[2m", "\033[1m", "\033[0m"


def _use_color(stream) -> bool:
    return stream.isatty() and "NO_COLOR" not in os.environ


def render_text(results: list[Result], stream=None, summary: bool = True) -> None:
    stream = stream or sys.stdout
    color = _use_color(stream)
    dim, bold, reset = (_DIM, _BOLD, _RESET) if color else ("", "", "")
    counts: Counter = Counter()
    for result in results:
        for note in result.notes:
            print(f"{dim}{result.path}: {note}{reset}", file=stream)
        for f in result.sorted():
            counts[f.code] += 1
            where = f"slide {f.slide}" if f.slide else "deck"
            conf = f" p={f.confidence:.2f}" if f.confidence is not None else ""
            code = f"{_COLOR.get(f.severity, '')}{f.code}{reset}" if color else f.code
            print(f"{bold}{result.path}{reset}:{where}: {code} {f.message}{dim}{conf}{reset}", file=stream)
            if f.snippet:
                print(f"    {dim}{f.snippet}{reset}", file=stream)
    if summary:
        total = sum(counts.values())
        files = len(results)
        if not total:
            print(f"All clear: {files} deck{'s' if files != 1 else ''} checked.", file=stream)
        else:
            top = ", ".join(f"{c} ×{n}" for c, n in counts.most_common())
            print(
                f"\n{total} finding{'s' if total != 1 else ''} in {files} deck{'s' if files != 1 else ''} ({top}).",
                file=stream,
            )


def _shape_dict(s: Shape, measured: dict) -> dict:
    return {
        "id": s.id,
        "source": s.source,
        "path": s.path,
        "name": s.name,
        "group": s.group,
        "box_pt": s.box and s.box.points(),
        "rotation": s.rotation,
        "text_extent_pt": s.text_extent and s.text_extent.points(),
        "measured": measured,
    }


def finding_dict(f: Finding) -> dict:
    per_shape = f.shape_measured or [{}] * len(f.shapes)
    return {
        "code": f.code,
        "message": f.message,
        "slide": f.slide,
        "label": f"slide {f.slide}" if f.slide else None,
        "severity": f.severity,
        "snippet": f.snippet,
        "confidence": f.confidence,
        "shapes": [_shape_dict(s, m) for s, m in zip(f.shapes, per_shape, strict=True)],
        "measured": f.measured,
    }


def render_json(results: list[Result], stream=None) -> None:
    stream = stream or sys.stdout
    out = []
    for r in results:
        out.append(
            {
                "path": str(r.path),
                "slides": r.slides,
                "slide_width_pt": r.width and round(r.width / EMU_PER_PT, 2),
                "slide_height_pt": r.height and round(r.height / EMU_PER_PT, 2),
                "rendered": r.rendered,
                "skipped": r.skipped,
                "notes": r.notes,
                "findings": [finding_dict(f) for f in r.sorted()],
            }
        )
    json.dump(out, stream, indent=2)
    stream.write("\n")
