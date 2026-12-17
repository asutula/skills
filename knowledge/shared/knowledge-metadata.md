---
type: Convention
title: Knowledge metadata
description: "Classify concepts, cite sources and track review status."
tags: [reference]
generated: { by: agent/codex, at: "2026-12-17T16:28:43Z" }
status: stable
sources:
  - resource: "Project owner, preservation and citation of imported reports, 2026-12-17"
    id: source-material
    title: Source material convention
  - resource: "Project owner, starter knowledge conventions, 2026-12-14"
    id: knowledge-conventions
    title: Starter knowledge conventions
  - resource: "https://diataxis.fr/"
    id: diataxis
    title: Diátaxis
  - resource: "https://github.com/okf-memory/okf-agent-memory"
    id: okf-memory
    title: OKF Agent Memory
  - resource: "https://github.com/open-knowledge-format/open-knowledge-format/blob/dfef2d1572aba0f9a1b7d305f6cf02836b62cce1/SPEC.md#51-provenance-sources"
    id: okf-sources
    title: OKF v0.3 provenance and sources
  - resource: "https://github.com/open-knowledge-format/open-knowledge-format/blob/dfef2d1572aba0f9a1b7d305f6cf02836b62cce1/SPEC.md#53-trust-tiers"
    id: okf-trust
    title: OKF v0.3 trust tiers
  - resource: "https://github.com/open-knowledge-format/open-knowledge-format/blob/dfef2d1572aba0f9a1b7d305f6cf02836b62cce1/skills/okf-generate/SKILL.md"
    id: okf-generate
    title: OKF authoring guidance 0.1.0
---

# Knowledge metadata

## Subject and reader

The path is the subject. Use a stable, descriptive ID such as
`product/onboarding` or `operations/restore-backup`. Create a subject when it
first has content. Business, strategy, domain and governance belong here too.

Diátaxis groups documentation by the reader's goal.[^diataxis] Give each
concept exactly one of the following tags. Other tags can describe topics
or decision status.[^knowledge-conventions]

| Tag | Reader's goal |
| --- | --- |
| `tutorial` | Learn through a guided exercise with a known result. |
| `how-to` | Complete a real task, including checking the result. |
| `reference` | Look up a term, owner or other fact that OKF owns. |
| `explanation` | Understand a choice, trade-off or underlying idea. |

## Kind and certainty

Use `type` for the principal kind of knowledge. Label individual claims
when their certainty differs from the rest of the entry.

| Type | Include |
| --- | --- |
| `Fact` | Evidence and limits of applicability. |
| `Observation` | What happened, when and under what conditions. |
| `Hypothesis` | A testable prediction and what would refute it. |
| `Assumption` | What relies on it and when to revisit it. |
| `Intent` | Whose goal it is and its horizon. |
| `Constraint` | The source of the limitation and where it applies. |
| `Question` | The unresolved issue and what would resolve it. |
| `Decision` | [Who chose what and why](decision-records.md). |
| `Procedure` or `Convention` | An operational practice or team agreement. |

## Sources and citations

Record the inputs to a concept as a list of objects in `sources`. Give each
source a stable `id` unique within the concept, a readable `title` and a
`resource`. Use a URL or a path inside the bundle when available. For an
unpublished discussion, identify the participants, topic and date as
precisely as the evidence allows. Include a source's author or modification
date only when known. Pair any usage count with the period it covers.[^okf-sources]

```yaml
sources:
  - resource: "https://diataxis.fr/"
    id: diataxis
    title: Diátaxis
```

Cite specific claims where they appear. Match each footnote label to
the source ID and define it at the end of the document. Keep IDs stable
when reordering entries. Give a different source a new ID so existing
citations retain their meaning.[^okf-sources]

```markdown
Diátaxis groups documentation by the reader's goal.[^diataxis]

[^diataxis]: Diátaxis
```

Use relative Markdown links between concepts. Add `code_refs` for repository
paths whose editors need this context.[^okf-memory]

## Local source citations

For a [retained input](maintain-knowledge.md#import-source-material), use
the exact repository-relative path beginning with `sources/` as the OKF
`resource`. Use forward slashes and a plain file path. Put the section,
page or time range in the footnote. Record the origin, author, version,
source date and retrieval date where known.[^source-material]

```yaml
sources:
  - id: handoff
    title: Implementation handoff (2026-12-12)
    resource: sources/2026-12-12/implementation-handoff.md
```

```markdown
The handoff proposed an offline trial.[^handoff]

[^handoff]: Implementation handoff, 2026-12-12, §3.
```

In OpenSpec specs and change Markdown, use a separate line like the one
below next to the derived claim. The path stays valid after archive.

```markdown
Source `sources/2026-12-12/implementation-handoff.md`, §3.
```

`python3 scripts/check_knowledge.py` checks these two forms for a file
inside `sources/`. It does not read the snapshot or verify individual
passages, permissions, authorship or external availability.

## Review and provenance

- **Status** — Set `status` explicitly. Use `draft` for provisional material,
  `stable` for current guidance and `deprecated` for history. A stable
  concept or an accepted decision can still be unreviewed.
- **Authorship** — `generated.by` and `generated.at` identify who created
  or last changed the meaning of the concept and when. Preserve both for
  formatting, link repairs and moves that leave the meaning intact.[^okf-generate]
- **Review** — Keep every `verified` event. An event covers the current
  text only if its `at` is at or after `generated.at`. Earlier events
  remain part of the history.[^okf-trust]
- **Freshness** — Set `stale_after` from a known refresh cycle or agreed
  review date. When due, recheck the source and update, replace or retire
  the claim. Renew a deadline only after review. Clear a spent deadline
  on retirement.

### Record a human review

This project records only actual human reviews in `verified`. Append an
event only when the reviewer confirms the current text, supplies their ID
and asks to record the review. Use `by: "human:<id>"` and the actual review
time in `at` with a UTC offset. Never infer identity from Git or a login.
Leave the history unchanged if details are missing and say what is missing.
Agents must never certify content they just generated.[^okf-generate]

[^diataxis]: [Diátaxis](https://diataxis.fr/)
[^knowledge-conventions]: Project owner, starter knowledge conventions, 2026-12-14.
[^okf-sources]: [Open Knowledge Format v0.3, section 5.1](https://github.com/open-knowledge-format/open-knowledge-format/blob/dfef2d1572aba0f9a1b7d305f6cf02836b62cce1/SPEC.md#51-provenance-sources).
[^okf-memory]: [OKF Agent Memory](https://github.com/okf-memory/okf-agent-memory) path-based search.
[^okf-trust]: Open Knowledge Format v0.3, section 5.3.
[^okf-generate]: OKF authoring guidance on authorship, verification and updates.

[^source-material]: Project owner, preservation and citation of imported reports, 2026-12-17.
