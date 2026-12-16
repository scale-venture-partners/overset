# Evidence base for overset's rules

Each rule's default is traced to a source and graded here. The detail pages hold
the per-rule reasoning and a bibliography; this page is the summary.

| Page | Rules |
|---|---|
| [Typography and legibility](evidence/typography.md) | OVS101, 102, 105, 106, 107, 111, 112 |
| [Density and structure](evidence/density.md) | OVS007, 008, 203, 209, 210, 211, 301 |
| [Colour and accessibility](evidence/color-accessibility.md) | OVS009, 103, 104, 107-110, 204-208, 212 |
| [Layout, charts and datasets](evidence/layout.md) | OVS001-006, 201, 202, and the corpus citations |

## Method

Every source was opened and its title, authors, year and venue checked against
the page, and the specific finding read there. Sources that could not be opened,
or that did not say what a secondary source claimed, were dropped. Where only an
abstract was available the detail page says so.

Grades:

- **strong**: replicated experiments, meta-analyses, or a normative standard in the right domain.
- **moderate**: a single controlled experiment, or a large systematic coding study.
- **weak**: a rule of thumb, a small study, an unreplicated preprint, or a domain mismatch.
- **none**: no source found that tests the rule or its threshold.

Verdicts describe the *default*, not the idea behind it. A rule can rest on a
sound principle and still have a threshold nobody has tested.

## Main conclusions

- **Normative standards carry the strongest rules.** Contrast (OVS104), alt text
  (OVS206) and table headers (OVS207) trace to WCAG 2.2 and Microsoft's
  Accessibility Checker.
- **The density rules (OVS203, 209, 210, 211) have no tested thresholds.** The
  numbers come from Kosslyn et al. (2012), a prevalence study: it counts how
  often the authors' own checklist is broken across 140 decks, with a deck
  counted if any one slide breaks a rule. It never tests whether breaking a rule
  harms an audience.
