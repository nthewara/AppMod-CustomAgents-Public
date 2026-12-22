#!/usr/bin/env python3
"""Turn a GHAS snapshot (from fetch_ghas.py) into a customer-facing report.

Outputs in --out-dir:
  summary.json   every number the report shows; read this to write narrative.md
  findings.csv   one row per open alert (no secret values), for Excel
  report.html    self-contained report (no external assets), print-to-PDF friendly

Examples
  # pass 1 - numbers only, to decide app grouping and write the narrative
  build_report.py customer.snapshot.json --customer "<Customer>" --group-by folder --summary-only --out-dir out/

  # pass 2 - final report with narrative and modernize assessment cross-reference
  build_report.py customer.snapshot.json --customer "<Customer>" --group-by folder \
      --narrative out/narrative.md \
      --modernize-report path/to/.github/modernize/assessment/reports-*/aggregate-report.json \
      --out-dir out/

Python 3.8+, stdlib only. Never contacts GitHub.
"""
import argparse
import collections
import csv
import datetime as dt
import html
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MAP = os.path.join(HERE, "..", "assets", "modernization_map.json")

SEV = ["critical", "high", "medium", "low"]
SEV_RANK = {s: i for i, s in enumerate(SEV)}
SEV_LABEL = {"critical": "Critical", "high": "High", "medium": "Medium", "low": "Low"}
ORIGIN_LABEL = {
    "first-party": ("Application code", "Code the customer wrote and maintains."),
    "vendored": ("Bundled third-party library", "A copy of an open-source library committed into the source tree, such as jQuery, AngularJS, Bootstrap or AjaxControlToolkit. Replace it with a current, package-managed version rather than patching it."),
    "backup": ("Backup or duplicate copy", "Files under Backup, Old or Copy folders. Delete them rather than fix them."),
    "test": ("Test or non-production", "Unit tests, test harnesses and test-environment configuration. Lower exposure, but still fix secrets and injection findings here."),
}
TIERS = [("immediate", "Immediate", "■"), ("high", "High", "▲"), ("medium", "Medium", "●"), ("low", "Low", "○")]
e = lambda s: html.escape("" if s is None else str(s))
LANG = {"csharp": "C#", "javascript-typescript": "JavaScript/TypeScript", "javascript": "JavaScript/TypeScript",
        "java-kotlin": "Java/Kotlin", "java": "Java/Kotlin", "python": "Python", "go": "Go", "ruby": "Ruby",
        "cpp": "C/C++", "c-cpp": "C/C++", "swift": "Swift", "rust": "Rust", "actions": "GitHub Actions"}
WHEN_ORDER = ["Immediately", "Now", "With modernization", "Regardless of target", "Assess", "Backlog"]


def lang(cat):
    c = (cat or "").replace("/language:", "")
    return LANG.get(c, c or "unknown")


def pct(n, d):
    if not d:
        return "0%"
    v = 100 * n / d
    return "<1%" if 0 < v < 1 else f"{v:.0f}%"


# ----------------------------------------------------------------------------- enrichment

def load_map(path):
    with open(path, encoding="utf-8") as fp:
        m = json.load(fp)
    flags = re.I
    m["_origin"] = {k: re.compile(v, flags) for k, v in m["code_origin"].items() if not k.startswith("_")}
    m["_code_rules"] = [(re.compile(r["match"], flags), r["workstream"]) for r in m["code_rules"]]
    m["_eol"] = [dict(r, _eco=re.compile(f"^({r['ecosystem']})$", flags), _pkg=re.compile(r["match"], flags))
                 for r in m["eol_packages"]]
    m["_owasp"] = {cwe: cat for cat, cwes in m["owasp_2021"].items() for cwe in cwes}
    m["_ws"] = {w["id"]: w for w in m["workstreams"]}
    return m


def major(v):
    mm = re.search(r"(\d+)", v or "")
    return int(mm.group(1)) if mm else None


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4])


def origin_of(path, m):
    p = path or ""
    for k in ("backup", "test", "vendored"):
        if m["_origin"][k].search(p):
            return k
    return "first-party"


def eol_of(a, m):
    for r in m["_eol"]:
        if r["_eco"].match(a.get("ecosystem") or "") and r["_pkg"].search(a.get("package") or ""):
            bm = r.get("below_major")
            cur = major(a.get("current_version"))
            if bm is None or (cur is not None and cur < bm):
                return r["note"]
    return None


def derive_app(repo, path, group_by, depth, app_map):
    """(display name, stable key) for a file path. app-map (longest prefix) > folder > repo."""
    full = f"{repo}/{path}"
    for prefix in sorted(app_map, key=len, reverse=True):
        if full.lower().startswith(prefix.lower().rstrip("/") + "/") or full.lower() == prefix.lower():
            return app_map[prefix], f"{repo}::{app_map[prefix]}"
    if group_by == "folder" and "/" in path:
        parts = path.split("/")
        pre = parts[:depth] if len(parts) > depth else parts[:-1]
        return pre[-1], f"{repo}::{'/'.join(pre)}"
    if group_by == "folder":
        return f"{repo} (root)", f"{repo}::(root)"
    return repo, f"{repo}::{repo}"


def enrich(a, m, group_by, depth, app_map):
    path = a.get("path") or ""
    repo = a.get("repo") or "?"
    a["app"], a["app_key"] = derive_app(repo, path, group_by, depth, app_map)
    a["origin"] = origin_of(path, m) if a["kind"] != "dependency" else (
        "backup" if m["_origin"]["backup"].search(path) else "first-party")
    a["upgrade_type"] = None
    a["eol_note"] = None

    if a["kind"] == "secret":
        ws = "secret-rotation"
    elif a["kind"] == "code":
        ws = None
        if not a.get("is_security"):
            ws = "code-quality"
        else:
            for rx, w in m["_code_rules"]:
                if rx.search(a.get("rule_id") or ""):
                    ws = w
                    break
        if ws is None:
            ws = "framework-upgrade" if a["origin"] == "vendored" else "code-fix"
    else:  # dependency
        note = eol_of(a, m)
        cur, fix = major(a.get("current_version")), major(a.get("patched_version"))
        if note:
            ws, a["upgrade_type"], a["eol_note"] = "framework-upgrade", "end-of-life", note
        elif not a.get("patched_version"):
            ws, a["upgrade_type"] = "no-fix", "no fix"
        elif cur is not None and fix is not None and fix > cur:
            ws, a["upgrade_type"] = "framework-upgrade", "major"
        else:
            ws, a["upgrade_type"] = "quick-win", "minor/patch" if cur is not None else "unknown"
    if a["origin"] == "backup" and a["kind"] != "secret":
        ws = "cleanup"  # delete the copy rather than fix it; secrets still need rotating
    a["workstream"] = ws

    if a["kind"] == "dependency":
        a["owasp"] = "A06 Vulnerable and Outdated Components"
    elif a["kind"] == "secret":
        a["owasp"] = "A07 Identification and Authentication Failures"
    else:
        a["owasp"] = next((m["_owasp"][int(c.split("-")[1])] for c in a.get("cwes", [])
                           if int(c.split("-")[1]) in m["_owasp"]), "Not in OWASP Top 10")

    if a["kind"] == "code":
        a["dedupe"] = (repo, a.get("rule_id"), os.path.basename(path), a.get("line"), a.get("message"))
    elif a["kind"] == "dependency":
        a["dedupe"] = (repo, a.get("ghsa") or a.get("cve") or a.get("title"), a.get("package"))
    else:
        a["dedupe"] = (repo, "secret", a.get("number"))
    return a


# ----------------------------------------------------------------------------- aggregation

def sev_counts(items):
    c = collections.Counter(a["severity"] for a in items)
    return {s: c.get(s, 0) for s in SEV}


def tier_of(row):
    if row["secrets"] or row["sev"]["critical"]:
        return "immediate"
    for s in ("high", "medium"):
        if row["sev"][s]:
            return s
    return "low"


