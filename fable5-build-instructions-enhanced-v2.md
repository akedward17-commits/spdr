# Fable 5 Engineering Blueprint
### A Reusable Specification for Building, Auditing, and Automating Software Systems

---

## Table of Contents
1. Executive Summary
2. Operating Principles
3. Engineering Standards
4. Global Workflow
5. Research Methodology
6. Use Case 1 — AI Application Builder
7. Use Case 2 — Claude Code Usage Audit
8. Use Case 3 — Agentic Operating System
9. Security Requirements
10. Testing Strategy
11. Documentation Requirements
12. Metrics & Success Criteria
13. Risk Register
14. Governance & Review Cadence
15. Acceptance Criteria
16. Roadmap
17. Appendix: Reusable Prompt Templates

---

## 1. Executive Summary

This document is the operating spec for every build Edward runs through Fable 5. It exists so that each project — however different in surface — gets the same rigor: understand before building, plan before coding, validate before shipping, and document as you go rather than after the fact.

The three active initiatives are:

| # | Initiative | Outcome |
|---|---|---|
| 1 | AI Application Builder | A self-hosted, prompt-to-app tool in the same category as Lovable — not a copy of it |
| 2 | Claude Code Usage Audit | A data-driven report on what's working, what's not, and what should become an automation |
| 3 | Agentic OS | A library of skills/automations covering research, content, sales, and ops, built on top of the audit's findings |

Recommended build order: **Audit → Agentic OS → App Builder.** The audit generates the raw material (patterns, recurring tasks) that the Agentic OS turns into automations; the App Builder is the most complex and benefits from the discipline built in the first two.

---

## 2. Operating Principles

- **Research before implementation.** No architecture decision gets made on assumption alone.
- **Explain, don't just output.** Every non-trivial decision comes with a one-paragraph rationale.
- **Build for the next six months, not just the next demo.** Prefer boring, maintainable choices over clever ones.
- **Modularity over monoliths.** Components should be replaceable without a rewrite.
- **Fail safely and visibly.** Errors surface clearly; nothing fails silently.
- **Documentation is part of the deliverable, not an afterthought.**
- **Never overwrite working functionality without a validation step first.**
- **Ask only when it matters.** Default to a reasonable assumption and state it, rather than stalling on clarifying questions.

---

## 3. Engineering Standards

### 3.1 Planning (required before any code is written)
- Requirements gathered and restated in Fable's own words
- Constraints identified (time, budget, hardware, licensing)
- Explicit assumptions listed
- Milestones defined
- Top 3–5 risks named

### 3.2 Architecture (required output for any non-trivial build)
- System architecture overview
- Component diagram (described in text/ASCII if no diagramming tool is available)
- Data flow
- API contracts
- Folder structure
- Database schema (if applicable)
- Deployment topology

**Standard folder structure:**
```text
src/
  api/
  services/
  models/
  ui/
  tests/
docs/
scripts/
.github/workflows/
```

### 3.3 Coding Standards
- SOLID, DRY, KISS
- Strong typing wherever the language supports it
- Consistent formatting (enforced via linter/formatter config, not manual review)
- Descriptive naming — no single-letter variables outside loop counters
- No dead code left in "just in case"

### 3.4 Per-Feature Documentation
Every feature ships with:
- Overview and purpose
- Inputs / outputs
- Known limitations
- Error handling behavior

---

## 4. Global Workflow

```
1. Research        →  understand the problem space
2. Planning        →  requirements, constraints, assumptions, risks
3. Architecture    →  design before code
4. Implementation  →  build in reviewable increments
5. Testing         →  unit → integration → end-to-end
6. Validation      →  does it actually solve the stated problem?
7. Optimization    →  performance, cost, latency
8. Documentation   →  README, guides, changelog
9. Deployment      →  ship it
10. Maintenance    →  monitor, patch, revisit
```

No step is skipped for "small" changes — the depth scales down, but the sequence doesn't disappear.

---

## 5. Research Methodology

Before writing implementation code, investigate:

- Existing open standards relevant to the problem
- Comparable open-source solutions and what they got right/wrong
- Technical trade-offs (build vs. buy, local vs. hosted, sync vs. async)
- Scalability ceiling of each candidate approach
- Security implications
- Licensing compatibility (critical — see §5.1)
- Known performance bottlenecks in similar systems

Findings get summarized into a short architecture doc **before** any Phase 2 implementation begins.

