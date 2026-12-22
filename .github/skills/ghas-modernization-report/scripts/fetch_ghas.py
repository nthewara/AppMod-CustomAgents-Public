#!/usr/bin/env python3
"""Pull GitHub Advanced Security alerts into a normalised, secret-free snapshot.

READ-ONLY by construction: every call goes through gh_get(), which always runs
`gh api --method GET`. Nothing here can dismiss, update or create anything.

Examples
  # one customer (repo) in an org on GHE.com - preferred, pulls nothing else
  fetch_ghas.py --host <HOST> --org <ORG> --repo <REPO> --out customer.snapshot.json

  # several repos for one customer
  fetch_ghas.py --host <HOST> --org <ORG> --repo <REPO1> --repo <REPO2> --out customer.snapshot.json

  # whole org (portfolio view)
  fetch_ghas.py --host <HOST> --org <ORG> --out org.snapshot.json

  # include fixed/dismissed alerts too (for remediation-progress numbers)
  fetch_ghas.py --host <HOST> --org <ORG> --repo <REPO> --state all --out customer.snapshot.json

Requires: gh CLI logged in to --host (`gh auth status`). Python 3.8+, stdlib only.
"""
import argparse
import datetime as dt
import json
import re
import subprocess
import sys

# Languages CodeQL can analyse (GitHub linguist names). Anything else in a repo
# is code that code scanning cannot see - the report calls this out as a gap.
CODEQL_LANGUAGES = {
    "C", "C++", "C#", "Go", "Java", "Kotlin", "JavaScript", "TypeScript",
    "Python", "Ruby", "Swift", "Rust", "Vue", "Objective-C",
    "ASP.NET",  # .aspx/.ascx markup - extracted by the CodeQL C# extractor
}
# Markup / non-code languages that shouldn't count against coverage.
NON_CODE_LANGUAGES = {
    "HTML", "CSS", "SCSS", "Less", "Sass", "Markdown", "MDX", "Rich Text Format",
    "XSLT", "Roff", "Vim Snippet", "Gherkin", "Batchfile", "Dockerfile",
    "Makefile", "Text", "JSON", "YAML", "XML", "SVG", "TeX", "Jupyter Notebook",
}


class GhError(RuntimeError):
    def __init__(self, path, status, message):
        super().__init__(f"{path}: HTTP {status} {message}")
        self.path, self.status, self.message = path, status, message


def gh_get(host, path, paginate=False):
    """GET a REST path via gh. Raises GhError on HTTP errors."""
    cmd = ["gh", "api", "--method", "GET", "--hostname", host,
           "-H", "Accept: application/vnd.github+json",
           "-H", "X-GitHub-Api-Version: 2022-11-28"]
    if paginate:
        cmd += ["--paginate", "--slurp"]
    cmd.append(path)
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        status, msg = "?", (p.stderr or p.stdout).strip()
        m = re.search(r"HTTP (\d{3})", msg)
        if m:
            status = m.group(1)
        try:
            body = json.loads(p.stdout)
            msg = body.get("message", msg)
            status = str(body.get("status", status))
        except json.JSONDecodeError:
            # gh may emit non-JSON errors; keep stderr/stdout-derived msg/status.
            pass
        raise GhError(path, status, msg.splitlines()[0] if msg else "")
    data = json.loads(p.stdout or "null")
    if paginate:  # --slurp gives a list of pages
        out = []
        for page in data:
            out.extend(page if isinstance(page, list) else [page])
        return out
    return data


def cwes_from_tags(tags):
    out = []
    for t in tags or []:
        m = re.match(r"external/cwe/cwe-0*(\d+)", t)
        if m:
            out.append(f"CWE-{m.group(1)}")
    return out


def norm_code(a):
    rule = a.get("rule") or {}
    inst = a.get("most_recent_instance") or {}
    loc = inst.get("location") or {}
    tags = rule.get("tags") or []
    sec = rule.get("security_severity_level")
    try:
        build_mode = json.loads(inst.get("environment") or "{}").get("build-mode")
    except (ValueError, AttributeError):
        build_mode = None
    return {
        "kind": "code",
        "repo": a["repository"]["name"] if a.get("repository") else None,
        "number": a.get("number"),
        "state": a.get("state"),
        "severity": sec or "none",           # critical/high/medium/low, or none for quality rules
        "is_security": bool(sec) or "security" in tags,
        "title": rule.get("description") or rule.get("name") or rule.get("id"),
        "rule_id": rule.get("id"),
        "rule_severity": rule.get("severity"),  # error/warning/note
        "rule_full_description": rule.get("full_description"),
        "tags": tags,
        "cwes": cwes_from_tags(tags),
        "tool": (a.get("tool") or {}).get("name"),
        "tool_version": (a.get("tool") or {}).get("version"),
        "category": inst.get("category"),
        "build_mode": build_mode,
        "message": ((inst.get("message") or {}).get("text") or "")[:500],
        "path": loc.get("path"),
        "line": loc.get("start_line"),
        "ref": inst.get("ref"),
        "created_at": a.get("created_at"),
        "updated_at": a.get("updated_at"),
        "fixed_at": a.get("fixed_at"),
        "dismissed_at": a.get("dismissed_at"),
        "dismissed_reason": a.get("dismissed_reason"),
        "url": a.get("html_url"),
    }