def load_modernize(paths):
    """modernize CLI aggregate-report.json -> one row per assessed application.

    The CLI reports per project (.csproj / pom module) but tags each with the
    application ('repo'); roll projects up to that level so they line up with
    GHAS applications.
    """
    rows = []
    for p in paths:
        try:
            with open(p, encoding="utf-8-sig") as f:
                d = json.load(f)
        except Exception as ex:
            print(f"! could not read modernize report {p}: {ex}", file=sys.stderr)
            continue
        meta = d.get("metadata", {})
        default_repo = next((r.get("name") for r in meta.get("repos") or []), None)
        local = {r.get("identity") or r.get("name"): r.get("path") for r in meta.get("repos") or []}
        groups = collections.OrderedDict()
        for pr in d.get("projects", []):
            props = pr.get("properties", {})
            key = props.get("repo") or default_repo or props.get("appName") or pr.get("path")
            g = groups.setdefault(key, {"app": key, "projects": 0, "issues": 0, "story_points": 0,
                                        "tech": [], "languages": [], "assessment_security": {},
                                        "analysed_at": meta.get("analysisEndTime"),
                                        "targets": meta.get("targetDisplayNames") or [], "source": p,
                                        "local_path": local.get(key) or (next(iter(local.values())) if len(local) == 1 else None)})
            g["projects"] += 1
            g["issues"] += pr.get("issues") or 0
            g["story_points"] += pr.get("storyPoints") or 0
            if props.get("jdkVersion"):
                g["tech"].append(f"JDK {props['jdkVersion']}")
            for k, v in props.items():
                if k in ("appName", "repo", "jdkVersion", "languages", "tools") or k.startswith("security") or k == "rearchitectCount":
                    continue
                if isinstance(v, list):
                    g["tech"].extend(str(x) for x in v)
                elif isinstance(v, str) and ("version" in k.lower() or "framework" in k.lower()):
                    g["tech"].append(v)
            g["languages"].extend(props.get("languages") or [])
            for k, v in props.items():
                if k.startswith("security") and isinstance(v, int):
                    g["assessment_security"][k] = max(v, g["assessment_security"].get(k, 0))
        sev = (d.get("summary", {}).get("charts", {}) or {}).get("severity")
        for g in groups.values():
            g["tech"] = list(dict.fromkeys(g["tech"]))
            g["languages"] = list(dict.fromkeys(g["languages"]))
            g["issue_severity"] = sev if len(groups) == 1 else None
            rows.append(g)
    return rows


