# NUREN — Design System

Single source of truth: [`frontend/packages/ui-components/src/design-tokens.css`](../frontend/packages/ui-components/src/design-tokens.css).

## Color palette

| Token | Hex | Purpose |
|---|---|---|
| `--color-trust` | `#0F3460` | Institutional brand · headers |
| `--color-action` | `#16C9B0` | Primary CTAs · live tech |
| `--triage-red` | `#E63946` | MTS immediate · critical alert |
| `--triage-orange` | `#F4A261` | MTS very urgent (<30 min) |
| `--triage-yellow` | `#E9C46A` | MTS urgent (<60 min) |
| `--triage-green` | `#2A9D8F` | MTS standard (<120 min) |
| `--triage-blue` | `#6B9AC4` | MTS non-urgent |

## Evidence grade colors

| Token | Hex | Meaning |
|---|---|---|
| `--evidence-e1` | `#2A9D8F` | Strong — directly cited in RAG |
| `--evidence-e2` | `#E9C46A` | Moderate — consistent with RAG |
| `--evidence-e3` | `#F4A261` | Weak — clinical inference |
| `--evidence-e4` | `#E63946` | Contradiction — auto-blocked |

## Components

| Component | File |
|---|---|
| `CrisisRoomMap` | [`CrisisRoomMap.tsx`](../frontend/packages/ui-components/src/CrisisRoomMap.tsx) |
| `PatientStory` | [`PatientStory.tsx`](../frontend/packages/ui-components/src/PatientStory.tsx) |
| `AIDecisionCard` | [`AIDecisionCard.tsx`](../frontend/packages/ui-components/src/AIDecisionCard.tsx) |
| `BiomarkerChart` | [`BiomarkerChart.tsx`](../frontend/packages/ui-components/src/BiomarkerChart.tsx) |
| `SHAPPlot` | [`SHAPPlot.tsx`](../frontend/packages/ui-components/src/SHAPPlot.tsx) |
| `AnatomyViewer` | [`AnatomyViewer.tsx`](../frontend/packages/ui-components/src/AnatomyViewer.tsx) |
| `GamificationBadge` | [`GamificationBadge.tsx`](../frontend/packages/ui-components/src/GamificationBadge.tsx) |

## Accessibility constants

- `--touch-min: 48px` — minimum tap target (WCAG 2.5.5 Enhanced + glove use)
- Always check color contrast with the dark-mode variants
- Never encode meaning by color alone — pair with text or shape
