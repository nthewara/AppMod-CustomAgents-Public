"""Render the application assessment report and plan on a page (Markdown + offline HTML) from JSON.

Standard library only. Reads `assessment-report.json` plus the plan on a page, scorecard and
AI-usage ledger it references, and writes the four presentation files named in their
`artifacts` blocks. Every chart is a static inline SVG (or plain HTML/CSS) generated from the
data: no scripts, no external resources, and the restrictive content-security policy stays.
Branding (colours, masthead text, language) comes from a theme in `assets/themes/`, chosen with
`--theme` or the workspace's `.github/assessment-report-config.json`; the default is `neutral`.

Scorecard ratings are drawn on ordinal rings (Weak / Adequate / Strong) for display only. No
area, total, average or numeric readiness score is ever computed or shown.
"""

from __future__ import annotations

import argparse
from datetime import date
from html import escape, unescape
import json
import os
import re
from pathlib import Path
from string import Template
import sys
import textwrap
from typing import Any
from math import cos, pi, sin

Record = dict[str, Any]
CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
SECTIONS = [
    ("executive-summary", "1. What the application does", "Summary"),
    ("current-state", "2. Where it is now", "Today"),
    ("target-gap", "3. The gap to the target", "Gap"),
    ("pathway", "4. The recommended path", "Pathway"),
    ("inaction-risk", "5. Risk of leaving it as it is", "Risks"),
    ("security-data", "6. Security and data", "Security"),
    ("scorecard", "7. Assessment scorecard", "Scorecard"),
    ("effort", "8. Effort and skills", "Effort"),
    ("consumption", "9. AI used for this assessment", "AI use"),
    ("next-step", "10. Next step", "Next step"),
]
RATINGS = ["strong", "adequate", "weak", "not-assessed"]
RATING_LABEL = {"strong": "Strong", "adequate": "Adequate", "weak": "Weak", "not-assessed": "Not assessed"}
# Display-only ring positions for the radar; never summed, averaged or shown as numbers.
RATING_RING = {"weak": 1, "adequate": 2, "strong": 3}
STAGES = ["inventoried", "reconciled", "brief-confirmed", "options-assessed", "reviewed", "plan-ready"]
STAGE_LABEL = {
    "inventoried": "Inventoried", "reconciled": "Evidence reconciled", "brief-confirmed": "Brief confirmed",
    "options-assessed": "Options assessed", "reviewed": "Reviewed", "plan-ready": "Plan ready",
}
DISPOSITIONS = ["Retain", "Rehost", "Replatform", "Refactor", "Re-architect", "Rebuild", "Retire"]
SIZE_LABEL = {"small": "Small", "medium": "Medium", "large": "Large", "unknown": "Size unknown"}
BANDS = ["S", "M", "L", "XL"]
PROVENANCE_LABEL = {
    "observed": "Seen in the code", "reported": "From a scan or report",
    "inferred-agency-to-confirm": "Agency to confirm", "agency-confirmed": "Confirmed by the agency",
}
INPUT_TYPES = [("decision", "Decisions"), ("information", "Information to supply"),
               ("confirmation", "Confirmations"), ("access", "Access to provide")]
AVAILABILITY = [("scarce", "Scarce"), ("specialist", "Specialist"), ("common", "Common")]


def e(value: Any) -> str:
    return escape("" if value is None else str(value), quote=True)


def wrap(text: str, width: int, max_lines: int | None = None) -> list[str]:
    lines = textwrap.wrap(str(text), width) or [""]
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" ,;:") + "…"
    return lines


def svg_text(x: float, y: float, lines: list[str], cls: str = "", anchor: str = "start", step: float = 15) -> str:
    spans = "".join(
        f'<tspan x="{x:.1f}" dy="{0 if index == 0 else step}">{e(line)}</tspan>' for index, line in enumerate(lines)
    )
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{spans}</text>'


def svg(view_w: float, view_h: float, title: str, desc: str, body: str, cls: str = "") -> str:
    return (
        f'<svg class="chart {cls}" viewBox="0 0 {view_w:.0f} {view_h:.0f}" role="img" '
        f'xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid meet">'
        f"<title>{e(title)}</title><desc>{e(desc)}</desc>{body}</svg>"
    )


def credits(value: float | None) -> str:
    return "not recorded" if value is None else f"{value:,.2f}"


def per_unit(value: float | None) -> str:
    return "not available" if value is None else f"{value:,.6f}".rstrip("0").rstrip(".")


# --------------------------------------------------------------------------- visuals

def stage_tracker_svg(stage: str | None, compact: bool = False) -> str:
    current = STAGES.index(stage) if stage in STAGES else -1
    done = [STAGE_LABEL[s] for s in STAGES[:current]]
    todo = [STAGE_LABEL[s] for s in STAGES[current + 1:]]
    where = f"Stage {current + 1} of {len(STAGES)}: {STAGE_LABEL[stage]}." if current >= 0 else "Stage not recorded."
    desc = f"{where} Done: {', '.join(done) or 'none'}. Still to come: {', '.join(todo) or 'none'}."
    gap, y = (40, 14) if compact else (110, 46)
    x0 = 10 if compact else 55
    parts = []
    for index in range(len(STAGES) - 1):
        state = "done" if index < current else "todo"
        parts.append(f'<line class="trk-line {state}" x1="{x0 + index * gap}" y1="{y}" x2="{x0 + (index + 1) * gap}" y2="{y}"/>')
    for index, name in enumerate(STAGES):
        cx = x0 + index * gap
        state = "done" if index < current else "current" if index == current else "todo"
        radius = (6 if index == current else 4.5) if compact else (13 if index == current else 10)
        if state == "current" and not compact:
            parts.append(f'<circle class="trk-halo" cx="{cx}" cy="{y}" r="19"/>')
        parts.append(f'<circle class="trk-dot {state}" cx="{cx}" cy="{y}" r="{radius}"/>')
        if not compact:
            mark = "✓" if state == "done" else str(index + 1)
            parts.append(svg_text(cx, y + 4.5, [mark], f"trk-num {state}", "middle"))
            parts.append(svg_text(cx, y + 36, wrap(STAGE_LABEL[name], 12), f"trk-label {state}", "middle", 14))
    if current >= 0 and not compact:
        parts.append(svg_text(x0 + current * gap, 14, ["We are here"], "trk-here", "middle"))
    width, height = ((x0 * 2 + gap * 5), 28) if compact else (660, 106)
    return svg(width, height, "Where this assessment is in the process", desc, "".join(parts), "tracker mini" if compact else "tracker")


def radar_svg(dimensions: list[Record], compact: bool = False) -> str:
    """Ordinal radar: rings are Weak/Adequate/Strong; no area or numeric score is drawn."""
    count = len(dimensions)
    if compact:
        cx = cy = 60
        radius, size = 46, (120, 120)
    else:
        cx, cy, radius, size = 300, 232, 132, (600, 470)
    parts = []
    for ring in (1, 2, 3):
        r = radius * ring / 3
        cls = "ring ready" if ring == 2 else "ring"
        parts.append(f'<circle class="{cls}" cx="{cx}" cy="{cy}" r="{r:.1f}"/>')
    angles = [-pi / 2 + index * 2 * pi / count for index in range(count)]
    for angle in angles:
        parts.append(f'<line class="spoke" x1="{cx}" y1="{cy}" x2="{cx + radius * cos(angle):.1f}" y2="{cy + radius * sin(angle):.1f}"/>')
    if not compact:
        label_angle = -pi / 2 + pi / count
        for ring, text in ((1, "Weak"), (2, "Adequate: ready line"), (3, "Strong")):
            r = radius * ring / 3
            parts.append(svg_text(cx + r * cos(label_angle) + 4, cy + r * sin(label_angle) - 3, [text], "ring-label"))
    for dimension, angle in zip(dimensions, angles):
        rating = dimension["rating"]
        if rating in RATING_RING:
            r = radius * RATING_RING[rating] / 3
            x, y = cx + r * cos(angle), cy + r * sin(angle)
            parts.append(f'<line class="stem {rating}" x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}"/>')
            parts.append(f'<circle class="mark {rating}" cx="{x:.1f}" cy="{y:.1f}" r="{4 if compact else 8}"/>')
        else:
            r = 7 if compact else 14
            x, y = cx + r * cos(angle), cy + r * sin(angle)
            parts.append(f'<circle class="mark not-assessed" cx="{x:.1f}" cy="{y:.1f}" r="{3 if compact else 6}"/>')
        if not compact:
            lx, ly = cx + (radius + 20) * cos(angle), cy + (radius + 20) * sin(angle)
            anchor = "start" if cos(angle) > 0.3 else "end" if cos(angle) < -0.3 else "middle"
            lines = wrap(dimension["name"], 18)
            block = len(lines) + 1
            top = ly - block * 15 + 10 if sin(angle) < -0.5 else ly + 12 if sin(angle) > 0.5 else ly - (block * 15) / 2 + 11
            parts.append(svg_text(lx, top, lines, "dim-label", anchor))
            parts.append(svg_text(lx, top + len(lines) * 15, [RATING_LABEL[rating]], f"dim-rating {rating}", anchor))
    desc = "; ".join(f"{d['name']}: {RATING_LABEL[d['rating']]}" for d in dimensions)
    desc += ". Rings show Weak, Adequate and Strong; the dashed Adequate ring is the ready line. Not assessed sits hollow at the centre."
    return svg(*size, "Assessment scorecard radar", desc, "".join(parts), "radar compact" if compact else "radar")


def rating_strip(dimensions: list[Record]) -> str:
    tiles = "".join(
        f'<li class="tile {d["rating"]}"><span class="tile-name">{e(d["name"])}</span>'
        f'<span class="tile-rating">{e(RATING_LABEL[d["rating"]])}</span></li>' for d in dimensions
    )
    return f'<ul class="tiles" aria-label="Scorecard ratings">{tiles}</ul>'


ALIGNMENT_LABEL = {"not-aligned": "Not aligned", "partly-aligned": "Partly aligned", "aligned": "Aligned",
                   "not-assessed": "Not yet assessed"}
ALIGNMENT_PILL = {"aligned": "ok", "partly-aligned": "soon", "not-aligned": "ended", "not-assessed": "neutral"}
ALIGNMENT_SECTION = ("scorecard", "7. Best-practice alignment", "Best practice")


def sections_for(scorecard: Record) -> list[tuple[str, str, str]]:
    """Reports with a best-practice alignment block lead section 7 with it; older runs keep the confidence scorecard."""
    if not scorecard.get("practiceAlignment"):
        return SECTIONS
    return [ALIGNMENT_SECTION if sid == "scorecard" else (sid, title, label) for sid, title, label in SECTIONS]


def target_name(alignment: Record) -> str:
    return f"{alignment['targetOptionId']}{' (conditional)' if alignment['targetConditional'] else ''}"


def alignment_svg(alignment: Record) -> str:
    """Today (dot) and expected under the preferred option (ring) per dimension; ordinal columns, never a score."""
    dims, has_target = alignment["dimensions"], alignment["targetOptionId"] is not None
    cols = {"not-aligned": 420, "partly-aligned": 560, "aligned": 700, "not-assessed": 846}
    top, row = 74, 40
    height = top + row * len(dims) - 4
    parts = [f'<circle class="al-today" cx="8" cy="14" r="7"/>', svg_text(22, 19, ["Today"], "legend")]
    if has_target:
        parts += [f'<circle class="al-target" cx="104" cy="14" r="10"/>',
                  svg_text(122, 19, [f"Expected under {target_name(alignment)}"], "legend")]
    for key, x in cols.items():
        parts.append(f'<rect class="al-band {key}" x="{x - 64}" y="{top - 24}" width="128" height="{row * len(dims) + 4}"/>')
        parts.append(svg_text(x, top - 32, [ALIGNMENT_LABEL[key]], f"al-col {key}", "middle"))
    desc = []
    for index, dim in enumerate(dims):
        y = top + index * row
        parts.append(svg_text(0, y + 5, wrap(dim["name"], 44, 1), "row-label"))
        today = cols[dim["current"]]
        target = cols[dim["target"]] if has_target else None
        rated = has_target and "not-assessed" not in (dim["current"], dim["target"])
        if rated and target != today:
            step = 1 if target > today else -1
            parts.append(f'<line class="al-arrow" x1="{today + 10 * step}" y1="{y}" x2="{target - 16 * step}" y2="{y}"/>')
            tip = target - 13 * step
            parts.append(f'<polygon class="al-tip" points="{tip - 8 * step},{y - 6} {tip},{y} {tip - 8 * step},{y + 6}"/>')
        parts.append(f'<circle class="al-today" cx="{today}" cy="{y}" r="7"/>')
        if target is not None:
            parts.append(f'<circle class="al-target" cx="{target}" cy="{y}" r="12"/>')
        text = f"{dim['name']}: today {ALIGNMENT_LABEL[dim['current']].lower()}"
        if has_target:
            text += f", expected under {alignment['targetOptionId']} {ALIGNMENT_LABEL[dim['target']].lower()}"
        desc.append(text)
    return svg(916, height, "Best-practice alignment today and under the preferred option", "; ".join(desc) + ".",
               "".join(parts), "alignment")


