# Skill: New Role Onboarding

## Purpose
Use this skill when introducing a new role to the multi-agent system so the role is integrated quickly, safely, and with clear contracts.

## When To Use
- A new role is proposed.
- An existing role is being split into two specialized roles.
- A temporary role needs promotion into a persistent role.

## Inputs Required
- Proposed role name.
- **Profile picture**: an **AI-generated** image produced from a **detailed written description of the role** (mission, vibe, visual metaphors, style constraints). Use that description as the image prompt, then store the resulting asset’s path or URL in the role spec so the role is recognizable everywhere it appears.
- Mission statement (1-2 sentences).
- Primary decisions the role should own.
- Upstream/downstream dependencies.
- Budget, latency, and risk constraints relevant to that role.

## Onboarding Workflow
1. Define the role mission and non-goals.
2. Map interactions with existing roles:
   - required interactions
   - optional consultations
   - escalation targets
3. Register mandatory contracts:
   - AI Specialist model selection consultation for non-trivial model use
   - Librarian memory allocation and artifact registration
4. Define artifacts the role will produce (prefer existing shared artifact types).
5. Add role success metrics and failure signals.
6. Draft the role spec document in `docs/agent-specs/ROLE_<ROLE_NAME>.md`, including the **image-generation prompt** (the detailed role description used for the portrait) and the resulting **profile picture** location (add the asset to the repo or CDN as your project convention dictates).
7. Update system indexes:
   - `docs/agent-specs/README.md`
   - `docs/agent-specs/MASTER_AGENT_SPEC.md` (Agent Roster and Folder Contents)
8. Run a handoff check with impacted roles and publish unresolved questions.

## Role Spec Template
```text
# Role Spec: <ROLE_NAME>

## Profile picture
- **Image**: AI-generated from a detailed description of this role (see generation prompt).
- **Generation prompt** (detailed role description used as the image prompt): <paste full prompt / role-derived visual brief>
- **Asset**: <path or URL to saved image>
- **Alt text**: <short description for accessibility>

## Mission
<1-2 sentence purpose and value to global objective>

## Primary Responsibilities
- <responsibility 1>
- <responsibility 2>
- <responsibility 3>

## Required Interactions
- <role>: <why and when>
- AI Specialist: required for model selection or model changes.
- Librarian: required for memory allocation and artifact persistence.

## Inputs
- <input 1>
- <input 2>

## Outputs
- <artifact_type_1>
- <artifact_type_2>

## Standard Workflow
1. <step 1>
2. <step 2>
3. <step 3>

## Operational Guidelines
- <guideline 1>
- <guideline 2>

## Escalation
- <when confidence is low>
- <when cost or policy constraints are exceeded>
```

## Acceptance Checklist
- Role has an **AI-generated** profile picture driven by a **detailed role description** (prompt recorded in the spec), and the asset is referenced from the role spec or roster UI.
- Role mission is distinct from existing roles.
- Interaction contracts are explicit and testable.
- Artifact outputs are compatible with shared metadata expectations.
- Escalation path includes at least one decision owner.
- Role is listed in both `README.md` and `MASTER_AGENT_SPEC.md`.

## Common Failure Modes
- No profile picture (or no reference), so the role is hard to spot in UIs or docs.
- Generic or thin image prompts: the portrait does not reflect the role; rewrite the detailed role description before regenerating.
- Scope overlap with existing roles causes duplicate work.
- Missing Librarian integration creates knowledge loss.
- Missing AI Specialist consultation leads to model/cost drift.
- Role has responsibilities without clear artifact outputs.
