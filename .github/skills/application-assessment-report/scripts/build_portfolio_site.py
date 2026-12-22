"""Build an offline, script-free portfolio site from compiled application assessment reports.

Standard library only. Reads the latest `application-assessment-report` run per
application under `compiled-assessment/` and publishes HTML only (no JSON or source):
an index plus, per application, the assessment report, plan on a page, technical
options report and the end-to-end review rendered from Markdown.

Published report, plan and options pages get the configured theme (see render_report.load_theme) at publish time (stylesheet, masthead bar,
breadcrumb and resizable table columns); the run files themselves are never edited.

Every page keeps the strict no-script CSP and may contain only static inline SVG. The one
exception is the interactive architecture diagrams listed in a report's `diagrams`: their
SHA-256 is verified, they must load nothing from the network, and they get a narrow CSP that
allows inline script but no connections, frames, forms or external resources.
"""

from __future__ import annotations

import argparse
import hashlib
from html import escape, unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_report import (ALIGNMENT_LABEL, ALIGNMENT_PILL, DEFAULT_THEME, STAGE_LABEL, STYLE as REPORT_STYLE, Theme,  # noqa: E402
                           alignment_mini_svg, enhance_tables, load_theme,
                           govbar, radar_svg, stage_tracker_svg)

CSP = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
DIAGRAM_CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; "
               "img-src data: blob:; connect-src 'none'; base-uri 'none'; form-action 'none'")
FORBIDDEN_TAGS = re.compile(r"<\s*(script|iframe|object|embed|link|img|video|audio|source|form|base)\b", re.IGNORECASE)
SVG_ELEMENTS = {"svg", "g", "path", "rect", "circle", "ellipse", "line", "polyline", "polygon", "text", "tspan", "title", "desc"}
EXTERNAL_RESOURCE = re.compile(
    r"""(\b(src|href|xlink:href|action|poster|data)\s*=\s*["']?\s*(https?:|//|\\\\|ftp:|file:))"""
    r"""|@import|url\s*\(\s*["']?\s*(https?:|//|ftp:|file:)"""
    r"""|<\s*(iframe|object|embed|base|link|form|meta\s+http-equiv\s*=\s*["']?refresh)\b""",
    re.IGNORECASE,
)
STYLE = REPORT_STYLE
LABEL = {"strong": "Strong", "adequate": "Adequate", "weak": "Weak", "not-assessed": "Not assessed"}
STYLE_BLOCK = re.compile(r"<style>.*?</style>", re.DOTALL | re.IGNORECASE)
GOVBAR_BLOCK = re.compile(r'<div class="govbar">.*?</div>\n?', re.DOTALL)
EYEBROW = re.compile(r'<div class="eyebrow">(.*?)</div>', re.DOTALL)
SKIP_LINK = re.compile(r'<a class="skip"[^>]*>.*?</a>\n?', re.DOTALL)
DOCUMENTS = [
    ("assessment-report.html", "Assessment report", "The plain-English report: what it does, where it is now, risks, scorecard and the recommended path."),
    ("plan-on-a-page.html", "Plan on a page", "Phases, what we need from the agency and when delivery can start, on one page."),
    ("options-report.html", "Technical options report", "The evidence-led architecture review of every modernisation option, for technical readers."),
    ("review.html", "End-to-end review", "The independent review of the assessment and how each finding was resolved."),
]
Crumbs = list[tuple[str, str | None]]
READINESS_CLASS = {"ready": "ok", "conditional": "soon", "not-ready": "ended"}


def breadcrumb(crumbs: Crumbs) -> str:
    items = []
    for index, (label, href) in enumerate(crumbs):
        if index == len(crumbs) - 1:
            items.append(f'<li aria-current="page">{escape(label)}</li>')
        elif href:
            items.append(f'<li><a href="{escape(href)}">{escape(label)}</a></li>')
        else:
            items.append(f"<li>{escape(label)}</li>")
    return f'<nav class="breadcrumb" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'


def portfolio_link(depth: int) -> tuple[str, str]:
    return ("../" * depth + "index.html", "Assessment portfolio")


