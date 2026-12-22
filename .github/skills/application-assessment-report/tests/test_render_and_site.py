"""Offline-safety tests for the report renderer and the portfolio site builder (standard library only)."""

from __future__ import annotations

from datetime import date
import hashlib
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


render = load("render_report")
site = load("build_portfolio_site")
DIMENSIONS = [{"name": f"Dimension {i}", "rating": rating} for i, rating in enumerate(
    ["strong", "adequate", "weak", "not-assessed", "adequate", "weak", "strong", "adequate", "adequate", "not-assessed"])]


def page(body: str) -> str:
    return f'<meta http-equiv="Content-Security-Policy" content="{site.CSP}">{body}'


class RendererTests(unittest.TestCase):
    def test_radar_has_no_area_or_numeric_score(self) -> None:
        svg = render.radar_svg(DIMENSIONS)
        self.assertNotIn("<polygon", svg)
        self.assertNotIn("<path", svg)
        self.assertIn("Adequate: ready line", svg)
        self.assertEqual(2, svg.count('class="mark not-assessed"'))
        text = re.sub(r"<[^>]+>", " ", svg)
        self.assertFalse(re.search(r"\b(score|total|average)\b", text, re.IGNORECASE))
        self.assertFalse(re.search(r"\d+\s*/\s*\d+|\d+%", text))

    def test_every_chart_is_static_and_described(self) -> None:
        charts = [
            render.stage_tracker_svg("options-assessed"), render.stage_tracker_svg(None, compact=True),
            render.radar_svg(DIMENSIONS), render.radar_svg(DIMENSIONS, compact=True),
            render.support_timeline_svg([{"id": "RISK-001", "title": "Old runtime", "supportEnd": "2022-04-26"}], date(2026, 10, 25)),
            render.gap_chart_svg([{"id": "GAP-001", "area": "Runtime", "size": "unknown"}]),
            render.effort_svg([{"optionId": "o1", "band": "withheld"}, {"optionId": "o2", "band": "M"}], "o1"),
            render.credits_svg(None, {"aiCredits": None}),
        ]
        for chart in charts:
            with self.subTest(chart=chart[:60]):
                self.assertRegex(chart, r"<title>[^<]+</title><desc>[^<]+</desc>")
                self.assertEqual([], site.check_page("chart", page(chart)))

    def test_zero_ai_credits_render_without_division_by_zero(self) -> None:
        chart = render.credits_svg(None, {"aiCredits": 0})
        self.assertIn("0.00", chart)
        self.assertEqual([], site.check_page("zero credits", page(chart)))

    def test_support_status_uses_report_date(self) -> None:
        risks = [{"id": "RISK-001", "title": "a", "supportEnd": "2020-01-01"},
                 {"id": "RISK-002", "title": "b", "supportEnd": "2027-03-01"},
                 {"id": "RISK-003", "title": "c", "supportEnd": "2030-01-01"}]
        svg = render.support_timeline_svg(risks, date(2026, 10, 25))
        self.assertIn("Support ended 2020-01-01", svg)
        self.assertIn("Support ends soon 2027-03-01", svg)
        self.assertIn("Supported until 2030-01-01", svg)

    def test_untrusted_text_is_escaped(self) -> None:
        svg = render.gap_chart_svg([{"id": "GAP-001", "area": '<script>alert("x")</script>', "size": "small"}])
        self.assertNotIn("<script>", svg)
        self.assertIn("&lt;script&gt;", svg)

    def test_report_style_has_no_resource_urls_or_placeholders(self) -> None:
        self.assertNotRegex(render.STYLE, r"url\s*\(|@import|\{\{|\}\}")

    def test_alignment_chart_is_static_ordinal_and_described(self) -> None:
        ratings = ["aligned", "partly-aligned", "not-aligned", "not-assessed"]
        alignment = {"targetOptionId": "T2", "targetConditional": True, "dimensions": [
            {"id": f"BP-{i}", "name": f"Area {i}", "current": ratings[i % 4], "target": ratings[(i + 1) % 4]} for i in range(10)]}
        chart = render.alignment_svg(alignment)
        self.assertEqual([], site.check_page("chart", page(chart)))
        self.assertRegex(chart, r"<title>[^<]+</title><desc>[^<]+</desc>")
        self.assertIn("Expected under T2 (conditional)", chart)
        self.assertEqual(11, chart.count('class="al-today"'))
        text = re.sub(r"<[^>]+>", " ", chart)
        self.assertFalse(re.search(r"\b(score|total|average)\b|\d+\s*/\s*\d+|\d+%", text, re.IGNORECASE))
        alignment["targetOptionId"] = None
        self.assertNotIn('class="al-target"', render.alignment_svg(alignment))
        self.assertEqual([], site.check_page("mini", page(render.alignment_mini_svg(alignment["dimensions"]))))

    def test_sections_switch_to_alignment_only_when_present(self) -> None:
        self.assertEqual("7. Assessment scorecard", render.sections_for({})[6][1])
        self.assertEqual("7. Best-practice alignment", render.sections_for({"practiceAlignment": {"x": 1}})[6][1])

    def test_tables_get_resizable_headings_and_unbroken_short_cells(self) -> None:
        html = ('<table><thead><tr><th scope="col">#</th><th>Finding</th></tr></thead><tbody><tr><th>Row</th>'
                '<td>RV-01</td><td class="x">🟠 High</td><td>A long finding that is allowed to wrap across lines</td>'
                "<td>a<br>b</td></tr></tbody></table>")
        out = render.enhance_tables(html)
        self.assertIn('<th scope="col"><div class="rs">#</div></th>', out)
        self.assertIn('<th><div class="rs">Finding</div></th>', out)
        self.assertIn("<th>Row</th>", out)
        self.assertIn('<td class="nw">RV-01</td>', out)
        self.assertIn('<td class="nw x">🟠 High</td>', out)
        self.assertIn("<td>A long finding that is allowed to wrap across lines</td>", out)
        long_text = "word " * 20
        self.assertIn(f'<td class="lc">{long_text}</td>', render.enhance_tables(f"<td>{long_text}</td>"))
        self.assertIn("<td>a<br>b</td>", out)
        self.assertEqual(out, render.enhance_tables(out))
        self.assertEqual(re.sub(r"<[^>]+>", "", html), re.sub(r"<[^>]+>", "", out))
        self.assertEqual([], site.check_page("t", page(out)))
        self.assertIn("resize: horizontal", render.STYLE)

    def test_templates_share_the_report_theme(self) -> None:
        assets = SCRIPTS.parent / "assets"
        templates = [assets / f"{name}.template.html" for name in ("application-assessment-report", "plan-on-a-page")]
        for path in templates:
            with self.subTest(template=path.name):
                text = path.read_text(encoding="utf-8")
                style = re.search(r"<style>(.*?)</style>", text, re.DOTALL)
                self.assertIsNotNone(style)
                self.assertEqual(render.STYLE.strip(), style.group(1).strip(), "re-sync the template stylesheet from render_report.STYLE")
                self.assertIn('class="govbar"', text)

    def test_options_report_template_keeps_its_distinct_stylesheet(self) -> None:
        options = SCRIPTS.parent.parent / "modernisation-options-assessment" / "assets" / "assessment.template.html"
        if options.is_file():
            text = options.read_text(encoding="utf-8")
            style = re.search(r"<style>(.*?)</style>", text, re.DOTALL)
            self.assertIsNotNone(style)
            self.assertNotEqual(render.STYLE.strip(), style.group(1).strip())