def alignment_mini_svg(dimensions: list[Record]) -> str:
    cells = "".join(f'<rect class="al-cell {d["current"]}" x="{i * 22 + 1}" y="1" width="18" height="18"/>' for i, d in enumerate(dimensions))
    desc = "; ".join(f"{d['name']}: {ALIGNMENT_LABEL[d['current']]}" for d in dimensions) + "."
    return svg(len(dimensions) * 22, 20, "Best-practice alignment today", desc, cells, "mini-strip")


def alignment_tally(dimensions: list[Record], key: str, label: str) -> str:
    counts = {rating: sum(1 for d in dimensions if d[key] == rating) for rating in ALIGNMENT_LABEL}
    pills = "".join(f"<li>{pill(f'{ALIGNMENT_LABEL[r]}: {n}', ALIGNMENT_PILL[r])}</li>" for r, n in counts.items() if n)
    return f'<ul class="tally"><li>{e(label)}</li>{pills}</ul>'


def frameworks_html(alignment: Record) -> str:
    items = "".join(
        f'<li><a href="{e(f["reference"])}">{e(f["name"])}</a><span class="fw-version">{e(f["version"])}</span><p>{e(f["covers"])}</p></li>'
        for f in alignment["frameworks"]
    )
    return f'<ul class="frameworks" aria-label="Frameworks used">{items}</ul>'


def support_timeline_svg(risks: list[Record], today: date) -> str:
    dated = sorted((r for r in risks if r.get("supportEnd")), key=lambda r: r["supportEnd"])
    if not dated:
        return ""
    ends = [date.fromisoformat(r["supportEnd"]) for r in dated]
    start = date(min(ends).year, 1, 1)
    finish = date(max(max(ends).year, today.year) + 1, 1, 1)
    x0, x1, top, row = 330, 900, 40, 52
    span = (finish - start).days

    def x_of(day: date) -> float:
        return x0 + (x1 - x0) * (day - start).days / span

    height = top + row * len(dated) + 20
    parts = []
    years = range(start.year, finish.year + 1)
    step = 1 if len(years) <= 8 else 2
    for year in years:
        x = x_of(date(year, 1, 1))
        parts.append(f'<line class="grid" x1="{x:.1f}" y1="{top - 8}" x2="{x:.1f}" y2="{height - 18}"/>')
        if (year - start.year) % step == 0:
            parts.append(svg_text(x, top - 14, [str(year)], "axis", "middle"))
    tx = x_of(today)
    parts.append(f'<line class="today" x1="{tx:.1f}" y1="{top - 8}" x2="{tx:.1f}" y2="{height - 12}"/>')
    parts.append(svg_text(tx - 4, height - 2, [f"Report date {today.isoformat()}"], "today-label", "end"))
    lines_desc = []
    for index, (risk, end) in enumerate(zip(dated, ends)):
        y = top + index * row + 18
        days_left = (end - today).days
        status = "ended" if days_left < 0 else "soon" if days_left <= 365 else "ok"
        word = {"ended": "Support ended", "soon": "Support ends soon", "ok": "Supported until"}[status]
        parts.append(svg_text(0, y - 4, [risk["id"]], "row-id"))
        parts.append(svg_text(70, y - 4, wrap(risk["title"], 38, 1), "row-label"))
        parts.append(svg_text(70, y + 13, [f"{word} {risk['supportEnd']}"], f"row-status {status}"))
        x = x_of(end)
        if status == "ended":
            parts.append(f'<rect class="overdue" x="{x:.1f}" y="{y - 6}" width="{max(tx - x, 2):.1f}" height="12" rx="3"/>')
        parts.append(f'<circle class="dot {status}" cx="{x:.1f}" cy="{y}" r="7"/>')
        lines_desc.append(f"{risk['id']} {word.lower()} {risk['supportEnd']}")
    desc = "; ".join(lines_desc) + f". Report date {today.isoformat()}."
    return svg(920, height, "When vendor support ends", desc, "".join(parts), "timeline")


def gap_chart_svg(gaps: list[Record]) -> str:
    length = {"small": 120, "medium": 240, "large": 380, "unknown": 380}
    x0, row, top = 330, 40, 44
    height = top + row * len(gaps)
    parts = [
        f'<circle class="g-today" cx="{x0}" cy="14" r="6"/>', svg_text(x0 + 12, 19, ["Today"], "legend"),
        f'<circle class="g-target" cx="{x0 + 90}" cy="14" r="6"/>', svg_text(x0 + 102, 19, ["Target"], "legend"),
        svg_text(x0 + 170, 19, ["Longer arrow = bigger gap"], "legend muted"),
    ]
    desc = []
    for index, gap in enumerate(gaps):
        y = top + index * row + 8
        size = gap["size"]
        end = x0 + length[size]
        parts.append(svg_text(0, y + 5, [gap["id"]], "row-id"))
        parts.append(svg_text(70, y + 5, wrap(gap["area"], 34, 1), "row-label"))
        parts.append(f'<line class="g-arrow {size}" x1="{x0}" y1="{y}" x2="{end - 12}" y2="{y}"/>')
        parts.append(f'<polygon class="g-head {size}" points="{end - 14},{y - 7} {end - 2},{y} {end - 14},{y + 7}"/>')
        parts.append(f'<circle class="g-today" cx="{x0}" cy="{y}" r="6"/>')
        parts.append(f'<circle class="g-target" cx="{end + 6}" cy="{y}" r="6"/>')
        parts.append(svg_text(end + 22, y + 5, [SIZE_LABEL[size]], f"g-size {size}"))
        desc.append(f"{gap['id']} {gap['area']}: {SIZE_LABEL[size].lower()}")
    return svg(880, height, "Size of each gap between today and the target", "; ".join(desc) + ".", "".join(parts), "gapchart")


def effort_svg(options: list[Record], preferred: str | None) -> str:
    row, top = 50, 10
    height = top + row * len(options)
    parts, desc = [], []
    for index, option in enumerate(options):
        y = top + index * row
        is_pref = option["optionId"] == preferred
        parts.append(svg_text(0, y + 22, [option["optionId"]], "row-id"))
        parts.append(svg_text(46, y + 22, ["preferred" if is_pref else "alternative"], "row-label muted"))
        band = option["band"]
        for slot, name in enumerate(BANDS):
            x = 160 + slot * 104
            state = "withheld" if band == "withheld" else "on" if name == band else "off"
            parts.append(f'<rect class="band {state}" x="{x}" y="{y + 4}" width="96" height="30" rx="6"/>')
            parts.append(svg_text(x + 48, y + 24, [name], f"band-text {state}", "middle"))
        status = "Withheld: not enough evidence to size" if band == "withheld" else f"Band {band}"
        parts.append(svg_text(586, y + 24, [status], "band-status " + ("withheld" if band == "withheld" else "on")))
        desc.append(f"{option['optionId']}: {status}")
    return svg(900, height, "Effort band by option (S, M, L, XL)", "; ".join(desc) + ".", "".join(parts), "effort")


def credits_svg(ledger: Record | None, consumption: Record) -> str:
    if ledger:
        rows = [(s["role"], s["status"], s["totals"]["aiCredits"] if s["totals"] else None) for s in ledger["sessions"]]
    else:
        rows = [("Measured sessions", "recorded", consumption["aiCredits"])]
    measured = [value for _, _, value in rows if value is not None]
    peak = max(measured, default=0) or 1
    x0, x1, row, top = 340, 760, 60, 8
    height = top + row * len(rows)
    parts, desc = [], []
    for index, (role, status, value) in enumerate(rows):
        y = top + index * row
        parts.append(svg_text(0, y + 14, wrap(role, 46, 3), "row-label", step=15))
        if value is None:
            width = (x1 - x0) * 0.35
            parts.append(f'<rect class="ghost" x="{x0}" y="{y + 6}" width="{width:.1f}" height="24" rx="5"/>')
            parts.append(svg_text(x0 + 10, y + 23, ["Not recorded"], "ghost-text"))
            desc.append(f"{role}: not recorded")
        else:
            width = max((x1 - x0) * value / peak, 3)
            parts.append(f'<rect class="bar {status}" x="{x0}" y="{y + 6}" width="{width:.1f}" height="24" rx="5"/>')
            note = " (snapshot)" if status == "in-progress" else ""
            parts.append(svg_text(x0 + width + 8, y + 23, [f"{credits(value)}{note}"], "bar-value"))
            desc.append(f"{role}: {credits(value)} AI credits{note}")
    return svg(940, height, "AI credits by work session", "; ".join(desc) + ".", "".join(parts), "credits")


# --------------------------------------------------------------------------- HTML pieces