def page(title: str, crumbs: Crumbs, heading: str, body: str, lede: str = "", depth: int = 0,
         theme: Theme = DEFAULT_THEME) -> str:
    lede_html = f'<p class="lede">{lede}</p>' if lede else ""
    note = f" {escape(theme.footer_note)}" if theme.footer_note else ""
    return (
        f'<!doctype html>\n<html lang="{escape(theme.lang)}">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">\n'
        f"<title>{escape(title)}</title>\n<style>{theme.style}</style>\n</head>\n<body>\n"
        f'<a class="skip" href="#content">Skip to content</a>\n{govbar(portfolio_link(depth) if depth else None, theme)}\n'
        f"<header>{breadcrumb(crumbs)}<h1>{escape(heading)}</h1>{lede_html}</header>\n"
        f'<main id="content">\n{enhance_tables(body)}\n</main>\n'
        "<footer>Private assessment portfolio. Generated from compiled assessment runs; HTML only, no JSON or source."
        f"{note}</footer>\n"
        "</body>\n</html>\n"
    )


def apply_theme(html: str, crumbs: Crumbs, depth: int, theme: Theme = DEFAULT_THEME) -> tuple[str, list[str]]:
    """Publish a run page with the current theme without editing the run: swap the stylesheet, add the masthead bar,
    turn the eyebrow into a breadcrumb and make table columns resizable. The text of the page is left untouched."""
    html, count = STYLE_BLOCK.subn(lambda _: f"<style>{theme.style}</style>", html, count=1)
    if count != 1:
        return html, ["page has no stylesheet to theme"]
    bar = govbar(portfolio_link(depth), theme) + "\n"
    html = GOVBAR_BLOCK.sub("", html, count=1)
    skip = SKIP_LINK.search(html)
    if skip:
        html = html[:skip.end()] + ("" if skip.group(0).endswith("\n") else "\n") + bar + html[skip.end():]
    else:
        body = re.search(r"<body[^>]*>\n?", html, re.IGNORECASE)
        if body is None:
            return html, ["page has no <body>"]
        html = html[:body.end()] + bar + html[body.end():]
    eyebrow = EYEBROW.search(html)
    if eyebrow:
        label = unescape(re.sub(r"<[^>]+>", "", eyebrow.group(1))).strip()
        html = html[:eyebrow.start()] + breadcrumb(crumbs + [(label, None)]) + html[eyebrow.end():]
    return enhance_tables(html), []


def inline(text: str) -> str:
    text = escape(text, quote=True)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![*\w])\*([^*\s][^*]*)\*(?![*\w])", r"<em>\1</em>", text)

    def link(match: re.Match[str]) -> str:
        label, url = match.group(1), match.group(2)
        return f'<a href="{url}">{label}</a>' if url.startswith(("https://", "#")) else label

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)


def render_markdown(markdown: str) -> str:
    """Render a safe Markdown subset: headings, tables, lists, quotes, paragraphs."""
    lines = re.sub(r"^---\n.*?\n---\n", "", markdown, flags=re.DOTALL).splitlines()
    out: list[str] = []
    index = 0
    block_start = re.compile(r"^(#|\||>|[-*]\s|\d+\.\s)")
    while index < len(lines):
        stripped = lines[index].strip()
        if not stripped or stripped.startswith("<!--"):
            index += 1
            continue
        heading = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading:
            level = min(len(heading.group(1)) + 1, 4)
            slug = re.sub(r"[^a-z0-9]+", "-", heading.group(2).lower()).strip("-")
            out.append(f'<h{level} id="{slug}">{inline(heading.group(2))}</h{level}>')
            index += 1
            continue
        if stripped.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(lines[index].strip())
                index += 1
            cells = [[cell.strip() for cell in row.strip("|").split("|")] for row in rows]
            body_rows = [row for row in cells[1:] if not all(re.fullmatch(r":?-{2,}:?", cell or "--") for cell in row)]
            html = "<thead><tr>" + "".join(f"<th>{inline(cell)}</th>" for cell in cells[0]) + "</tr></thead><tbody>"
            html += "".join("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>" for row in body_rows)
            out.append(f'<div class="table-wrap"><table>{html}</tbody></table></div>')
            continue
        if re.match(r"^([-*]|\d+\.)\s+", stripped):
            ordered = bool(re.match(r"^\d+\.", stripped))
            items = []
            while index < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[index]):
                items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[index]))
                index += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(item)}</li>" for item in items) + f"</{tag}>")
            continue
        if stripped.startswith(">"):
            quote = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                quote.append(lines[index].strip().lstrip("> "))
                index += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
            continue
        paragraph = []
        while index < len(lines) and lines[index].strip() and (not paragraph or not block_start.match(lines[index].strip())):
            paragraph.append(lines[index].strip())
            index += 1
        out.append(f"<p>{inline(' '.join(paragraph))}</p>")
    return "\n".join(out)