def norm_name(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def aggregate(snap, alerts_all, m, args):
    open_ = [a for a in alerts_all if a.get("state") == "open"]
    closed = [a for a in alerts_all if a.get("state") != "open"]
    code = [a for a in open_ if a["kind"] == "code"]
    deps = [a for a in open_ if a["kind"] == "dependency"]
    secs = [a for a in open_ if a["kind"] == "secret"]
    rated = code + deps
    now = dt.datetime.now(dt.timezone.utc)

    def uniq(items):
        return len({a["dedupe"] for a in items})

    # --- per application
    apps = collections.OrderedDict()
    for a in open_:
        r = apps.setdefault(a["app_key"], {"app": a["app"], "repo": a["repo"], "items": []})
        r["items"].append(a)
    app_rows = []
    for k, r in apps.items():
        items = r["items"]
        rated_i = [a for a in items if a["kind"] != "secret"]
        row = {
            "key": k, "app": r["app"], "repo": r["repo"],
            "sev": sev_counts(rated_i),
            "code": len([a for a in items if a["kind"] == "code"]),
            "dependency": len([a for a in items if a["kind"] == "dependency"]),
            "secrets": len([a for a in items if a["kind"] == "secret"]),
            "total": len(items), "unique": uniq(items),
            "workstreams": dict(collections.Counter(a["workstream"] for a in items)),
            "top_rules": collections.Counter(a["title"] for a in items if a["kind"] == "code").most_common(3),
        }
        row["tier"] = tier_of(row)
        app_rows.append(row)
    app_rows.sort(key=lambda r: ([t[0] for t in TIERS].index(r["tier"]), -r["sev"]["critical"], -r["sev"]["high"], -r["total"]))

    # --- workstreams
    ws_rows = []
    for w in m["workstreams"]:
        items = [a for a in open_ if a["workstream"] == w["id"]]
        ex = collections.Counter((a.get("package") if a["kind"] == "dependency" else a["title"]) for a in items).most_common(4)
        ws_rows.append({"id": w["id"], "label": w["label"], "when": w["when"], "meaning": w["meaning"], "color": w.get("color"),
                        "action": w["action"], "count": len(items), "unique": uniq(items),
                        "sev": sev_counts([a for a in items if a["kind"] != "secret"]),
                        "examples": [x for x, _ in ex]})

    # --- code scanning
    rules = collections.OrderedDict()
    for a in code:
        r = rules.setdefault(a["rule_id"], {"rule_id": a["rule_id"], "title": a["title"], "severity": a["severity"],
                                            "owasp": a["owasp"], "cwes": a.get("cwes", []), "items": []})
        r["items"].append(a)
    top_rules = []
    for r in rules.values():
        it = r.pop("items")
        r.update(count=len(it), unique=uniq(it), apps=sorted({a["app"] for a in it}),
                 workstream=collections.Counter(a["workstream"] for a in it).most_common(1)[0][0])
        top_rules.append(r)
    top_rules.sort(key=lambda r: (SEV_RANK.get(r["severity"], 9), -r["count"]))
    top_rules_by_count = sorted(top_rules, key=lambda r: -r["count"])

    origin = []
    for k in ("first-party", "vendored", "backup", "test"):
        it = [a for a in code if a["origin"] == k]
        origin.append({"origin": k, "label": ORIGIN_LABEL[k][0], "meaning": ORIGIN_LABEL[k][1],
                       "count": len(it), "unique": uniq(it), "sev": sev_counts(it)})

    owasp = collections.Counter(a["owasp"] for a in open_)
    hot = collections.defaultdict(list)
    for a in code:
        if a["origin"] == "first-party":
            hot[(a["app"], a["path"])].append(a)
    hotspots = sorted(({"app": k[0], "path": k[1], "count": len(v),
                        "max_severity": min((a["severity"] for a in v), key=lambda s: SEV_RANK.get(s, 9)),
                        "top_rule": collections.Counter(a["title"] for a in v).most_common(1)[0][0]}
                       for k, v in hot.items()), key=lambda r: (-r["count"], SEV_RANK.get(r["max_severity"], 9)))[:12]
    langs = collections.Counter(lang(a.get("category")) for a in code)
    build_modes = collections.Counter(f"{lang(a.get('category'))}:{a.get('build_mode')}"
                                      for a in code if a.get("build_mode"))

    # --- dependencies
    pk = collections.OrderedDict()
    for a in deps:
        r = pk.setdefault((a["ecosystem"], a["package"]), {"package": a["package"], "ecosystem": a["ecosystem"], "items": []})
        r["items"].append(a)
    pkgs = []
    for r in pk.values():
        it = r.pop("items")
        patched = [a["patched_version"] for a in it if a.get("patched_version")]
        ups = collections.Counter(a["upgrade_type"] for a in it)
        r.update(count=len(it), advisories=len({a.get("ghsa") for a in it}),
                 max_severity=min((a["severity"] for a in it), key=lambda s: SEV_RANK.get(s, 9)),
                 versions=[v for v, _ in collections.Counter((a.get("current_version") or "").lstrip("= ") for a in it).most_common(3)],
                 fixed_in=max(patched, key=vtuple) if patched else None,
                 all_fixed=len(patched) == len(it),
                 upgrade=("end-of-life" if ups.get("end-of-life") else "major" if ups.get("major")
                          else "no fix" if ups.get("no fix") == len(it) else "minor/patch"),
                 eol_note=next((a["eol_note"] for a in it if a.get("eol_note")), None),
                 scope=sorted({a.get("scope") or "unknown" for a in it}),
                 relationship=sorted({a.get("relationship") or "unknown" for a in it}),
                 apps=sorted({a["app"] for a in it}))
        pkgs.append(r)
    pkgs.sort(key=lambda r: (SEV_RANK.get(r["max_severity"], 9), -r["count"]))
    eco = []
    for k in sorted({a["ecosystem"] for a in deps}):
        it = [a for a in deps if a["ecosystem"] == k]
        eco.append({"ecosystem": k, "sev": sev_counts(it), "count": len(it), "unique": uniq(it),
                    "fixable": sum(1 for a in it if a.get("patched_version"))})
    eol = collections.OrderedDict()
    for a in deps:
        if a.get("eol_note"):
            r = eol.setdefault(a["eol_note"], {"note": a["eol_note"], "packages": set(), "apps": set(), "count": 0})
            r["packages"].add(a["package"]); r["apps"].add(a["app"]); r["count"] += 1
    eol_rows = [dict(r, packages=sorted(r["packages"]), apps=sorted(r["apps"])) for r in eol.values()]
    eol_rows.sort(key=lambda r: -r["count"])
    epss = sorted((a for a in deps if (a.get("epss") or 0) >= 0.01), key=lambda a: -(a.get("epss") or 0))
    seen, epss_top = set(), []
    for a in epss:
        k = (a.get("cve") or a.get("ghsa"), a["app"])
        if k in seen:
            continue
        seen.add(k)
        epss_top.append({k2: a.get(k2) for k2 in ("cve", "ghsa", "package", "ecosystem", "app", "severity", "epss",
                                                   "epss_percentile", "patched_version", "url", "title")})
        if len(epss_top) == 8:
            break
    scope = collections.Counter(a.get("scope") or "unknown" for a in deps)
    rel = collections.Counter(a.get("relationship") or "unknown" for a in deps)

    # --- secrets (never values - snapshot doesn't contain them)
    sec_rows = [{k: a.get(k) for k in ("title", "secret_type", "provider", "app", "repo", "path", "line",
                                       "validity", "publicly_leaked", "push_protection_bypassed", "created_at", "url")}
                for a in secs]

    # --- coverage
    repos_in_scope = {a["repo"] for a in alerts_all} | set(args.repos or [])
    cov = [r for r in snap.get("repos", []) if not args.repos or r["name"] in args.repos]
    if not args.repos and snap.get("scope", {}).get("repos") is None:
        cov = [r for r in cov if r["name"] in repos_in_scope] or cov

    # --- modernize assessment cross-reference
    mod_rows = []
    known_repos = {**{r["name"].lower(): r["name"] for r in snap.get("repos", [])},
                   **{a["repo"].lower(): a["repo"] for a in alerts_all if a.get("repo")}}
    merged = collections.OrderedDict()
    for mr in load_modernize(args.modernize_report or []):
        key = None
        segs = (mr.get("local_path") or "").replace("\\", "/").split("/")
        for i, sg in enumerate(segs):
            if sg.lower() in known_repos:
                repo, relpath = known_repos[sg.lower()], "/".join(segs[i + 1:])
                mr["app"], key = derive_app(repo, relpath + "/_", args.group_by, args.folder_depth, args.app_map_data)
                break
        k = (mr["source"], key or mr["app"])
        if k in merged:  # several modules of one application in the same report
            g = merged[k]
            for f in ("projects", "issues", "story_points"):
                g[f] += mr[f]
            g["tech"] = list(dict.fromkeys(g["tech"] + mr["tech"]))
            g["languages"] = list(dict.fromkeys(g["languages"] + mr["languages"]))
        else:
            mr["app_key"] = key
            merged[k] = mr
    mod_rows = list(merged.values())
    if mod_rows:
        by_key = {r["key"]: r for r in app_rows}
        by_norm = {norm_name(r["app"]): r for r in app_rows}
        for mr in mod_rows:
            hit = by_key.get(mr.get("app_key")) or by_norm.get(norm_name(mr["app"]))
            mr["ghas"] = ({"app": hit["app"], "repo": hit["repo"], "sev": hit["sev"], "secrets": hit["secrets"],
                           "total": hit["total"], "unique": hit["unique"], "tier": hit["tier"]} if hit else None)

    # --- folder preview (helps pick --group-by / --app-map)
    fprev = {}
    for repo in sorted({a["repo"] for a in open_}):
        fprev[repo] = {}
        for dpt in (1, 2, 3, 4, 5):
            c = collections.Counter("/".join((a.get("path") or "").split("/")[:dpt]) for a in open_
                                    if a["repo"] == repo and (a.get("path") or "").count("/") >= dpt)
            if c:
                fprev[repo][f"depth{dpt}"] = c.most_common(10)

    ages = [(now - dt.datetime.fromisoformat(a["created_at"].replace("Z", "+00:00"))).days
            for a in rated if a.get("created_at")]
    closed_stats = collections.Counter(f"{a['kind']}:{a['state']}" for a in closed)

    total = len(open_)
    fw = next(w for w in ws_rows if w["id"] == "framework-upgrade")
    now_ids = {"cleanup", "config-hardening", "quick-win"}
    summary = {
        "meta": {
            "customer": args.customer, "title": args.title, "prepared_by": args.prepared_by,
            "host": snap.get("host"), "org": snap.get("scope", {}).get("org"),
            "enterprise": snap.get("scope", {}).get("enterprise"),
            "repos": sorted(repos_in_scope) if (args.repos or snap.get("scope", {}).get("repos")) else sorted({r["name"] for r in cov}),
            "snapshot_at": snap.get("generated_at"), "report_at": now.isoformat(timespec="seconds"),
            "alert_state_fetched": snap.get("state"), "group_by": args.group_by,
            "fetch_errors": snap.get("errors", []),
        },
        "totals": {
            "open": total, "unique": uniq(open_),
            "code": len(code), "code_unique": uniq(code),
            "dependency": len(deps), "dependency_unique": uniq(deps),
            "secret": len(secs),
            "sev": sev_counts(rated), "code_sev": sev_counts(code), "dependency_sev": sev_counts(deps),
            "critical_high": sum(1 for a in rated if a["severity"] in ("critical", "high")),
            "dependency_fixable": sum(1 for a in deps if a.get("patched_version")),
            "framework_upgrade_share": round(100 * fw["count"] / total, 1) if total else 0,
            "now_count": sum(w["count"] for w in ws_rows if w["id"] in now_ids),
            "applications": len(app_rows),
            "median_age_days": statistics.median(ages) if ages else None,
            "max_age_days": max(ages) if ages else None,
        },
        "applications": [{k: v for k, v in r.items()} for r in app_rows],
        "workstreams": ws_rows,
        "code": {"top_rules": top_rules[:20], "top_rules_by_count": [r["rule_id"] for r in top_rules_by_count[:10]],
                 "origin": origin, "hotspots": hotspots, "languages": dict(langs), "build_modes": dict(build_modes)},
        "owasp": [{"category": k, "count": v} for k, v in sorted(owasp.items(), key=lambda kv: kv[0])],
        "dependencies": {"ecosystems": eco, "top_packages": pkgs[:25], "eol": eol_rows, "epss_top": epss_top,
                         "scope": dict(scope), "relationship": dict(rel)},
        "secrets": sec_rows,
        "coverage": cov,
        "modernize": mod_rows,
        "folder_preview": fprev,
        "closed": dict(closed_stats),
    }
    return summary, open_


# ----------------------------------------------------------------------------- narrative

def default_narrative(s):
    t, meta = s["totals"], s["meta"]
    apps = s["applications"]
    lines = ["## Executive summary", ""]
    scope = f"{t['applications']} application{'s' if t['applications'] != 1 else ''}"
    lines.append(
        f"GitHub Advanced Security currently reports **{t['open']:,} open findings** across {scope} "
        f"({t['code']:,} from CodeQL code scanning, {t['dependency']:,} from Dependabot, and "
        f"{('no' if not t['secret'] else t['secret'])} exposed secret{'s' if t['secret'] != 1 else ''}). After removing repeats in backup folders, copied files and "
        f"shared manifests, these come down to **{t['unique']:,} unique issues**.")
    lines.append("")
    if apps:
        top = apps[0]
        share = round(100 * top["total"] / t["open"]) if t["open"] else 0
        lines.append(
            f"**{t['critical_high']:,}** findings are rated critical or high ({t['sev']['critical']} critical). "
            f"The largest concentration is in **{top['app']}**, with {top['total']:,} findings ({share}% of the total).")
        lines.append("")
    fw = next(w for w in s["workstreams"] if w["id"] == "framework-upgrade")
    lines.append(
        f"**{t['framework_upgrade_share']:.0f}%** of findings trace back to end-of-life frameworks, major-version-behind "
        f"packages or old third-party libraries bundled in the source ({fw['count']:,} findings). These are best handled "
        f"as part of the modernization rather than patched in place. A further **{t['now_count']:,}** can be cleared "
        f"before migration starts with low-risk work: patch-level upgrades, configuration fixes and deleting backup copies.")
    gaps = [r for r in s["coverage"] if r.get("codeql_supported_pct") is not None and r["codeql_supported_pct"] < 75]
    if gaps:
        lines.append("")
        g = "; ".join(f"{r['name']}: {100 - r['codeql_supported_pct']:.0f}% in "
                      f"{', '.join(x['language'] for x in r['unsupported_languages'][:2])}" for r in gaps)
        lines.append(f"Code scanning cannot analyse every language in these repositories ({g}). "
                     f"Low finding counts for those parts of the code base do not mean they are secure.")
    lines += ["", "## Recommendations", ""]
    for w in sorted(s["workstreams"], key=lambda w: WHEN_ORDER.index(w["when"]) if w["when"] in WHEN_ORDER else 9):
        if w["count"]:
            lines.append(f"- **{w['label']}** ({w['when'].lower()}, {w['count']:,} findings). {w['action']}")
    return "\n".join(lines)


def md_inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return s


def md_to_html(md):
    out, para, lines, i = [], [], md.splitlines(), 0

    def flush():
        if para:
            out.append("<p>" + md_inline(" ".join(para)) + "</p>")
            para.clear()
    while i < len(lines):
        ln = lines[i]
        h = re.match(r"^(#{1,4})\s+(.*)", ln)
        if not ln.strip():
            flush(); i += 1
        elif h:
            flush()
            lvl = {1: 2, 2: 2, 3: 3, 4: 4}[len(h.group(1))]
            out.append(f"<h{lvl}>{md_inline(h.group(2))}</h{lvl}>"); i += 1
        elif re.match(r"^\s*([-*]|\d+\.)\s+", ln):
            flush()
            ordered = bool(re.match(r"^\s*\d+\.", ln))
            items = []
            while i < len(lines) and re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i])); i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not re.match(r"^\s*([-*]|\d+\.)\s+", lines[i]):
                    items[-1] += " " + lines[i].strip(); i += 1
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{md_inline(x)}</li>" for x in items) + f"</{tag}>")
        elif ln.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{3,}", lines[i + 1]):
            flush()
            hdr = [c.strip() for c in ln.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            out.append("<table class='t'><thead><tr>" + "".join(f"<th>{md_inline(c)}</th>" for c in hdr) +
                       "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in r) + "</tr>"
                                                         for r in rows) + "</tbody></table>")
        else:
            para.append(ln.strip()); i += 1
    flush()
    return "\n".join(out)