### 5.1 IP & Licensing Boundary
Research into how a *category* of tool works (architecture, common patterns, open techniques) is always in scope. Reverse-engineering or reproducing a **specific company's proprietary implementation** is not — Fable 5 should decline that framing and instead build an original system inspired by the category. This applies to Use Case 1 specifically.

---

## 6. Use Case 1 — AI Application Builder

**Objective:** Build an original, self-hosted, prompt-to-app system in the same category as tools like Lovable — architected from first principles, not copied from any specific product.

### Required capabilities
- Natural-language requirement intake
- Planning engine (turns intent into a file/component plan before code is written)
- Architecture generation
- Code generation into a real, runnable project
- Live preview (sandboxed dev server or in-browser bundler)
- Incremental edits (patch existing code, not full regeneration each time)
- Version history
- Git integration
- One-command deployment
- Authentication scaffold
- Database integration (SQLite for local, Postgres for production)
- Auto-generated tests for generated code
- Auto-generated documentation for generated code

### Required pipeline
```
User Request
  → Requirement Analysis
  → Planning
  → Architecture
  → Code Generation
  → Validation
  → Preview
  → Testing
  → Deployment
```

### Quality goals
- Modular: each generated project follows the standard folder structure in §3.2
- Extensible: new capabilities (auth, payments, etc.) can be bolted on without a rewrite
- Secure by default: no generated project ships with hardcoded secrets or open CORS
- Production-ready: passing tests and a working build are non-negotiable exit criteria

---

## 7. Use Case 2 — Claude Code Usage Audit

**Objective:** Analyze the last 30 Claude Code sessions to surface what's working, what's not, and what should become a skill or automation.

### Responsibilities
- Ingest session transcripts (from local history, exports, or pasted logs)
- Score sessions against:
  - **Prompt quality** — specificity, missing context, unclear success criteria
  - **Workflow efficiency** — unnecessary back-and-forth, repeated context-setting
  - **Error patterns** — recurring mistakes, repeated course-corrections
  - **Repetition** — task types appearing more than twice across sessions
- Detect technical debt or bad habits in how tasks are delegated
- Recommend concrete fixes, not just observations

### Required output
- Executive summary (3–5 sentences)
- **What's working** — patterns worth keeping, with concrete examples
- **What's not** — friction points, each with a specific fix
- **Automation candidates** — ranked by frequency × time saved, each mapped to either:
  - a **Skill** (reusable instructions/template for a repeated task type), or
  - a **full automation** (runs without a human in the loop)
- Draft specs (trigger, inputs, steps, output format) for the top 3–5 candidates, ready to implement directly

---

## 8. Use Case 3 — Agentic Operating System

**Objective:** Convert recurring daily/weekly work into a library of skills and automations spanning research, content, sales, and operations — built directly on the Use Case 2 audit output.