def rewrite_links(html: str, source_dir: Path, mapping: dict[Path, str]) -> str:
    """Point links at published pages; turn links to unpublished files into plain text."""

    class Rewriter(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=False)
            self.parts: list[str] = []
            self.anchor_stack: list[bool] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag != "a":
                self.parts.append(self.get_starttag_text())
                return
            attributes = dict(attrs)
            href = attributes.get("href") or ""
            if href.startswith(("https://", "#")):
                self.anchor_stack.append(True)
                self.parts.append(self.get_starttag_text())
                return
            path, separator, fragment = href.partition("#")
            target = (source_dir / path).resolve()
            published = mapping.get(target)
            if published is None:
                self.anchor_stack.append(False)
                return
            attributes["href"] = published + (f"#{fragment}" if separator else "")
            self.anchor_stack.append(True)
            rendered = "".join(
                f' {name}="{escape(value or "", quote=True)}"'
                for name, value in attributes.items()
            )
            self.parts.append(f"<a{rendered}>")

        def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            self.parts.append(self.get_starttag_text())

        def handle_endtag(self, tag: str) -> None:
            if tag == "a" and self.anchor_stack:
                if self.anchor_stack.pop():
                    self.parts.append("</a>")
                return
            self.parts.append(f"</{tag}>")

        def handle_data(self, data: str) -> None:
            self.parts.append(data)

        def handle_entityref(self, name: str) -> None:
            self.parts.append(f"&{name};")

        def handle_charref(self, name: str) -> None:
            self.parts.append(f"&#{name};")

        def handle_comment(self, data: str) -> None:
            self.parts.append(f"<!--{data}-->")

        def handle_decl(self, decl: str) -> None:
            self.parts.append(f"<!{decl}>")

    parser = Rewriter()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts)


