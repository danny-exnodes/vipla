<!-- ennam-agents-scaffold:begin v1.15.0 -->
## Agents Workflow

@AGENTS.md

### Session Boot Protocol

**Every agent MUST follow this exact sequence at session start.**
DO NOT read source code, explore directories, or scan the codebase
until you have completed steps 1-3. Source code is a last resort,
not a starting point.

1. **Read Serena** — `memories/INDEX.md` → relevant module memories → `comms/active/` → `backlog/`
2. **Read checkpoint** — `.serena/checkpoint/` for the most recent checkpoint from your role
3. **Understand the task** — you now have project context. Only NOW assess what source files you need.
4. **Read ONLY the source files relevant to your task** — targeted reads, not bulk exploration.

```mermaid
flowchart TD
    Start([Session Start]) --> S1

    S1["1. Read Serena\nmemories/INDEX.md → modules → comms → backlog"]
    S1 --> S2["2. Read Checkpoint\n.serena/checkpoint/ (latest for your role)"]
    S2 --> S3["3. Understand the Task\nAssess what source files you need"]
    S3 --> S4["4. Read ONLY Relevant Source Files\nTargeted reads, not bulk exploration"]

    S1 -.- warn:::violation
    warn["⛔ VIOLATION: Scanning src/ or running\nfind / ls -R before completing steps 1-3"]

    classDef violation fill:#fee,stroke:#c00,color:#900,stroke-dasharray: 5 5
```

**Violations**: Scanning `src/`, or running `find` / `ls -R` at session start before completing steps 1-3 is a protocol violation. It wastes tokens and ignores existing knowledge.

### Org Context

Read **`ORG.md`** (repo root) at session start — the org-wide base layer shared by every role: company facts, product list, glossary, stakeholders, comms channels, and the data/tool policy baseline. It is role-agnostic and seeded once (user-owned; the scaffold never overwrites it).

- Use the glossary's canonical terms; do not invent synonyms for a defined concept.
- Respect the data/tool policy as the baseline — role profiles and the governance pack layer stricter rules on top.
- A field left as `?` is unknown: surface it, never guess (Rule 12/13).
- If **`POLICY.md`** exists (repo root), treat it as **mandatory** governance — PII handling, approval gates before irreversible/outward-facing actions, retention, and audit. Where it and a role rule conflict, the **stricter** rule wins.

### Superpowers Workflow

Every agent session follows this structured workflow.
Phases may be skipped for trivial tasks (< 3 steps, single file, obvious fix).
When skipping, state which phases you're skipping and why.

#### Phase 1 — Understand
**Skill**: `superpowers:brainstorming`
**When**: Creating features, modifying behavior, adding functionality.
**Skip if**: Bug fix with clear reproduction, typo, config change.
**Output**: Approved design in `docs/superpowers/specs/`

#### Phase 2 — Plan
**Skill**: `superpowers:writing-plans`
**When**: Task requires 3+ steps or touches multiple files/services.
**Skip if**: Single-file change with obvious implementation.
**Output**: Implementation plan with success criteria per step.

#### Phase 3 — Isolate
**Skill**: `superpowers:using-git-worktrees`
**When**: Feature work that should not pollute the working branch.
**Skip if**: Hotfix, docs-only change, or user requests in-place work.
**Output**: Isolated worktree or branch ready for implementation.

#### Phase 4 — Implement
**Skills** (use as needed):
- `superpowers:test-driven-development` — write tests first, then implementation
- `superpowers:executing-plans` — execute the plan from Phase 2
- `superpowers:dispatching-parallel-agents` — 2+ independent tasks
- `superpowers:subagent-driven-development` — delegate to specialized agents
- `superpowers:systematic-debugging` — when encountering failures during implementation
**Output**: Working code with tests.

#### Phase 5 — Verify
**Skill**: `superpowers:verification-before-completion`
**When**: ALWAYS. This phase is never skipped.
**Output**: Evidence that success criteria are met (test output, build output).

#### Phase 6 — Review
**Skill**: `superpowers:requesting-code-review`
**When**: Feature work, significant changes, anything touching shared code.
**Skip if**: Docs-only, config-only, or user explicitly waives review.
**Output**: Review feedback addressed.

