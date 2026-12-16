---
name: design-change
description: Change how a screen looks or behaves in the mockups in docs/design/ and carry the change into the plan, the specifications, or a new change. Use when the owner asks for a design change or reviews the mockups; do not use to implement the change in the app.
---

# Design Change

The mockups show what the stories' scenarios look like; the plan and the
specifications say what they do. `docs/design/mockup.html#s=<scenario>` and
`docs/design/mockup-mobile.html#s=<scenario>` open a scenario's view, and
`scripts/check_mockup_scenarios.py` keeps scenarios and views in step.

1. Find the scenarios the request touches: open their views, and search the
   plan stories and `docs/specs/` for them. A scenario in a plan story is not
   built yet; a scenario named by its test in a specification is built. A
   built screen is shown as the app renders it: when a mockup differs from
   the app, change the mockup, and change the app only through a plan.
2. Change both mockups the same way, in English, showing the demo user of
   `backend/accounts/demo.py`; a change to that data changes `demo.py` too. Keep the patterns of `docs/decisions/ui-components.md`; a request
   against one is a decision change and needs the owner's agreement first.
3. Carry the change where it belongs:
   - Look only (layout, wording, styling): the mockups alone. A built screen
     that should follow needs a change in a plan, as below.
   - New or changed behavior that is not built: edit the story's scenarios
     and the acceptance criteria of the changes that deliver them.
   - Behavior that is built: add a story with scenarios and a change that
     updates the existing code, its tests, and the specification, to the
     current plan or a new one.
   - A new scenario with a screen gets a view in both mockups, or an entry
     under "Missing mockup states" for the mockup that lacks it. One without
     a screen is marked "(no screen)".
   - Something a mockup shows that no scenario asks for goes under the
     plan's open questions until the owner decides.
4. Run `python3 scripts/check_mockup_scenarios.py` and fix what it reports.
5. Show the owner a screenshot of each changed view at phone and desktop
   width, and republish the mockup artifact if the owner reviews one.
6. Commit the mockups and the documents together. A plan edit is its own
   pull request, or part of the open plan pull request, as
   `docs/plans/README.md` describes.
