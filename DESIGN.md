---
version: alpha
colors:
  canvas: "#101217"
  surface: "#171a21"
  raised: "#1d222c"
  line: "#303540"
  text: "#f0f2f6"
  muted: "#a4adbd"
  primary: "#91a8ff"
  accent: "#67d8be"
typography:
  body:
    fontFamily: "Segoe UI, Arial, sans-serif"
  data:
    fontFamily: "Cascadia Code, Consolas, monospace"
rounded:
  panel: "10px"
  control: "7px"
spacing:
  panel: "16px"
  gap: "14px"
---
## Overview
NexusOps is a local, read-only diagnostic workbench for engineers investigating recorded microservice failures. A calibrated instrument, not a landing page. Its signature is the real telemetry waveform and known fault-injection marker.
## Colors
Graphite neutrals, periwinkle blue for analysis/selection, mint for completed actions and the observed cutoff. Runtime CSS variables in nexusops/dashboard.html are canonical.
## Typography
Segoe UI for UI text; Cascadia Code for data and timestamps. Compact headings, tabular numbers.
## Layout
Desktop rail, case toolbar, waveform and investigation inspector, evidence table and searchable history. Collapse rail on tablet, stack on mobile. Table scrolling remains local to table.
## Elevation & Depth
Hairline borders, subtle surface contrast, shadow reserved for overlays.
## Shapes
10px panel corners, 7px controls, outline SVG icon family.
## Components
Chart selection is linked to evidence rows. Compact assistant tracks pointer locally; bell activates on saved investigation. Native selects retain OS keyboard behavior; search has clear button; local status feedback is explicit.
## Do's and Don'ts
Respect reduced motion and focus. Distinguish preview from saved results, statistical scores from probabilities, recorded telemetry from live monitoring. Do not invent metrics or agent execution. No external assets or paid libraries.
