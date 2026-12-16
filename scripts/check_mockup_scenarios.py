#!/usr/bin/env python3
"""Check that the plan's story scenarios and the design mockups match.

Every scenario under a `### story-` heading of a plan in docs/plans/ needs a
view in both mockups, unless it is marked "(no screen)" or listed under
"### Missing mockup states" for that mockup. A listed gap that is drawn,
a tag without a scenario, and a broken view reference fail as well. A tag
may also name a scenario that already moved to a specification, where it is
named by its test, `test_<scenario>`.
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DESKTOP = ROOT / "docs/design/mockup.html"
PHONE = ROOT / "docs/design/mockup-mobile.html"
MEDIA = {"desktop": DESKTOP, "phone": PHONE}

SCENARIO = re.compile(r"^- `([a-z0-9_]+)`( \(no screen\))?:")
GAP = re.compile(r"^- `([a-z0-9_]+)`: ([a-z, ]+)$")


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.states, self.views = set(), set(), {"shared"}
        self.desktop, self.phone = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if "data-state" in a:
            self.states.add(a["data-state"])
        for key in ("data-screen", "data-auth"):
            if key in a:
                self.views.add(a[key])
        if "data-scenario" in a:
            self.desktop.append(a)
        if tag == "figure" and "data-scenarios" in a:
            self.phone.extend(a["data-scenarios"].split())


def parse(path):
    tags = Tags()
    tags.feed(path.read_text(encoding="utf-8"))
    return tags


def plan_scenarios():
    scenarios, gaps = {}, {}
    for plan in sorted((ROOT / "docs/plans").glob("[0-9]*.md")):
        heading = ""
        for line in plan.read_text(encoding="utf-8").splitlines():
            if line.startswith("#"):
                heading = line
            elif heading.startswith("### story-") and (m := SCENARIO.match(line)):
                scenarios[m[1]] = bool(m[2])
            elif heading == "### Missing mockup states" and (m := GAP.match(line)):
                gaps[m[1]] = {medium.strip() for medium in m[2].split(",")}
    return scenarios, gaps


def main():
    errors = []
    scenarios, gaps = plan_scenarios()
    specs = " ".join(p.read_text(encoding="utf-8") for p in (ROOT / "docs/specs").glob("*.md"))
    desktop, phone = parse(DESKTOP), parse(PHONE)

    tagged = {"desktop": set(), "phone": set(phone.phone)}
    for link in desktop.desktop:
        sid = link["data-scenario"]
        if sid in tagged["desktop"]:
            errors.append(f"{DESKTOP.name}: `{sid}` has more than one view")
        tagged["desktop"].add(sid)
        if link.get("data-view") not in desktop.views:
            errors.append(f"{DESKTOP.name}: `{sid}` names an unknown view {link.get('data-view')!r}")
        for state in link.get("data-states", "").split():
            if state not in desktop.states:
                errors.append(f"{DESKTOP.name}: `{sid}` names an unknown state {state!r}")
        for key in ("data-dialog", "data-open"):
            if key in link and link[key] not in desktop.ids:
                errors.append(f"{DESKTOP.name}: `{sid}` names a missing element #{link[key]}")

    for medium, ids in tagged.items():
        for sid in sorted(ids):
            if scenarios.get(sid):
                errors.append(f"{MEDIA[medium].name}: `{sid}` is marked (no screen) in the plan")
            elif sid not in scenarios and f"test_{sid}" not in specs:
                errors.append(f"{MEDIA[medium].name}: `{sid}` is no scenario of a plan or a specification")

    for sid, no_screen in sorted(scenarios.items()):
        if no_screen:
            continue
        for medium in MEDIA:
            listed = medium in gaps.get(sid, set())
            if sid not in tagged[medium] and not listed:
                errors.append(
                    f"`{sid}` has no view in {MEDIA[medium].name}: tag one, "
                    "or list it under Missing mockup states"
                )
            elif sid in tagged[medium] and listed:
                errors.append(f"`{sid}` has a view in {MEDIA[medium].name} but is listed under Missing mockup states")

    for sid, media in sorted(gaps.items()):
        if sid not in scenarios or scenarios[sid]:
            errors.append(f"Missing mockup states: `{sid}` is no scenario with a screen")
        if media - set(MEDIA):
            errors.append(f"Missing mockup states: `{sid}` names unknown media {sorted(media - set(MEDIA))}")

    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