def norm_dep(a):
    dep = a.get("dependency") or {}
    pkg = dep.get("package") or {}
    adv = a.get("security_advisory") or {}
    vul = a.get("security_vulnerability") or {}
    cvss = adv.get("cvss_severities") or {}
    score = None
    for k in ("cvss_v4", "cvss_v3"):
        s = (cvss.get(k) or {}).get("score")
        if s:
            score = s
            break
    if score is None:
        score = (adv.get("cvss") or {}).get("score") or None
    epss = adv.get("epss") or {}
    if isinstance(epss, list):
        epss = epss[0] if epss else {}
    return {
        "kind": "dependency",
        "repo": a["repository"]["name"] if a.get("repository") else None,
        "number": a.get("number"),
        "state": a.get("state"),
        "severity": adv.get("severity") or vul.get("severity") or "unknown",
        "title": adv.get("summary"),
        "ecosystem": pkg.get("ecosystem"),
        "package": pkg.get("name"),
        "path": dep.get("manifest_path"),
        "scope": dep.get("scope"),
        "relationship": dep.get("relationship"),
        "current_version": dep.get("version_requirement"),
        "vulnerable_range": vul.get("vulnerable_version_range"),
        "patched_version": (vul.get("first_patched_version") or {}).get("identifier"),
        "ghsa": adv.get("ghsa_id"),
        "cve": adv.get("cve_id"),
        "cvss": score,
        "epss": epss.get("percentage"),
        "epss_percentile": epss.get("percentile"),
        "cwes": [c.get("cwe_id") for c in adv.get("cwes") or [] if c.get("cwe_id")],
        "created_at": a.get("created_at"),
        "updated_at": a.get("updated_at"),
        "fixed_at": a.get("fixed_at"),
        "dismissed_at": a.get("dismissed_at"),
        "dismissed_reason": a.get("dismissed_reason"),
        "url": a.get("html_url"),
    }


def norm_secret(a):
    a.pop("secret", None)  # belt and braces - we also request hide_secret=true
    loc = a.get("first_location_detected") or {}
    return {
        "kind": "secret",
        "repo": a["repository"]["name"] if a.get("repository") else None,
        "number": a.get("number"),
        "state": a.get("state"),
        "severity": "secret",
        "title": a.get("secret_type_display_name") or a.get("secret_type"),
        "secret_type": a.get("secret_type"),
        "provider": a.get("provider"),
        "validity": a.get("validity"),
        "publicly_leaked": a.get("publicly_leaked"),
        "multi_repo": a.get("multi_repo"),
        "push_protection_bypassed": a.get("push_protection_bypassed"),
        "path": loc.get("path"),
        "line": loc.get("start_line"),
        "created_at": a.get("created_at"),
        "updated_at": a.get("updated_at"),
        "resolved_at": a.get("resolved_at"),
        "resolution": a.get("resolution"),
        "url": a.get("html_url"),
    }


def state_q(kind, state):
    if state == "all":
        return ""
    if kind == "secret" and state != "open":
        return "&state=resolved"
    return f"&state={state}"


def fetch_alerts(host, base, kind, state, errors, label):
    """base is 'orgs/X', 'enterprises/X' or 'repos/O/R'."""
    ep = {"code": "code-scanning/alerts", "dependency": "dependabot/alerts",
          "secret": "secret-scanning/alerts"}[kind]
    extra = "&hide_secret=true" if kind == "secret" else ""
    path = f"{base}/{ep}?per_page=100{state_q(kind, state)}{extra}"
    try:
        raw = gh_get(host, path, paginate=True)
    except GhError as e:
        errors.append({"scope": label, "kind": kind, "status": e.status, "message": e.message})
        return None
    norm = {"code": norm_code, "dependency": norm_dep, "secret": norm_secret}[kind]
    return [norm(a) for a in raw]


