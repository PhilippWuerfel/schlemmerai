# UI Components

**Last reviewed:** 2026-11-26
**Status:** Accepted

## Context

The UI should be minimal, work equally on phones and desktops, and look close
to shadcn/ui. Dependencies must be widely adopted. The component styling should
survive a later move to another frontend framework.

## Decision

- **Tailwind CSS v4 with daisyUI** for component classes, with a custom theme
  in shadcn style: neutral colors, subtle borders, small radius, few accents.
- **Colors** (`docs/design/theme.css`): secondary text uses solid tokens
  (`text-muted`, `text-subtle`), never text opacity, because opacity reads far
  weaker on the dark theme. The dark theme uses dark gray and off-white, not
  black and white, to avoid glare. Status colors differ in lightness as well as
  hue, so they stay distinguishable with color blindness, and never carry
  meaning without an icon or text. The accent is never a status color.
- **Native HTML** for interactive primitives (`<dialog>`, the `popover`
  attribute, `<details>`). No JavaScript UI library; Alpine.js only if a
  concrete interaction cannot be done with HTMX and native HTML, and then its
  CSP build (`@alpinejs/csp`), because the strict CSP forbids `unsafe-eval`.
- **Interaction patterns:** choices and short forms open as a bottom sheet on
  phones and as a dropdown or popover on desktop, with the same content.
  Touch targets are at least 44 px high on phones. An on/off option is a
  switch inside a bordered option field, or a toggle button with
  `aria-pressed`; it carries no extra "on/off" text. Cooking options use one
  option-field pattern (small caption above the value, chevron when it opens
  a choice) in a three-column grid.
- **Mockups:** `docs/design/mockup.html` (desktop and responsive) and
  `docs/design/mockup-mobile.html` (phone frames) are the reference for
  screens. A design change updates both mockups, and the plan and
  decisions where it changes scope or behavior.
- **Forms:** a project-wide form renderer (`FORM_RENDERER`) with daisyUI field
  templates. Templates render forms with `{{ form }}` or
  `{{ field.as_field_group }}`, never with hand-written field markup.
- **Reuse** through Django template includes and partials under
  `templates/ui/` for repeated patterns (recipe card, chat message, tab bar).
- **Build:** a minimal `package.json` with `tailwindcss` and `daisyui`, built in
  a Node stage of the Docker image. In development, a Compose service runs the
  Tailwind watcher, so the host needs no Node. Node does not run in
  production.

## Consequences

- daisyUI's default look differs from shadcn; the theme needs one design pass.
- daisyUI is plain CSS, so the same classes work in a later Vue, Svelte, or
  React frontend.

## Alternatives

- **django-cotton and basecoat-css:** nicer component syntax and a closer
  shadcn look, but both are small, mostly single-maintainer projects, and
  basecoat is pre-1.0.
- **Hand-written components from shadcn tokens:** no dependency, but more
  component code to own.
