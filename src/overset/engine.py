"""Load, render if any active rule needs it, run the rules."""

from __future__ import annotations

import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from overset import decisions
from overset import deck as deck_mod
from overset import package as package_mod
from overset import render as render_mod
from overset.rules.base import REGISTRY, Finding
from overset.rules.render_rules import measure_text_extents
from overset.settings import Settings


@dataclass
class Context:
    deck: deck_mod.Deck
    settings: Settings
    render: render_mod.Render | None = None
    vision_backend: object = None  # a decisions.Backend to use instead of resolving settings.vision_model
    cache: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


@dataclass
class Result:
    path: Path
    findings: list[Finding]
    slides: int
    rendered: bool
    skipped: list[str] = field(default_factory=list)  # codes that could not run, and why
    notes: list[str] = field(default_factory=list)
    width: int | None = None  # slide size, EMU; None if the deck could not be loaded
    height: int | None = None

    def sorted(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: (f.slide or 0, f.code))


def _package_findings(path) -> list[Finding]:
    out = []
    for problem in package_mod.check(path):
        hint = package_mod.fix_hint(problem)
        out.append(Finding("OVS000", problem + (f" -- {hint}" if hint else ""), None, REGISTRY["OVS000"].severity))
    return out


def lint(path: str | Path, settings: Settings, workdir: Path | None = None, vision_backend=None) -> Result:
    codes = settings.active_codes()
    # The package first: a deck PowerPoint would have to repair is a finding, and one
    # python-pptx can't load is reported as that rather than as overset failing.
    package = _package_findings(path) if "OVS000" in codes else []
    try:
        deck = deck_mod.load(path)
    except Exception as e:
        if not package:
            raise
        result = Result(Path(path), package, 0, rendered=False)
        result.notes.append(f"the deck could not be loaded ({type(e).__name__}: {e}), so no other rule ran")
        return result
    result = Result(Path(path), list(package), len(deck.slides), rendered=False, width=deck.width, height=deck.height)
    codes = [c for c in codes if c != "OVS000"]
    if vision_backend is None and any(REGISTRY[c].kind == "vision" for c in codes):
        vision_backend = decisions.resolve(
            settings.vision_model
        )  # before the render, so a missing key stops the run early
    ctx = Context(deck, settings, vision_backend=vision_backend)

    needs_render = [c for c in codes if REGISTRY[c].kind in ("render", "vision")]
    # A render of a private deck is deleted unless the caller asked to keep it.
    scratch = Path(tempfile.mkdtemp(prefix="overset-")) if needs_render and workdir is None else None
    try:
        if needs_render:
            try:
                wants_sheet = any(REGISTRY[c].kind == "vision" for c in codes)
                ctx.render = render_mod.render(
                    deck,
                    scratch or workdir,
                    settings.font_dirs,
                    contact_sheet=wants_sheet,
                    as_powerpoint=settings.render_as == "powerpoint",
                )
                result.rendered = True
                measure_text_extents(ctx)
                result.notes += ctx.render.notes
            except render_mod.RenderError as e:
                # Structure rules still run; the render rules are reported as skipped, not passed.
                result.skipped = needs_render
                result.notes.append(f"render failed, so {', '.join(needs_render)} did not run: {e}")
                codes = [c for c in codes if c not in needs_render]

        for code in codes:
            result.findings += REGISTRY[code].check(ctx)
        result.notes += ctx.notes
    finally:
        if scratch is not None:
            shutil.rmtree(scratch, ignore_errors=True)
    return result