STYLE_TEMPLATE = """/* ${comment} */
:root { color-scheme: light dark; --wrap: 1200px;
  --page: #ffffff; --surface: #ffffff; --surface-alt: #f5f5f5; --hero: #f5f5f5; --zebra: #fafafa;
  --text: #4d4d4d; --heading: #1a1a1a; --muted: #6b6b6b; --line: #d1d1d1; --line-strong: #a6a6a6; --grid: #e6e6e6;
  --brand: ${light_brand}; --brand-hover: ${light_brand_hover}; --brand-focus: ${light_brand_focus}; --on-brand: ${light_on_brand};
  --charcoal: ${light_charcoal}; --on-charcoal: ${light_on_charcoal}; --charcoal-text: ${light_charcoal_text};
  --accent: ${light_accent}; --accent-2: ${light_accent_2}; --on-accent: ${light_on_accent}; --accent-soft: ${light_accent_soft};
  --strong: #2e6b26; --strong-bg: #e8f2e3; --strong-mark: #3d8b33;
  --adequate: #7a4f00; --adequate-bg: #fbefd5; --amber: #7a4f00; --amber-bg: #fdf3e1; --amber-mark: #e09600;
  --weak: #a3201b; --weak-bg: #fbe4df; --red: #a3201b; --red-bg: #fbe4df;
  --na: #5f6368; --na-bg: #eeeeee; }
@media (prefers-color-scheme: dark) {
  :root { --page: #121212; --surface: #1e1e1e; --surface-alt: #2a2a2a; --hero: #1e1e1e; --zebra: #222222;
    --text: #cfcfcf; --heading: #f0f0f0; --muted: #9a9a9a; --line: #444444; --line-strong: #666666; --grid: #333333;
    --brand: ${dark_brand}; --brand-hover: ${dark_brand_hover}; --brand-focus: ${dark_brand_focus}; --on-brand: ${dark_on_brand};
    --charcoal: ${dark_charcoal}; --charcoal-text: ${dark_charcoal_text};
    --accent: ${dark_accent}; --accent-2: ${dark_accent_2}; --on-accent: ${dark_on_accent}; --accent-soft: ${dark_accent_soft};
    --strong: #8fd18a; --strong-bg: #1d2e1b; --strong-mark: #6cc065;
    --adequate: #f2c46b; --adequate-bg: #33290f; --amber: #f2c46b; --amber-bg: #33290f; --amber-mark: #e0a030;
    --weak: #ff8f85; --weak-bg: #3a1d1a; --red: #ff8f85; --red-bg: #3a1d1a; --na: #b0b4ba; --na-bg: #2a2a2a; }
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body { margin: 0; color: var(--text); background: var(--page); font-family: ${font_family};
  font-weight: 300; line-height: 1.6; font-size: 1rem; }
strong, b, th { font-weight: 700; }
h1, h2, h3, h4 { color: var(--heading); line-height: 1.25; }
a { color: var(--text); font-weight: 500; text-decoration: underline; text-decoration-thickness: 1px; text-underline-offset: .18em; transition: color .2s; }
a:hover { color: var(--brand); }
:focus-visible { outline: 3px solid var(--brand-focus); outline-offset: 2px; }
.skip { position: absolute; left: 1rem; top: -5rem; padding: .8rem 1rem; background: var(--brand); color: var(--on-brand); z-index: 30; }
.skip:focus { top: 1rem; }
.sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }

/* chrome: masthead bar, page hero, breadcrumb, section bar, footer */
.govbar { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; background: var(--charcoal); color: var(--on-charcoal);
  padding: 1rem max(1.2rem, calc((100vw - var(--wrap)) / 2)); }
.govbar-mark { width: 6px; align-self: stretch; min-height: 2.6rem; background: var(--brand); }
.govbar-name { display: flex; flex-direction: column; line-height: 1.2; }
.govbar-name strong { font-size: 1.35rem; font-weight: 700; letter-spacing: -.01em; color: #fff; }
.govbar-name span { font-size: .95rem; color: var(--charcoal-text); }
.govbar a { margin-left: auto; color: #fff; font-size: .95rem; }
.govbar a:hover { color: #fff; text-decoration-thickness: 3px; text-decoration-color: var(--brand); }
body > header { background: var(--hero); color: var(--text); border-bottom: 1px solid var(--line); border-top: 0;
  padding: 2.5rem max(1.2rem, calc((100vw - var(--wrap)) / 2)) 2.75rem; }
body > header h1 { color: var(--heading); font-family: inherit; font-weight: 900; font-size: clamp(2rem, 4.2vw, 2.75rem);
  line-height: 1.12; letter-spacing: -.015em; margin: .6rem 0 1rem; overflow-wrap: anywhere; }
body > header a { color: var(--heading); }
.eyebrow { font-size: .9rem; font-weight: 500; color: var(--heading); letter-spacing: 0; text-transform: none; }
.breadcrumb ol { list-style: none; display: flex; flex-wrap: wrap; gap: .25rem .55rem; margin: 0; padding: 0; font-size: .9rem; font-weight: 500; color: var(--heading); }
.breadcrumb li + li::before { content: "›"; margin-right: .55rem; color: var(--muted); font-weight: 700; }
.lede, body > header > p:not(.meta):not(.metadata) { font-size: clamp(1.1rem, 1.9vw, 1.45rem); font-weight: 300; line-height: 1.55;
  max-width: 72ch; margin: 0 0 1rem; color: var(--text); }
.meta, .metadata { font-size: .95rem; font-weight: 500; color: var(--heading); margin: 0; overflow-wrap: anywhere; }
.meta code, .metadata code { background: var(--surface); color: var(--heading); border: 1px solid var(--line); }
nav.toc { position: sticky; top: 0; z-index: 10; background: var(--surface); border-bottom: 1px solid var(--line); box-shadow: 0 2px 6px rgba(0, 0, 0, .04); }
nav.toc ol { list-style: none; margin: 0 auto; padding: 0 max(.6rem, calc((100vw - var(--wrap)) / 2 - .9rem)); display: flex; overflow-x: auto; white-space: nowrap; }
nav.toc a { display: inline-block; padding: .95rem .9rem .8rem; text-decoration: none; font-weight: 400; color: var(--text); border-bottom: 4px solid transparent; }
nav.toc a:hover { color: var(--heading); border-bottom-color: var(--brand); }
main { max-width: calc(var(--wrap) + 2.4rem); margin: 0 auto 2rem; padding: 0 1.2rem; }
section { margin: 3rem 0; scroll-margin-top: 4rem; }
h2 { font-family: inherit; font-weight: 700; font-size: 2rem; letter-spacing: -.01em; margin: 0 0 1rem; border: 0; padding: 0; }
h3 { font-size: 1.25rem; font-weight: 700; margin: 1.6rem 0 .6rem; }
p, li { overflow-wrap: anywhere; }
body > footer { max-width: none; margin: 4rem 0 0; border: 0; background: var(--charcoal); color: var(--charcoal-text); font-size: .92rem;
  padding: 2.5rem max(1.2rem, calc((100vw - var(--wrap)) / 2)); }
body > footer a { color: #fff; }
.top { display: inline-block; margin-top: .6rem; font-size: .9rem; }

/* callouts */
.in-short { font-size: 1.15rem; font-weight: 300; background: var(--surface-alt); border-left: 6px solid var(--brand); padding: 1rem 1.25rem; margin: 1rem 0 1.4rem; max-width: 80ch; }
.in-short strong { color: var(--heading); }
.note, .notice { border-left: 6px solid var(--amber-mark); background: var(--amber-bg); color: var(--text); padding: .8rem 1.1rem; margin: 1rem 0; }
blockquote { border-left: 4px solid var(--brand); margin: 1rem 0; padding: .3rem 0 .3rem 1.5rem; background: transparent; }

/* tags */
.pill, .rating { display: inline-block; padding: .15rem .6rem; border-radius: 3px; font-weight: 500; font-size: .84rem; border: 1px solid currentColor; white-space: nowrap; }
.pill.strong, .pill.ok, .rating.strong { color: var(--strong); background: var(--strong-bg); }
.pill.adequate, .pill.soon, .pill.confirm, .rating.adequate { color: var(--adequate); background: var(--adequate-bg); }
.pill.weak, .pill.ended, .rating.weak { color: var(--weak); background: var(--weak-bg); }
.pill.not-assessed, .pill.neutral, .rating.not-assessed { color: var(--na); background: var(--na-bg); }
.status-strip { display: flex; flex-wrap: wrap; gap: .5rem; margin: .4rem 0 1.2rem; padding: 0; list-style: none; }
.chips { display: flex; flex-wrap: wrap; gap: .45rem; padding: 0; margin: .6rem 0; list-style: none; }
.chip { display: inline-block; padding: .25rem .7rem; border-radius: 3px; background: var(--surface); border: 1px solid var(--line); font-size: .88rem; font-weight: 400; }
.chip.scarce { border-color: var(--red); color: var(--red); background: var(--red-bg); }
.chip.specialist { border-color: var(--amber-mark); color: var(--amber); background: var(--amber-bg); }
.chip.common { border-color: var(--strong); color: var(--strong); background: var(--strong-bg); }

/* boxed cards: 1px border, 6px base */
.glance, .cards, .badges, .doc-grid, .app-grid { padding: 0; list-style: none; display: grid; gap: 1.5rem; margin: 1.2rem 0; }
.glance { grid-template-columns: repeat(3, minmax(0, 1fr)); align-items: stretch; }
.cards { grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); }
.badges { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.glance > li, .cards > li, .badges > li, .card, .doc-card, .app-grid > li { background: var(--surface); border: 1px solid var(--line); border-bottom: 6px solid var(--line); padding: 1.5rem; }
.glance > li { display: flex; flex-direction: column; }
.glance > li.risk { border-bottom-color: var(--red); }
.glance h3, .cards h3 { margin: 0 0 .6rem; font-size: 1.25rem; letter-spacing: 0; text-transform: none; color: var(--heading); }
.glance .q { display: inline-flex; width: 1.9rem; height: 1.9rem; background: var(--accent); color: var(--on-accent); align-items: center; justify-content: center;
  margin-right: .6rem; font-size: .9rem; font-weight: 700; vertical-align: .1em; }
.glance > li.risk .q { background: var(--red); color: var(--surface); }
.glance p, .glance ul { margin: 0 0 .8rem; }
.glance ul { padding-left: 1.1rem; font-size: .95rem; line-height: 1.45; }
.glance ul li { margin-bottom: .35rem; }
.glance .more { margin-top: auto; font-size: .95rem; }
.cards .big { font-size: 2.6rem; font-weight: 900; line-height: 1; color: var(--brand); display: block; margin-bottom: .4rem; }
.cards p { margin: 0; font-size: .95rem; }
.badges > li.confirm { border-bottom-color: var(--amber-mark); }
.badges h3 { margin: .5rem 0 .3rem; font-size: 1rem; color: var(--heading); text-transform: none; letter-spacing: 0; }
.badges p { margin: 0 0 .6rem; font-weight: 500; color: var(--heading); }
.badges svg { width: 38px; height: 38px; }
.badges svg .ico { fill: none; stroke: var(--brand); stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
.doc-grid { grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); }
.doc-card { display: flex; flex-direction: column; gap: .4rem; height: 100%; text-decoration: none; color: var(--text); font-weight: 300; transition: border-color .2s; }
.doc-card strong { font-size: 1.25rem; color: var(--heading); }
.doc-card:hover { border-bottom-color: var(--brand); color: var(--text); }
.doc-card:hover strong { text-decoration: underline; text-underline-offset: .18em; }
.app-grid { grid-template-columns: repeat(auto-fit, minmax(min(100%, 520px), 1fr)); }
.app-grid > li:hover { border-bottom-color: var(--brand); }
.app-grid h3 { margin: 0 0 .4rem; font-size: 1.6rem; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem 1.5rem; margin: 1.2rem 0 0; }
.facts dt { font-size: .85rem; font-weight: 500; color: var(--muted); }
.facts dd { margin: .2rem 0 0; color: var(--heading); font-weight: 400; }
.facts .rating { margin: .15rem .2rem 0 0; }
.facts svg.chart { margin: 0 0 .4rem; }

/* rating tiles */
.tiles { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: .6rem; padding: 0; margin: 1rem 0 0; list-style: none; }
.tile { border: 1px solid currentColor; border-bottom-width: 5px; padding: .65rem .8rem; display: flex; flex-direction: column; gap: .15rem; }
.tile.strong { color: var(--strong); background: var(--strong-bg); } .tile.adequate { color: var(--adequate); background: var(--adequate-bg); }
.tile.weak { color: var(--weak); background: var(--weak-bg); } .tile.not-assessed { color: var(--na); background: var(--na-bg); border-style: dashed; }
.tile-name { color: var(--heading); font-size: .88rem; line-height: 1.3; font-weight: 400; }
.tile-rating { font-weight: 700; font-size: .88rem; }

/* call to action banner */
.diagram-link { display: flex; gap: 1.2rem; align-items: center; background: var(--brand); color: var(--on-brand); padding: 1.4rem 1.5rem;
  text-decoration: none; margin: 1.2rem 0; font-weight: 300; border-radius: 0; }
.diagram-link:hover { background: var(--brand-hover); color: var(--on-brand); }
.diagram-link span { color: inherit; font-size: .98rem; }
.diagram-link strong { font-size: 1.2rem; font-weight: 700; display: block; margin-bottom: .15rem; }
.diagram-link .go { margin-left: auto; font-size: 2rem; line-height: 1; color: inherit; }

/* figures and charts */
figure.viz { margin: 1.2rem 0; background: var(--surface); border: 1px solid var(--line); padding: 1.25rem; overflow-x: auto; }
figure.viz figcaption { font-size: .9rem; color: var(--muted); margin-top: .6rem; }
svg.chart { display: block; width: 100%; height: auto; font-family: ${font_family}; }
svg.tracker { min-width: 560px; max-width: 760px; }
svg.radar { max-width: 640px; margin: 0 auto; min-width: 330px; }
svg.timeline, svg.gapchart, svg.credits, svg.effort { min-width: 700px; }
svg.compact { width: 96px; min-width: 0; }
svg.mini { width: 220px; max-width: 100%; min-width: 0; margin-bottom: .3rem; }
svg .trk-line { stroke: var(--line); stroke-width: 4; }
svg .trk-line.done { stroke: var(--accent); }
svg .trk-line.todo { stroke-dasharray: 6 5; }
svg .trk-dot.done { fill: var(--accent); }
svg .trk-dot.current { fill: var(--brand); }
svg .trk-dot.todo { fill: var(--surface); stroke: var(--line-strong); stroke-width: 2; }
svg .trk-halo { fill: var(--accent-soft); }
svg .trk-num { fill: var(--on-accent); font-size: 12px; font-weight: 700; }
svg .trk-num.current { fill: var(--on-brand); }
svg .trk-num.todo { fill: var(--muted); }
svg .trk-label { fill: var(--muted); font-size: 12.5px; }
svg .trk-label.current { fill: var(--heading); font-weight: 700; }
svg .trk-here { fill: var(--brand); font-size: 12px; font-weight: 700; }
svg .ring { fill: none; stroke: var(--line); stroke-width: 1.2; }
svg .ring.ready { stroke: var(--heading); stroke-dasharray: 7 5; stroke-width: 1.6; }
svg .spoke { stroke: var(--grid); stroke-width: 1; }
svg .ring-label { fill: var(--muted); font-size: 11px; paint-order: stroke; stroke: var(--surface); stroke-width: 4px; }
svg .stem { stroke-width: 3; stroke-linecap: round; }
svg .stem.strong, svg .mark.strong { stroke: var(--strong-mark); fill: var(--strong-mark); }
svg .stem.adequate, svg .mark.adequate { stroke: var(--amber-mark); fill: var(--amber-mark); }
svg .stem.weak, svg .mark.weak { stroke: var(--weak); fill: var(--weak); }
svg .mark { stroke: var(--surface); stroke-width: 2; }
svg .mark.not-assessed { fill: var(--surface); stroke: var(--na); stroke-width: 2.5; }
svg .dim-label { fill: var(--heading); font-size: 12.5px; }
svg .dim-rating { font-size: 12.5px; font-weight: 700; }
svg .dim-rating.strong { fill: var(--strong); } svg .dim-rating.adequate { fill: var(--adequate); }
svg .dim-rating.weak { fill: var(--weak); } svg .dim-rating.not-assessed { fill: var(--na); }
svg .grid { stroke: var(--grid); stroke-width: 1; }
svg .axis { fill: var(--muted); font-size: 12px; }
svg .today { stroke: var(--brand); stroke-width: 2; stroke-dasharray: 5 4; }
svg .today-label { fill: var(--brand); font-size: 12px; font-weight: 700; }
svg .row-id { fill: var(--heading); font-size: 12.5px; font-weight: 700; }
svg .row-label { fill: var(--heading); font-size: 13px; }
svg .muted, svg .legend.muted { fill: var(--muted); }
svg .legend { fill: var(--heading); font-size: 12.5px; }
svg .row-status { font-size: 12px; font-weight: 600; }
svg .row-status.ended { fill: var(--red); } svg .row-status.soon { fill: var(--amber); } svg .row-status.ok { fill: var(--strong); }
svg .dot { stroke: var(--surface); stroke-width: 2; }
svg .dot.ended { fill: var(--red); } svg .dot.soon { fill: var(--amber-mark); } svg .dot.ok { fill: var(--strong-mark); }
svg .overdue { fill: var(--red); opacity: .18; }
svg .g-today { fill: var(--accent); }
svg .g-target { fill: var(--surface); stroke: var(--brand); stroke-width: 3; }
svg .g-arrow { stroke: var(--accent); stroke-width: 4; }
svg .g-arrow.large { stroke: var(--red); } svg .g-arrow.medium { stroke: var(--amber-mark); }
svg .g-arrow.unknown { stroke: var(--na); stroke-dasharray: 7 6; }
svg .g-head { fill: var(--accent); } svg .g-head.large { fill: var(--red); } svg .g-head.medium { fill: var(--amber-mark); } svg .g-head.unknown { fill: var(--na); }
svg .g-size { font-size: 12.5px; font-weight: 700; fill: var(--heading); }
svg .g-size.large { fill: var(--red); } svg .g-size.medium { fill: var(--amber); } svg .g-size.unknown { fill: var(--na); }
svg .band { stroke-width: 2; }
svg .band.on { fill: var(--brand); stroke: var(--brand); } svg .band.off { fill: var(--surface); stroke: var(--line); }
svg .band.withheld { fill: var(--surface-alt); stroke: var(--line-strong); stroke-dasharray: 5 4; }
svg .band-text { font-size: 14px; font-weight: 700; fill: var(--muted); } svg .band-text.on { fill: var(--on-brand); }
svg .band-status { font-size: 13px; font-weight: 700; fill: var(--brand); } svg .band-status.withheld { fill: var(--na); }
svg .bar { fill: var(--accent); } svg .bar.in-progress { fill: var(--accent-2); }
svg .ghost { fill: none; stroke: var(--na); stroke-width: 1.5; stroke-dasharray: 6 4; }
svg .ghost-text { fill: var(--na); font-size: 12.5px; font-style: italic; }
svg .bar-value { fill: var(--heading); font-size: 13px; font-weight: 700; }

/* best-practice alignment */
.frameworks { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 1rem; padding: 0; margin: .8rem 0 1.2rem; list-style: none; }
.frameworks li { background: var(--surface-alt); border-left: 4px solid var(--brand); padding: .8rem 1rem; }
.frameworks a { font-weight: 700; color: var(--heading); }
.frameworks .fw-version { display: block; font-size: .82rem; color: var(--muted); margin-top: .15rem; }
.frameworks p { margin: .35rem 0 0; font-size: .9rem; line-height: 1.4; }
.tally { display: flex; flex-wrap: wrap; gap: .4rem; align-items: center; margin: .5rem 0; padding: 0; list-style: none; }
.tally > li:first-child { font-weight: 500; color: var(--heading); margin-right: .2rem; }
.confidence { margin: 2rem 0 1rem; padding: 1.25rem 1.5rem; border: 1px dashed var(--line-strong); background: var(--surface-alt); }
.confidence h3 { margin-top: 0; }
.confidence details { background: var(--surface); }
.confidence .tiles { gap: .4rem; margin-top: .6rem; }
.confidence .tile { padding: .35rem .55rem; border-bottom-width: 3px; }
.confidence .tile-name, .confidence .tile-rating { font-size: .8rem; }
svg.alignment { min-width: 760px; }
svg.mini-strip { width: 220px; max-width: 100%; min-width: 0; margin-bottom: .4rem; }
svg .al-band { stroke: none; }
svg .al-band.not-aligned { fill: var(--weak-bg); } svg .al-band.partly-aligned { fill: var(--adequate-bg); }
svg .al-band.aligned { fill: var(--strong-bg); } svg .al-band.not-assessed { fill: var(--na-bg); }
svg .al-col { font-size: 12.5px; font-weight: 700; }
svg .al-col.not-aligned { fill: var(--weak); } svg .al-col.partly-aligned { fill: var(--adequate); }
svg .al-col.aligned { fill: var(--strong); } svg .al-col.not-assessed { fill: var(--na); }
svg .al-today { fill: var(--accent); stroke: var(--surface); stroke-width: 2; }
svg .al-target { fill: none; stroke: var(--brand); stroke-width: 3; }
svg .al-arrow { stroke: var(--brand); stroke-width: 2.5; }
svg .al-tip { fill: var(--brand); }
svg .al-cell { stroke-width: 1.5; }
svg .al-cell.not-aligned { fill: var(--weak); stroke: var(--weak); } svg .al-cell.partly-aligned { fill: var(--amber-mark); stroke: var(--amber-mark); }
svg .al-cell.aligned { fill: var(--strong-mark); stroke: var(--strong-mark); }
svg .al-cell.not-assessed { fill: var(--na-bg); stroke: var(--na); stroke-dasharray: 3 2; }

/* disposition matrix and phase flow */
.dispo { width: 100%; border-collapse: collapse; background: var(--surface); font-size: .92rem; min-width: 640px; }
.dispo th, .dispo td { border-bottom: 1px solid var(--line); padding: .6rem .65rem; text-align: center; }
.dispo thead th { background: var(--surface-alt); color: var(--heading); font-weight: 500; border-bottom: 2px solid var(--line-strong); }
.dispo th:first-child, .dispo td:first-child { text-align: left; }
.dispo th.unused { color: var(--muted); font-weight: 300; }
.dispo .hit { display: inline-block; padding: .15rem .55rem; border-radius: 3px; font-weight: 700; font-size: .8rem; background: var(--charcoal); color: #fff; }
.dispo .hit.Retain { background: #5f6368; } .dispo .hit.Replatform { background: #0b62a4; } .dispo .hit.Refactor { background: #d14210; }
.dispo .hit.Rehost { background: #6b4fa0; } .dispo .hit.Re-architect, .dispo .hit.Rebuild { background: #a3201b; } .dispo .hit.Retire { background: #1a1a1a; }
.flow { display: flex; gap: .3rem; padding: 0; margin: 1.2rem 0; list-style: none; }
.flow li { flex: 1; background: #3a3d41; color: #fff; padding: .9rem 1.4rem .9rem 1.7rem; min-width: 0;
  clip-path: polygon(0 0, calc(100% - 14px) 0, 100% 50%, calc(100% - 14px) 100%, 0 100%, 14px 50%); }
.flow li:first-child { background: ${light_brand}; padding-left: 1.1rem; clip-path: polygon(0 0, calc(100% - 14px) 0, 100% 50%, calc(100% - 14px) 100%, 0 100%); }
.flow li:nth-child(3) { background: #4d5055; } .flow li:nth-child(4) { background: #606368; } .flow li:nth-child(n+5) { background: #73777c; }
.flow .ph { display: block; font-size: .75rem; font-weight: 500; letter-spacing: .08em; text-transform: uppercase; opacity: .9; }
.flow strong { display: block; font-size: .98rem; line-height: 1.25; }
.checklist { list-style: none; padding: 0; margin: .4rem 0 1rem; }
.checklist li { padding: .55rem 0 .55rem 2.1rem; position: relative; border-bottom: 1px solid var(--line); }
.checklist li::before { content: ""; position: absolute; left: 0; top: .7rem; width: 1.15rem; height: 1.15rem; border: 2px solid var(--heading); background: var(--surface); }
.checklist .id { font-weight: 700; color: var(--heading); margin-right: .4rem; }
.groups { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 2rem; }

/* accordions */
details { background: var(--surface); border: 1px solid var(--line); margin: 1.2rem 0; }
details > summary { cursor: pointer; padding: 1rem 3rem 1rem 1.25rem; font-weight: 500; color: var(--heading); list-style: none; position: relative; }
details > summary::-webkit-details-marker { display: none; }
details > summary::after { content: "+"; position: absolute; right: 1.25rem; top: 50%; transform: translateY(-50%); font-size: 1.5rem; font-weight: 300; color: var(--brand); }
details[open] > summary::after { content: "−"; }
details > summary:hover { background: var(--surface-alt); }
details[open] > summary { border-bottom: 1px solid var(--line); }
details .inner { padding: .4rem 1.25rem 1.25rem; }

/* tables */
.table-wrap { overflow-x: auto; border: 1px solid var(--line); margin: 1rem 0; }
.table-wrap table { min-width: 700px; }
table.data, .table-wrap table { width: 100%; border-collapse: collapse; background: var(--surface); font-size: .9rem; }
table.data th, table.data td, .table-wrap th, .table-wrap td { padding: .65rem .8rem; text-align: left; vertical-align: top; border-bottom: 1px solid var(--line); }
table.data th, .table-wrap th { background: var(--surface-alt); color: var(--heading); font-weight: 500; border-bottom: 2px solid var(--line-strong); }
table.data tbody tr:nth-child(even) td, .table-wrap tbody tr:nth-child(even) td { background: var(--zebra); }
table.data td, .table-wrap td { overflow-wrap: break-word; word-break: normal; color: var(--text); }
td.nw { white-space: nowrap; }
td.lc { width: 15rem; }
th > .rs { resize: horizontal; overflow: hidden; min-width: 2.5rem; padding-right: .9rem; }
.table-wrap::before { content: "↔ To resize a column, drag the bottom-right corner of its heading."; display: block; position: sticky; left: 0;
  width: max-content; max-width: 100%; padding: .35rem .8rem; font-size: .8rem; color: var(--muted); }
caption { text-align: left; padding: .8rem; font-weight: 500; color: var(--heading); }
code { background: var(--surface-alt); color: var(--heading); padding: .05rem .3rem; border-radius: 2px; font-size: .86em; overflow-wrap: anywhere; }
pre { overflow-x: auto; }
.links { display: flex; flex-wrap: wrap; gap: .5rem 1.2rem; margin: 0; padding: 0; list-style: none; }

/* technical options report layout (side navigation) */
.summary { max-width: calc(var(--wrap) + 2.4rem); margin: 2rem auto; padding: 0 1.2rem; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.5rem; }
.card h2 { font-size: 1.1rem; margin: 0 0 .5rem; color: var(--heading); text-transform: none; letter-spacing: 0; }
.card p { margin-bottom: 0; }
.card.review, .card.alert { border-bottom-color: var(--amber-mark); }
.layout { max-width: calc(var(--wrap) + 2.4rem); margin: 2rem auto; padding: 0 1.2rem; display: grid; grid-template-columns: 240px minmax(0, 1fr); gap: 3rem; }
.layout > nav { align-self: start; position: sticky; top: 1rem; }
.layout > nav ol { padding: 0; margin: 0; list-style: none; border-top: 4px solid var(--brand); }
.layout > nav li { border-bottom: 1px solid var(--line); }
.layout > nav a { display: block; padding: .6rem 0; font-size: .95rem; }
.layout > main { max-width: none; margin: 0; padding: 0; min-width: 0; }
.layout > main > section:first-child { margin-top: 0; }

@media (max-width: 900px) {
  .glance, .badges { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tiles { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 760px) {
  .glance, .badges, .groups, .summary, .layout, .facts { grid-template-columns: 1fr; }
  .layout { gap: 1rem; } .layout > nav { position: static; }
  body > header { padding: 1.8rem 1.1rem 2rem; }
  .flow { flex-direction: column; }
  .flow li, .flow li:first-child { clip-path: none; padding: .75rem 1rem; }
  h2 { font-size: 1.6rem; }
  .govbar a { margin-left: 0; }
}
@media print {
  :root { --page: #fff; --surface: #fff; --surface-alt: #f5f5f5; --hero: #fff; --zebra: #fafafa; --text: #333; --heading: #000; --muted: #555;
    --line: #ccc; --line-strong: #999; --grid: #e6e6e6; --brand: ${light_brand}; --on-brand: #fff; --accent: ${light_accent}; --on-accent: #fff; }
  body { font-size: 9.5pt; } nav.toc, .layout > nav, .skip, .top { display: none; }
  .govbar { background: #fff; color: #000; padding: 0 0 .4rem; border-bottom: 3px solid ${light_brand}; }
  .govbar-name strong, .govbar a { color: #000; } .govbar-name span { color: #555; }
  body > header { padding: .8rem 0; border: 0; } .layout { display: block; padding: 0; } .summary { padding: 0; }
  body > footer { background: #fff; color: #555; padding: 1rem 0; border-top: 1px solid #ccc; }
  details { border: 0; } figure.viz, tr, .card, .glance > li { break-inside: avoid; } svg.chart { min-width: 0; }
  .table-wrap { overflow: visible; } .table-wrap table { min-width: 0; }
  .table-wrap::before { display: none; } th > .rs { resize: none; }
}
"""