# ----------------------------------------------------------------------------- html

CSS = r"""
.viz-root{color-scheme:light;
 --surface-1:#fcfcfb;--page:#f9f9f7;--ink:#0b0b0b;--ink-2:#52514e;--muted:#898781;--grid:#e1e0d9;--axis:#c3c2b7;
 --border:rgba(11,11,11,.10);--wash:rgba(11,11,11,.035);
 --s1:#2a78d6;--s2:#eb6834;--s3:#1baf7a;--s4:#eda100;--s5:#e87ba4;--s6:#008300;--s7:#6250d6;--s8:#e34948;
 --sev-critical:#d03b3b;--sev-high:#ec835a;--sev-medium:#fab219;--sev-low:#b5b3ab;--good:#0ca30c}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;
 --surface-1:#1a1a19;--page:#0d0d0d;--ink:#f0efec;--ink-2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;
 --border:rgba(255,255,255,.10);--wash:rgba(255,255,255,.04);
 --s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--s5:#d55181;--s6:#008300;--s7:#9085e9;--s8:#e66767;--sev-low:#6f6e69}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;
 --surface-1:#1a1a19;--page:#0d0d0d;--ink:#f0efec;--ink-2:#c3c2b7;--muted:#898781;--grid:#2c2c2a;--axis:#383835;
 --border:rgba(255,255,255,.10);--wash:rgba(255,255,255,.04);
 --s1:#3987e5;--s2:#d95926;--s3:#199e70;--s4:#c98500;--s5:#d55181;--s6:#008300;--s7:#9085e9;--s8:#e66767;--sev-low:#6f6e69}
*{box-sizing:border-box}
body{margin:0;background:var(--page);font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink)}
.viz-root{background:var(--page);color:var(--ink);min-height:100vh}
.wrap{max-width:1120px;margin:0 auto;padding:32px 28px 64px}
header.cover{padding:8px 0 20px;border-bottom:1px solid var(--grid);margin-bottom:24px}
.eyebrow{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--ink-2);font-weight:600}
h1{font-size:32px;line-height:1.2;margin:6px 0 6px;font-weight:650}
.sub{color:var(--ink-2)}
.meta{color:var(--muted);font-size:12.5px;margin-top:8px}
section.card{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:22px 24px;margin:18px 0;break-inside:avoid-page}
section.card>h2:first-child,.narr h2:first-child{margin-top:0}
h2{font-size:19px;margin:22px 0 6px;font-weight:650}
h3{font-size:15px;margin:18px 0 6px;font-weight:650}
h4{font-size:14px;margin:14px 0 4px}
p{margin:6px 0 10px}
.lede{color:var(--ink-2);margin:0 0 14px;max-width:80ch}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:18px 0}
.kpi{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:14px 16px}
.kpi .l{font-size:12.5px;color:var(--ink-2)}
.kpi .v{font-size:28px;font-weight:650;line-height:1.2;margin-top:4px}
.kpi .d{font-size:12px;color:var(--muted);margin-top:2px}
table.t{width:100%;border-collapse:collapse;font-size:13px;margin:8px 0 4px}
.t th{text-align:left;font-weight:600;color:var(--ink-2);font-size:12px;border-bottom:1px solid var(--axis);padding:6px 8px;vertical-align:bottom}
.t td{border-bottom:1px solid var(--grid);padding:7px 8px;vertical-align:top}
.t td.n,.t th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.t tr:hover td{background:var(--wash)}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px}
.t .mono{word-break:break-all}
.tw{overflow-x:auto;margin:8px 0 4px}.tw>table.t{margin:0}
.muted{color:var(--muted)} .ink2{color:var(--ink-2)}
.chip{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;font-size:12.5px}
.chip i{display:inline-block;width:9px;height:9px;border-radius:2px}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;margin:4px 0 12px;font-size:12.5px;color:var(--ink-2)}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend i{width:10px;height:10px;border-radius:2px;display:inline-block}
.bars{margin:6px 0 8px}
.brow{display:grid;grid-template-columns:220px 1fr;gap:12px;align-items:center;padding:5px 0}
.brow .bl{font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bars.wide .brow{grid-template-columns:330px 1fr}
.brow .bl small{color:var(--muted);margin-left:6px}
.btrack{display:flex;align-items:center;gap:8px;min-width:0}
.bar{display:flex;gap:2px;height:14px;min-width:3px}
.bar span{position:relative;height:100%;min-width:3px;display:block}
.bar span:last-child{border-radius:0 4px 4px 0}
.bar span::after{content:"";position:absolute;inset:-6px 0}
.bval{font-size:12.5px;color:var(--ink-2);font-variant-numeric:tabular-nums;white-space:nowrap}
.stack100{display:flex;gap:2px;height:22px;margin:10px 0 6px}
.stack100 span{position:relative;display:block;height:100%;min-width:3px}
.stack100 span:last-child{border-radius:0 4px 4px 0}
.ibar{height:8px;background:transparent;display:inline-block;width:120px;vertical-align:middle;margin-right:8px}
.ibar span{display:block;height:100%;background:var(--s1);border-radius:0 4px 4px 0;min-width:2px}
.when{display:inline-block;font-size:11.5px;padding:1px 8px;border:1px solid var(--axis);border-radius:999px;color:var(--ink-2);white-space:nowrap}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.note{font-size:12.5px;color:var(--ink-2);border-left:3px solid var(--axis);padding:4px 10px;margin:10px 0}
details summary{cursor:pointer;color:var(--ink-2);font-weight:600;margin:6px 0}
a{color:var(--s1)} a:hover{text-decoration:underline}
.tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--surface-1);font-size:12px;padding:6px 9px;border-radius:6px;opacity:0;transition:opacity .08s;z-index:10;max-width:340px}
footer{color:var(--muted);font-size:12px;margin-top:28px}
.narr ul,.narr ol{padding-left:20px} .narr li{margin:4px 0}
@media (max-width:900px){.kpis{grid-template-columns:repeat(2,1fr)}.cols2{grid-template-columns:1fr}.brow{grid-template-columns:140px 1fr}}
@media print{
 .viz-root{--surface-1:#fff;--page:#fff;--ink:#0b0b0b;--ink-2:#52514e;--grid:#e1e0d9;--axis:#c3c2b7;color-scheme:light}
 body{font-size:11.5px}.wrap{padding:0;max-width:none}.tip{display:none}
 section.card{border:none;padding:8px 0;margin:10px 0;break-inside:auto}
 tr,.kpi,.brow,li{break-inside:avoid} h2,h3,h4{break-after:avoid}
 .kpi .v{font-size:22px} .kpi{padding:10px 12px}
 .tw{overflow:visible} table.t{font-size:10.5px} .t td,.t th{padding:5px 6px}
 details{display:block} details>summary{display:none} details[open] *,details *{display:revert}
 a{color:inherit;text-decoration:none}
 .kpis{grid-template-columns:repeat(5,1fr)}
 @page{size:A4;margin:14mm}
}
"""

JS = r"""
(function(){var t=document.createElement('div');t.className='tip';document.body.appendChild(t);
document.addEventListener('mouseover',function(e){var el=e.target.closest&&e.target.closest('[data-tip]');
 if(!el){t.style.opacity=0;return;} t.textContent=el.getAttribute('data-tip'); t.style.opacity=1;});
document.addEventListener('mousemove',function(e){var x=e.clientX+14,y=e.clientY+14;
 if(x+t.offsetWidth>innerWidth-8)x=e.clientX-t.offsetWidth-14; t.style.left=x+'px'; t.style.top=y+'px';});
window.addEventListener('beforeprint',function(){document.querySelectorAll('details').forEach(function(d){d.open=true;});});
})();
"""


def fmt_date(iso):
    if not iso:
        return ""
    try:
        return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%d %b %Y")
    except ValueError:
        return iso[:10]


