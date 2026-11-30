# Frontend workbench redesign

The current frontend is an operational workbench rather than a promotional dashboard. DESIGN.md records the visual identity: graphite neutrals, periwinkle blue for analysis, mint for completed actions and the known fault-injection cutoff. The existing local-first architecture and primary incident database are preserved.

The read-only GET /api/telemetry?case_id=... endpoint provides up to ten ranked metrics and at most 240 uniformly sampled, finite timestamp/value pairs per metric, using the same authorized case manifest as the statistical diagnostic engine. The source is actual recorded RCAEval data, not a live monitoring feed. The displayed cutoff is the supplied fault injection time. Previewing does not save an incident. The chart lets users switch metrics, inspect observations with a crosshair, and select metrics from a sortable evidence table. Evidence scores are robust shifts, not calibrated probabilities or causal proof.

The compact pointer-responsive assistant and event-driven notification bell preserve the original animation inspirations without dominating the workbench. The motion preference is stored locally; system reduced motion is respected. No external fonts, paid services, libraries or tracking endpoints are required.

Verified in Chrome at 1440 x 1000 and 390 x 844 against a separate QA SQLite database: real data, case switching, metric selection, sorting, pointer tracking, notifications, history search, motion toggle and mobile overflow/overlap. The browser download flow and a complete formal accessibility audit were not included in this pass. The Python HTTP regression test covers real numeric previews, correct cutoff and denial of unauthorized case IDs.

The project still runs statistical diagnostics; this frontend does not claim live multi-agent, LLM or self-healing integration.
