# Scroll-led frontend experience

This iteration responds to the request for more open feature placement and richer scrolling animation. It preserves the original working APIs, evidence rankings, persistent history and all existing diagnosis controls.

The page is a vertically staged experience: animated opening signal illustration, real dataset summary, full-width recorded telemetry chart, investigation results, sortable evidence, and searchable incident history. The opening signal network is explicitly labeled an illustration; it is not a measured dependency graph.

## Free motion techniques

- Native CSS keyframes and transforms for the opening illustration, flowing paths, pulse, notification and chart drawing.
- IntersectionObserver for one-time reveal as chapters enter the viewport.
- Passive scroll listener with requestAnimationFrame for bounded parallax, scroll progress and active chapter navigation.
- Native smooth anchor scrolling; reduced-motion preference and the existing motion toggle suppress decorative animation.
- No external animation CDN, paid library, tracking or model calls.

References:
- https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Scroll-driven_animations
- https://developer.chrome.com/docs/modern-web-guidance/guides/ui-behaviors/scroll-entry-exit-effects
- Previous eye tracking and notification references: docs/frontend-motion.md.

## Verification
Chrome QA exercises real case switching, sorting, chart selection, pointer tracking, notifications, history filtering, motion toggle, four scrolling chapter transitions, active navigation, scroll progress, mobile viewport overflow and control overlap. The test uses a separate QA SQLite database. Desktop and mobile screenshots and individual chapter screenshots are saved locally under runs/. Formal accessibility certification and export-download verification remain outside this pass.