def sev_chip(s):
    if s not in SEV_RANK:
        return f"<span class='chip muted'>{e(s)}</span>"
    return f"<span class='chip'><i style='background:var(--sev-{s})'></i>{SEV_LABEL[s]}</span>"


def tier_chip(t):
    color = {"immediate": "--sev-critical", "high": "--sev-high", "medium": "--sev-medium", "low": "--sev-low"}[t]
    lab, ico = next((l, i) for k, l, i in TIERS if k == t)
    return f"<span class='chip'><span style='color:var({color})'>{ico}</span>{lab}</span>"


def link(url, text, links):
    return f"<a href='{e(url)}'>{e(text)}</a>" if (links and url) else e(text)


def render(s, findings, narrative_md, links):
    meta, t = s["meta"], s["totals"]
    ws_color = {w["id"]: f"var(--{w.get('color') or f's{i + 1}'})" for i, w in enumerate(s["workstreams"])}
    ws_label = {w["id"]: w["label"] for w in s["workstreams"]}
    H = []
    title = meta["title"] or "Application security posture"
    scope_txt = f"{meta['host']}/{meta['org'] or meta['enterprise']}"
    repos_txt = ", ".join(meta["repos"]) if meta["repos"] else "all repositories"
    H.append(f"""<header class='cover'><div class='eyebrow'>Legacy application modernization · Security assessment</div>
<h1>{e(meta['customer'] or title)}</h1><div class='sub'>{e(title)}, based on GitHub Advanced Security findings</div>
<div class='meta'>Data as of {e(fmt_date(meta['snapshot_at']))} · {e(scope_txt)} · Repositories: {e(repos_txt)}
{(' · Prepared by ' + e(meta['prepared_by'])) if meta['prepared_by'] else ''}</div></header>""")

    fixable_pct = round(100 * t["dependency_fixable"] / t["dependency"]) if t["dependency"] else 0
    kpis = [
        ("Open findings", f"{t['open']:,}", f"{t['unique']:,} unique after de-duplication"),
        ("Critical and high", f"{t['critical_high']:,}", f"{t['sev']['critical']} critical · {t['code_sev']['critical'] + t['code_sev']['high']:,} code · {t['dependency_sev']['critical'] + t['dependency_sev']['high']:,} dependency"),
        ("Exposed secrets", f"{t['secret']}", "rotate immediately" if t["secret"] else "none detected"),
        ("Tied to outdated frameworks", f"{t['framework_upgrade_share']:.0f}%", "addressed through modernization"),
        ("Dependency alerts with a fix", f"{fixable_pct}%", f"{t['dependency_fixable']:,} of {t['dependency']:,} have a patched version"),
    ]
    H.append("<div class='kpis'>" + "".join(
        f"<div class='kpi'><div class='l'>{e(l)}</div><div class='v'>{e(v)}</div><div class='d'>{e(d)}</div></div>"
        for l, v, d in kpis) + "</div>")

    H.append(f"<section class='card narr'>{md_to_html(narrative_md)}</section>")

    # --- by application
    apps = s["applications"]
    mx = max([a["total"] for a in apps] or [1])
    rows = []
    for a in apps:
        segs = []
        for sv in SEV:
            n = a["sev"][sv]
            if n:
                segs.append(f"<span style='flex:{n};background:var(--sev-{sv})' data-tip='{e(a['app'])} · {SEV_LABEL[sv]}: {n:,}'></span>")
        if a["secrets"]:
            segs.append(f"<span style='flex:{a['secrets']};background:var(--ink)' data-tip='{e(a['app'])} · Exposed secrets: {a['secrets']}'></span>")
        w = max(0.6, 86 * a["total"] / mx)
        rows.append(f"<div class='brow'><div class='bl' title='{e(a['app'])}'>{e(a['app'])}<small>{e(a['repo']) if a['repo'] != a['app'] else ''}</small></div>"
                    f"<div class='btrack'><div class='bar' style='width:{w:.2f}%'>{''.join(segs)}</div><span class='bval'>{a['total']:,}</span></div></div>")
    legend = "".join(f"<span><i style='background:var(--sev-{sv})'></i>{SEV_LABEL[sv]}</span>" for sv in SEV)
    if t["secret"]:
        legend += "<span><i style='background:var(--ink)'></i>Exposed secret</span>"
    trows = "".join(
        f"<tr><td>{e(a['app'])}</td><td class='ink2'>{e(a['repo'])}</td>" +
        "".join(f"<td class='n'>{a['sev'][sv]:,}</td>" for sv in SEV) +
        f"<td class='n'>{a['secrets']}</td><td class='n'>{a['total']:,} <span class='muted'>({a['code']:,} code · {a['dependency']:,} dep)</span></td>"
        f"<td class='n'>{a['unique']:,}</td><td>{tier_chip(a['tier'])}</td></tr>" for a in apps)
    H.append(f"""<section class='card'><h2>Where the risk sits</h2>
<p class='lede'>Open findings by application, coloured by severity. Hover a segment for its count. Priority is <b>Immediate</b> when an application has a critical finding or an exposed secret, otherwise its highest severity.</p>
<div class='legend'>{legend}</div><div class='bars'>{''.join(rows)}</div>
<table class='t'><thead><tr><th>Application</th><th>Repository</th><th class='n'>Critical</th><th class='n'>High</th><th class='n'>Medium</th><th class='n'>Low</th><th class='n'>Secrets</th><th class='n'>Total</th><th class='n'>Unique</th><th>Priority</th></tr></thead><tbody>{trows}</tbody></table></section>""")

    # --- remediation paths
    wss = [w for w in s["workstreams"] if w["count"]]
    tot = sum(w["count"] for w in wss) or 1
    stack = "".join(f"<span style='flex:{w['count']};background:{ws_color[w['id']]}' data-tip='{e(w['label'])}: {w['count']:,} ({pct(w['count'], tot)})'></span>" for w in wss)
    leg = "".join(f"<span><i style='background:{ws_color[w['id']]}'></i>{e(w['label'])} · {e(pct(w['count'], tot))}</span>" for w in wss)
    wrows = "".join(
        f"<tr><td><span class='chip'><i style='background:{ws_color[w['id']]}'></i><b>{e(w['label'])}</b></span><div class='ink2' style='margin-top:4px'>{e(w['meaning'])}</div>"
        + (f"<div class='muted' style='margin-top:4px'>e.g. {e('; '.join(w['examples'][:3]))}</div>" if w["examples"] else "") +
        f"</td><td><span class='when'>{e(w['when'])}</span></td><td class='n'>{w['count']:,}<div class='muted'>{w['unique']:,} unique</div></td>"
        f"<td class='n'>{w['sev']['critical'] + w['sev']['high']:,}</td><td>{e(w['action'])}</td></tr>" for w in wss)
    H.append(f"""<section class='card'><h2>Remediation paths and the modernization lens</h2>
<p class='lede'>Each finding is assigned to the path that resolves it most efficiently. Some are cleared now, some are absorbed by the modernization itself, and code defects have to be fixed whatever the target platform.</p>
<div class='stack100'>{stack}</div><div class='legend'>{leg}</div>
<table class='t'><thead><tr><th style='width:34%'>Path</th><th>When</th><th class='n'>Findings</th><th class='n'>Critical and high</th><th style='width:36%'>Recommended action</th></tr></thead><tbody>{wrows}</tbody></table></section>""")

    # --- code scanning
    c = s["code"]
    if t["code"]:
        orows = "".join(f"<tr><td><b>{e(o['label'])}</b><div class='ink2'>{e(o['meaning'])}</div></td><td class='n'>{o['count']:,}</td><td class='n'>{o['unique']:,}</td><td class='n'>{e(pct(o['count'], t['code']))}</td></tr>"
                        for o in c["origin"] if o["count"])
        rmax = max(r["count"] for r in c["top_rules"]) if c["top_rules"] else 1
        rrows = "".join(
            f"<tr><td>{e(r['title'])}<div class='mono muted'>{e(r['rule_id'])}</div></td><td>{sev_chip(r['severity'])}</td>"
            f"<td class='n'><span class='ibar'><span style='width:{100 * r['count'] / rmax:.1f}%'></span></span>{r['count']:,}</td><td class='n'>{r['unique']:,}</td>"
            f"<td class='ink2'>{e(r['owasp'].split(' ', 1)[0]) if r['owasp'].startswith('A') else '—'}</td><td class='ink2'>{e(', '.join(r['apps'][:3]))}{' …' if len(r['apps']) > 3 else ''}</td></tr>"
            for r in c["top_rules"][:15])
        hrows = "".join(f"<tr><td class='mono'>{e(h['path'])}</td><td class='ink2'>{e(h['app'])}</td><td class='n'>{h['count']}</td><td>{sev_chip(h['max_severity'])}</td><td class='ink2'>{e(h['top_rule'])}</td></tr>" for h in c["hotspots"][:10])
        ow = [o for o in s["owasp"] if o["count"]]
        omax = max([o["count"] for o in ow] or [1])
        obars = "".join(f"<div class='brow'><div class='bl' title='{e(o['category'])}'>{e(o['category'])}</div><div class='btrack'><div class='bar' style='width:{max(0.6, 86 * o['count'] / omax):.2f}%'><span style='flex:1;background:var(--s1)' data-tip='{e(o['category'])}: {o['count']:,}'></span></div><span class='bval'>{o['count']:,}</span></div></div>" for o in ow)
        H.append(f"""<section class='card'><h2>Code scanning (CodeQL)</h2>
<p class='lede'>{t['code']:,} open alerts ({t['code_unique']:,} unique) from static analysis of {e(', '.join(f'{k} ({v:,})' for k, v in sorted(c['languages'].items(), key=lambda kv: -kv[1])))}.</p>
<h3>Where the findings are</h3><table class='t'><thead><tr><th>Code origin</th><th class='n'>Alerts</th><th class='n'>Unique</th><th class='n'>Share</th></tr></thead><tbody>{orows}</tbody></table>
<h3>Top rules</h3><table class='t'><thead><tr><th>Rule</th><th>Severity</th><th class='n'>Alerts</th><th class='n'>Unique</th><th>OWASP</th><th>Applications</th></tr></thead><tbody>{rrows}</tbody></table>
<h3>OWASP Top 10 (2021) view</h3><p class='lede'>All open findings mapped by CWE. A06 counts Dependabot alerts and A07 includes exposed secrets. The mapping is indicative.</p><div class='bars wide'>{obars}</div>
<h3>Hotspot files (application code)</h3><table class='t'><thead><tr><th>File</th><th>Application</th><th class='n'>Alerts</th><th>Worst</th><th>Most common rule</th></tr></thead><tbody>{hrows}</tbody></table></section>""")

    # --- dependencies
    d = s["dependencies"]
    if t["dependency"]:
        sc, rl = d["scope"], d["relationship"]
        parts = [f"{sc[k]:,} {lab}" for k, lab in (("runtime", "runtime"), ("development", "development-only")) if sc.get(k)]
        parts += [f"{rl[k]:,} {lab}" for k, lab in (("direct", "direct"), ("transitive", "transitive")) if rl.get(k)]
        exposure = ("By exposure: " + " · ".join(parts) + "." if parts else "") + (
            " Direct or transitive isn't recorded for some manifests, such as NuGet packages.config." if rl.get("unknown") else "")
        erows = "".join(f"<tr><td>{e(x['ecosystem'])}</td>" + "".join(f"<td class='n'>{x['sev'][sv]:,}</td>" for sv in SEV) +
                        f"<td class='n'>{x['count']:,}</td><td class='n'>{x['unique']:,}</td><td class='n'>{e(pct(x['fixable'], x['count']))}</td></tr>" for x in d["ecosystems"])
        prow = "".join(
            f"<tr><td class='mono'>{e(p['package'])}</td><td class='ink2'>{e(p['ecosystem'])}</td><td>{sev_chip(p['max_severity'])}</td><td class='n'>{p['count']}</td><td class='n'>{p['advisories']}</td>"
            f"<td class='mono'>{e(', '.join(p['versions']))}</td><td class='mono'>{e(p['fixed_in'] or '—')}{'' if p['all_fixed'] or not p['fixed_in'] else ' <span class=muted>(partial)</span>'}</td>"
            f"<td class='ink2'>{e(p['upgrade'])}</td><td class='ink2'>{e(', '.join(sorted(p['scope'])))}</td></tr>" for p in d["top_packages"][:15])
        eolrows = "".join(f"<tr><td>{e(x['note'])}</td><td class='mono'>{e(', '.join(x['packages'][:6]))}{' …' if len(x['packages']) > 6 else ''}</td><td class='ink2'>{e(', '.join(x['apps']))}</td><td class='n'>{x['count']}</td></tr>" for x in d["eol"])
        eps = "".join(f"<tr><td class='mono'>{link(x['url'], x['cve'] or x['ghsa'], links)}</td><td class='mono'>{e(x['package'])}</td><td class='ink2'>{e(x['app'])}</td><td>{sev_chip(x['severity'])}</td><td class='n'>{100 * x['epss']:.1f}%</td><td class='n'>{100 * (x['epss_percentile'] or 0):.0f}th</td><td class='mono'>{e(x['patched_version'] or '—')}</td></tr>" for x in d["epss_top"])
        H.append(f"""<section class='card'><h2>Vulnerable dependencies (Dependabot)</h2>
<p class='lede'>{t['dependency']:,} open alerts ({t['dependency_unique']:,} unique advisory and package pairs). {e(exposure)}</p>
<table class='t'><thead><tr><th>Ecosystem</th><th class='n'>Critical</th><th class='n'>High</th><th class='n'>Medium</th><th class='n'>Low</th><th class='n'>Total</th><th class='n'>Unique</th><th class='n'>Fix available</th></tr></thead><tbody>{erows}</tbody></table>
<h3>Most significant packages</h3><table class='t'><thead><tr><th>Package</th><th>Ecosystem</th><th>Worst</th><th class='n'>Alerts</th><th class='n'>Advisories</th><th>In use</th><th>Fixed in</th><th>Upgrade</th><th>Scope</th></tr></thead><tbody>{prow}</tbody></table>
{('<h3>End-of-life frameworks detected</h3><table class="t"><thead><tr><th>Finding</th><th>Packages</th><th>Applications</th><th class="n">Alerts</th></tr></thead><tbody>' + eolrows + '</tbody></table>') if eolrows else ''}
{('<h3>Highest exploit likelihood (EPSS)</h3><p class="lede">EPSS estimates the probability that a vulnerability is exploited in the wild in the next 30 days. These are listed above 1%.</p><table class="t"><thead><tr><th>Advisory</th><th>Package</th><th>Application</th><th>Severity</th><th class="n">EPSS</th><th class="n">Percentile</th><th>Fixed in</th></tr></thead><tbody>' + eps + '</tbody></table>') if eps else '<p class="note">No open dependency alert has an EPSS exploit probability above 1%.</p>'}
</section>""")

    # --- secrets
    if s["secrets"]:
        srows = "".join(f"<tr><td>{link(x['url'], x['title'], links)}</td><td class='ink2'>{e(x['app'])}</td><td class='mono'>{e(x['path'])}{(':' + str(x['line'])) if x.get('line') else ''}</td><td class='ink2'>{e(x['validity'])}</td><td class='ink2'>{e(fmt_date(x['created_at']))}</td></tr>" for x in s["secrets"])
        H.append(f"""<section class='card'><h2>Exposed secrets</h2><p class='lede'>Secret values are never included in this report. Treat every entry as compromised until it is rotated, because the secret stays in Git history even after it is deleted from the current code.</p>
<table class='t'><thead><tr><th>Secret type</th><th>Application</th><th>Location</th><th>Validity</th><th>Detected</th></tr></thead><tbody>{srows}</tbody></table></section>""")
    else:
        H.append("<section class='card'><h2>Exposed secrets</h2><p class='lede'>Secret scanning reports no open alerts in scope.</p></section>")

    # --- modernize alignment
    if s["modernize"]:
        def mrow(r):
            sev = r.get("issue_severity") or {}
            sev_txt = " · ".join(f"{v} {k}" for k, v in sev.items() if v) if sev else ""
            g = r.get("ghas")
            ghas = (f"<td>{e(g['app'])}</td><td class='n'>{g['sev']['critical'] + g['sev']['high']:,}</td><td class='n'>{g['total']:,}</td>"
                    f"<td class='n'>{g['secrets']}</td><td>{tier_chip(g['tier'])}</td>") if g else \
                "<td class='muted' colspan='5'>No open GHAS findings matched this application. It may be clean, outside the scanned scope, or named differently (see --app-map).</td>"
            return (f"<tr><td>{e(r['app'])}<div class='muted'>{r['projects']} project{'s' if r['projects'] != 1 else ''} · assessed {e(fmt_date(r['analysed_at']))}</div></td>"
                    f"<td class='ink2'>{e(', '.join(r['tech']) or ', '.join(r['languages']))}</td>"
                    f"<td class='n'>{r['issues']:,}<div class='muted'>{e(sev_txt)}</div></td><td class='n'>{r['story_points']:,}</td>{ghas}</tr>")
        mrows = "".join(mrow(r) for r in s["modernize"])
        H.append(f"""<section class='card'><h2>Alignment with the modernization assessment</h2>
<p class='lede'>Results from the GitHub Copilot modernization assessment (<span class='mono'>modernize assess</span>) set beside the security findings for the same application. Use both when ordering migration waves. Applications with high migration effort and high security debt are the strongest candidates to refactor rather than rehost.</p>
<table class='t'><thead><tr><th>Application (assessment)</th><th>Technology</th><th class='n'>Issues</th><th class='n'>Points</th><th>GHAS application</th><th class='n'>Crit + high</th><th class='n'>Open</th><th class='n'>Secrets</th><th>Priority</th></tr></thead><tbody>{mrows}</tbody></table></section>""")

    # --- coverage and method
    crow = []
    for r in s["coverage"]:
        an = (r.get("code_scanning") or {}).get("analyses") or []
        an_txt = ", ".join(f"{lang(x['category'])} ({fmt_date(x['last_analysis'])})" for x in an) or \
            ((r.get("code_scanning") or {}).get("reason") or "—")
        un = ", ".join(f"{x['language']} {x['pct']:.0f}%" for x in (r.get("unsupported_languages") or [])[:4]) or "—"
        on = lambda k: "On" if (r.get(k) or {}).get("enabled") else ("Off" if r.get(k) else "—")
        cpct = r.get("codeql_supported_pct")
        crow.append(f"<tr><td>{e(r['name'])}</td><td class='ink2'>{e(r.get('primary_language') or '')}</td><td class='n'>{'' if cpct is None else f'{cpct:.0f}%'}</td><td class='ink2'>{e(un)}</td><td class='ink2'>{e(an_txt)}</td><td>{on('dependabot')}</td><td>{on('secret_scanning')}</td></tr>")
    bm = s["code"]["build_modes"]
    bm_note = ""
    if any(k.endswith(":none") for k in bm):
        langs_none = sorted({k.split(":")[0] for k in bm if k.endswith(":none")})
        bm_note = f"<li>CodeQL ran with <b>build mode none</b> (no compilation) for {e(', '.join(langs_none))}. That's quick to set up, but it can miss findings that a full build would surface.</li>"
    closed = s["closed"]
    closed_note = ""
    if closed:
        closed_note = "<li>Closed alerts in the snapshot (not counted above): " + e(", ".join(f"{k.replace(':', ' ')} {v:,}" for k, v in sorted(closed.items()))) + ".</li>"
    errs = meta.get("fetch_errors") or []
    err_note = ("<li>Some data could not be retrieved: " + e("; ".join(f"{x['scope']} {x['kind']} (HTTP {x['status']})" for x in errs)) + ".</li>") if errs else ""
    H.append(f"""<section class='card'><h2>Coverage and method</h2>
<table class='t'><thead><tr><th>Repository</th><th>Primary language</th><th class='n'>Code CodeQL can analyse</th><th>Not analysable by CodeQL</th><th>CodeQL analyses (last run)</th><th>Dependabot</th><th>Secret scanning</th></tr></thead><tbody>{''.join(crow)}</tbody></table>
<ul class='ink2'>
<li><b>Source.</b> GitHub Advanced Security on {e(meta['host'])}: CodeQL code scanning, Dependabot alerts and secret scanning. Only open alerts on the default branch are counted, as of {e(fmt_date(meta['snapshot_at']))}.</li>
<li><b>Severity.</b> Code scanning uses CodeQL's security severity, which is derived from CVSS. Dependabot uses the GitHub Advisory Database severity. Secrets have no severity and are always treated as Immediate.</li>
<li><b>Unique findings.</b> Repeats are collapsed: the same rule at the same line in identically named files (copied folders), and the same advisory for the same package across manifests.</li>
<li><b>Code origin and remediation path</b> are assigned by path and rule heuristics (modernization_map.json). They're indicative. Validate them with the application team before committing effort estimates.</li>
<li><b>No alerts doesn't mean secure.</b> Languages CodeQL can't analyse, such as VB6, ColdFusion, T-SQL and PL/SQL, aren't scanned, and runtime or configuration issues outside source control aren't visible to these tools.</li>
{bm_note}{closed_note}{err_note}
</ul></section>""")

    # --- appendix
    crit = sorted((a for a in findings if a["severity"] in ("critical", "high") or a["kind"] == "secret"),
                  key=lambda a: (0 if a["kind"] == "secret" else 1, SEV_RANK.get(a["severity"], 9), a["app"], a.get("path") or ""))
    seen, uniq_crit = set(), []
    for a in crit:
        if a["dedupe"] in seen:
            continue
        seen.add(a["dedupe"]); uniq_crit.append(a)
    kind_label = {"code": "Code", "dependency": "Dependency", "secret": "Secret"}

    def appendix_row(a):
        sev = sev_chip(a["severity"]) if a["kind"] != "secret" else tier_chip("immediate")
        detail = ""
        if a["kind"] == "dependency":
            detail = (f"<div class='mono muted'>{e(a['package'])} {e((a.get('current_version') or '').lstrip('= '))}"
                      f" → {e(a.get('patched_version') or 'no fix')}</div>")
        loc = e(a.get("path")) + (f":{a['line']}" if a.get("line") else "")
        return (f"<tr><td>{sev}</td><td class='ink2'>{kind_label[a['kind']]}</td>"
                f"<td>{link(a.get('url'), a.get('title') or a.get('rule_id'), links)}{detail}</td>"
                f"<td class='ink2'>{e(a['app'])}</td><td class='mono'>{loc}</td>"
                f"<td class='ink2'>{e(ws_label.get(a['workstream']))}</td></tr>")
    arows = "".join(appendix_row(a) for a in uniq_crit[:200])
    H.append(f"""<section class='card'><h2>Appendix: critical and high findings</h2>
<p class='lede'>{len(uniq_crit):,} unique critical and high findings and exposed secrets{', the first 200 shown' if len(uniq_crit) > 200 else ''}. The full list of every open finding is in <span class='mono'>findings.csv</span>.</p>
<details{' open' if len(uniq_crit) <= 40 else ''}><summary>Show findings</summary><table class='t'><thead><tr><th>Severity</th><th>Type</th><th>Finding</th><th>Application</th><th>Location</th><th>Path</th></tr></thead><tbody>{arows}</tbody></table></details></section>""")

    H.append(f"<footer>Generated {e(fmt_date(meta['report_at']))} from a read-only snapshot of GitHub Advanced Security data. Contains no secret values. Confidential: prepared for {e(meta['customer'] or 'the customer')}.</footer>")
    doc_title = f"{meta['customer'] + ' · ' if meta['customer'] else ''}{title}"
    body = "".join(H).replace("<table class='t'>", "<div class='tw'><table class='t'>").replace("</table>", "</table></div>")
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{e(doc_title)}</title><style>{CSS}</style></head><body><div class='viz-root'><div class='wrap'>{body}</div></div><script>{JS}</script></body></html>")


