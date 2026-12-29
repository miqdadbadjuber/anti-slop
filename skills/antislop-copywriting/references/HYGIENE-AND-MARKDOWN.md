# Hygiene & Markdown Patterns

> Reference for `antislop-copywriting`. Linked from [SKILL.md](../SKILL.md).

## Hygiene & Markdown

### Em Dashes

- **The pattern:** the em dash character (`—`) used as an aside or connector: *"institutions — not the people — continue"*.
- **Why it reads as AI:** it is one of the most reliable AI tells, and the core bans it outright.
- **Rule:** R-02 forbids the em dash in any text. Replace each one, in rough order of preference: a period (start a new sentence), a comma (a tight aside), a colon (introduce an explanation), parentheses (a true aside), or restructure the sentence. Also catch spaced em dashes (` — `) and double hyphens (` -- `) used the same way.
- **Before:**
  > The policy — announced without warning — affects thousands of workers.
- **After:**
  > The policy, announced without warning, affects thousands of workers.
- **Before:**
  > You don't say "Netherlands, Europe" as an address — yet this mislabeling continues.
- **After:**
  > You don't say "Netherlands, Europe" as an address, yet this mislabeling continues.
- **False positive:** many editors and journalists use em dashes deliberately. On its own an em dash is not proof of AI. It counts when it sits in a cluster with other tells (R-02 still bans it in output, but do not rewrite the user's deliberate style without saying so).
- **Voice sample:** if the user provides a writing sample that uses em dashes, that sample is a direction rather than agent copy. Surface it the way R-37 says (name the character, name the rule, ask), then match the sample's frequency only if the owner keeps it. Never keep or cut them silently.

### Boldface Overuse

- **The pattern:** every key term bolded mechanically: **"OKRs**, **KPIs**, **BMC**".
- **Why it reads as AI:** emphasis everywhere is emphasis nowhere. The page shouts at the reader.
- **Before:**
  > It blends **OKRs**, **KPIs**, and **visual strategy tools** for planning.
- **After:**
  > It blends OKRs, KPIs, and visual strategy tools for planning.
- **Rule:** R-36.
- **Carve-out:** the structural labels inside the antislop rules themselves (the `**FORBIDDEN**` / `**REQUIRED**` markers in `antislop.md`) are documentation conventions, not the mechanical bold-every-key-term pattern above, and are exempt.

### Excessive Quotation Marks

- **The pattern:** long text studded with quotation marks: quoting words that do not need quoting, scare quotes around ordinary terms, and quotes used as a default for emphasis or hedging. The page reads quoted rather than written.
- **Why it reads as AI:** models reach for quotation marks as a default way to add distance, irony, or emphasis without writing it into the sentence. Dense quoting is a reliable machine tell in longer text.
- **Before:**
  > The "solution" "streamlines" your "workflow" so you can "focus" on "what matters."
- **After:**
  > The solution streamlines your workflow so you can focus on what matters.
- **Rule:** R-36.
- **Not a ban:** dialogue, short stories, quoted real sources, and titles of works keep their quotes. The tell is quotes doing the work the sentence should do. One scare quote used once for a real reason is fine; a cluster of them is not. Minimize, do not strip quotes that carry meaning.

### Inline-Header Lists

- **The pattern:** list items that start with a bolded header followed by a colon: "- **User Experience:** The UX has been improved".
- **Why it reads as AI:** the header restates what the item already says. It is a formatting habit, not a structure.
- **Before:**
  > - **User Experience:** The interface is easier to use.
  > - **Performance:** Load times are faster.
  > - **Security:** Data is encrypted.
- **After:**
  > The update improves the interface, speeds up load times, and encrypts data in transit.
- **Rule:** R-36.
- **Carve-out:** the `- **Tell:**` / `- **Why:**` / `- **Fix:**` headers that structure every antislop skill entry are a documentation convention, not the header-restates-the-item habit above, and are exempt.

### Title Case in List Elements

- **The pattern:** capitalizing every word in bullet items, feature cards, or body list entries: "- Comprehensive Security Audits Across All Repositories".
- **Why it reads as AI:** models default to title case for list elements and short blocks to make them feel official. Sentence case is easier to read and sounds like a human wrote it.
- **Before:**
  > - Comprehensive Security Audits Across All Repositories
  > - Instant Notifications Delivered Right To Your Team's Slack Channel
- **After:**
  > - Comprehensive security audits across all repositories
  > - Instant notifications delivered to your team's Slack channel
- **Rule:** R-36.
- **Not a ban:** proper nouns, acronyms, and genuine publication titles keep their capitalization. The tell is capitalizing every word in a regular list item or feature bullet.

### Emojis in Headings

- **The pattern:** decoration emojis leading headings or bullets: 🚀 Launch, 💡 Key insight, ✅ Next steps.
- **Why it reads as AI:** the emoji carries no information. It decorates instead of communicating.
- **Before:**
  > 🚀 **Launch Phase:** The product ships in Q3
  > 💡 **Key Insight:** Users prefer simple pricing
- **After:**
  > The product ships in Q3. User research showed a preference for simple pricing.
- **Rule:** R-36.

### Filler Phrases

- **The pattern:** "In order to" for "to", "Due to the fact that" for "because", "At this point in time" for "now", "It is important to note that" for nothing.
- **Why it reads as AI:** filler inflates the sentence without adding meaning. It is padding a model adds to sound formal.
- **Before:**
  > In order to achieve this goal, it is important to note that we need more data.
- **After:**
  > To reach this goal, we need more data.
- **Rule:** R-36.

### Excessive Hedging

- **The pattern:** multiple qualifiers stacked on one claim: "could potentially possibly", "may perhaps".
- **Why it reads as AI:** hedging everywhere makes the text sound evasive. One qualifier does the work.
- **Before:**
  > This could potentially possibly be the reason the feature went unused.
- **After:**
  > This may be why the feature went unused.
- **Rule:** R-36.

### Colon-Reveal Headings

- **The pattern:** a heading built as a metaphor, a colon, then the real topic: "The Elephant in the Server Room: Why Latency Matters", "The Silent Killer: Slow Builds", "Beyond the Dashboard: Rethinking Analytics".
- **Why it reads as AI:** the first half performs and the second half does the labelling. Models produce this shape for almost every title, so a page of them reads as generated before the body is read.
- **Before:**
  > ## The Silent Killer: Why Your Builds Are Slow
- **After:**
  > ## Why your builds are slow
- **Rule:** R-02 (text must feel natural and human).
- **Not a ban:** a colon that separates a product name from its description ("Starter: for teams of three") is a label. So is a headline that states a specific benefit or asks a question the section answers.

### Template Section Names

- **The pattern:** sections named after the shape of an essay instead of their content: "Introduction", "Overview", "Key Takeaways", "Final Thoughts", "Conclusion", "Wrapping Up".
- **Why it reads as AI:** the names come from a template, not from the material. A "Key Takeaways" block usually repeats the body, and a "Final Thoughts" block usually holds a Generic Positive Conclusion.
- **Before:**
  > ## Key Takeaways
  > - Caching speeds up builds
  > - Smaller images deploy faster
- **After:**
  > (Cut the section. If the page needs a summary, put one line at the top, where it saves the reader time.)
- **Rule:** R-05 (structure built around actual content needs).
- **Not a ban:** formats with a fixed convention keep their names: an academic paper, a README, an API reference. The tell is essay scaffolding on a landing page, a blog post, or an email.

### Bullets for an Argument

- **The pattern:** reasoning chopped into bullet points, so each step of an argument becomes a separate fragment with no "because" or "so" between them.
- **Why it reads as AI:** bullets are for items a reader scans or compares. An argument is a chain, and bullets remove the links. Models bullet by default because the result looks organized.
- **Before:**
  > - Users drop off at signup
  > - The form has twelve fields
  > - Shorter forms convert better
- **After:**
  > Users drop off at signup because the form asks for twelve fields. Shorter forms convert better, so cut the fields we do not need.
- **Rule:** R-05 (structure built around actual content needs).
- **Not a ban:** steps, options, specs, and checklists belong in lists.

### Exclamation Stacking

- **The pattern:** exclamation marks on neutral statements, several to a paragraph: "Setup takes two minutes! You'll love the new dashboard!"
- **Why it reads as AI:** the punctuation supplies excitement the content does not. Like All-Caps Emphasis, it flattens the real peaks by making every line loud.
- **Before:**
  > We've shipped dark mode! It's live for everyone today! Try it out!
- **After:**
  > Dark mode is live for everyone today.
- **Rule:** R-02 (text must feel natural and human).
- **Not a ban:** one exclamation in a voice that is genuinely excited, or in dialogue, can stay. The tell is one on every line. Minimize, do not strip every one.

### Line-Per-Sentence Posts

- **The pattern:** a social post with every sentence on its own line: a one-line hook, a blank line, "Here's what I learned:", a numbered list, an "Agree?" ending, and a wall of hashtags.
- **Why it reads as AI:** the format began with human growth-posters, and models now reproduce it for any topic. The layout is the same whatever the content, so readers recognize the template before they read a word.
- **Before:**
  > We rewrote our onboarding last month.
  >
  > It changed everything.
  >
  > Here's what I learned:
  >
  > 1. Shorter forms win.
  >
  > Agree? #onboarding #growth #saas #startup #product
- **After:**
  > We rewrote our onboarding last month and cut the signup form to three fields. Shorter forms won. Has anyone seen the opposite? #onboarding
- **Rule:** R-02, R-05 (no template layouts).
- **Not a ban:** a single line set apart for emphasis is fine, and so is a user's own posting style when they supply a sample. The tell is the whole template at once.