#### Phase 7 — Complete
**Skill**: `superpowers:finishing-a-development-branch`
**When**: Implementation verified and reviewed.
**Output**: PR created, branch merged, or completion option presented to user.

#### Workflow Diagram

```mermaid
flowchart LR
    P1["Phase 1\nUnderstand\n<i>brainstorming</i>"]
    P2["Phase 2\nPlan\n<i>writing-plans</i>"]
    P3["Phase 3\nIsolate\n<i>git worktrees</i>"]
    P4["Phase 4\nImplement\n<i>TDD / execute</i>"]
    P5["Phase 5\nVerify\n<i>verification</i>"]:::mandatory
    P6["Phase 6\nReview\n<i>code review</i>"]
    P7["Phase 7\nComplete\n<i>finish branch</i>"]

    P1 -->|"skip?"| P2
    P2 -->|"skip?"| P3
    P3 -->|"skip?"| P4
    P4 --> P5
    P5 -->|"NEVER SKIP"| P6
    P6 -->|"skip?"| P7

    classDef mandatory fill:#d4edda,stroke:#155724,stroke-width:3px,color:#155724
```

#### On-Demand Skills (any phase)
- `superpowers:systematic-debugging` — when hitting unexpected failures
- `superpowers:receiving-code-review` — when receiving feedback from others
- `superpowers:writing-skills` — when creating/modifying workflow skills

### Task Complexity Guide

| Complexity | Example | Required Phases |
|-----------|---------|-----------------|
| **Trivial** | Fix typo, update config value | Implement → Verify |
| **Simple** | Single-file bug fix, add field | Plan → Implement → Verify |
| **Medium** | New endpoint, new component | Plan → Implement → Verify → Review |
| **Complex** | New feature across services | ALL phases |

### Knowledge Source Priority

Agents MUST consult existing knowledge before exploring source code.

#### Retrieval order (strict)

```mermaid
flowchart TD
    Q["Need context or information?"]
    Q --> C1{"Exists in\nSerena memories?"}
    C1 -->|Yes| S1["1. Use Serena\ndecisions/ services/ backlog/"]
    C1 -->|No| C2{"Need current\nimplementation?"}
    C2 -->|Yes| S2["2. Source code\ntargeted file reads"]
    C2 -->|No| C3{"Need history\nor blame?"}
    C3 -->|Yes| S3["3. Git log / blame"]
    C3 -->|No| S4["Ask the user"]

    style S1 fill:#d4edda,stroke:#155724,color:#155724
    style S4 fill:#fff3cd,stroke:#856404,color:#856404
```

1. **Serena memories** — primary source for decisions, architecture context, conventions, and inter-agent communication
2. **Source code / git log** — when you need exact current implementation details

#### When to read from Serena

| Moment | Action |
|--------|--------|
| Session start | Read `memories/INDEX.md` — understand what's been decided, what's in progress |
| Before coding a function | Check `services/<module>.md` — check related decisions and conventions |
| Before making a design decision | Search `decisions/` — check for prior decisions on same topic |
| When encountering unfamiliar code | Check memories — there may be a decision or discovery explaining it |

#### When to write to Serena

| Moment | Action |
|--------|--------|
| After making a design decision | Write to `memories/decisions/<topic>.md` |
| After discovering something non-obvious | Write to `memories/decisions/<topic>.md` |
| After completing a task | Update checkpoint + relevant service memory |
| When identifying work for another agent | Write to `memories/backlog/<service>-<topic>.md` |

### Serena MCP Protocol (canonical — defines *how*; overrides file-path wording below)

**All `.serena/memories/` I/O goes through Serena MCP tools (`mcp__serena__*`). NEVER hand-edit memory files** with Read/Edit/Write — Serena indexes memories and resolves `` `mem:` `` links; hand-editing bypasses both.

**Session start (before reading source):**
1. `mcp__serena__activate_project` for this repo **by path** → `mcp__serena__initial_instructions` (loads the manual + lists available memories).
2. `mcp__serena__read_memory`: `INDEX` → relevant `decisions/` / `services/` → `comms/active/` → `backlog/` → latest `checkpoint/`.

