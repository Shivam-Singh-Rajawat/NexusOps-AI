---
version: alpha
colors:
  canvas: "#110f19"
  surface: "#1c1828"
  raised: "#282237"
  line: "#40354e"
  text: "#faf6ff"
  muted: "#b9aecb"
  primary: "#b8a2ff"
  accent: "#ffc08a"
typography:
  body:
    fontFamily: "Segoe UI, Arial, sans-serif"
  data:
    fontFamily: "Cascadia Code, Consolas, monospace"
rounded:
  panel: "18px"
  control: "10px"
spacing:
  panel: "26px"
  gap: "24px"
---
## Overview
NexusOps is a local, read-only diagnostic workbench for engineers investigating recorded microservice failures. The landing experience is a spacious, scroll-led visual narrative, followed by real operational tools. The opening signature is a real recorded telemetry playback console; the diagnostic signature is the real recorded waveform and known fault-injection marker.
## Colors
Deep aubergine, lavender for analysis and selection, warm copper for observed cutoffs and completed actions. Runtime CSS variables in nexusops/dashboard.html are canonical. Lavender-to-copper gradients are reserved for the opening title, signal artwork and scroll progress.
## Typography
Bahnschrift for display, Segoe UI for text; Cascadia Code for data and timestamps. Large editorial opening and chapter headings, compact readable diagnostic labels, tabular numbers.
## Layout
Sticky horizontal navigation, spacious two-column opening scene, horizontal statistics band, keyboard-accessible sliding feature cards, four vertically separated full-width chapters: telemetry, investigation, evidence and history. Mobile stacks content with scrollable navigation and a locally scrollable data table.
## Elevation & Depth
Subtle borders, ambient opening illumination, restrained panel shadows. No excessive card nesting.
## Shapes
18px chapter panels, 10px hero controls, outline SVG icon family. Existing smaller workbench controls retain their established styling.
## Components
Real telemetry selection remains linked to evidence rows. Scroll position updates navigation and progress. Viewport entry reveals chapters; the opening scene uses bounded scroll motion and recorded signal replay. Compact assistant tracks pointer locally; bell activates on saved investigation. Native selects retain OS keyboard behavior. Completing an investigation scrolls to the result. Motion pause and system reduced motion suppress decorative motion.
## Do's and Don'ts
Content is visible by default without scroll enhancement. Respect reduced motion and focus. Distinguish illustrative graphics from recorded telemetry, preview from saved results, and statistical scores from probabilities. Do not invent metrics, agent execution or live infrastructure. No remote assets or paid libraries.