class SvgChecker(HTMLParser):
    """Inline SVG may contain only static drawing elements, with no links or references."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.errors: list[str] = []

    def check(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.depth or tag == "svg":
            if tag not in SVG_ELEMENTS:
                self.errors.append(f"disallowed SVG element {tag}")
            if any(key in {"href", "xlink:href"} for key, _ in attrs):
                self.errors.append("SVG must not link or reference resources")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.check(tag, attrs)
        if self.depth or tag == "svg":
            self.depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.check(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if self.depth:
            self.depth -= 1


def check_page(name: str, html: str) -> list[str]:
    errors = []
    svg = SvgChecker()
    svg.feed(html)
    errors.extend(f"{name}: {message}" for message in svg.errors)
    if re.search(r"url\s*\(|@import", html, re.IGNORECASE):
        errors.append(f"{name}: CSS resource URL or import present")
    if f'content="{CSP}"' not in html:
        errors.append(f"{name}: missing restrictive CSP")
    if FORBIDDEN_TAGS.search(html):
        errors.append(f"{name}: active or external element present")
    if "{{" in html or "}}" in html:
        errors.append(f"{name}: unresolved template placeholder")
    if re.search(r"<[^>]+\son\w+\s*=", html, re.IGNORECASE) or re.search(r"javascript:", html, re.IGNORECASE):
        errors.append(f"{name}: event handler or javascript URL present")
    for href in re.findall(r'href="([^"]+)"', html):
        if not (href.startswith(("https://", "#")) or re.fullmatch(r"[\w./-]+(#[\w-]+)?", href)):
            errors.append(f"{name}: unsafe link {href}")
    return errors


def publish_diagram(source: Path, expected_sha256: str, name: str) -> tuple[str | None, list[str]]:
    """Verify an interactive diagram page and return it with the narrow diagram CSP injected."""
    if not source.is_file():
        return None, [f"{name}: missing diagram source {source}"]
    data = source.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_sha256:
        return None, [f"{name}: diagram hash does not match the report"]
    html = data.decode("utf-8")
    errors = [f"{name}: diagram loads an external resource: {match.group(0)[:60]}" for match in EXTERNAL_RESOURCE.finditer(html)]
    head = re.search(r"<head[^>]*>", html, re.IGNORECASE)
    if head is None:
        return None, errors + [f"{name}: diagram has no <head>"]
    meta = f'\n<meta http-equiv="Content-Security-Policy" content="{DIAGRAM_CSP}">'
    return html[:head.end()] + meta + html[head.end():], errors


def check_diagram_page(name: str, html: str) -> list[str]:
    errors = []
    head = re.search(r"<head[^>]*>\s*<meta http-equiv=\"Content-Security-Policy\" content=\"([^\"]*)\">", html, re.IGNORECASE)
    if head is None or head.group(1) != DIAGRAM_CSP:
        errors.append(f"{name}: diagram CSP must be the first element in <head>")
    if EXTERNAL_RESOURCE.search(html):
        errors.append(f"{name}: diagram loads an external resource")
    return errors


def latest_reports(workspace: Path) -> list[Path]:
    root = workspace / "compiled-assessment"
    if not root.is_dir():
        return []
    reports = []
    for app_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        candidates = sorted(app_dir.glob("*/assessment-report.json"))
        if candidates:
            reports.append(candidates[-1])
    return reports


def build(workspace: Path, out: Path, theme: Theme | None = None) -> list[str]:
    theme = theme or load_theme(None, workspace)
    errors: list[str] = []
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / ".nojekyll").write_text("")
    rows: list[str] = []
    tiles: list[str] = []
    for report_path in latest_reports(workspace):
        report = json.loads(report_path.read_text(encoding="utf-8"))
        app = re.sub(r"[^a-z0-9-]", "-", report["applicationId"].lower())
        app_out = out / app
        app_out.mkdir()
        inputs = report["inputs"]
        scorecard = json.loads((workspace / inputs["scorecard"]["path"]).read_text(encoding="utf-8"))
        plan = json.loads((workspace / inputs["planOnAPage"]["path"]).read_text(encoding="utf-8"))
        published: dict[Path, str] = {
            (workspace / report["artifacts"]["reportHtml"]).resolve(): "assessment-report.html",
            (workspace / plan["artifacts"]["planHtml"]).resolve(): "plan-on-a-page.html",
        }
        review_md = None
        if inputs["assessment"]:
            assessment = json.loads((workspace / inputs["assessment"]["path"]).read_text(encoding="utf-8"))
            published[(workspace / assessment["artifacts"]["assessmentHtml"]).resolve()] = "options-report.html"
        if inputs["review"]:
            candidate = (workspace / inputs["review"]["path"]).resolve().parent / "review.md"
            if candidate.is_file():
                review_md = candidate
                published[review_md] = "review.html"
        diagrams = {}
        for diagram in report.get("diagrams", []):
            name = f"diagram-{diagram['kind']}.html"
            source = (workspace / diagram["htmlPath"]).resolve()
            html, problems = publish_diagram(source, diagram["sha256"], f"{app}/{name}")
            errors.extend(problems)
            if html is not None:
                problems = check_diagram_page(f"{app}/{name}", html)
                errors.extend(problems)
                if not problems:
                    (app_out / name).write_text(html, encoding="utf-8")
                    published[source] = name
                    diagrams[name] = diagram["title"]
        name_html = escape(report["applicationName"])
        crumbs: Crumbs = [("Assessment portfolio", "../index.html"), (report["applicationName"], "index.html")]
        for source, name in list(published.items()):
            if name in diagrams:
                continue
            if source == review_md:
                body = rewrite_links(render_markdown(source.read_text(encoding="utf-8")), source.parent, published)
                html = page(f"{report['applicationName']} | End-to-end review", crumbs + [("End-to-end review", None)],
                            f"{report['applicationName']}: end-to-end review", body, depth=1, theme=theme)
            elif source.is_file():
                html, problems = apply_theme(rewrite_links(source.read_text(encoding="utf-8"), source.parent, published), crumbs, 1, theme)
                errors.extend(f"{app}/{name}: {problem}" for problem in problems)
            else:
                errors.append(f"Missing published source: {source}")
                continue
            errors.extend(check_page(f"{app}/{name}", html))
            (app_out / name).write_text(html, encoding="utf-8")
        tally = {rating: sum(1 for d in scorecard["dimensions"] if d["rating"] == rating) for rating in LABEL}
        preferred = next((o for o in report["effort"]["options"] if o["optionId"] == report["pathway"]["preferredOptionId"]), None)
        band = preferred["band"] if preferred else "withheld"
        credits = report["consumption"]["aiCredits"]
        readiness = scorecard["overall"]["decisionReadiness"]
        readiness_pill = f'<span class="pill {READINESS_CLASS.get(readiness, "neutral")}">{escape(readiness)}</span>'
        conditional = " (conditional)" if report["pathway"]["conditional"] else ""
        chips = " ".join(f'<span class="rating {r}">{LABEL[r]} {tally[r]}</span>' for r in LABEL if tally[r])
        credit_text = "-" if credits is None else f"{credits:,.2f}"
        if report["consumption"]["unrecordedSessions"]:
            credit_text += " + unrecorded"
        stage = scorecard.get("processStage")
        stage_text = escape(STAGE_LABEL.get(stage, "not recorded"))
        alignment = scorecard.get("practiceAlignment")
        if alignment:
            adims = alignment["dimensions"]
            alignment_chips = " ".join(
                f'<span class="pill {ALIGNMENT_PILL[r]}">{ALIGNMENT_LABEL[r]} {n}</span>'
                for r in ALIGNMENT_LABEL if (n := sum(1 for d in adims if d["current"] == r)))
            scorecard_facts = (f'<div><dt>Best-practice alignment today</dt><dd>{alignment_mini_svg(adims)}{alignment_chips}</dd></div>'
                               f"<div><dt>Assessment confidence</dt><dd>{readiness_pill}</dd></div>")
            chips = alignment_chips
        else:
            scorecard_facts = (f"<div><dt>Decision readiness</dt><dd>{readiness_pill}</dd></div>"
                               f'<div><dt>Scorecard</dt><dd>{radar_svg(scorecard["dimensions"], compact=True)}{chips}</dd></div>')
        facts = (
            f'<dl class="facts"><div><dt>Process stage</dt><dd>{stage_tracker_svg(stage, compact=True)}{stage_text}</dd></div>'
            f"{scorecard_facts}"
            f'<div><dt>Recommended path</dt><dd>{escape(report["pathway"]["preferredLabel"])}{conditional}</dd></div>'
            f"<div><dt>Effort band</dt><dd>{escape(band)}</dd></div><div><dt>AI credits</dt><dd>{credit_text}</dd></div></dl>"
        )
        docs = [(name, label, text) for name, label, text in DOCUMENTS if (app_out / name).exists()]
        docs += [(name, f"Interactive diagram: {title}", "An interactive architecture diagram on its own page. Works offline.")
                 for name, title in diagrams.items()]
        cards = "".join(f'<li><a class="doc-card" href="{name}"><strong>{escape(label)}</strong><span>{escape(text)}</span></a></li>'
                        for name, label, text in docs)
        app_index = page(f"{report['applicationName']} | Assessment", [("Assessment portfolio", "../index.html"), (report["applicationName"], None)],
                         report["applicationName"], f'<section aria-labelledby="docs-h"><h2 id="docs-h">Documents</h2><ul class="doc-grid">{cards}</ul></section>'
                         f'<section aria-labelledby="facts-h"><h2 id="facts-h">Where it stands</h2>{facts}</section>',
                         escape(report["summary"]["headline"]), depth=1, theme=theme)
        errors.extend(check_page(f"{app}/index.html", app_index))
        (app_out / "index.html").write_text(app_index, encoding="utf-8")
        tiles.append(f'<li><h3><a href="{app}/index.html">{name_html}</a></h3><p>{escape(report["summary"]["headline"])}</p>{facts}</li>')
        rows.append(
            f'<tr><td><a href="{app}/index.html">{name_html}</a></td><td>{stage_text}</td><td>{readiness_pill}</td><td>{chips}</td>'
            f'<td>{escape(report["pathway"]["preferredLabel"])}{conditional}</td><td>{escape(band)}</td><td>{credit_text}</td></tr>'
        )
    if rows:
        body = (f'<section aria-labelledby="apps-h"><h2 id="apps-h">Applications</h2><ul class="app-grid">{"".join(tiles)}</ul>'
                '<details><summary>Compare applications in a table</summary><div class="inner"><div class="table-wrap"><table><thead><tr>'
                "<th>Application</th><th>Process stage</th><th>Readiness</th><th>Alignment today / scorecard</th><th>Pathway</th><th>Effort band</th>"
                "<th>AI credits</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div></div></details></section>")
    else:
        body = "<p>No application assessment reports found.</p>"
    index = page("Application modernisation assessments", [("Assessment portfolio", None)], "Application assessment portfolio",
                 body, "One consistent view of each application and where it sits in the assessment process. "
                 "Ratings are categories, not numeric scores; effort is a T-shirt band, never hours or cost.", theme=theme)
    errors.extend(check_page("index.html", index))
    (out / "index.html").write_text(index, encoding="utf-8")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path, default=Path("_site"))
    parser.add_argument("--theme", help="theme preset (e.g. neutral, public-sector) or JSON file; default: the `theme` in "
                        ".github/assessment-report-config.json, else neutral")
    args = parser.parse_args()
    workspace = args.workspace.resolve()
    try:
        theme = load_theme(args.theme, workspace)
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    errors = build(workspace, args.out.resolve(), theme)
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)
    print(f"Site written to {args.out} with {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
