# Writing the narrative (narrative.md)

`build_report.py` computes every number. Your job is the words around them: what the numbers mean for this customer's modernization, in language a CIO and an application owner can both act on. The report renders `narrative.md` straight after the KPI tiles.

## Audience and tone

- **Readers.** The customer's IT leadership (CIO, application portfolio owner) and the engineering leads who own each application. Some readers will forward it to their security team.
- **Tone.** Factual, calm, specific. These are legacy applications, and findings are expected. Don't alarm, blame, or imply negligence. "<App> carries most of the code-level risk" works. "<App> is dangerously insecure" doesn't.
- **Frame it as modernization input.** The customer commissioned a modernization assessment, not a penetration test. Every paragraph should help them decide what to fix now, what the modernization absorbs, and what must be fixed whatever the target.

## Structure

Use `##` headings. They render as section titles. Keep the narrative to roughly 250–450 words.

```markdown
## Executive summary
2–4 short paragraphs:
1. Scale: open findings, unique findings, critical and high, secrets, applications in scope.
2. Where it concentrates: the application(s) and the dominant finding types (top 2–3 rules or packages), in plain words
   ("unvalidated redirects and cross-site scripting in the WebForms pages").
3. The modernization angle: share tied to outdated frameworks (framework_upgrade_share), the quick-win count (now_count),
   and the code-fix share that will move with the code under a rehost or replatform.
4. (If relevant) coverage gaps that limit what this shows, such as VB6, ColdFusion, T-SQL or build mode none.

## Key risks
3–5 bullets, each naming a specific item and why it matters, for example:
- an exposed secret and where it is,
- a critical rule and its count,
- an end-of-life framework,
- a dependency with high EPSS, where exploit likelihood beats the severity label.

## Recommendations
Group by when (Immediately / Now / With modernization / Regardless of target). One bullet per action.
Name the application and the scale. Mention the GitHub capability that helps (Copilot Autofix, Dependabot security
updates, push protection, GitHub Copilot app modernization) only where it genuinely applies.

## Next steps
2–4 bullets: who validates what, which application to start with, when to re-run this report.
```

## Where the facts come from

| You want to say… | Read from summary.json |
|---|---|
| totals, unique, critical and high, secrets | `totals` |
| largest application, its share, priority | `applications[]` (already sorted by priority) |
| what dominates | `code.top_rules[]` (sorted by severity, then count); `code.top_rules_by_count` |
| bundled libraries vs backup copies vs own code | `code.origin[]` |
| end-of-life frameworks | `dependencies.eol[]` |
| likely-exploited dependencies | `dependencies.epss_top[]` (EPSS ≥ 1%) |
| quick wins vs modernization vs code fixes | `workstreams[]` (count, unique, sev, examples) |
| coverage gaps | `coverage[].unsupported_languages`, `code.build_modes` |
| link to the migration assessment | `modernize[]` (issues, story_points, tech, matched `ghas`) |

## Guard rails

- **Use only numbers from summary.json.** Don't round 69% to "nearly three quarters". Say "69%". When you cite a count, say whether it's alerts or unique findings. Unique is usually the better headline.
- **Don't overclaim modernization.** Say "best handled as part of the modernization" or "absorbed by the framework upgrade". Never say "will be fixed by migrating". Code defects survive a rehost or replatform, so say so.
- **No alerts doesn't mean secure.** If a repository is mostly in languages CodeQL can't analyse, say that clearly. Never describe an application as "secure" or "clean".
- **Secrets.** Name the type and the file only. Never quote, partially mask, or describe the value.
- **One customer only.** Don't mention other agencies, other repositories in the org, or portfolio-wide numbers.
- **Severity vs EPSS.** If a "medium" dependency has an EPSS of 80%+, call that out. It's often the most important line in the report.
- **No internal jargon.** Write "open redirect", not `cs/web/unvalidated-url-redirection`. The rule ids are in the tables.

## Example (shape, not content to copy)

```markdown
## Executive summary

GitHub Advanced Security reports **<N> open findings** across <Customer>'s two applications in scope, <App1> and <App2>.
After collapsing repeats in backup folders and copied project folders, that is **<N> unique issues**. **<N>** are rated
critical or high. No secrets are exposed.

<App1> accounts for <N>% of findings, mostly unvalidated redirects and cross-site scripting in its ASP.NET WebForms pages.
In <App2>, <N> of <N> alerts sit in backup copies of the source. Deleting those copies removes them outright.

Only <N>% of findings trace to outdated frameworks (<framework and version list>). Most of the risk is
code-level: <N>% are defects in the application's own code that a rehost would carry across unchanged, so they belong
in the modernization backlog whatever target is chosen.

## Key risks
- <package and version> in <App1> has <CVE ID> with a <N>% exploit probability (EPSS), although Dependabot rates it medium.
- …
```
