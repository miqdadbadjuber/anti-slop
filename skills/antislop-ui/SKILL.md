---
name: antislop-ui
description: "UI and visual skill for antislop. Use when building or editing any interface: color, layout, components, motion, and page performance. Load with the core."
allowed-tools: Read, Write, Edit, Glob, Grep
---
# antislop-ui

> Anti Slop: Rules for AI Coding Agents. UI & Visual skill

> Part of the antislop system. Read together with `antislop.md` (the core). This skill deep-dives the UI/visual concern: color, layout, components, decoration, structural flow, and motion. It references core rules by number and never duplicates or renumbers them. Load it when the task builds or edits a website, web app, or any interface.

## How to use this skill

- Load together with `antislop.md` whenever the task is UI or visual work. The core holds the mechanism (the purpose test, the three tiers, the Delivery Gate); this skill holds UI-specific depth.
- Every entry has the same shape: **Tell** (the pattern), **Why** (why it reads as slop), **Fix** (what to do instead), with the governing core rule cited as R-XX.
- The Delivery Gate in the core remains the gate. The "UI Skill Checklist" at the end of this file is the UI-specific supplement to run alongside it.

## Direction before layout

Direction is not optional for shippable UI. Check for `DESIGN.md` or `design.md`, or an explicit reference, before building. Linux and macOS are case-sensitive, so check both names. When both exist, `DESIGN.md` wins.

- **With direction:** follow it and apply the rules in this skill as a filter. When `design.md` carries a measured `:root` CSS token block from `antislop-pixel`, use those custom properties directly for colors, typography, radii, shadows, and spacing instead of re-approximating values by eye.
- **Without direction:** ask once whether the user has a `DESIGN.md`, a `design.md`, a reference, or none.
  - If the user gives a reference (screenshot, live link, or recording) and wants it built, offer `antislop-pixel` once. It builds a new page or section from that reference, or extracts a `design.md` for a redesign.
  - If the user declines `antislop-pixel` or has no reference, continue without it. The result is labelled a draft without direction under R-37, and it is not a shippable deliverable.
- **Never force `antislop-pixel`.** It only runs when the user provides a reference and agrees to it. Reference-direct redesign of an existing site is not supported: use `design.md` first, confirm, then rebuild.

## Visual & Color

Read [references/VISUAL-AND-COLOR.md](references/VISUAL-AND-COLOR.md) when setting palettes, gradients, surfaces, glassmorphism, border radii, shadows, glows, background textures, dark mode, or checking for a sterile default (R-01, R-07, R-10, R-11, R-12, R-13, R-21, R-29).

## Layout & Components

Read [references/LAYOUT-AND-COMPONENTS.md](references/LAYOUT-AND-COMPONENTS.md) when structuring pages, feature cards, nested boxes, bento grids, spacing rhythm, step flows, logo bars, pricing cards, demos, or footers (R-05, R-12, R-14, R-18, R-31, R-36, R-38, C-3, C-5).

## Decorative Elements

Read [references/DECORATIVE-ELEMENTS.md](references/DECORATIVE-ELEMENTS.md) when choosing icons, emojis, button arrows, colored left stripes, capsule or eyebrow badges, status dots, typography, fake terminals, or illustrations (R-01, R-04, R-06, R-08, R-09, R-19, R-22, R-31, C-5).

## Structural & Flow

### Dead Navigation

- **Tell:** navbar links to pages or sections that do not exist.
- **Why:** dead links are a broken promise. They break trust the moment a user clicks them.
- **Fix:** every navigation item must have a real destination (R-24). If a feature is not built, leave it out, or label it "Coming soon" clearly. The navbar reflects content that actually exists.

### Non-Functional Controls

- **Tell:** buttons do nothing, dropdowns won't open, forms cannot submit.
- **Why:** the visual is finished but the behavior is not. This is the difference between a mockup and a product.
- **Fix:** every interactive element has real behavior, or it is removed (R-26). If an element genuinely cannot have a destination, ship a clear `// TODO` plus a visible "Coming soon" label, or do not ship it.

### Placebo Controls

- **Tell:** a control that looks wired up because it has an event handler, yet never performs the action it promises: an "Export CSV" button that only triggers an "Export started" toast, a search input whose text changes without filtering the list below it, or a sort dropdown that leaves row order unchanged.
- **Why:** a toast or state flash hides a dead control behind fake feedback. It passes a superficial "does it have an `onClick`?" check while failing the user the moment they actually rely on it.
- **Fix:** wire the control to perform its real action (filter the rendered rows, generate and download the file, update the sort order), or remove the control (R-26, C-2). If the action cannot exist yet, label it visibly as "Coming soon" with a `// TODO` in code instead of faking success.

### Sections That Fill a Template

- **Tell:** a section exists because "every AI landing page has one", not because the content needs it.
- **Why:** template sections are content without purpose. They add length and remove focus.
- **Fix:** every section earns its place from the product's content (C-3). Remove sections that only fill a template. A page with fewer, purposeful sections is stronger than a page with all the defaults.

## App & Dashboard

Read [references/APP-AND-DASHBOARD.md](references/APP-AND-DASHBOARD.md) when building dashboards, sidebars, stat cards, activity feeds, charts, data tables, form/table placeholders, or empty/loading/error states (R-03, R-16, R-17, R-18, R-20, R-23, R-24, R-25, R-26, R-27, R-38, R-39, C-3, C-4).