- **Several docstring figures misstate that paper.** See
  [typography.md](evidence/typography.md#0-cross-cutting-warnings-read-first).
- **10 pt is a screen floor, not a projection size.** See below.
- **Most style and layout rules are off by default, and that matches the
  evidence.** Nothing supports their thresholds.

## Rule by rule

"Default" is the shipped state. "Recommend" is what the evidence supports; the
changes are tracked as separate issues.

| Rule | Default | Grade | Verdict on the default | Recommend |
|---|---|---|---|---|
| <a id="ovs101"></a>OVS101 text-too-small (10 pt) | on | strong framework, moderate threshold | supported for personal-screen reading only | keep as a floor; add a viewing-distance profile |
| <a id="ovs102"></a>OVS102 off-brand-font | opt-in | n/a | policy rule, no research needed | keep opt-in |
| <a id="ovs103"></a>OVS103 off-palette-color | opt-in | n/a | policy rule | keep opt-in |
| <a id="ovs104"></a>OVS104 low-contrast (4.5:1, 3:1) | on | strong | supported (WCAG 1.4.3, Section 508) | keep |
| <a id="ovs105"></a>OVS105 too-many-font-families (2) | off | none | not supported | keep off |
| <a id="ovs106"></a>OVS106 emphasis-overuse | on | weak to moderate | partly supported; bold/italic and the 10-word cut untested | keep, low severity |
| <a id="ovs107"></a>OVS107 underline-not-link | off | weak | web convention only | info level |
| <a id="ovs108"></a>OVS108 too-many-colors (6) | off | none | not supported; rank-eval points the other way | keep off or remove |
| <a id="ovs109"></a>OVS109 saturated-blue-text | off | weak | prevalence count only | lower severity |
| <a id="ovs110"></a>OVS110 red-blue-adjacent | off | weak | prevalence count plus chromostereopsis theory | lower severity |
| <a id="ovs111"></a>OVS111 weak-title-hierarchy (1.0) | off | moderate principle, no threshold | a logical minimum only | keep off |
| <a id="ovs112"></a>OVS112 off-style-slide | off | none | no source for the tolerances | keep off |
| <a id="ovs113"></a>OVS113 tight-tracking | off | weak to moderate | Arditi & Cho 2005 (6 readers) tested added spacing only | keep off |
| <a id="ovs114"></a>OVS114 line-spacing-extremes | off | weak | Rello 2016: only the extremes impaired readability, marginally | keep off |
| <a id="ovs203"></a>OVS203 too-many-words (90) | on | weak | no evidence for 90; about 23 s of reading | label as a heuristic; reading-time measure |
| <a id="ovs209"></a>OVS209 too-many-bullets (4) | on | weak | memory research, not slide lists | loosen or keep as heuristic |
| <a id="ovs210"></a>OVS210 long-bullet (2 lines) | on | weak | direction supported, threshold untested | keep as heuristic |
| <a id="ovs211"></a>OVS211 bullet-depth (2) | off | none | no study tests a depth limit | keep off |
| <a id="ovs301"></a>OVS301 repeated-layout | off | none | literature favours consistency | remove or keep off |
| <a id="ovs007"></a>OVS007 crowded-slide | off | none | corpus percentile | keep off |
| <a id="ovs008"></a>OVS008 cluttered-slide | off | weak | metric defensible, threshold untested | keep off |
| <a id="ovs009"></a>OVS009 busy-behind-text | off | moderate principle, none for metric | edge density unvalidated | keep off |
| <a id="ovs204"></a>OVS204 missing-slide-title | on | moderate | Microsoft checker plus WCAG 2.4.6 by analogy | keep |
| <a id="ovs205"></a>OVS205 duplicate-slide-title | on | weak | nothing says titles must be unique | info level |
| <a id="ovs206"></a>OVS206 missing-alt-text | on | strong | WCAG 1.1.1, Microsoft checker | keep |
| <a id="ovs207"></a>OVS207 table-without-header | on | strong | WCAG 1.3.1, Microsoft checker | keep |
| <a id="ovs208"></a>OVS208 default-section-name | on | weak | vendor advice only | info level |
| <a id="ovs212"></a>OVS212 reading-order | on | moderate principle | cutoff unvalidated, conservative | keep |
| <a id="ovs213"></a>OVS213 missing-document-title | on | moderate | WCAG 2.2 SC 2.4.2 and Section 508 apply to the document title | keep |
| <a id="ovs214"></a>OVS214 merged-table-cells | on | moderate | Microsoft's checker warns on merged or split cells | keep |
| <a id="ovs215"></a>OVS215 truncated-value-axis | on | moderate | Pandey 2015 and Correll 2020: truncation exaggerates the difference | keep |
| <a id="ovs216"></a>OVS216 inverted-value-axis | on | moderate | Pandey 2015: 79% of 38 readers took the trend backwards | keep |
| <a id="ovs217"></a>OVS217 three-d-chart | off | weak | Zacks 1998: a small accuracy cost that shrinks with a delay | keep off |
| <a id="ovs218"></a>OVS218 bubble-size-by-width | off | weak to moderate | Pandey 2015, about 40 readers per condition | keep off |
| <a id="ovs219"></a>OVS219 low-contrast-graphic | on | strong | WCAG 2.2 SC 1.4.11 (Level AA, 3:1); only colours stated as RGB are checked | keep |
| <a id="ovs220"></a>OVS220 colour-only-series | on | strong principle, weak detection | WCAG 2.2 SC 1.4.1 (Level A); detection covers only clear cases | keep |
| <a id="ovs221"></a>OVS221 auto-advancing-slide | on | moderate | WCAG 2.2 SC 2.2.1 (Level A), by analogy to a time limit | keep |
| <a id="ovs222"></a>OVS222 looping-animation | on | moderate | WCAG 2.2 SC 2.2.2 (Level A) | keep |
| <a id="ovs005"></a>OVS005 misaligned (4 pt) | on | none | pragmatic floor; no study ties it to harm | on by maintainer decision; calibrate against labels |
| <a id="ovs006"></a>OVS006 unbalanced-layout (0.05) | off | weak | combined balance uncorrelated with human ratings | keep off; prefer horizontal-only |
| <a id="ovs202"></a>OVS202 image-distorted (2%) | on | weak | a detection floor, not a harm threshold | tier by severity |
| <a id="ovs201"></a>OVS201 empty-placeholder | off | none | harm is edit-time clutter only | info level or remove |
| <a id="ovs001"></a><a id="ovs002"></a><a id="ovs003"></a><a id="ovs004"></a>OVS001 / 002 / 004 / 003 | on | n/a | objective defects | keep; validate by precision |

## Viewing distance and OVS101

Legibility depends on visual angle, so a point size means something only for a
viewing distance. With `k` the viewing distance in slide heights, and x-height at
0.46 of the em:

| k | situation | Legge (0.2 deg) | DISCAS (0.286 deg) |
|---|---|---|---|
| 2.0 | monitor at arm's length | 8.2 pt | 11.7 pt |
| 2.5 | laptop, full screen | 10.2 pt | 14.7 pt |
| 4.0 | small meeting room | 16.4 pt | 23.5 pt |
| 6.0 | farthest viewer in a room | 24.6 pt | 35.2 pt |

10 pt text passes the Legge criterion out to k = 2.4 and the DISCAS one out to
k = 1.7. Rello et al. (CHI 2016, n = 104) found reading improved up to 18 pt on
screen. `scripts/legibility_calc.py` regenerates the table and takes the same
assumptions: a 7.5 in slide and the Karow x-height fraction.

## Limitations

- The AVIXA DISCAS standard (ANSI/AVIXA V202.01) is paywalled. Its formula is
  cited from an AVIXA training deck, a secondary source. ISO 9241-303 is cited
  the same way.
- Ngo, Teo and Byrne (2003) is paywalled. That balance is one of its 14 measures
  is confirmed, but overset's exact formula, and the README's "alignment lines"
  description, could not be checked against the paper.
- Several sources were read to abstract depth only; each detail page marks which.
- Several automated-assessment sources are preprints on small test sets.
- Kosslyn et al. (2012) supports prevalence claims only. Wherever this repo
  quotes it, the quote is of how often decks break the authors' rule.
