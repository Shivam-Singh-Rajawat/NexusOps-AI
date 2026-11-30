# NexusOps AI frontend motion

The command center uses original HTML, CSS, SVG and JavaScript. No external animation runtime, tracking service or paid library is required.

## Design references

- Nana, [Interactive Eye-Tracking Subscription Form](https://freefrontend.com/css-animations/#2026-01-01-interactive-eye-tracking-subscription-form-l): inspired the bounded, local pointer-responsive pupils and animated assistant state. The subscription form, caret tracking and drag physics were not copied.
- Rafa, [CSS Hyper-Realistic Animated Glowing Bell](https://freefrontend.com/css-animations/#2026-07-14-css-hyper-realistic-animated-glowing-bell-l): inspired layered glow, rotation and the notification activation effect. The dashboard uses its own compact SVG and CSS implementation rather than copying the demonstration.

The bell activates after successful completion of a real diagnostic request. Opening notifications clears the current session's unread indicator. The motion toggle and system reduced-motion preference suppress continuous motion. The assistant is a visual status indicator, not an independently reasoning agent.

## Browser QA

Tested on Windows Chrome at 1440 x 1000 and 390 x 844, with actual RCAEval telemetry and a separate SQLite database. Verified eye tracking, real investigation results, notification toggling, history filtering, motion preference, mobile overflow and absence of browser runtime exceptions. Python suite: 25 passed.

To repeat the browser QA (Node 26, Chrome at its standard Windows installation path), run a separate dashboard:

    python -m nexusops.dashboard --port 8769 --db runs/frontend-qa.sqlite

Then in another terminal at the project root:

    node scripts/frontend-qa.cjs

Screenshots are written locally to runs/frontend-desktop.png and runs/frontend-mobile.png. The browser QA does not use the primary incident database. Export is implemented, but its download flow was not included in this automated browser check.