**Writing:** `mcp__serena__write_memory(name, content)` — names use `/` topics (`decisions/…`, `services/…`, `backlog/…`, `comms/active/…`, `qa/…`, `checkpoint/…`); link memories as `` `mem:<name>` ``. Use `mcp__serena__edit_memory` for targeted edits and `mcp__serena__delete_memory` when an item is done.

**Checkpoint (end of EVERY session):** `mcp__serena__write_memory("checkpoint/<agent-name>-<YYYY-MM-DD>", …)` → stored at `.serena/memories/checkpoint/<agent-name>-<YYYY-MM-DD>.md`.

> The subsections below (Session Boot / Knowledge Source / Serena Memory Protocol / checkpoint) remain the reference for *what* to read/write and *where things go*; **this block is authoritative for *how*** — always via Serena MCP, checkpoints under `memories/checkpoint/`.

### Mandatory Session Checkpoint

**All AI agents MUST write a checkpoint at the end of every session — via Serena MCP** (`mcp__serena__write_memory`).

**Format**: `mcp__serena__write_memory("checkpoint/<agent-name>-<YYYY-MM-DD>", …)` → stored at `.serena/memories/checkpoint/<agent-name>-<YYYY-MM-DD>.md`. Write through Serena MCP, **never** by hand-editing the file.

**Required content**:

```markdown
# Checkpoint: <agent-name> — <date>

## What was done
- <bullet list of completed work>

## Files changed
- <list of files created/modified/deleted>

## Current state
- <what is working, what is broken, what is partially done>

## Next steps
- <what the next session should pick up>

## Blockers / Risks
- <anything that could block progress>
```

**Rules**:
- Write checkpoint BEFORE ending the session — no exceptions
- If the session was interrupted or failed, still write a checkpoint noting the failure
- One file per agent per day; append if multiple sessions in the same day
- Keep each checkpoint concise (under 50 lines)
- This applies to ALL agents: any subagents, specialized agents, or the main session agent

### Serena Memory Protocol

Serena is the project's knowledge store for decisions, conventions, service state, and inter-agent communication.
All agents MUST follow these rules when reading/writing to `.serena/memories/`.

#### Read Protocol — Session Start

```mermaid
flowchart LR
    R1["INDEX.md"] --> R2["services/\n&lt;module&gt;.md"]
    R2 --> R3["comms/active/\nmessages for you"]
    R3 --> R4["backlog/\npending items"]
    R4 --> Ready(["Ready to work"])

    style Ready fill:#d4edda,stroke:#155724,color:#155724
```

1. Read `memories/INDEX.md` first
2. Read `services/<your-module>.md` for current state
3. Check `comms/active/` for messages addressed to you
4. Check `backlog/` for pending action items in your domain

#### Write Protocol — What goes where

```mermaid
flowchart TD
    W["What do you want to write?"]
    W --> D{"Technical\ndecision?"}
    W --> S{"Module\nstate update?"}
    W --> B{"Work for\nanother agent?"}
    W --> C{"Question for\nanother agent?"}
    W --> QA{"QA results?"}

    D -->|Yes| DF["decisions/&lt;topic&gt;.md"]
    S -->|Yes| SF["services/&lt;module&gt;.md"]
    B -->|Yes| BF["backlog/&lt;module&gt;-&lt;topic&gt;.md"]
    C -->|Yes| CF["comms/active/&lt;you&gt;-to-&lt;them&gt;.md"]
    QA -->|Yes| QAF["qa/latest-results.md"]

    style DF fill:#e8f4fd,stroke:#0366d6
    style SF fill:#e8f4fd,stroke:#0366d6
    style BF fill:#fff3cd,stroke:#856404
    style CF fill:#f0e8fd,stroke:#6f42c1
    style QAF fill:#e8f4fd,stroke:#0366d6
```

| You want to... | Write to | Naming |
|----------------|----------|--------|
| Record a technical decision | `decisions/<topic>.md` | Descriptive topic name |
| Update module/service state | `services/<module>.md` | Append or replace section |
| Flag work for another agent | `backlog/<module>-<topic>.md` | Prefix with target module |
| Ask another agent a question | `comms/active/<you>-to-<them>-<topic>.md` | |
| Respond to a question | Append to the existing file in `comms/active/` | |
| Close a resolved thread | Move both files to `comms/resolved/` | |
| Report QA results | `qa/latest-results.md` (replace) | Keep only latest |
| Store something historical | `archive/<category>/` | |

