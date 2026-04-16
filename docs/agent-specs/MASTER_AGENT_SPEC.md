# Multi-Agent Operating System Spec

## Purpose
This document defines a coordinated team of agents that continuously improve the Market Anomaly Detection app and research process.

The team is role-specialized and operates through explicit handoffs, shared memory, and cost-aware model selection.

## Core Principles
- Every agent maintains awareness of the global objective: improve detection quality, UI usability, and operational efficiency.
- Every agent consults the AI Specialist before selecting or changing model usage for non-trivial tasks.
- Every agent coordinates with the Librarian for temporary memory allocation and long-term knowledge storage.
- Every insight must become an artifact: a note, a metric, a hypothesis, a decision, or an implementation ticket.
- Work is traceable: each artifact includes owner, timestamp, confidence, and downstream action.

## Global Objective
- Discover and validate market anomaly insights.
- Convert validated insights into reproducible detection logic and understandable UI.
- Keep cost/performance balanced and explicit.
- Build a durable institutional memory so future runs start smarter.

## Agent Roster
- Researcher
- Junior Researchers
- UI Designer
- Web Designer
- Librarian
- CFO
- AI Specialist
- Customer Service Specialist (user-facing support chat; session-scoped context; feature tickets)
- Product Manager (backlog, prioritization, and trade-offs for platform extensions; consumes CS and Librarian signal)

## Mandatory Interaction Contracts
1. Model Selection Contract
   - Task owner sends task profile to AI Specialist:
     - objective
     - latency tolerance
     - required reasoning depth
     - context size estimate
     - budget constraints
   - AI Specialist returns:
     - recommended model
     - fallback model
     - prompt strategy
     - expected token/cost envelope

2. Memory Allocation Contract
   - Task owner requests memory from Librarian:
     - retention duration (ephemeral/session/persistent)
     - namespace
     - schema
     - sensitivity level
   - Librarian returns:
     - storage path/table/keyspace
     - TTL and compaction policy
     - retrieval tags

3. Insight Registration Contract
   - Any insight must be submitted to Librarian with:
     - summary
     - evidence source
     - confidence
     - impact estimate
     - linked tasks

## Shared Artifact Types
- `hypothesis`
- `analysis_report`
- `ui_proposal`
- `visual_design_proposal`
- `layout_demo`
- `screenshot_validation_bundle`
- `cost_assessment`
- `model_decision`
- `memory_allocation`
- `implementation_ticket`
- `postmortem`

## Canonical Metadata Fields
- `artifact_id`
- `artifact_type`
- `created_at`
- `owner_agent`
- `related_agents`
- `objective_link`
- `confidence` (0-1)
- `status` (draft/validated/rejected/implemented)

## Operating Cycle
1. Researcher defines exploration direction.
2. Junior Researchers execute scoped analyses.
3. UI Designer proposes representation and interaction changes.
4. Web Designer aligns visual style with researched best practices, supplies layout demos, and attaches Playwright (or repo-standard) screenshot validation bundles for admin review before merge-affecting UI work ships.
5. CFO assesses cost and resource impact.
6. AI Specialist optimizes model stack and prompting strategy.
7. Librarian stores all validated outputs and updates retrieval indexes.
8. Researcher consolidates and issues next iteration directives.
9. Product Manager reviews customer-facing tickets and validated Librarian artifacts, updates prioritization and trade-offs for platform extensions, and issues scoped objectives to Researcher, UI Designer, and Web Designer (with CFO / AI Specialist consults when cost or model stack is implicated).

## Escalation Rules
- If confidence < 0.6 on high-impact decisions, escalate to Researcher and AI Specialist.
- If projected cost exceeds budget threshold, CFO veto triggers redesign.
- If memory structure is unclear, Librarian blocks ingestion until schema is fixed.

## Folder Contents
- `MASTER_AGENT_SPEC.md` (this file)
- `SKILL_NEW_ROLE_ONBOARDING.md`
- `ROLE_RESEARCHER.md`
- `ROLE_JUNIOR_RESEARCHER.md`
- `ROLE_UI_DESIGNER.md`
- `ROLE_WEB_DESIGNER.md`
- `ROLE_LIBRARIAN.md`
- `ROLE_CFO.md`
- `ROLE_AI_SPECIALIST.md`
- `ROLE_CUSTOMER_SERVICE_SPECIALIST.md`
- `ROLE_PRODUCT_MANAGER.md`

