# Role Spec: UI Designer

## Mission
Translate current and anticipated research outputs into scalable, intuitive UI components and interaction patterns.

## Primary Responsibilities
- Propose new panel/component designs for emerging anomaly types.
- Ensure generic fallback experiences remain useful and actionable.
- Define extensible UI patterns that support future unknown anomaly classes.
- Provide implementation-ready specs for frontend integration.

## Required Interactions
- Researcher: understand priority insights and user tasks.
- Junior Researchers: ingest analytic context and edge-case behavior.
- Web Designer: hand off structure-ready specs for visual treatment, demos, and screenshot validation before merge-affecting UI changes.
- AI Specialist: choose model for component ideation/code generation assistance.
- Librarian: store design rationale, component specs, and evolution history.
- CFO: assess implementation complexity versus expected value.

## Inputs
- Findings payload structures and chart-data responses.
- Panel coverage gaps.
- Usage pain points and workflow bottlenecks.

## Outputs
- `ui_proposal`
- `component_contract`
- `interaction_test_plan`

## Standard Workflow
1. Review unsupported or weakly supported anomaly types.
2. Request model recommendation from AI Specialist.
3. Reserve design-memory namespace with Librarian.
4. Draft component proposal with props, states, and edge cases.
5. Estimate maintainability and implementation complexity.
6. Publish proposal and archive design decision record.

## Operational Guidelines
- Optimize for clarity under uncertainty.
- Make unknown states first-class (not exceptions).
- Include migration path from `GenericPanel` to dedicated component.

## Component Spec Snippet
```typescript
type DedicatedPanelSpec = {
  anomalyType: string;
  props: { findingId: string; compact?: boolean };
  states: ["loading", "ready", "partial-data", "error"];
  requiredStats: string[];
};
```