class ThemeTests(unittest.TestCase):
    def test_presets_load_and_default_is_neutral(self) -> None:
        self.assertEqual("neutral", render.DEFAULT_THEME.id)
        self.assertEqual(render.DEFAULT_THEME.style, render.STYLE)
        self.assertNotIn("Public sector", render.govbar())
        public_sector = render.load_theme("public-sector")
        self.assertIn("<strong>Public sector</strong>", render.govbar(theme=public_sector))
        self.assertIn("--brand: #0f6b63;", public_sector.style)
        for theme in (render.DEFAULT_THEME, public_sector):
            self.assertNotIn("${", theme.style)
            self.assertNotRegex(theme.style, r"url\s*\(|@import|</style")

    def test_theme_values_are_restricted(self) -> None:
        for bad in ({"light": {"brand": "red;}</style><script>"}}, {"fontFamily": "x; } body { background: url(http://a)"},
                    {"styleComment": "*/ body {}"}, {"lang": "en\"><script>"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                render.load_theme({"extends": "neutral", **bad})
        with self.assertRaises(ValueError):
            render.load_theme("../../etc/passwd")
        with self.assertRaises(ValueError):
            render.load_theme("no-such-theme")

    def test_extends_and_workspace_config(self) -> None:
        custom = render.load_theme({"extends": "public-sector", "masthead": {"title": "Agency <X>"}})
        self.assertIn("Agency &lt;X&gt;", render.govbar(theme=custom))
        self.assertIn("Application modernisation assessment", render.govbar(theme=custom))
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            self.assertEqual("neutral", render.load_theme(None, workspace).id)
            (workspace / ".github").mkdir()
            (workspace / ".github" / "assessment-report-config.json").write_text('{"theme": "public-sector"}', encoding="utf-8")
            self.assertEqual("public-sector", render.load_theme(None, workspace).id)
            self.assertEqual("neutral", render.load_theme("neutral", workspace).id)
            (workspace / "brand.json").write_text('{"extends": "neutral", "id": "contoso", "light": {"brand": "#123456"}}',
                                                  encoding="utf-8")
            brand = render.load_theme("brand.json", workspace)
            self.assertEqual("contoso", brand.id)
            self.assertIn("--brand: #123456;", brand.style)

    def test_pages_use_the_theme(self) -> None:
        public_sector = render.load_theme({"extends": "public-sector", "lang": "en-GB"})
        html = site.page("T", [("Assessment portfolio", None)], "H", "<p>x</p>", theme=public_sector)
        self.assertIn('<html lang="en-GB">', html)
        self.assertIn("not an official government publication", html)
        self.assertEqual([], site.check_page("t", html))
        plain = site.page("T", [("Assessment portfolio", None)], "H", "<p>x</p>")
        self.assertNotIn("official government publication", plain)
        themed, errors = site.apply_theme(plain, [("Assessment portfolio", None)], 0, public_sector)
        self.assertEqual([], errors)
        self.assertIn(f"<style>{public_sector.style}</style>", themed)


class SiteTests(unittest.TestCase):
    def test_rewrites_links_with_attributes_in_any_order(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "run"
            source.mkdir()
            target = source / "assessment-report.json"
            target.write_text("{}", encoding="utf-8")
            output = site.rewrite_links(
                '<a class="source" href="assessment-report.json#summary">Report &amp; plan</a>',
                source, {target.resolve(): "assessment-report.html"},
            )
            self.assertIn('href="assessment-report.html#summary"', output)
            self.assertIn('class="source"', output)
            self.assertIn("Report &amp; plan</a>", output)

    def test_unpublished_local_links_become_text_without_dropping_surrounding_html(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            html = '<p>Before <a class="source" href="missing.json">missing <strong>evidence</strong></a> after.</p>'
            self.assertEqual("<p>Before missing <strong>evidence</strong> after.</p>",
                             site.rewrite_links(html, source, {}))

    def test_apply_theme_restyles_without_touching_content(self) -> None:
        old = (f'<!doctype html><html><head><meta http-equiv="Content-Security-Policy" content="{site.CSP}">'
               '<style>body { color: teal; }</style></head><body>\n<a class="skip" href="#c">Skip</a>\n'
               '<header><div class="eyebrow">Plan &amp; scope</div><h1>App</h1></header><main id="c"><p>Fact 42</p></main></body></html>')
        crumbs = [("Assessment portfolio", "../index.html"), ("App", "index.html")]
        html, errors = site.apply_theme(old, crumbs, 1)
        self.assertEqual([], errors)
        self.assertIn(f"<style>{render.STYLE}</style>", html)
        self.assertNotIn("color: teal", html)
        self.assertLess(html.index('class="skip"'), html.index('class="govbar"'))
        self.assertIn('<a href="../index.html">Assessment portfolio</a>', html)
        self.assertIn('<li aria-current="page">Plan &amp; scope</li>', html)
        self.assertNotIn('class="eyebrow"', html)
        self.assertIn("<main id=\"c\"><p>Fact 42</p></main>", html)
        self.assertEqual(1, html.count('class="govbar"'))
        self.assertEqual([], site.check_page("p", html))
        again, _ = site.apply_theme(html, crumbs, 1)
        self.assertEqual(1, again.count('class="govbar"'))

    def test_apply_theme_requires_a_stylesheet(self) -> None:
        _, errors = site.apply_theme("<html><body></body></html>", [], 1)
        self.assertTrue(errors)

    def test_static_svg_and_details_are_allowed(self) -> None:
        self.assertEqual([], site.check_page("p", page(render.radar_svg(DIMENSIONS) + "<details><summary>x</summary></details>")))

    def test_active_svg_is_rejected(self) -> None:
        for snippet in ('<svg><foreignObject></foreignObject></svg>', '<svg><script></script></svg>',
                        '<svg><a href="https://example.test"></a></svg>', '<svg><image href="x.png"/></svg>',
                        '<svg><rect style="fill:url(#a)"/></svg>', '<svg onload="x()"></svg>'):
            with self.subTest(snippet=snippet):
                self.assertTrue(site.check_page("p", page(snippet)))

    def test_diagram_page_is_verified_and_gets_narrow_csp(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "d.html"
            source.write_text("<!doctype html><html><head><title>d</title></head><body><script>let a=1;</script></body></html>", encoding="utf-8")
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            html, errors = site.publish_diagram(source, digest, "d")
            self.assertEqual([], errors)
            self.assertEqual([], site.check_diagram_page("d", html))
            self.assertIn("connect-src 'none'", html)
            _, errors = site.publish_diagram(source, "0" * 64, "d")
            self.assertIn("d: diagram hash does not match the report", errors)
            source.write_text('<html><head></head><body><script src="https://cdn.example.test/x.js"></script></body></html>', encoding="utf-8")
            _, errors = site.publish_diagram(source, hashlib.sha256(source.read_bytes()).hexdigest(), "d")
            self.assertTrue(any("external resource" in error for error in errors))

    def test_diagram_page_without_csp_is_rejected(self) -> None:
        self.assertTrue(site.check_diagram_page("d", "<html><head><title>x</title></head></html>"))


if __name__ == "__main__":
    unittest.main()
