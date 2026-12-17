---
type: Procedure
title: Record a consequential decision
description: "Capture the choice, decision makers, trade-offs and any later replacement."
tags: [how-to]
generated: { by: agent/codex, at: "2026-12-15T04:42:29Z" }
status: stable
sources:
  - resource: "Project owner, starter decision record conventions, 2026-12-14"
    id: decision-conventions
    title: Starter decision record conventions
---

# Record a consequential decision

Use a decision record when a future contributor might reasonably reverse a
choice without knowing the constraints or trade-offs.[^decision-conventions] Maintain ordinary
knowledge in place through the [authoring workflow](maintain-knowledge.md).

1. Search the affected subject for a prior choice. Check who has authority
   to decide. An agent can document a human decision or exercise delegated
   authority. An unapproved recommendation stays proposed.
2. Create a concept under that subject with `type: Decision`, the
   `explanation` tag and one of the state tags below. Cite the source
   of the choice. Keep speculation clearly identified.
3. Use these sections. Omit information that has no bearing on the choice.

   - **Context** — the problem and relevant constraints.
   - **Decision** — the choice, date, decision makers and scope.
   - **Alternatives and consequences** — viable options, trade-offs and
     what would justify revisiting the choice.
   - **Relationships** — related records, spec IDs and source paths.

| State tag | OKF status | Use when |
| --- | --- | --- |
| `proposed` | `draft` | A decision is pending. |
| `accepted` | `stable` | An authorized decision maker chose this direction. |
| `superseded` | `deprecated` | A new decision replaces the old one. |
| `reversed` | `deprecated` | The choice was withdrawn without a replacement. |

Preserve the substance of accepted decisions. To supersede one, create a
successor, link the two records in both directions and change the old
record's state. For reversal, record who withdrew it, when and why.
Check the resulting links and status before relying on search results.

See [the starter's ownership decision](information-ownership.md) for an example.

[^decision-conventions]: Project owner, starter decision record conventions, 2026-12-14.