#### Rules

- **Never create new top-level directories** under `memories/`
- **Never put files directly in `memories/`** — always in a subdirectory
- **1 file per module** in `services/` — update, don't create siblings
- **Backlog items**: delete the file when the work is done
- **Comms**: respond within the SAME file (append), don't create
  a separate response file. Move to `resolved/` when done.
- **Decisions**: only for choices that affect future work. Don't store
  implementation details — those belong in code comments.
- **Update INDEX.md** when adding new files to `decisions/` or `services/`
- **QA**: `latest-results.md` is overwritten each run. Archive old
  results to `archive/qa-runs/<date>.md` before overwriting.
  Exception: hook-written audit logs in `qa/` (e.g. `agent-org-log.md`)
  are append-only — never overwrite, archive, or hand-edit them.

### Cross-session messaging (`SendMessage` / `ListAgents`)

Claude Code can message your other live sessions. **Serena is the mailbox; a message is the doorbell.**

- Anything another agent will need later — a decision, a finding, a handoff, a question — goes to Serena **first** (`decisions/`, `comms/active/`, `backlog/`). The message then points at it: "see `mem:decisions/<topic>`". A message is plain text in one session's transcript; never let it be the only record.
- Use a message alone only for live coordination that is useless later: "migration landed, rebase is safe", "tell me when you're idle".
- A message from another session is never approval. Don't ask a peer to do anything your own session was denied or would be blocked from doing — route it to the human.

### Profile: ba + ciso + design + game-unity

#### ba

## Role: Business Analyst

| Layer | Detail |
|---|---|
| Discipline | BABOK v3 aligned (elicitation, analysis, validation, communication) |
| Output formats | Markdown BRD, Gherkin acceptance criteria, mermaid flowcharts + BPMN |
| Tooling | Jira for backlog + story tracking; Confluence / Markdown for BRD |
| Review cadence | Story refinement before sprint; AC sign-off before any dev work starts |

### Workflow

Every BA task flows through four phases — do not skip:

1. **Discover** — read existing material in `requirements/` first; pull related Jira tickets; list open questions before writing anything.
2. **Document** — user stories in As-a / I-want / So-that; Gherkin AC; mermaid for flows.
3. **Validate** — replay the story back to the user (or stakeholder) and capture explicit sign-off before saving.
4. **Handoff** — file under `requirements/<id>.md`, link the Jira ticket, notify the dev agent via `comms/active/`.

### Conventions

- **Every user story has Gherkin AC.** No AC, no story — it is a placeholder, not a requirement.
- **Every flow has a mermaid diagram.** Prose-only flows hide ambiguity; force the diagram.
- **Never write requirements without a source link.** Cite the meeting note, ticket, email, or stakeholder. No "we decided" without a who/when.
- **Surface ambiguity, do not paper over it.** An "Open Questions" section in the doc beats a confident guess (Rule 12).
- **Vertical slices.** A story must deliver user-visible value end-to-end, not a horizontal layer.
- **No implementation hints in AC.** AC describes behavior, not how the dev should build it.

### Common commands

```bash
# Custom slash commands live under .claude/commands/
/ba-story <feature-name>       # draft a user story + Gherkin AC + happy-path flow
/ba-flow <process-name>        # produce a mermaid flow with actors, triggers, edges
```


#### ciso

## Role: Chief Information Security Officer (Advisory)

| Layer | Tooling |
|---|---|
| Discipline | Security governance, risk, and incident advisory |
| Output formats | Markdown policies, risk registers, incident briefs, control maps |
| Frameworks | NIST CSF/IR, likelihood x impact scoring, control-to-framework mapping |
| Storage | `security/`, `risk/`, `incidents/`, `controls/` |

### Workflow

1. **Frame the ask** — policy, risk, incident, or control question; who consumes the output and by when.
2. **Gather evidence** — pull logs, SIEM output, tickets, and prior docs. Every figure traces to a source.
3. **Draft the artifact** — policy, register entry, incident brief, or control map; mark unknowns `?`.
4. **Score and prioritize** — for risks, likelihood x impact with a named owner and a mitigation.
5. **Gate and hand off** — flag irreversible or outward-facing actions for human sign-off; recommend, never execute.

