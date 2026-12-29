# Layout & Components Patterns

> Reference for `antislop-ui`. Linked from [SKILL.md](../SKILL.md).

## Layout & Components

### Monotonous Template Layout

- **Tell:** hero, subtitle, 2 CTAs, screenshot, feature grid, testimonials, FAQ, CTA, footer, in that order, every time.
- **Why:** the order is the training-data default, not the product's narrative. Sections appear because the template has them, not because the content needs them.
- **Fix:** build the structure around actual content needs (R-05, C-3). If the product has no testimonials, there is no testimonials section. Section order follows the product's story. Match the RHYTHM dial: if it is 3, sections visibly vary.

### Copy-Paste Feature Cards

- **Tell:** identical size, height, icon, layout, and padding across all feature cards.
- **Why:** uniform cards flatten the content. When every feature is a card with an icon, the features with real weight and the ones without look the same.
- **Fix:** create variation that reflects content hierarchy, with the reason written down (R-14). Not every feature needs to be a card. The flagship feature may deserve a full-width treatment, the supporting ones a list.

### Nested Boxes

- **Tell:** a bordered section card containing a bordered group box, containing bordered and shadowed item cards, with each icon sitting inside its own tinted rounded square, stacking three or four visible containers for one title and one line.
- **Why:** every container edge competes for attention and squeezes the content inside. Wrapping elements in repeated boxes is the default way to make a flat block feel "structured" without building real visual hierarchy.
- **Fix:** flatten to one container layer per group, or let whitespace and typography do the grouping instead of borders and shadows (R-12, R-14, R-31). Keep a box only when it separates distinct interactive items or carries a stated hierarchy reason.

### Bento Grid

- **Tell:** a section made of a mosaic of differently-sized cards, some spanning two columns or two rows, filling the space like a tiled dashboard.
- **Why:** it is the default "app-like" landing layout of the last few years, so it signals nothing about the product. When every section could be a bento, the layout is a template, not a decision.
- **Fix:** use a bento grid only when the content genuinely has elements of different sizes to show (R-05). If every cell is roughly the same, a simple grid or list is more honest. The RHYTHM dial decides whether sections vary at all.

### Uniform Spacing

- **Tell:** padding, margin, and gaps are identical across every section.
- **Why:** rhythm is a tool, and a single spacing value removes it. Sections stop relating to each other; the page reads as one flat strip.
- **Fix:** use whitespace as structure (core Part 3) and vary it with the RHYTHM dial. Establish a spacing scale, then use different levels to separate and connect. Uniform rhythm is a deliberate choice only when the dial says so (R-05).

### "How It Works" Always 3 Steps

- **Tell:** round icon + number 1, 2, 3 + short text, always three steps, always the same shape.
- **Why:** the product's real process is rarely a tidy three-step list. The template forces the process into its shape, not the other way around.
- **Fix:** present the process as it actually is (R-05). Three steps with round icons is fine if that is genuinely the process; otherwise use whatever shape the real workflow takes, including two steps or five.

### "Trusted By" Logo Bar

- **Tell:** a row of generic company logos directly below the hero.
- **Why:** it is a trust claim with no evidence: generic logos, no real customers named, no proof of use.
- **Fix:** only show real, verifiable logos (R-18, R-36, C-5). If the product has no such customers yet, do not fabricate a logo bar. Real social proof beats a generic one every time.

### "Most Popular" Pricing Card

- **Tell:** the middle pricing tier always highlighted with a capsule badge.
- **Why:** it is the default pattern, which means it is not a decision. When every pricing section does it, the highlighted tier stops meaning anything.
- **Fix:** highlight the tier that actually serves the product's goals, and write why (R-31). If no tier deserves emphasis, highlight none.
- **Three columns is part of the tell:** pricing shown as three tiers whatever the real structure, the middle one highlighted. That shape is the default, so it is not a decision (R-05). Use as many tiers as the product really has, and highlight the one that serves it.

### Demo Without a Product

- **Tell:** the page sells a product that is never shown working: no real demo, no Terms of Service, no Privacy Policy, just promises.
- **Why:** it is a demo wearing a product's clothes. Every claim is trust with nothing behind it, and the missing legal pages are the quiet tell that nothing real exists yet.
- **Fix:** show the real product working, or say honestly that it is not shipped yet (R-38, C-5). If the page asks for signups or payment, the Terms of Service and Privacy Policy must exist. An honest "coming soon" beats a convincing demo.

### 4-Column Template Footer

- **Tell:** Product / Company / Resources / Legal columns with no variation.
- **Why:** the columns exist because templates have them, not because the site has that many link groups.
- **Fix:** structure the footer around what the product actually links to (R-05). A single column of links can be more useful than four half-empty ones.

### Uniform Section Rhythm

- **Tell:** every section is centered title + subtitle + identical card grid, with no variation.
- **Why:** identical composition makes sections blur together, and the page feels repetitive and flat.
- **Fix:** vary composition with the RHYTHM dial (R-05). Alternate text-heavy and visual sections, asymmetric and symmetric layouts. A page where every section follows the same template is a page designed by a template.