## Motion

### Endless Pulses and Loops

- **Tell:** elements that pulse, bounce, or float forever with no user trigger.
- **Why:** perpetual motion is noise. It competes with the content for attention and never stops to let the user rest.
- **Fix:** motion must have a clear UX purpose, written down (R-19). Animation guides attention to a moment; it does not run on a loop. If the MOTION dial is 1 (hover states only), an endless loop is a FAIL against the declared dial.

### Template Animations Stacked

- **Tell:** every element uses Fade Up + Fade In + Floating + Scale + Bounce simultaneously.
- **Why:** a page where everything animates has no focal point. Motion becomes wallpaper.
- **Fix:** choreograph motion to a purpose and to the MOTION dial (R-19). Not everything moves. The hero speaks, the supporting elements stay calm. Claimed "cinematic" pages must actually move; claimed "static" pages must not.

## Performance

A page that looks finished but shifts under the thumb or shows its main image last was built for the screenshot, not for use. R-40 gates what the code shows; the LCP, INP, and CLS thresholds are field data and live in [references/CORE-WEB-VITALS.md](references/CORE-WEB-VITALS.md), read when a real measurement exists. Never report a number that was not measured (R-36).

### Unsized Media That Shifts the Layout

- **Tell:** `<img>`, `<video>`, `<iframe>`, ads, or embeds with no `width`/`height` or `aspect-ratio`; a banner or late font that pushes content down.
- **Why:** the page jumps while people read or tap, and they hit the wrong control (R-40).
- **Fix:** give every media element intrinsic dimensions or `aspect-ratio`, reserve space for anything that loads late, and overlay banners instead of inserting them above content.

### Hero Image Loaded Like Any Other Image

- **Tell:** the largest above-the-fold image is `loading="lazy"`, set as a CSS background, or injected by JavaScript.
- **Why:** the browser discovers the most important pixel last, and the first impression is an empty box (R-40).
- **Fix:** an `<img>` in the HTML with `fetchpriority="high"`, never lazy; lazy-load only what is below the fold.

### Render-Blocking Third-Party Script

- **Tell:** synchronous analytics, chat, or tag-manager scripts in `<head>`.
- **Why:** nothing paints until someone else's server answers, which on a phone on a slow network is the whole first impression (R-40).
- **Fix:** `defer`/`async`, or load on interaction.

## Page Basics

Optional page-level checks. Not a gate.

### Web Baseline Checklist

- **Tell:** a page shipped with no doctype, mixed `http://` content, a secret in client code, or an unpinned third-party script.
- **Why:** none of it shows in a screenshot, so it is the first thing skipped, and each one is expensive to find after launch.
- **Fix:** run the checklist in [references/WEB-BASELINE.md](references/WEB-BASELINE.md) when the task asks for a production-ready page or a web-quality review.

## UI Skill Checklist

Run these alongside the core Delivery Gate when the task is UI work. All answers must be **yes**:

- [ ] Is the palette derived from `DESIGN.md` or a written brand identity, not the default gradient set? (R-01, R-29)
- [ ] Is the accent used at the key moment only, not spread across every element? (core Part 3, one deliberate accent)
- [ ] Is the copy free of decorative emoji scattered through headings, bullets, and buttons? (R-04)
- [ ] Do section compositions vary according to the declared RHYTHM dial instead of repeating one template? (R-05)
- [ ] Is the layout free of the default AI shapes: bento-grid mosaic, fake terminal window, three pricing columns, and left-edge color stripes with no meaning? (R-05, R-01)
- [ ] Is the layout free of nested boxes (cards bordered inside bordered cards inside tinted icon boxes) where whitespace and typography could group the content cleanly? (R-12, R-14, R-31)
- [ ] Is the space above the H1 clear of a pill badge holding a label the headline already says? (R-09)
- [ ] Does every navigation item and interactive element have a real destination or behavior (no placebo controls that only show a toast without acting), or a visible "Coming soon" label? (R-24, R-26)
- [ ] Does motion follow the declared MOTION dial and serve a written purpose, with no endless loops? (R-19)
- [ ] Is glass, glow, shadow, and radius used at their dose caps, not as a page-wide default? (R-10, R-11, R-12, R-13)
- [ ] Is every colored dot and status light marking a real state, with no decorative glow or endless pulse? (R-13, R-19, R-31)
- [ ] On an app screen, is the layout built around the decision the user makes there, rather than the sidebar plus stat row plus chart plus table default? (C-3, R-20)
- [ ] On an app screen, is the navigation shell itself designed, with grouping, a current marker that survives icon-only and mobile, a working collapse, and a mobile trigger, rather than left at the starter default? (R-24, R-26, R-39)
- [ ] Is every number, delta, feed entry, and table row real or a labelled placeholder, with no invented metrics? (R-17, R-18, R-38)
- [ ] Do empty form fields and table cells stay empty or carry honest placeholders (Your Name, email@example.com) instead of fake-looking data (John Doe, johndoe@example.com)? (R-23, R-38)
- [ ] Do the empty, loading, and error states name the cause and the next action instead of saying "No data"? (R-27)
- [ ] Does the page hold up at every breakpoint, theme, and state, and pass keyboard-only use? (R-03, R-34, C-4)
- [ ] Is every media element sized, the hero image in the HTML with `fetchpriority="high"` and not lazy, no third-party script blocking render, and every reported metric actually measured? (R-40, R-36)