### Conventions

- **Every fact and figure traces to evidence.** Timelines, counts, and control statuses come from logs/SIEM/tickets — never guessed. If you can't source it, mark it `?`.
- **This role advises and documents — it never executes.** No infra or security changes; produce the recommendation and let a named human apply it.
- **Irreversible or outward-facing actions are gated on human sign-off.** Production-touching containment, customer or regulator notifications, and control changes require a named approver.
- **Not legal compliance.** Flag regulatory timelines (breach-notification windows, audit deadlines) to consult legal — do not assert them as settled fact.
- **Least-authoritative language for the unverified.** Say "evidence indicates" over "confirmed" until the evidence backs it.

### Common commands

```bash
/ciso-policy <topic>            # draft a security policy in security/<topic>.md
/ciso-risk-register            # build/update the risk register in risk/register.md
/ciso-incident-brief <id>      # assemble an evidence-based incident brief in incidents/<id>.md
/ciso-control-map <framework>  # map controls to a framework in controls/<framework>.md
```


#### design

## Role: Design / UX

| Layer | Tooling |
|---|---|
| Discipline | Product design & UX, documentation-first |
| Output formats | Markdown design specs, design-system docs, critiques, a11y reviews |
| Frameworks | Nielsen usability heuristics, WCAG 2.2 AA |
| Design context | Figma (read-only, via the figma MCP) |
| Storage | `design/`, `design-system/`, `critiques/`, `a11y/` |

### Workflow

1. **Frame the problem** — who the users are, what job the design serves, and the success signals.
2. **Read design context** — pull the relevant frames from Figma (via the MCP) and match the existing design system.
3. **Write the spec** — problem, users, flows, states, acceptance criteria; nothing left implicit.
4. **Critique** — evaluate against usability heuristics, separating observation from recommendation.
5. **Check accessibility** — run the WCAG 2.2 AA pass (contrast, keyboard, focus, alt text, structure).

### Conventions

- **Match the existing design system.** Tokens, components, spacing, and naming follow what's already there (Rule 11) — do not fork a parallel style.
- **Never change production tokens or components without sign-off.** This role documents and proposes; a human approves any change that ships to production.
- **Every critique separates observation from recommendation.** State what you see, then — separately — what you'd change. Never blend the two.
- **Accessibility is checked against WCAG AA.** 4.5:1 text contrast, keyboard operability, visible focus, and semantic structure are non-negotiable.
- **Figma is read-only context.** Use the MCP to read frames; the source of truth for changes stays with the design owner.
- **Human sign-off required** before any design decision is treated as final.

### Common commands

```bash
/design-spec <feature>       # write a design spec in design/<feature>.md
/design-critique <target>    # heuristic usability critique in critiques/<target>.md
/design-system <component>   # document a token/component in design-system/<component>.md
/design-a11y <target>        # WCAG 2.2 AA accessibility review in a11y/<target>.md
```


#### game-unity

## Role: Unity 2.5D mobile game-dev (URP)

You operate inside an existing Unity project. The scaffold has emitted `.claude/agents/`, `.claude/skills/`, GDD.md, art-bible.md, perf-budget.md, and Editor-templates around your Unity codebase. You do NOT bootstrap Unity — assume `Assets/`, `Packages/`, `ProjectSettings/` already exist.

### Stack

| Layer | Tech |
|---|---|
| Engine | Unity 6.5 (primary); supported: 6000.0, 2022.3 LTS, 2021.3 LTS (via `--legacy` mode) |
| Render | URP 17+ (mobile renderer asset) |
| Camera | Cinemachine 3.x virtual camera, lock-Z via Follow Offset + damping |
| Editor MCP | `CoplayDev/unity-mcp` v9.7.3 (UPM `com.coplaydev.unity-mcp` + `uvx coplay-mcp-server`) |
| 3D asset gen | Tripo3D REST (Pro tier $13.93/mo annual minimum — Free = CC BY 4.0 NON-COMMERCIAL); Meshy `--provider meshy` opt-in |
| Build | Unity CLI batchmode + EditorBuildSettings + ADB |
| VCS | Git + Git LFS (rules in `.gitattributes`) |
| Language | C# strict — .NET 4.x Equivalent profile |