def app_section_md(row, items, s, m):
    """Markdown block for one application, to paste into its modernization assessment."""
    meta = s["meta"]
    code = [a for a in items if a["kind"] == "code"]
    deps = [a for a in items if a["kind"] == "dependency"]
    secs = [a for a in items if a["kind"] == "secret"]
    uniq = lambda xs: len({a["dedupe"] for a in xs})
    sv = row["sev"]
    tier = next(l for k, l, _ in TIERS if k == row["tier"])
    L = [f"## Security posture (GitHub Advanced Security)", "",
         f"*Source: GitHub Advanced Security on {meta['host']}, repository `{row['repo']}`. Open alerts on the default branch "
         f"as of {fmt_date(meta['snapshot_at'])}, from a read-only snapshot.*", "",
         f"**Summary.** {row['total']:,} open findings ({row['unique']:,} unique): {sv['critical']} critical, {sv['high']:,} high, "
         f"{sv['medium']:,} medium, {sv['low']:,} low. {len(code):,} come from CodeQL code scanning, {len(deps):,} from Dependabot, "
         f"and {len(secs) or 'no'} from secret scanning. Priority: **{tier}**.", "",
         "| Severity | Code scanning | Dependencies | Total |", "|---|---:|---:|---:|"]
    cs, ds = sev_counts(code), sev_counts(deps)
    for k in SEV:
        L.append(f"| {SEV_LABEL[k]} | {cs[k]:,} | {ds[k]:,} | {cs[k] + ds[k]:,} |")
    L += ["", "### Remediation paths", "", "| Path | When | Findings | Unique | Critical and high |", "|---|---|---:|---:|---:|"]
    for w in m["workstreams"]:
        it = [a for a in items if a["workstream"] == w["id"]]
        if it:
            ch = sum(1 for a in it if a["severity"] in ("critical", "high"))
            L.append(f"| {w['label']} | {w['when']} | {len(it):,} | {uniq(it):,} | {ch:,} |")
    if code:
        L += ["", "### Top code scanning rules", "", "| Rule | Severity | Alerts | Unique |", "|---|---|---:|---:|"]
        rules = collections.defaultdict(list)
        for a in code:
            rules[(a["title"], a["rule_id"], a["severity"])].append(a)
        for (title, rid, sev), it in sorted(rules.items(), key=lambda kv: (SEV_RANK.get(kv[0][2], 9), -len(kv[1])))[:8]:
            L.append(f"| {title} (`{rid}`) | {SEV_LABEL.get(sev, sev)} | {len(it):,} | {uniq(it):,} |")
        oc = collections.Counter(a["origin"] for a in code)
        L += ["", "Code origin: " + " · ".join(f"{ORIGIN_LABEL[k][0].lower()} {oc[k]:,}" for k in ORIGIN_LABEL if oc.get(k)) + "."]
    if deps:
        L += ["", "### Vulnerable dependencies", ""]
        eol = sorted({a["eol_note"] for a in deps if a.get("eol_note")})
        for n in eol:
            L.append(f"- End of life: {n}")
        ep = sorted((a for a in deps if (a.get("epss") or 0) >= 0.01), key=lambda a: -a["epss"])
        seen, top = set(), []
        for a in ep:
            if a.get("cve") not in seen:
                seen.add(a.get("cve")); top.append(a)
        if top:
            L.append("- Highest exploit likelihood (EPSS): " + "; ".join(
                f"{a.get('cve') or a.get('ghsa')} in {a['package']} {100 * a['epss']:.1f}%" for a in top[:4]) + ".")
        L += ["", "| Package | Worst | Alerts | In use | Fixed in | Upgrade |", "|---|---|---:|---|---|---|"]
        pk = collections.defaultdict(list)
        for a in deps:
            pk[a["package"]].append(a)
        for name, it in sorted(pk.items(), key=lambda kv: (min(SEV_RANK.get(a["severity"], 9) for a in kv[1]), -len(kv[1])))[:8]:
            worst = min((a["severity"] for a in it), key=lambda x: SEV_RANK.get(x, 9))
            vers = ", ".join(dict.fromkeys((a.get("current_version") or "").lstrip("= ") for a in it))
            fixed = max((a["patched_version"] for a in it if a.get("patched_version")), key=vtuple, default="none")
            ups = {a["upgrade_type"] for a in it}
            up = "end-of-life" if "end-of-life" in ups else "major" if "major" in ups else "no fix" if ups == {"no fix"} else "minor/patch"
            L.append(f"| `{name}` | {SEV_LABEL.get(worst, worst)} | {len(it)} | {vers} | {fixed} | {up} |")
    L += ["", "### Exposed secrets", ""]
    if secs:
        for a in secs:
            L.append(f"- {a['title']} at `{a.get('path')}`{(':' + str(a['line'])) if a.get('line') else ''} "
                     f"(validity: {a.get('validity') or 'unknown'}). The value is not reproduced here. Rotate it and move it to a vault.")
    else:
        L.append("- No open secret scanning alerts.")
    cov = next((r for r in s["coverage"] if r["name"] == row["repo"]), {})
    an = (cov.get("code_scanning") or {}).get("analyses") or []
    bms = sorted({f"{lang(a.get('category'))} ({a.get('build_mode')})" for a in code if a.get("build_mode")})
    manifests = sorted({os.path.basename(a.get("path") or "") for a in deps})
    L += ["", "### Checks actually performed", ""]
    L.append("- CodeQL code scanning: " + (", ".join(f"{lang(x['category'])} (last run {fmt_date(x['last_analysis'])})" for x in an)
                                           if an else "languages per alert categories") +
             (f". Build mode: {', '.join(bms)}." if bms else "."))
    L.append("- Dependabot alerts" + (f": {', '.join(manifests)}." if manifests else ": enabled, no open alerts for this application."))
    L.append("- Secret scanning: " + ("enabled." if (cov.get("secret_scanning") or {}).get("enabled", True) else "not enabled."))
    L += ["", "### Not covered", ""]
    un = cov.get("unsupported_languages") or []
    if un:
        L.append("- Repository code in languages CodeQL can't analyse: " + ", ".join(f"{x['language']} {x['pct']:.0f}%" for x in un) + ".")
    if any(b.endswith("(none)") for b in bms):
        L.append("- CodeQL ran without compiling the code (build mode none), so some data-flow findings may be missed.")
    L.append("- Exploitability, runtime configuration, infrastructure, and anything outside source control. "
             "Origin and remediation paths are path and rule heuristics. Validate them with the application team.")
    return "\n".join(L) + "\n"