THEMES_DIR = Path(__file__).resolve().parent.parent / "assets" / "themes"
CONFIG_PATH = Path(".github") / "assessment-report-config.json"
DEFAULT_THEME_ID = "neutral"
THEME_COLOURS = {
    "light": ["brand", "brand-hover", "brand-focus", "on-brand", "charcoal", "on-charcoal", "charcoal-text",
              "accent", "accent-2", "on-accent", "accent-soft"],
    "dark": ["brand", "brand-hover", "brand-focus", "on-brand", "charcoal", "charcoal-text",
             "accent", "accent-2", "on-accent", "accent-soft"],
}
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?")
FONT_STACK = re.compile(r"[A-Za-z0-9 ,\"'-]+")
LANG_TAG = re.compile(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*")


class Theme:
    """Branding for rendered and published pages. Only colours, the font stack, the language tag and plain text
    (escaped on output) are themeable; layout, CSP and accessibility rules are fixed."""

    def __init__(self, data: Record) -> None:
        self.id: str = data["id"]
        self.lang: str = data["lang"]
        self.masthead_title: str = data["masthead"]["title"]
        self.masthead_subtitle: str = data["masthead"]["subtitle"]
        self.footer_note: str = data.get("footerNote", "")
        values = {"comment": data["styleComment"], "font_family": data["fontFamily"]}
        for mode, keys in THEME_COLOURS.items():
            for key in keys:
                values[f"{mode}_{key.replace('-', '_')}"] = data[mode][key]
        self.style: str = Template(STYLE_TEMPLATE).substitute(values)


def _merge(base: Record, override: Record) -> Record:
    merged = dict(base)
    for key, value in override.items():
        merged[key] = _merge(base[key], value) if isinstance(value, dict) and isinstance(base.get(key), dict) else value
    return merged


def _theme_data(spec: str | Record, seen: tuple[str, ...] = ()) -> Record:
    if isinstance(spec, dict):
        data = dict(spec)
        parent = data.pop("extends", None)
        return _merge(_theme_data(parent, seen), data) if parent else data
    path = Path(spec)
    if path.suffix != ".json":
        if not re.fullmatch(r"[a-z0-9-]+", spec) or spec in seen:
            raise ValueError(f"unknown or circular theme preset {spec!r}")
        seen += (spec,)
        path = THEMES_DIR / f"{spec}.json"
    if not path.is_file():
        raise ValueError(f"theme not found: {spec} (presets: {', '.join(sorted(p.stem for p in THEMES_DIR.glob('*.json')))})")
    data = json.loads(path.read_text(encoding="utf-8"))
    parent = data.pop("extends", None)
    return _merge(_theme_data(parent, seen), data) if parent else data


def _check_theme(data: Record) -> None:
    problems = []
    for key in ("id", "lang", "styleComment", "fontFamily"):
        if not isinstance(data.get(key), str) or not data[key]:
            problems.append(f"{key} is required")
    for key in ("title", "subtitle"):
        if not isinstance(data.get("masthead", {}).get(key), str):
            problems.append(f"masthead.{key} is required")
    if isinstance(data.get("lang"), str) and not LANG_TAG.fullmatch(data["lang"]):
        problems.append("lang must be a BCP 47 tag such as en-AU")
    if isinstance(data.get("fontFamily"), str) and not FONT_STACK.fullmatch(data["fontFamily"]):
        problems.append("fontFamily may contain only letters, digits, spaces, commas, quotes and hyphens")
    if "*/" in str(data.get("styleComment", "")):
        problems.append("styleComment must not contain */")
    for mode, keys in THEME_COLOURS.items():
        for key in keys:
            value = data.get(mode, {}).get(key)
            if not isinstance(value, str) or not HEX_COLOUR.fullmatch(value):
                problems.append(f"{mode}.{key} must be a #rgb or #rrggbb colour")
    if problems:
        raise ValueError("invalid theme: " + "; ".join(problems))


def load_theme(spec: str | Record | None = None, workspace: Path | None = None) -> Theme:
    """Resolve a theme: an explicit preset name, JSON path or object; else the `theme` of the workspace's
    `.github/assessment-report-config.json`; else the neutral preset. Objects may `extends` a preset."""
    if spec is None and workspace is not None and (workspace / CONFIG_PATH).is_file():
        spec = json.loads((workspace / CONFIG_PATH).read_text(encoding="utf-8")).get("theme")
    if isinstance(spec, str) and spec.endswith(".json") and workspace is not None and not Path(spec).is_absolute():
        spec = str(workspace / spec)
    data = _theme_data(spec or DEFAULT_THEME_ID)
    _check_theme(data)
    return Theme(data)


DEFAULT_THEME = load_theme(DEFAULT_THEME_ID)
STYLE = DEFAULT_THEME.style


def details(summary: str, inner: str) -> str:
    return f'<details><summary>{e(summary)}</summary><div class="inner">{inner}</div></details>'


def table(headers: list[str], rows: list[list[str]]) -> str:
    """Cells are pre-escaped HTML."""
    head = "".join(f"<th>{e(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="table-wrap"><table class="data"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def codes(values: list[str]) -> str:
    return ", ".join(f"<code>{e(v)}</code>" for v in values) if values else "none"


def link_or_text(value: str) -> str:
    return f'<a href="{e(value)}">{e(value)}</a>' if value.startswith("https://") else e(value)


def figure(svg_markup: str, caption: str) -> str:
    return f'<figure class="viz">{svg_markup}<figcaption>{e(caption)}</figcaption></figure>'


def pill(text: str, cls: str) -> str:
    return f'<span class="pill {cls}">{e(text)}</span>'


def provenance_pill(record: Record) -> str:
    provenance = record["provenance"]
    label = PROVENANCE_LABEL[provenance]
    if record.get("agencyInputId"):
        label += f" · {record['agencyInputId']}"
    cls = "confirm" if provenance == "inferred-agency-to-confirm" else "ok" if provenance == "agency-confirmed" else "neutral"
    return pill(label, cls)


ICONS = {
    "exposure": '<circle class="ico" cx="17" cy="17" r="13"/><path class="ico" d="M4 17h26M17 4c5 5 5 21 0 26M17 4c-5 5-5 21 0 26"/>',
    "personalData": '<circle class="ico" cx="17" cy="12" r="6"/><path class="ico" d="M5 31c1-7 6-10 12-10s11 3 12 10"/>',
    "dataClassification": '<rect class="ico" x="7" y="15" width="20" height="15" rx="2"/><path class="ico" d="M11 15v-4a6 6 0 0 1 12 0v4"/>',
    "criticality": '<path class="ico" d="M3 18h7l3-9 5 18 4-12 2 3h7"/>',
}
FACT_TITLE = {"exposure": "Who can reach it", "personalData": "Personal data", "dataClassification": "Data classification",
              "criticality": "Business criticality"}


def relative(target: str, base_dir: Path, workspace: Path) -> str:
    return Path(os.path.relpath(workspace / target, base_dir)).as_posix()


THEAD = re.compile(r"<thead>.*?</thead>", re.DOTALL | re.IGNORECASE)
HEAD_CELL = re.compile(r"<th(\s[^>]*)?>(.*?)</th>", re.DOTALL | re.IGNORECASE)
BODY_CELL = re.compile(r"<td(\s[^>]*)?>(.*?)</td>", re.DOTALL | re.IGNORECASE)
SHORT_CELL = 20
LONG_CELL = 60


def enhance_tables(html: str) -> str:
    """Make every table column resizable (CSS `resize` on a heading wrapper; no script), keep short cells such as
    IDs and ratings on one line and give long prose cells a readable minimum width. Text is not changed; running it
    twice gives the same result."""

    def head_cell(match: re.Match[str]) -> str:
        attrs, inner = match.group(1) or "", match.group(2)
        if inner.startswith('<div class="rs">'):
            return match.group(0)
        return f'<th{attrs}><div class="rs">{inner}</div></th>'

    def body_cell(match: re.Match[str]) -> str:
        attrs, inner = match.group(1) or "", match.group(2)
        text = unescape(re.sub(r"<[^>]+>", "", inner)).strip()
        if not text or re.search(r'class="[^"]*\b(nw|lc)\b', attrs):
            return match.group(0)
        if len(text) > LONG_CELL:
            mark = "lc"
        elif len(text) <= SHORT_CELL and "<br" not in inner.lower():
            mark = "nw"
        else:
            return match.group(0)
        if re.search(r'class="', attrs):
            attrs = re.sub(r'class="', f'class="{mark} ', attrs, count=1)
        else:
            attrs += f' class="{mark}"'
        return f"<td{attrs}>{inner}</td>"

    html = THEAD.sub(lambda block: HEAD_CELL.sub(head_cell, block.group(0)), html)
    return BODY_CELL.sub(body_cell, html)


def govbar(link: tuple[str, str] | None = None, theme: Theme = DEFAULT_THEME) -> str:
    """Masthead bar from the theme. A text wordmark only: never reproduce a government crest or logo."""
    action = f'<a href="{e(link[0])}">{e(link[1])}</a>' if link else ""
    return ('<div class="govbar"><span class="govbar-mark" aria-hidden="true"></span><span class="govbar-name">'
            f'<strong>{e(theme.masthead_title)}</strong><span>{e(theme.masthead_subtitle)}</span></span>{action}</div>')


def html_page(title: str, eyebrow: str, heading: str, lede: str, meta: str, nav: str, body: str, footer: str,
              theme: Theme = DEFAULT_THEME) -> str:
    return (
        f'<!doctype html>\n<html lang="{e(theme.lang)}">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
        f"<title>{e(title)}</title>\n<style>{theme.style}</style>\n</head>\n<body>\n"
        f'<a class="skip" href="#content">Skip to content</a>\n{govbar(theme=theme)}\n'
        f'<header class="masthead" id="top"><div class="eyebrow">{e(eyebrow)}</div><h1>{e(heading)}</h1>'
        f'<p class="lede">{lede}</p><p class="meta">{meta}</p></header>\n{nav}\n'
        f'<main id="content">\n{enhance_tables(body)}\n</main>\n<footer>{footer}</footer>\n</body>\n</html>\n'
    )


# --------------------------------------------------------------------------- report

def section(sid: str, title: str, in_short: str | None, visual: str, detail_title: str, detail: str, after: str = "") -> str:
    short = f'<p class="in-short"><strong>In short:</strong> {e(in_short)}</p>' if in_short else ""
    return (
        f'<section id="{sid}" aria-labelledby="{sid}-h"><h2 id="{sid}-h">{e(title)}</h2>{short}{visual}'
        f'{details(detail_title, detail)}{after}<a class="top" href="#top">Back to top ↑</a></section>'
    )


def diagram_card(report: Record, kind: str, base: Path, workspace: Path) -> str:
    for diagram in report.get("diagrams", []):
        if diagram["kind"] == kind:
            href = relative(diagram["htmlPath"], base, workspace)
            words = "how the parts fit together today" if kind == "current" else "how the parts would fit under the preferred option"
            return (f'<a class="diagram-link" href="{e(href)}"><span><strong>Open the interactive diagram: {e(diagram["title"])}</strong>'
                    f'<span>Shows {words}. Opens a separate page that works offline.</span></span><span class="go" aria-hidden="true">→</span></a>')
    return ""


def glance_html(report: Record, scorecard: Record) -> str:
    glance = report.get("glance")
    readiness = scorecard["overall"]["decisionReadiness"]
    strip = (f'<ul class="status-strip"><li>{pill("Decision readiness: " + readiness, {"ready": "ok", "conditional": "soon", "not-ready": "ended"}[readiness])}</li>'
             f'<li>{pill("Path: " + (report["pathway"]["preferredOptionId"] or "none") + (" (conditional)" if report["pathway"]["conditional"] else ""), "neutral")}</li></ul>')
    tracker = figure(stage_tracker_svg(scorecard.get("processStage")), "Where this application is in the assessment process.")
    if not glance:
        return f'<section id="at-a-glance" aria-label="At a glance"><h2>At a glance</h2>{strip}{tracker}<p>{e(report["summary"]["headline"])}</p></section>'
    risks = "".join(f"<li>{e(item)}</li>" for item in glance["biggestRisks"])
    cards = [
        ("1", "What it does", f"<p>{e(glance['whatItDoes'])}</p>", "executive-summary", ""),
        ("2", "Where it is now", f"<p>{e(glance['whereItIsNow'])}</p>", "current-state", ""),
        ("3", "Biggest risks", f"<ul>{risks}</ul>", "inaction-risk", "risk"),
        ("4", "Where it needs to go", f"<p>{e(glance['whereItNeedsToGo'])}</p>", "pathway", ""),
        ("5", "The gap", f"<p>{e(glance['theGap'])}</p>", "target-gap", ""),
        ("6", "Next step", f"<p>{e(glance['nextStep'])}</p>", "next-step", ""),
    ]
    items = "".join(
        f'<li class="{cls}"><h3><span class="q">{n}</span>{e(name)}</h3>{text}<a class="more" href="#{target}">Read more ↓</a></li>'
        for n, name, text, target, cls in cards
    )
    return f'<section id="at-a-glance" aria-labelledby="glance-h"><h2 id="glance-h">At a glance</h2>{strip}<ul class="glance">{items}</ul>{tracker}</section>'


def render_report_html(report: Record, plan: Record, scorecard: Record, ledger: Record | None, workspace: Path,
                       theme: Theme = DEFAULT_THEME) -> str:
    base = (workspace / report["artifacts"]["reportHtml"]).parent
    short = report.get("inShort", {})
    summary, current, pathway = report["summary"], report["currentState"], report["pathway"]
    today = date.fromisoformat(report["generatedAt"][:10])
    out: list[str] = [glance_html(report, scorecard)]
    sections = sections_for(scorecard)

    # 1. executive summary
    cards = "".join(
        f'<li><span class="big">{len(f["featureIds"])}</span><h3>{e(f["name"])}</h3><p>{e(f["description"])}</p></li>'
        for f in summary["functions"]
    )
    users = "".join(f'<li class="chip">{e(u)}</li>' for u in summary["users"])
    visual = (f'<p>Business functions, with the number of features found for each:</p><ul class="cards">{cards}</ul>'
              f'<p>Who uses it:</p><ul class="chips">{users}</ul>')
    detail = (f"<p>{e(summary['headline'])}</p><p>{e(summary['description'])}</p>"
              + table(["Business function", "What it does", "Features"],
                      [[e(f["name"]), e(f["description"]), codes(f["featureIds"])] for f in summary["functions"]])
              + table(["Information it holds", "Description", "Evidence"],
                      [[e(a["name"]), e(a["description"]), codes(a["evidence"])] for a in summary["informationAssets"]]))
    out.append(section("executive-summary", sections[0][1], short.get("executive-summary"), visual, "Full detail: functions and information", detail))

    # 2. current state
    chips = "".join(f'<li class="chip">{e(c["area"])}</li>' for c in current["characteristics"])
    visual = diagram_card(report, "current", base, workspace) + f'<p>Areas looked at:</p><ul class="chips">{chips}</ul>'
    tech = current.get("technicalReport")
    tech_link = ""
    if tech:
        html_target = tech[:-3] + ".html" if tech.endswith(".md") and (workspace / (tech[:-3] + ".html")).is_file() else tech
        tech_link = f'<p>More technical depth: <a href="{e(relative(html_target, base, workspace))}">technical options report</a>.</p>'
    detail = (f"<p>{e(current['overview'])}</p>"
              + table(["Area", "What it looks like today", "Evidence"],
                      [[e(c["area"]), e(c["description"]), codes(c["evidence"])] for c in current["characteristics"]]) + tech_link)
    out.append(section("current-state", sections[1][1], short.get("current-state"), visual, "Full detail: today's technology", detail))

    # 3. target gap
    visual = figure(gap_chart_svg(report["targetGap"]), "Each row is one gap. The dot is today, the ring is the target under the preferred option.")
    visual += diagram_card(report, "target", base, workspace)
    note = "" if not pathway["conditional"] else f'<p class="note">The target shown is the preferred option ({e(pathway["preferredOptionId"])}). It is conditional, not yet an approved target.</p>'
    detail = note + table(["ID", "Area", "Today", "Target", "Gap", "Size", "Change areas", "Evidence"],
                          [[e(g["id"]), e(g["area"]), e(g["current"]), e(g["target"]), e(g["gap"]), e(SIZE_LABEL[g["size"]]),
                            codes(g["changeAreaIds"]), codes(g["evidence"])] for g in report["targetGap"]])
    out.append(section("target-gap", sections[2][1], short.get("target-gap"), visual, "Full detail: every gap", detail))

    # 4. pathway
    used = {d["disposition"] for d in pathway["componentDispositions"]}
    head = "".join(f'<th class="{"" if name in used else "unused"}">{e(name)}</th>' for name in DISPOSITIONS)
    def hit(name: str) -> str:
        return f'<span class="hit {e(name)}">{e(name)}</span>'

    rows = "".join(
        "<tr><td>" + e(d["component"]) + "</td>"
        + "".join("<td>" + (hit(name) if d["disposition"] == name else "") + "</td>" for name in DISPOSITIONS)
        + "</tr>" for d in pathway["componentDispositions"]
    )
    tally = " · ".join(f"{name}: {sum(1 for d in pathway['componentDispositions'] if d['disposition'] == name)}" for name in DISPOSITIONS if name in used)
    visual = (f'<p><strong>Preferred: {e(pathway["preferredLabel"])}</strong>{" (conditional)" if pathway["conditional"] else ""}</p>'
              f'<figure class="viz"><table class="dispo"><caption class="sr">What happens to each part</caption><thead><tr><th>Part of the system</th>{head}</tr></thead>'
              f'<tbody>{rows}</tbody></table><figcaption>What happens to each part. {e(tally)}.</figcaption></figure>')
    detail = (f"<p>{e(pathway['rationale'])}</p>"
              + table(["Option", "Label", "Role"], [[e(a["optionId"]), e(a["label"]), e(a["role"])] for a in pathway["alternatives"]])
              + table(["Part of the system", "Disposition", "Note"],
                      [[e(d["component"]), e(d["disposition"]), e(d["note"])] for d in pathway["componentDispositions"]]))
    out.append(section("pathway", sections[3][1], short.get("pathway"), visual, "Full detail: options and reasons", detail))

    # 5. inaction risk
    timeline = support_timeline_svg(report["inactionRisks"], today)
    undated = [r for r in report["inactionRisks"] if not r.get("supportEnd")]
    visual = figure(timeline, "Red: vendor support has ended. Amber: ends within a year. Green: still supported.") if timeline else ""
    if undated:
        visual += '<p>Other risks with no fixed end date:</p><ul class="chips">' + "".join(
            f'<li class="chip"><strong>{e(r["id"])}</strong> {e(r["title"])}</li>' for r in undated) + "</ul>"
    detail = table(["ID", "Category", "Risk", "If we don't act", "Support ends", "Source", "Evidence", "References"],
                   [[e(r["id"]), e(r["category"]), e(r["title"]), e(r["consequence"]), e(r["supportEnd"] or "no fixed date"),
                     provenance_pill(r), codes(r["evidence"]), "<br>".join(link_or_text(x) for x in r["references"]) or "none"]
                    for r in report["inactionRisks"]])
    out.append(section("inaction-risk", sections[4][1], short.get("inaction-risk"), visual, "Full detail: every risk and its source", detail))

    # 6. security and data
    facts = report["securityData"]
    badges = "".join(
        f'<li class="{"confirm" if facts[k]["provenance"] == "inferred-agency-to-confirm" else ""}">'
        f'<svg viewBox="0 0 34 34" role="img" xmlns="http://www.w3.org/2000/svg"><title>{e(FACT_TITLE[k])}</title><desc>Icon</desc>{ICONS[k]}</svg>'
        f'<h3>{e(FACT_TITLE[k])}</h3><p>{e(facts[k]["value"])}</p>{provenance_pill(facts[k])}</li>'
        for k in ("exposure", "personalData", "dataClassification", "criticality")
    )
    concerns = "".join(f'<li class="chip"><strong>{e(c["id"])}</strong> {e(c["title"])}</li>' for c in facts["considerations"])
    visual = f'<ul class="badges">{badges}</ul>' + (f'<p>Security points found:</p><ul class="chips">{concerns}</ul>' if concerns else "")
    detail = (table(["Topic", "Assessment", "Detail", "Confidence", "Source", "Evidence"],
                    [[e(FACT_TITLE[k]), e(facts[k]["value"]), e(facts[k]["detail"]), e(facts[k]["confidence"]), provenance_pill(facts[k]),
                      codes(facts[k]["evidence"])] for k in ("exposure", "personalData", "dataClassification", "criticality")])
              + table(["ID", "Point", "Detail", "Source", "Evidence"],
                      [[e(c["id"]), e(c["title"]), e(c["detail"]), provenance_pill(c), codes(c["evidence"])] for c in facts["considerations"]]))
    out.append(section("security-data", sections[5][1], short.get("security-data"), visual, "Full detail: security and data", detail))

    # 7. best-practice alignment (with assessment confidence as a compact note), or the confidence scorecard for older runs
    dims = scorecard["dimensions"]
    confidence_table = (table(["ID", "Dimension", "Rating", "What we found", "Why it matters", "Next action", "Rule applied", "Evidence"],
                              [[e(d["id"]), e(d["name"]), pill(RATING_LABEL[d["rating"]], d["rating"]), e(d["finding"]), e(d["businessImpact"]),
                                e(d["nextAction"] or "none needed"), e(d["rule"]), codes(d["evidence"])] for d in dims])
                        + "<p>Ratings are categories (Strong, Adequate, Weak, Not assessed). They are never added up or turned into a score.</p>")
    alignment = scorecard.get("practiceAlignment")
    after = ""
    if alignment:
        adims = alignment["dimensions"]
        has_target = alignment["targetOptionId"] is not None
        visual = (f"<p>Judged against these frameworks:</p>{frameworks_html(alignment)}"
                  + alignment_tally(adims, "current", "Today:")
                  + (alignment_tally(adims, "target", f"Expected under {target_name(alignment)}:") if has_target else "")
                  + figure(alignment_svg(alignment),
                           "Each row is one best-practice area. The dot is today; the ring is what the preferred option is designed "
                           "to achieve if its conditions are met. Not yet assessed means the evidence can't support a rating. "
                           "Ratings are categories, not scores, and are not a compliance certification."))
        detail = (table(["ID", "Area", "Judged against", "Today", "Expected under " + (alignment["targetOptionId"] or "the target"),
                         "What we found", "Why the target rating", "Why it matters", "Next action", "Confidence", "Evidence"],
                        [[e(d["id"]), e(d["name"]), "<br>".join(f"{e(r['framework'])}: {e(r['clause'])}" for r in d["frameworkRefs"]),
                          pill(ALIGNMENT_LABEL[d["current"]], ALIGNMENT_PILL[d["current"]]),
                          pill(ALIGNMENT_LABEL[d["target"]], ALIGNMENT_PILL[d["target"]]), e(d["finding"]), e(d["targetBasis"]),
                          e(d["businessImpact"]), e(d["nextAction"] or "none needed"), e(d["confidence"]), codes(d["evidence"])] for d in adims])
                  + ("<ul>" + "".join(f"<li>{e(x)}</li>" for x in alignment["limitations"]) + "</ul>" if alignment["limitations"] else ""))
        readiness = scorecard["overall"]["decisionReadiness"]
        after = (f'<div class="confidence" id="assessment-confidence"><h3>How confident is this assessment?</h3>'
                 "<p>This rates the evidence behind this report, not the application. "
                 f'Decision readiness: {pill(readiness, {"ready": "ok", "conditional": "soon", "not-ready": "ended"}[readiness])} '
                 f"{e(scorecard['overall']['rationale'])}</p>{rating_strip(dims)}"
                 f'{details("Full detail: assessment confidence", confidence_table)}</div>')
        detail_title = "Full detail: every area, framework and evidence"
    else:
        visual = figure(radar_svg(dims), "Each spoke is one dimension. To be ready, every spoke must reach the dashed Adequate ring. "
                        "Rings are categories, not scores.") + rating_strip(dims)
        detail = (f"<p>Overall readiness: <strong>{e(scorecard['overall']['decisionReadiness'])}</strong>. "
                  f"{e(scorecard['overall']['rationale'])}</p>" + confidence_table)
        detail_title = "Full detail: every dimension"
    out.append(section("scorecard", sections[6][1], short.get("scorecard"), visual, detail_title, detail, after))

    # 8. effort
    effort = report["effort"]
    groups = "".join(
        f'<h3>{e(label)} skills</h3><ul class="chips">' + "".join(
            f'<li class="chip {key}">{e(p["name"])}</li>' for p in effort["skillProfiles"] if p["availability"] == key) + "</ul>"
        for key, label in AVAILABILITY if any(p["availability"] == key for p in effort["skillProfiles"])
    )
    visual = figure(effort_svg(effort["options"], pathway["preferredOptionId"]),
                    "Bands are T-shirt sizes (S, M, L, XL), never hours, dates or cost.") + groups
    detail = (f"<p>{e(effort['bandBasis'])}</p>"
              + table(["Option", "Band", "Points (low–high)", "Basis"],
                      [[e(o["optionId"]), e(o["band"]), e("not available" if o["pointsLow"] is None else f"{o['pointsLow']}–{o['pointsHigh']}"), e(o["basis"])]
                       for o in effort["options"]])
              + table(["Skill", "Why it is needed", "Parts", "Availability", "Source"],
                      [[e(p["name"]), e(p["why"]), codes(p["components"]), e(p["availability"]), provenance_pill(p)] for p in effort["skillProfiles"]])
              + table(["Role", "Focus"], [[e(r["role"]), e(r["focus"])] for r in effort["roles"]]))
    out.append(section("effort", sections[7][1], short.get("effort"), visual, "Full detail: bands, skills and roles", detail))

    # 9. consumption
    consumption = report["consumption"]
    stats = "".join(
        f'<li><span class="big">{n["value"]:,}</span><h3>{e(n["name"])}</h3><p>{e(per_unit(n["aiCreditsPerUnit"]))} AI credits each</p></li>'
        for n in consumption["normalisers"]
    )
    visual = (f'<p><strong>{e(credits(consumption["aiCredits"]))} AI credits measured</strong> across {consumption["measuredSessions"]} sessions; '
              f'{consumption["unrecordedSessions"]} sessions were not recorded.</p>'
              + figure(credits_svg(ledger, consumption), "Dashed bars are sessions whose AI use was not recorded. Credits are never converted to money.")
              + (f'<ul class="cards">{stats}</ul>' if stats else ""))
    detail = ""
    if ledger:
        detail += table(["Session", "Role", "Status", "Calls", "AI credits", "Note"],
                        [[f"<code>{e(s['sessionId'])}</code>", e(s["role"]), e(s["status"]),
                          e(s["totals"]["calls"] if s["totals"] else "not recorded"), e(credits(s["totals"]["aiCredits"] if s["totals"] else None)),
                          e(s["reason"] or "")] for s in ledger["sessions"]])
        detail += "<ul>" + "".join(f"<li>{e(item)}</li>" for item in ledger["limitations"]) + "</ul>"
    detail += table(["Size measure", "Value", "How it was counted", "AI credits per unit"],
                    [[e(n["name"]), e(f"{n['value']:,}"), e(n["basis"]), e(n["aiCreditsPerUnit"])] for n in consumption["normalisers"]])
    out.append(section("consumption", sections[8][1], short.get("consumption"), visual, "Full detail: sessions and size measures", detail))

    # 10. next step
    plan_href = relative(plan["artifacts"]["planHtml"], base, workspace)
    counts = " ".join(pill(f"{label}: {sum(1 for a in plan['agencyInputs'] if a['type'] == key)}", "neutral")
                      for key, label in INPUT_TYPES if any(a["type"] == key for a in plan["agencyInputs"]))
    visual = (phase_flow(plan) + f'<p>What we need from the agency: {counts}</p>'
              f'<a class="diagram-link" href="{e(plan_href)}"><span><strong>Open the plan on a page</strong>'
              f'<span>Phases, agency inputs and entry criteria on one page.</span></span><span class="go" aria-hidden="true">→</span></a>')
    detail = (f"<p>{e(report['nextStep']['summary'])}</p>"
              + table(["ID", "Type", "What we need", "Why", "Linked"],
                      [[e(a["id"]), e(a["type"]), e(a["item"]), e(a["why"]), codes(a["linkedIds"])] for a in plan["agencyInputs"]]))
    out.append(section("next-step", sections[9][1], short.get("next-step"), visual, "Full detail: every agency input", detail))

    inputs = [[e(name), f"<code>{e(ref['path'])}</code>", f"<code>{e(ref['runId'])}</code>"] for name, ref in report["inputs"].items() if ref]
    about = ("<ul>" + "".join(f"<li>{e(item)}</li>" for item in report["limitations"]) + "</ul>"
             + f"<p>Replaces earlier runs: {codes(report['supersedes'])}.</p>" + table(["Input", "Path", "Run"], inputs))
    out.append(f'<div id="about">{details("Limitations, inputs and earlier runs", about)}</div>')

    nav_items = [("at-a-glance", "At a glance")] + [(sid, label) for sid, _, label in sections]
    nav = '<nav class="toc" aria-label="Report sections"><ol>' + "".join(f'<li><a href="#{sid}">{e(label)}</a></li>' for sid, label in nav_items) + "</ol></nav>"
    lede = ("This report answers six questions in plain English. Start with the six cards below, then open "
            "<em>Full detail</em> in any section for the evidence.") if report.get("glance") else e(summary["description"])
    meta = (f"Application assessment report · run <code>{e(report['runId'])}</code> · {e(report['generatedAt'][:10])} · "
            f"status {e(report['status'])} · <a href=\"{e(plan_href)}\">Plan on a page</a>")
    return html_page(f"{report['applicationName']} | Application assessment", "Application assessment", report["applicationName"],
                     lede, meta, nav, "\n".join(out),
                     "Offline report: no scripts or external resources. Ratings are categories, not scores. Effort is a band, never hours or cost. "
                     "AI credits are never converted to money.", theme)


def phase_flow(plan: Record) -> str:
    items = "".join(f'<li><span class="ph">{e(p["id"])}</span><strong>{e(p["name"])}</strong></li>' for p in plan["phases"])
    return f'<ol class="flow" aria-label="Plan phases in order">{items}</ol>'


# --------------------------------------------------------------------------- plan on a page

PLAN_SECTIONS = [("objective", "Objective", "Objective"), ("pathway", "Pathway", "Pathway"), ("phases", "Scope by phase", "Phases"),
                 ("agency-inputs", "What we need from the agency", "Agency inputs"),
                 ("entry-criteria", "Ready to start delivery when…", "Entry criteria"), ("effort", "Effort", "Effort"),
                 ("risks", "Key risks and responses", "Risks")]


def render_plan_html(plan: Record, report: Record, workspace: Path, theme: Theme = DEFAULT_THEME) -> str:
    base = (workspace / plan["artifacts"]["planHtml"]).parent
    report_href = relative(report["artifacts"]["reportHtml"], base, workspace)
    risks = {r["id"]: r for r in report["inactionRisks"]}
    out = []
    out.append(f'<section id="objective"><h2>Objective</h2><p class="in-short"><strong>Goal:</strong> {e(plan["objective"])}</p></section>')
    cond = "Conditional: depends on the agency inputs below." if plan["pathway"]["conditional"] else "Unconditional."
    out.append(f'<section id="pathway"><h2>Pathway</h2><p><strong>{e(plan["pathway"]["label"])}</strong></p><p>{e(cond)}</p></section>')
    cards = "".join(
        f'<li><h3>{e(p["id"])}: {e(p["name"])}</h3><p>{e(p["scope"])}</p><p><strong>Done when:</strong></p>'
        f'<ul class="checklist">{"".join(f"<li>{e(c)}</li>" for c in p["exitCriteria"])}</ul></li>' for p in plan["phases"]
    )
    out.append(f'<section id="phases"><h2>Scope by phase</h2>{phase_flow(plan)}<ul class="cards">{cards}</ul>'
               '<p>Phases are an order of work, not a schedule. No dates, durations or costs.</p></section>')
    groups = ""
    for key, label in INPUT_TYPES:
        items = [a for a in plan["agencyInputs"] if a["type"] == key]
        if items:
            rows = "".join(f'<li><span class="id">{e(a["id"])}</span>{e(a["item"])}<br><small>Why: {e(a["why"])} · Linked: {e(", ".join(a["linkedIds"]))}'
                           f' · Owner: {e(a["owner"] or "to be assigned")}</small></li>' for a in items)
            groups += f'<div><h3>{e(label)} ({len(items)})</h3><ul class="checklist">{rows}</ul></div>'
    out.append(f'<section id="agency-inputs"><h2>What we need from the agency</h2><div class="groups">{groups}</div></section>')
    crit = "".join(f"<li>{e(c)}</li>" for c in plan["entryCriteria"])
    out.append(f'<section id="entry-criteria"><h2>Ready to start delivery when…</h2><p>Tick each box before delivery starts.</p><ul class="checklist">{crit}</ul></section>')
    band = plan["effortBand"]
    band_text = "Withheld: there is not yet enough evidence to size the preferred option." if band == "withheld" else f"Band {band} (T-shirt size, never hours or cost)."
    out.append(f'<section id="effort"><h2>Effort</h2>{figure(effort_svg([{"optionId": plan["pathway"]["optionId"] or "none", "band": band}], plan["pathway"]["optionId"]), band_text)}</section>')
    rows = [[e(k["riskId"]), e(risks[k["riskId"]]["title"]) if k["riskId"] in risks else "", e(k["response"])] for k in plan["keyRisks"]]
    limits = "<ul>" + "".join(f"<li>{e(x)}</li>" for x in plan["limitations"]) + "</ul>"
    out.append(f'<section id="risks"><h2>Key risks and responses</h2>{table(["Risk", "What it is", "Planned response"], rows)}'
               f'{details("Limitations of this plan", limits)}</section>')
    nav = '<nav class="toc" aria-label="Plan sections"><ol>' + "".join(f'<li><a href="#{sid}">{e(label)}</a></li>' for sid, _, label in PLAN_SECTIONS) + "</ol></nav>"
    meta = (f"Plan on a page · run <code>{e(plan['runId'])}</code> · <a href=\"{e(report_href)}\">Full assessment report</a>")
    return html_page(f"{report['applicationName']} | Plan on a page", "Plan on a page", report["applicationName"],
                     e(plan["objective"]), meta, nav, "\n".join(out),
                     "Planning handoff only: no dates, durations, costs, RACI or task backlog. Offline page with no scripts.", theme)


# --------------------------------------------------------------------------- Markdown

def md(text: Any) -> str:
    return ("" if text is None else str(text)).replace("|", "\\|").replace("\n", " ")


def md_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    lines += ["| " + " | ".join(md(cell) for cell in row) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def ticks(values: list[str]) -> str:
    return ", ".join(f"`{v}`" for v in values) if values else "none"


def render_report_md(report: Record, plan: Record, scorecard: Record, ledger: Record | None, workspace: Path) -> str:
    base = (workspace / report["artifacts"]["reportMarkdown"]).parent
    short = report.get("inShort", {})
    s, pw, fx = report["summary"], report["pathway"], report["securityData"]
    out = [f"# {report['applicationName']}: application assessment\n",
           f"Run `{report['runId']}` · {report['generatedAt'][:10]} · status {report['status']} · "
           f"stage {scorecard.get('processStage', 'not recorded')} · decision readiness **{scorecard['overall']['decisionReadiness']}**\n",
           "> The HTML version of this report has the charts (stage tracker, "
           + ("best-practice alignment chart" if scorecard.get("practiceAlignment") else "scorecard radar")
           + ", support timeline, gap chart and more). "
           "This Markdown copy carries the same facts as text.\n"]
    g = report.get("glance")
    if g:
        out.append("## At a glance\n")
        out.append(f"1. **What it does:** {g['whatItDoes']}\n2. **Where it is now:** {g['whereItIsNow']}\n3. **Biggest risks:**\n"
                   + "".join(f"   - {r}\n" for r in g["biggestRisks"])
                   + f"4. **Where it needs to go:** {g['whereItNeedsToGo']}\n5. **The gap:** {g['theGap']}\n6. **Next step:** {g['nextStep']}\n")
    else:
        out.append(f"> {s['headline']}\n")

    def head(index: int) -> None:
        sid, title, _ = sections_for(scorecard)[index]
        out.append(f"## {title}\n")
        if short.get(sid):
            out.append(f"**In short:** {short[sid]}\n")

    head(0)
    out.append(f"{s['headline']}\n\n{s['description']}\n\nWho uses it: {'; '.join(s['users'])}.\n")
    out.append(md_table(["Business function", "What it does", "Features"], [[f["name"], f["description"], ticks(f["featureIds"])] for f in s["functions"]]))
    out.append(md_table(["Information it holds", "Description", "Evidence"], [[a["name"], a["description"], ticks(a["evidence"])] for a in s["informationAssets"]]))
    head(1)
    out.append(report["currentState"]["overview"] + "\n")
    out.append(md_table(["Area", "What it looks like today", "Evidence"], [[c["area"], c["description"], ticks(c["evidence"])] for c in report["currentState"]["characteristics"]]))
    for d in report.get("diagrams", []):
        out.append(f"Interactive diagram ({d['kind']} state): [{d['title']}]({relative(d['htmlPath'], base, workspace)})\n")
    if report["currentState"].get("technicalReport"):
        out.append(f"Technical depth: [technical options report]({relative(report['currentState']['technicalReport'], base, workspace)})\n")
    head(2)
    if pw["conditional"]:
        out.append(f"The target shown is the preferred option ({pw['preferredOptionId']}). It is conditional, not yet an approved target.\n")
    out.append(md_table(["ID", "Area", "Today", "Target", "Gap", "Size", "Change areas", "Evidence"],
                        [[x["id"], x["area"], x["current"], x["target"], x["gap"], x["size"], ticks(x["changeAreaIds"]), ticks(x["evidence"])] for x in report["targetGap"]]))
    head(3)
    out.append(f"Preferred: **{pw['preferredLabel']}**{' (conditional)' if pw['conditional'] else ''}. {pw['rationale']}\n")
    out.append(md_table(["Option", "Label", "Role"], [[a["optionId"], a["label"], a["role"]] for a in pw["alternatives"]]))
    out.append(md_table(["Part of the system", "Disposition", "Note"], [[d["component"], d["disposition"], d["note"]] for d in pw["componentDispositions"]]))
    head(4)
    out.append(md_table(["ID", "Category", "Risk", "If we don't act", "Support ends", "Source", "Evidence", "References"],
                        [[r["id"], r["category"], r["title"], r["consequence"], r["supportEnd"] or "no fixed date",
                          PROVENANCE_LABEL[r["provenance"]] + (f" ({r['agencyInputId']})" if r["agencyInputId"] else ""),
                          ticks(r["evidence"]), "; ".join(r["references"]) or "none"] for r in report["inactionRisks"]]))
    head(5)
    out.append(md_table(["Topic", "Assessment", "Detail", "Confidence", "Source", "Evidence"],
                        [[FACT_TITLE[k], fx[k]["value"], fx[k]["detail"], fx[k]["confidence"],
                          PROVENANCE_LABEL[fx[k]["provenance"]] + (f" ({fx[k]['agencyInputId']})" if fx[k]["agencyInputId"] else ""), ticks(fx[k]["evidence"])]
                         for k in ("exposure", "personalData", "dataClassification", "criticality")]))
    out.append(md_table(["ID", "Point", "Detail", "Source", "Evidence"],
                        [[c["id"], c["title"], c["detail"], PROVENANCE_LABEL[c["provenance"]] + (f" ({c['agencyInputId']})" if c["agencyInputId"] else ""), ticks(c["evidence"])]
                         for c in fx["considerations"]]))
    head(6)
    alignment = scorecard.get("practiceAlignment")
    confidence_rows = [[d["id"], d["name"], RATING_LABEL[d["rating"]], d["finding"], d["businessImpact"], d["nextAction"] or "none needed",
                        d["rule"], ticks(d["evidence"])] for d in scorecard["dimensions"]]
    confidence_headers = ["ID", "Dimension", "Rating", "What we found", "Why it matters", "Next action", "Rule applied", "Evidence"]
    if alignment:
        out.append("Judged against: " + "; ".join(f"[{f['name']}]({f['reference']}) ({f['version']})" for f in alignment["frameworks"]) + ".\n")
        target = alignment["targetOptionId"] or "the target"
        out.append(md_table(["ID", "Area", "Judged against", "Today", f"Expected under {target}", "What we found", "Why the target rating",
                             "Why it matters", "Next action", "Confidence", "Evidence"],
                            [[d["id"], d["name"], "; ".join(f"{r['framework']}: {r['clause']}" for r in d["frameworkRefs"]),
                              ALIGNMENT_LABEL[d["current"]], ALIGNMENT_LABEL[d["target"]], d["finding"], d["targetBasis"], d["businessImpact"],
                              d["nextAction"] or "none needed", d["confidence"], ticks(d["evidence"])] for d in alignment["dimensions"]]))
        out.append("Ratings are categories, not scores, and are not a compliance certification. The target column is what the "
                   "preferred option is designed to achieve if its conditions are met.\n")
        out += [f"- {x}\n" for x in alignment["limitations"]]
        out.append("### How confident is this assessment?\n")
        out.append("This rates the evidence behind this report, not the application. "
                   f"Decision readiness: **{scorecard['overall']['decisionReadiness']}**. {scorecard['overall']['rationale']}\n")
    else:
        out.append(f"Overall readiness: **{scorecard['overall']['decisionReadiness']}**. {scorecard['overall']['rationale']}\n")
    out.append(md_table(confidence_headers, confidence_rows))
    head(7)
    ef = report["effort"]
    out.append(ef["bandBasis"] + "\n")
    out.append(md_table(["Option", "Band", "Points (low–high)", "Basis"],
                        [[o["optionId"], o["band"], "not available" if o["pointsLow"] is None else f"{o['pointsLow']}–{o['pointsHigh']}", o["basis"]] for o in ef["options"]]))
    out.append(md_table(["Skill", "Why it is needed", "Parts", "Availability", "Source"],
                        [[p["name"], p["why"], ticks(p["components"]), p["availability"], PROVENANCE_LABEL[p["provenance"]]] for p in ef["skillProfiles"]]))
    out.append(md_table(["Role", "Focus"], [[r["role"], r["focus"]] for r in ef["roles"]]))
    head(8)
    c = report["consumption"]
    out.append(f"{credits(c['aiCredits'])} AI credits measured across {c['measuredSessions']} sessions; {c['unrecordedSessions']} sessions were not recorded. "
               "Credits are never converted to money.\n")
    if ledger:
        out.append(md_table(["Session", "Role", "Status", "Calls", "AI credits", "Note"],
                            [[f"`{x['sessionId']}`", x["role"], x["status"], x["totals"]["calls"] if x["totals"] else "not recorded",
                              credits(x["totals"]["aiCredits"] if x["totals"] else None), x["reason"] or ""] for x in ledger["sessions"]]))
    out.append(md_table(["Size measure", "Value", "How it was counted", "AI credits per unit"],
                        [[n["name"], f"{n['value']:,}", n["basis"], n["aiCreditsPerUnit"]] for n in c["normalisers"]]))
    head(9)
    out.append(report["nextStep"]["summary"] + "\n")
    out.append(md_table(["ID", "Type", "What we need", "Why", "Linked"], [[a["id"], a["type"], a["item"], a["why"], ticks(a["linkedIds"])] for a in plan["agencyInputs"]]))
    out.append(f"Plan on a page: [{Path(report['nextStep']['planOnAPage']).name}]({relative(report['nextStep']['planOnAPage'], base, workspace)})\n")
    out.append("## Limitations\n\n" + "".join(f"- {x}\n" for x in report["limitations"]))
    out.append(f"\nReplaces earlier runs: {ticks(report['supersedes'])}.\n")
    return "\n".join(out)


def render_plan_md(plan: Record, report: Record) -> str:
    risks = {r["id"]: r for r in report["inactionRisks"]}
    out = [f"# {report['applicationName']}: plan on a page\n",
           md_table(["", ""], [["Objective", plan["objective"]],
                               ["Pathway", plan["pathway"]["label"] + (" (conditional)" if plan["pathway"]["conditional"] else "")],
                               ["Effort", plan["effortBand"]]]),
           "## Scope by phase\n",
           " → ".join(f"**{p['id']}** {p['name']}" for p in plan["phases"]) + "\n",
           md_table(["Phase", "Scope", "Done when"], [[f"{p['id']}: {p['name']}", p["scope"], "; ".join(p["exitCriteria"])] for p in plan["phases"]]),
           "## What we need from the agency\n"]
    for key, label in INPUT_TYPES:
        items = [a for a in plan["agencyInputs"] if a["type"] == key]
        if items:
            out.append(f"### {label}\n\n" + "".join(
                f"- [ ] **{a['id']}** {a['item']}. Why: {a['why']}. Linked: {', '.join(a['linkedIds'])}. Owner: {a['owner'] or 'to be assigned'}.\n" for a in items))
    out.append("## Ready to start delivery when…\n\n" + "".join(f"- [ ] {x}\n" for x in plan["entryCriteria"]))
    out.append("## Key risks and responses\n")
    out.append(md_table(["Risk", "What it is", "Planned response"], [[k["riskId"], risks.get(k["riskId"], {}).get("title", ""), k["response"]] for k in plan["keyRisks"]]))
    out.append("## Limitations\n\n" + "".join(f"- {x}\n" for x in plan["limitations"]))
    return "\n".join(out)


# --------------------------------------------------------------------------- CLI

def load(path: Path) -> Record:
    return json.loads(path.read_text(encoding="utf-8"))


def render(report_path: Path, workspace: Path, theme: Theme | None = None) -> list[Path]:
    theme = theme or load_theme(None, workspace)
    report = load(report_path)
    inputs = report["inputs"]
    plan = load(workspace / inputs["planOnAPage"]["path"])
    scorecard = load(workspace / inputs["scorecard"]["path"])
    ledger = load(workspace / inputs["aiUsage"]["path"]) if inputs.get("aiUsage") else None
    outputs = {
        report["artifacts"]["reportHtml"]: render_report_html(report, plan, scorecard, ledger, workspace, theme),
        report["artifacts"]["reportMarkdown"]: render_report_md(report, plan, scorecard, ledger, workspace),
        plan["artifacts"]["planHtml"]: render_plan_html(plan, report, workspace, theme),
        plan["artifacts"]["planMarkdown"]: render_plan_md(plan, report),
    }
    written = []
    for relative_path, text in outputs.items():
        target = workspace / relative_path
        target.write_text(text, encoding="utf-8")
        written.append(target)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="assessment-report.json of a new (unpublished) report run")
    parser.add_argument("--workspace", type=Path, default=Path("."))
    parser.add_argument("--theme", help="theme preset (e.g. neutral, public-sector) or JSON file; default: the `theme` in "
                        ".github/assessment-report-config.json, else neutral")
    args = parser.parse_args()
    try:
        workspace = args.workspace.resolve()
        for path in render(args.report, workspace, load_theme(args.theme, workspace)):
            print(f"wrote {path}")
    except (OSError, KeyError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