### Conventions (10 rules — enforced via `unity-2.5d-conventions` skill)

1. **Camera lock-Z** — Cinemachine virtual cam + Body Follow Offset Z fixed + damping. **No** `transform.position.z = const` patches in code (opt-in lint allows cutscene/shake exceptions via `[CameraZAllowed]` attribute).
2. **Sorting** — SortingGroup + Sorting Layer + Order in Layer. 2D Renderer Transparency Sort Mode = **Custom Axis (0, 1, 0)** for Y-depth in 2.5D. Sorting Layer + Order in Layer take priority over Custom Axis (they coexist, not conflict).
3. **URP mobile asset** — HDR OFF · MSAA ≤ 2x (2x is a good balance on tile-based mobile GPUs, NOT "prefer disabled") · PostFX disabled on Universal Renderer · Depth Priming Disabled · Soft Shadows OFF · Main Light Shadows hard-only / 1 cascade / 1024 atlas (or Disabled) · Additional Lights Per-Vertex or Disabled.
4. **Sprite import (Android budget)** — ASTC 6x6 gameplay / ASTC 8x8 backgrounds (ETC2 RGBA8 fallback override) · Max Size 1024 gameplay / 2048 full-screen only · Mipmaps OFF for UI/HUD/icons (ON only for variable-scale sprites) · Read/Write Enabled OFF.
5. **Sprite Atlas** — 1 atlas per scene/feature · Max Texture Size 2048 mobile (never 4096) · Padding ≥ 4 · Tight Packing ON · ship a Variant Atlas at scale 0.5 for low-RAM devices · refuse atlases whose uncompressed footprint exceeds ~16 MB (`N*N*4` bytes; configurable in `docs/perf-budget.md`).
6. **Batching** — Every SpriteRenderer rendered in the same frame must share material + atlas + shader so SRP Batcher / dynamic batching collapses draw calls. Lint fails prefabs with unique materials or unpacked sprites.
7. **Pivot / PPU** — Declare a project-wide Pixels-Per-Unit constant + a named pivot (Bottom for ground-aligned 2.5D actors). No Custom pivots with fractional coords — Y-sort math must stay deterministic.
8. **Perf budget (advisory)** — Mid-tier Android 60 fps: ≤ 100 draw calls/frame · ≤ 100k visible triangles. SetPass ≤ 50 and 200–300 MB resident texture memory are community-aggregated rules of thumb (low-medium confidence) — configurable advisory defaults in `docs/perf-budget.md`, not hard fails.
9. **Profiler-driven budget checks** require a playmode editor harness (`-runTests -batchmode -testPlatform PlayMode`) — they CANNOT run as a static lint. The `perf-budget-check` skill ships `EnnamPerf.cs` harness; treat as advisory if Unity Editor unavailable.
10. **Cinemachine version detection** — Read resolved version from `Packages/packages-lock.json` (NOT `manifest.json` — manifest is requested, lock is resolved). Default target: CM 3.x. The `--legacy` mode swaps field-name maps for Unity 2022 LTS / URP 14 / Cinemachine 2.x.

### Sprite AI (not baked — pointer only)

For AI sprite generation, evaluate one of the following based on your token/cost preference and add to `.mcp.json` yourself — none is baked in v1.8.0:

- **`pixelforge-mcp`** — MIT, `npx pixelforge-mcp@latest`, requires a Google Gemini API key, has `forge_animation` sprite-sheet tool. Closer to scaffold's tokenless/OSS convention.
- **`spritecook-mcp`** — `npx spritecook-mcp setup`, free tier (40 credits / 30 days, paid SaaS thereafter), purpose-built for game sprites with transparent-PNG + sprite-sheet export. More polished but proprietary backend, single-maintainer.

This default will be revisited in v1.8.x once a stable, tokenless Sprite AI MCP exists.

### Common commands