CSV_COLS = ["kind", "repo", "app", "severity", "title", "rule_id", "package", "ecosystem", "current_version",
            "patched_version", "upgrade_type", "scope", "relationship", "cve", "ghsa", "cvss", "epss", "workstream",
            "origin", "owasp", "cwes", "path", "line", "category", "created_at", "url"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("snapshot")
    ap.add_argument("--customer", help="customer display name")
    ap.add_argument("--title", help="report subtitle (default 'Application security posture')")
    ap.add_argument("--prepared-by")
    ap.add_argument("--repos", help="comma list - only these repos from the snapshot")
    ap.add_argument("--group-by", choices=["repo", "folder"], default="repo",
                    help="application = repository (default) or top-level folder inside the repo")
    ap.add_argument("--folder-depth", type=int, default=1, help="folder levels that name an application (with --group-by folder)")
    ap.add_argument("--app-map", help="JSON {\"<repo>/<path prefix>\": \"App name\"}; longest prefix wins")
    ap.add_argument("--map", default=DEFAULT_MAP, help="modernization_map.json")
    ap.add_argument("--modernize-report", action="append", help="modernize CLI aggregate-report.json (repeatable)")
    ap.add_argument("--narrative", help="markdown file with the executive summary and recommendations")
    ap.add_argument("--no-links", action="store_true", help="omit links to GitHub alerts")
    ap.add_argument("--summary-only", action="store_true", help="write summary.json and findings.csv only")
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    args.repos = [r.strip() for r in args.repos.split(",")] if args.repos else None

    with open(args.snapshot, encoding="utf-8") as f:
        snap = json.load(f)
    m = load_map(args.map)
    if args.app_map:
        with open(args.app_map, encoding="utf-8") as f:
            app_map = json.load(f)
    else:
        app_map = {}
    args.app_map_data = app_map
    alerts = [a for a in snap["alerts"] if not args.repos or a.get("repo") in args.repos]
    for a in alerts:
        a.pop("secret", None)
        enrich(a, m, args.group_by, args.folder_depth, app_map)
    summary, open_ = aggregate(snap, alerts, m, args)

    os.makedirs(args.out_dir, exist_ok=True)
    with open(os.path.join(args.out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1, default=list)
    with open(os.path.join(args.out_dir, "findings.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS, extrasaction="ignore")
        w.writeheader()
        for a in sorted(open_, key=lambda a: (a["app"], a["kind"], SEV_RANK.get(a["severity"], 9))):
            row = dict(a)
            row["cwes"] = ";".join(a.get("cwes") or [])
            w.writerow(row)
    sec_dir = os.path.join(args.out_dir, "sections")
    os.makedirs(sec_dir, exist_ok=True)
    for old in os.listdir(sec_dir):  # our own output from a previous run
        if old.endswith(".md"):
            os.remove(os.path.join(sec_dir, old))
    for row in summary["applications"]:
        items = [a for a in open_ if a["app_key"] == row["key"]]
        fname = re.sub(r"[^\w.-]+", "_", f"{row['repo']}-{row['app']}" if row["repo"] != row["app"] else row["app"]).strip("_")
        with open(os.path.join(sec_dir, f"{fname}.md"), "w", encoding="utf-8") as f:
            f.write(app_section_md(row, items, summary, m))
    t = summary["totals"]
    print(f"{t['open']:,} open findings ({t['unique']:,} unique) across {t['applications']} applications; "
          f"critical+high {t['critical_high']:,}; secrets {t['secret']}", file=sys.stderr)
    for a in summary["applications"]:
        print(f"  {a['tier']:<9} {a['app'][:40]:<40} {a['repo']:<12} total {a['total']:>5}  unique {a['unique']:>5}  C{a['sev']['critical']} H{a['sev']['high']} S{a['secrets']}", file=sys.stderr)
    if args.summary_only:
        print(f"wrote {args.out_dir}/summary.json, findings.csv, sections/*.md", file=sys.stderr)
        return
    if args.narrative:
        with open(args.narrative, encoding="utf-8") as f:
            narrative = f.read()
    else:
        narrative = default_narrative(summary)
    with open(os.path.join(args.out_dir, "report.html"), "w", encoding="utf-8") as f:
        f.write(render(summary, open_, narrative, not args.no_links))
    print(f"wrote {args.out_dir}/report.html, summary.json, findings.csv, sections/*.md", file=sys.stderr)


if __name__ == "__main__":
    main()