def repo_coverage(host, org, name, errors):
    cov = {"name": name}
    try:
        meta = gh_get(host, f"repos/{org}/{name}")
        cov.update({
            "full_name": meta.get("full_name"),
            "private": meta.get("private"),
            "archived": meta.get("archived"),
            "default_branch": meta.get("default_branch"),
            "primary_language": meta.get("language"),
            "pushed_at": meta.get("pushed_at"),
            "url": meta.get("html_url"),
        })
    except GhError as e:
        errors.append({"scope": name, "kind": "repo", "status": e.status, "message": e.message})
    try:
        langs = gh_get(host, f"repos/{org}/{name}/languages") or {}
    except GhError:
        langs = {}
    code_bytes = {k: v for k, v in langs.items() if k not in NON_CODE_LANGUAGES}
    total = sum(code_bytes.values()) or 0
    covered = sum(v for k, v in code_bytes.items() if k in CODEQL_LANGUAGES)
    cov["languages"] = langs
    cov["codeql_supported_pct"] = round(100 * covered / total, 1) if total else None
    cov["unsupported_languages"] = [
        {"language": k, "pct": round(100 * v / total, 1)}
        for k, v in sorted(code_bytes.items(), key=lambda kv: -kv[1])
        if k not in CODEQL_LANGUAGES and total and 100 * v / total >= 0.5]
    # Latest analyses -> which CodeQL languages actually ran and when.
    try:
        an = gh_get(host, f"repos/{org}/{name}/code-scanning/analyses?per_page=50") or []
        cats = {}
        for x in an:
            c = x.get("category") or x.get("tool", {}).get("name")
            if c not in cats:
                cats[c] = {"category": c, "tool": x.get("tool", {}).get("name"),
                           "last_analysis": x.get("created_at"), "results": x.get("results_count")}
        cov["code_scanning"] = {"enabled": True, "analyses": list(cats.values())}
    except GhError as e:
        cov["code_scanning"] = {"enabled": False, "reason": f"HTTP {e.status}: {e.message}"}
    for kind, ep in (("dependabot", "dependabot/alerts"), ("secret_scanning", "secret-scanning/alerts")):
        extra = "&hide_secret=true" if kind == "secret_scanning" else ""
        try:
            gh_get(host, f"repos/{org}/{name}/{ep}?per_page=1{extra}")
            cov[kind] = {"enabled": True}
        except GhError as e:
            cov[kind] = {"enabled": False, "reason": f"HTTP {e.status}: {e.message}"}
    return cov


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="github.com", help="github.com or your GHE.com / GHES host, e.g. <tenant>.ghe.com")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--org", help="organization login")
    g.add_argument("--enterprise", help="enterprise slug (needs enterprise owner/security manager)")
    ap.add_argument("--repo", action="append", default=[], help="limit to repo(s) in --org; repeatable")
    ap.add_argument("--state", default="open", choices=["open", "fixed", "dismissed", "all"],
                    help="alert state to pull (default open; 'all' adds fixed/dismissed for progress metrics)")
    ap.add_argument("--kinds", default="code,dependency,secret", help="comma list of code,dependency,secret")
    ap.add_argument("--skip-coverage", action="store_true", help="skip per-repo language/coverage calls")
    ap.add_argument("--out", required=True, help="snapshot JSON path")
    args = ap.parse_args()

    kinds = [k.strip() for k in args.kinds.split(",") if k.strip()]
    errors, alerts = [], []

    if args.repo and not args.org:
        ap.error("--repo needs --org")
    if args.repo:
        scopes = [(f"repos/{args.org}/{r}", r) for r in args.repo]
    elif args.org:
        scopes = [(f"orgs/{args.org}", args.org)]
    else:
        scopes = [(f"enterprises/{args.enterprise}", args.enterprise)]

    for base, label in scopes:
        for kind in kinds:
            got = fetch_alerts(args.host, base, kind, args.state, errors, label)
            if got is None:
                continue
            if base.startswith("repos/"):
                for a in got:
                    a["repo"] = a["repo"] or label
            alerts.extend(got)
            print(f"  {label:<24} {kind:<11} {len(got):>5} alerts", file=sys.stderr)

    # Repos in scope: explicit list, or every repo that has alerts / exists in the org.
    repos = []
    if not args.skip_coverage and args.org:
        if args.repo:
            names = args.repo
        else:
            try:
                names = [r["name"] for r in gh_get(args.host, f"orgs/{args.org}/repos?per_page=100&type=all", paginate=True)
                         if not r.get("archived")]
            except GhError as e:
                errors.append({"scope": args.org, "kind": "repos", "status": e.status, "message": e.message})
                names = sorted({a["repo"] for a in alerts if a.get("repo")})
        for n in names:
            print(f"  coverage {n}", file=sys.stderr)
            repos.append(repo_coverage(args.host, args.org, n, errors))
    else:
        repos = [{"name": n} for n in sorted({a["repo"] for a in alerts if a.get("repo")})]

    snap = {
        "schema": "ghas-snapshot/1",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "host": args.host,
        "scope": {"org": args.org, "enterprise": args.enterprise, "repos": args.repo or None},
        "state": args.state,
        "kinds": kinds,
        "repos": repos,
        "alerts": alerts,
        "errors": errors,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(snap, f, indent=1)
    by = {}
    for a in alerts:
        by[a["kind"]] = by.get(a["kind"], 0) + 1
    print(f"wrote {args.out}: {len(alerts)} alerts {by}, {len(repos)} repos, {len(errors)} errors", file=sys.stderr)
    for e in errors:
        print(f"  ! {e['scope']} {e['kind']}: HTTP {e['status']} {e['message']}", file=sys.stderr)


if __name__ == "__main__":
    main()