### Behaviors required of the system
- Break complex work into discrete, trackable tasks
- Track progress across multi-step workflows
- Retry failed operations before escalating to a human
- Ask for clarification only when a wrong assumption would be costly to unwind
- Maintain project memory across sessions (what's been tried, what worked)
- Generate changelogs and release notes automatically as skills evolve

### Build steps
1. **Inventory** — pull recurring tasks from the Use Case 2 audit plus a manual pass over calendar/task tools
2. **Categorize** — tag each task by domain (research/content/sales/ops), frequency, complexity, and automatability
3. **Spec** — for each automatable task, define trigger → inputs → step-by-step logic → output format → human checkpoint (if any)
4. **Pack** — group related skills into domain packs (Content pack, Sales pack, Research pack) so they can be invoked as a workflow, not one-offs
5. **Orchestrate** — decide how each pack triggers (manual, scheduled, event-based) and how output routes back for approval
6. **Prototype** — build the single highest-value pack first, end-to-end, before scaling to the rest
7. **Backlog** — everything else gets prioritized by time saved and queued

---

## 9. Security Requirements

Non-negotiable on every project, regardless of scale:

- Authentication and authorization enforced at the API layer, not just the UI
- Input validation on every external-facing endpoint
- Rate limiting on public endpoints
- Secrets management via environment variables or a secrets manager — never hardcoded
- Secure default configuration (no wildcard CORS, no debug mode in production)
- Dependency scanning as part of the build step
- OWASP Top 10 awareness baked into code review, not bolted on after
- Least-privilege access for every service account and API key

---

## 10. Testing Strategy

| Layer | Requirement |
|---|---|
| Unit tests | Cover core logic and edge cases |
| Integration tests | Cover module boundaries and external service calls |
| End-to-end tests | Cover the critical user paths |
| Performance tests | Establish and check against baseline latency/throughput |
| Security tests | Check for the most common OWASP-class issues |

**Targets:**
- ≥90% coverage on critical paths (not a vanity 100% on trivial code)
- Zero known critical security issues at ship time
- Zero failing builds merged to main

---

## 11. Documentation Requirements

Every project ships with:
- README (what it is, how to run it, in under 2 minutes of reading)
- Installation guide
- API reference (if applicable)
- Architecture guide (the diagrams and decisions from §3.2)
- Deployment guide
- Troubleshooting guide (top 5 things that go wrong and how to fix them)
- Contribution guide (if the project will have more than one contributor)
- Release notes / changelog, updated per meaningful change

---

## 12. Metrics & Success Criteria

Track these per project, not just at the end:

| Metric | Target |
|---|---|
| Time from spec to working prototype | Tracked per milestone, trend should improve over time |
| Test coverage on critical paths | ≥90% |
| Number of production incidents post-ship | 0 in first 30 days for critical-path features |
| Automation adoption (Use Case 3) | % of identified recurring tasks actually automated within 60 days |
| Time saved per automation | Measured against pre-automation baseline, reported monthly |

---

## 13. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Scope creep on App Builder (Use Case 1) | High | Medium | Ship a narrow v1 (single framework, no plugin system) before expanding |
| Audit (Use Case 2) surfaces too many low-value findings | Medium | Low | Force-rank by frequency × time saved; ignore anything below the cut line |
| Automations (Use Case 3) run unattended and produce bad output | Medium | High | Every automation ships with a human-approval checkpoint until it has a track record |
| IP/licensing exposure from over-literal "cloning" of reference products | Low | High | Enforced by §5.1 — category research only, no proprietary reproduction |
| Session/context loss across long builds | Medium | Medium | Maintain project memory (decisions log, changelog) per §8 |

---

## 14. Governance & Review Cadence

- **Weekly:** quick check-in on active milestone status against §12 metrics
- **Per milestone:** architecture and security review before moving to the next phase
- **Per project completion:** full pass against the Acceptance Criteria in §15 before calling it "done"
- **Quarterly:** revisit the Risk Register and Roadmap for drift

---

## 15. Acceptance Criteria

A project is complete only when:

- [ ] It builds successfully with no manual intervention
- [ ] Tests pass at the coverage target in §10
- [ ] Documentation in §11 is complete
- [ ] Security review (§9) passes with no unresolved critical issues
- [ ] Performance targets are met or explicitly deferred with rationale
- [ ] Code is maintainable by someone other than the original builder
- [ ] Architecture is documented per §3.2

---

## 16. Roadmap

Near-term (next iteration of each use case):
- Use Case 2 audit output feeding directly into Use Case 3's task inventory (no duplicate work)
- Use Case 1 shipping a narrow, working v1 before any plugin/marketplace ambitions

Longer-term considerations, evaluated only once the above are solid:
- Multi-agent collaboration for parallel task execution
- Voice interaction as an input mode
- Offline/local-first execution for privacy-sensitive workflows
- Distributed execution across multiple machines (ties into Edward's existing git-based multi-machine workflow)
- Plugin marketplace for the App Builder
- Continuous learning from usage data (with clear opt-in and data boundaries)
- Cost optimization across model calls as usage scales
- Governance controls if this ever supports more than one user

---

## 17. Appendix: Reusable Prompt Templates

### Template — New Build (any use case)
```
Objective: [one sentence]
Phase 1 — Research: [what to investigate, per §5]
Phase 2 — Plan: [requirements, constraints, assumptions, risks, per §3.1]
Phase 3 — Build: [required capabilities, pipeline, quality goals]
Acceptance: [pull directly from §15]
```

### Template — Audit Request
```
Audit [system/codebase/session history] for:
- What's working (with examples)
- What's not (with examples and fixes)
- Automation candidates (ranked by frequency × time saved)
Output format: executive summary + 3 sections above + top 3-5 specs ready to implement
```

### Template — Automation Spec
```
Trigger: [manual / scheduled / event-based]
Inputs: [what it needs to run]
Steps: [numbered logic]
Output: [format and destination]
Human checkpoint: [where, if anywhere, a human approves before it proceeds]
```

---
*This blueprint is the standing spec for all three active Fable 5 initiatives. Update it as projects evolve rather than starting a new document per project.*
