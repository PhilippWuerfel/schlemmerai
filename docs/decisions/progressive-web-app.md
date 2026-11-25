# Progressive Web App

**Last reviewed:** 2026-11-26
**Status:** Proposed

## Context

The app must be installable on phones and desktops as a progressive web app,
without a native app. Pages are server-rendered and user-specific, carry CSRF
tokens, and the chats stream over long-lived responses. A cached copy of such
a page goes stale and outlives a logout unless the cache is cleared.

## Decision

- **Installable:** a web app manifest (name, icons including maskable and
  Apple touch icons, `display: standalone`, theme color from the daisyUI
  theme) and a service worker, served over HTTPS.
- **Hand-written service worker** of a few dozen lines, no PWA package or
  Workbox. It is served at `/sw.js` by a Django view so its scope covers the
  whole app.
- **Caching:** the service worker precaches only hashed static assets and one
  static offline page without user data. HTML pages, htmx requests, non-GET
  requests, and streams always go to the network; a failed navigation shows
  the offline page.
- **Standalone layout:** the base layout uses `viewport-fit=cover` and
  safe-area insets, so the bottom tab bar clears the home indicator when the
  app runs installed.

## Consequences

- The app is not usable offline beyond the offline page; that matches an app
  whose core features need the server and the LLM.
- A new service worker version ships with each deploy; the cache name includes
  the release so old assets are dropped.
- Installation prompts differ by platform; iOS installs only through the share
  menu.

## Alternatives

- **Read-only offline pages:** network-first caching of full pages (recipes,
  favorites, pantry), skipping htmx fragments, with forms disabled while
  offline. Logout and account deletion would send
  `Clear-Site-Data: "cache", "storage"` so cached pages do not outlive the
  session. Feasible without a new dependency; left out to keep the MVP small.
- **Offline editing with later sync:** needs a client-side change queue,
  conflict handling, and client-side rendering, which conflicts with the
  server-rendered htmx stack.
- **Workbox or a Django PWA package:** more features than one fallback page
  needs, plus another dependency.
- **Native app:** out of scope for the MVP.
