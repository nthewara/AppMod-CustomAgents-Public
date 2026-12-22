# Round template

Use this layout for every round. Replace `<…>` tokens. Ask the whole frontier
(capped only by the user's `maxQuestionsPerRound`), in layer order, then open
challenges. Number questions from Q1 in every round. One question per node.

```markdown
### Round <n> — <k> questions (frontier: <node-id>, <node-id>, …)

<One line: what changed since the last round, or the round 1 framing.>

<Round 1 only — pruned nodes, so the user can veto them:>
**Pruned as not applicable** (reply `restore <node-id>` to ask it):
- `<node-id>` — <evidence-based reason, FACT-###>

❓ **Q1** - **<title>** `<node-id>`: <one decision, asked plainly>
- Evidence: <FACT-### (`path:line`); …> | none found (<what was searched>)
- Options: **A** <option> — <trade-off>; **B** <option> — <trade-off>; **C** <option> — <trade-off>
- Unlocks: `<dependant-id>`, `<dependant-id>` | nothing further

➡️ <recommended answer, worded so "yes" accepts it> — <one-line why>

---

❓ **Q2** - **Challenge CH-<###>** `<node-id>`, `<node-id>`: <the contradiction, its evidence and consequence; ask once>
- Evidence: <FACT-###; earlier decision with round>
- Options: **A** <revise> — <effect>; **B** <keep and accept the risk> — <risk>
- Unlocks: <what is waiting on this>

➡️ <recommended resolution> — <one-line why>

---

⏳ Looking up: <FACT-### — what is being checked> (only `<node-id>` waits for it)

**How to reply**
- `yes` or `all yes` — accept every ➡️ recommendation.
- `yes except Q3` — accept the others; answer Q3 separately.
- `Q2: B` — choose an option. `Q2: B, but <condition>` adds a condition.
- `Q3: don't know` — I record the recommendation as an assumption; tell me who should confirm it.
- `Q4: defer — <reason>, <owner>` — park it; questions that depend on it wait.
- Free text — answer in your own words; I will read back how I recorded it.

Unanswered questions return in the next round.
```

## Rules

- Send the round as plain numbered text, not through a structured question tool.
- Title and body must stand alone; the user should not need the tree to answer.
- Cite facts, never paste secrets, credentials, connection strings or personal data.
- Options are real alternatives with trade-offs, not a straw man around the recommendation.
- A `business-fact` question with no evidence recommends who supplies the value
  and an owned unknown, never a guessed number.
- Leave a question for a later round if its answer depends on another question in this round.

## Example (synthetic)

### Round 2 — 2 questions (frontier: disposition@web, landing-zone)

Round 1 settled scope, drivers and platform baselines; constraints are assumed (owner: programme sponsor); users and channels are deferred (owner: product owner).

❓ **Q1** - **Component disposition** `disposition@web`: What should happen to the web front end?
- Evidence: FACT-001 (`source/example-app/Web/Web.config:12`) — out-of-support framework on a Windows web server
- Options: **A** Rehost — fastest, keeps the unsupported framework; **B** Refactor — supported framework, same behaviour; **C** Rebuild — new user experience, highest change; **D** Retain — no change, support risk stays
- Unlocks: `architecture-style` (with `disposition@api`), `file-storage`, `transition-cutover`

➡️ B — refactor the web front end onto a supported framework, keeping its behaviour — removes the support risk (driver 1) without changing the business process.

---

❓ **Q2** - **Landing zone** `landing-zone`: Should the workload deploy into the organisation's existing Azure landing zone, as round 1 recorded?
- Evidence: platform-baselines (round 1, "existing landing zone, nothing else is mandated"); no landing-zone configuration in source
- Options: **A** Existing landing zone, new application subscription — inherits policy and connectivity; **B** New dedicated landing zone — more control, more platform work
- Unlocks: `environments`, `iac`, `secrets-keys`, `compute` (with other prerequisites)

➡️ A — use the existing landing zone with a new application subscription — matches the round 1 baseline and avoids duplicate platform work.

---

⏳ Looking up: FACT-003 — whether the API hosts scheduled jobs (only `disposition@api` waits for it)

**How to reply**: `yes` · `yes except Q2` · `Q1: C` · `Q2: don't know` · `Q2: defer — <reason>, <owner>` · free text.

> Brought to you by LegacyAppMod/Shared