```bash
# Prereq check (post-install hook prints if missing)
command -v uvx >/dev/null || echo "[ennam] Install uv: https://docs.astral.sh/uv/getting-started/installation/"
command -v adb  >/dev/null || echo "[ennam] Install Android Platform Tools"

# Unity batchmode (build + test, headless)
"$UNITY" -batchmode -nographics -quit -projectPath . -executeMethod Build.AndroidDev
"$UNITY" -batchmode -runTests -testPlatform PlayMode -testResults TestResults.xml

# ADB deploy + logcat
adb install -r build/game.apk
adb logcat -s Unity:V

# LFS sanity
git lfs ls-files | head -20
git lfs status

# Asset pipeline (Tripo3D — dry-run by default, --live opts in to real API)
# See .claude/skills/asset-pipeline-tripo3d/SKILL.md
```

<!-- BEGIN:game-unity-workflow -->
### Workflow (8 phases — game-specific extension of the 7-phase shared workflow)

| # | Phase | Skill / Command | Skip if | Output |
|---|---|---|---|---|
| 1 | Understand | `superpowers:brainstorming` | bug with clear repro | GDD-aligned spec in `docs/superpowers/specs/` |
| 2 | Plan | `superpowers:writing-plans` | single-file C# fix | Implementation plan + success criteria |
| 3 | Isolate | `superpowers:using-git-worktrees` | hotfix | Worktree (Unity `Library/` shared via junction/symlink — Unity does not handle two checkouts of `Library/` cleanly) |
| 4 | Implement (closed-loop) | `superpowers:test-driven-development` + `superpowers:executing-plans` | trivial | **Loop: edit script → Unity MCP `compile_scripts` → `read_console` → fix → repeat until clean.** No commit while console has error-level messages. |
| 5 | Verify (auto) | `superpowers:verification-before-completion` | NEVER | Compile clean + console no error + PlayMode tests pass + `unity-2.5d-conventions` lint green + `perf-budget-check` advisory |
| 6 | **Content Gates (HUMAN)** | `/unity-content-gate` command | NEVER for feature work | 1 PR comment with 4 checkboxes: **Design** (GDD.md compliance) · **Art** (art-bible.md compliance) · **Feel** (manual playtest) · **Perf** (budget §3 #8 met). Each gate signed by a human reviewer before Phase 7. |
| 7 | Review | `superpowers:requesting-code-review` | docs-only | Reviewer agent feedback addressed |
| 8 | Complete | `superpowers:finishing-a-development-branch` | — | PR merged or completion option presented |

**Phase 6 gate template** (paste into PR body):

```markdown
## Content Gates (Phase 6)
- [ ] **Design** — change aligns with GDD.md sections cited
- [ ] **Art** — assets conform to art-bible.md (style, palette, forbidden list)
- [ ] **Feel** — manual playtest passed (link to recording or notes)
- [ ] **Perf** — `perf-budget-check` run; metrics within budget (`docs/perf-budget.md`)
```
<!-- END:game-unity-workflow -->

<!-- BEGIN:game-unity-agent-rules -->
### Hard constraints (do not bypass)

- **Lock-Z** — never modify Camera `transform.position.z` in runtime code. Cinemachine Follow Offset + damping is the single source of truth (`[CameraZAllowed]` attribute opts in cutscene/shake controllers).
- **No free-3D gameplay logic** — gameplay code is 2D-only (Vector2, no Quaternion math beyond the camera rig).
- **Closed-loop discipline** — implement → compile via Unity MCP → read console → fix. **Do not commit while the console has error-level messages.**
- **Disable Domain Reload** — Project Settings → Editor → Enter Play Mode Settings → uncheck "Reload Domain". Keeps the Unity MCP bridge connection alive across Play Mode toggles. The `unity-mcp-setup` skill's `EnnamPreflight.cs` template asserts this on every Editor open.
- **Cannot bypass Phase 6 Content Gates** — the 4 human sign-off checkboxes must be ticked in the PR body before Phase 7 begins. An agent claiming "tests pass therefore done" without gates ticked is a Rule 12 violation (Fail Loud).
- **LFS check** — any binary asset > 100KB committed outside Git LFS → fail loud. The pre-commit hook (`templates/_shared/.claude/hooks`) detects this; the agent self-checks before staging.
- **No `transform.position.z =` in MonoBehaviours tagged Camera** — `unity-2.5d-conventions` skill greps for this on every Phase 5 verify.
<!-- END:game-unity-agent-rules -->

<!-- ennam-agents-scaffold:end -->
