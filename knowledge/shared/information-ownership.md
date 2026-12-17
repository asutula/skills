---
type: Decision
title: Where project information belongs
description: "Find the authority for a fact and report gaps in documentation, specification or knowledge management conventions."
tags: [explanation, accepted]
generated: { by: agent/codex, at: "2026-12-17T17:18:38Z" }
status: stable
code_refs: [.starter/agent-instructions.md, AGENTS.md, openspec/config.yaml, openspec/acceptance.py]
sources:
  - resource: "Project owner, handling unsupported documentation and workflow conventions, 2026-12-17"
    id: convention-gaps
    title: Reporting gaps to starter maintainers
  - resource: "Project owner, preservation and citation of imported reports, 2026-12-17"
    id: source-material
    title: Source material convention
  - resource: "Project owner, starter information architecture discussion, 2026-12-14"
    id: information-architecture
    title: Starter information architecture discussion
---

# Where project information belongs

## Context

The starter serves people and agents working across business, product and
engineering. A single change can affect a promise, its implementation and
the reasons for it. Independently maintaining the same fact in three places
makes it difficult to tell which answer to trust.

## Decision

The project owner adopted one authority per fact on 2026-12-14.[^information-architecture]

| Question | Authority |
| --- | --- |
| How does this work? | Executable code, configuration and machine-readable structural definitions. Use names, types and composition to explain the implementation. |
| What can a user or internal caller rely on? | Current OpenSpec requirements and observable scenarios. |
| Was the behavior demonstrated? | OpenSpec acceptance records and the evidence they reference. Ongoing regression results stay with the systems that run the checks. |
| Why did we choose this? How do we operate it? | OKF holds decisions, strategy, domain language, procedures and lessons. |
| What work remains? | The active OpenSpec change's task list. |

On 2026-12-17 the project owner reserved the repository's `sources/`
directory for original inputs worth retaining. A snapshot answers “What
did the source say at that time?” A report can recommend a design, list
tests or address an agent directly. None of that establishes approval,
a current contract, a passing result or permission to act.[^source-material]

When a decision changes, update the authority above and keep the original
intact. Investigate discrepancies and record uncertainty. Follow the
[import procedure](maintain-knowledge.md#import-source-material) before
adding a report, transcript or other source.

## When no convention fits

Agents must never silently invent or extend a documentation, specification
or knowledge management convention. Creating a new subject under the
existing OKF rules is routine. Introducing a new document store, spec
format or approval status requires an explicit decision.[^convention-gaps]

If the starter and project guidance leave a need unsupported, pause only
the affected work. Tell the user what you were trying to do, which
guidance you checked, where it fell short and what that blocks. Offer a
way forward and ask for the user's decision before adopting a workaround.

Give the user a short summary they can forward to the
[starter maintainers](https://github.com/asutula/starter). Ask them to
report the gap even if they approve a local solution. Include the starter
version from `.copier-answers.yml` when available and a minimal example
without private project details. Leave submission to the user.

## Alternatives and consequences

Separate handwritten reference guides would let a reader stay on one page,
but each change would require synchronizing copies. Instead, link to the
authority or generate a view from it. For example, a recovery guide can
explain when to intervene and cite a scenario ID for the desired outcome.
Keep the scenario's acceptance criteria in OpenSpec.

When an observation conflicts with a contract, investigate the discrepancy.
Changing the requirement to match a failure needs a behavioral decision.
Before archiving a change, [preserve enduring context](maintain-knowledge.md)
so the planning archive can remain historical.

[^information-architecture]: Project owner, starter information architecture discussion, 2026-12-14.

[^source-material]: Project owner, preservation and citation of imported reports, 2026-12-17.

[^convention-gaps]: Project owner, handling unsupported documentation and workflow conventions, 2026-12-17.
