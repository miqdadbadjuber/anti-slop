---
name: antislop-copywriting
description: "Copy and text skill for antislop. Use when writing or editing prose: headlines, tone, CTAs, and anti-AI-writing patterns. Load with the core."
allowed-tools: Read, Write, Edit, Glob, Grep
---
# antislop-copywriting

> Anti Slop: Rules for AI Coding Agents. Copy & Text skill

> Part of the antislop system. Read together with `antislop.md` (the core). This skill deep-dives the copy and text concern: headlines, CTAs, tone, value propositions, and the patterns that make AI-written prose easy to spot. It references core rules by number and never duplicates or renumbers them. Load it when the task writes or edits marketing copy, product copy, landing-page text, or any prose meant for people to read.

## How to use this skill

- Load together with `antislop.md` whenever the task is copy or text work. The core holds the mechanism (the purpose test, the three tiers, the Delivery Gate) and the hard bans (R-02, R-15, R-16, R-17, R-18, R-36, R-38). This skill holds copy-specific depth that the core does not.
- Every pattern has the same shape: **The pattern**, **Why it reads as AI**, **Before** (the slop), **After** (the fix), with the governing core rule cited as R-XX.
- Two rules apply to everything below:
  - **Never invent facts** (R-17, R-36, R-38). A rewrite adds no fact, name, number, date, quote, or citation that is not in the source text or supplied by the user. Specificity comes from the source or the user, not from the rewrite. If a sentence needs real detail to work, ask for it or write the plain version without it.
  - **Do not over-sterilize.** Avoiding AI patterns is half the job. Copy with no voice is as obviously machine-made as copy full of AI tells (R-37). When a user supplies a voice, keep it.
- The Delivery Gate in the core remains the gate. The "Copywriting Skill Checklist" at the end of this file is the copy-specific supplement to run alongside it.

## Tone & Voice

Read [references/TONE-AND-VOICE.md](references/TONE-AND-VOICE.md) for all 21 tone and voice tells: empty AI vocabulary, significance inflation, unsourced claims, weasel attributions, authority tropes, chatbot openers/closers, fake-candid openers, signposting, temporal runways, all-caps emphasis, actorless passive, inanimate human verbs, teaser reveals, scene-setting hypotheticals, faux-intimate address, audience sweeps, straw-man setups, copula avoidance, vague quantifiers, and nominalized verbs (R-02, R-16, R-17, R-18, R-36, C-5).

## Rhythm & Structure

Read [references/RHYTHM-AND-STRUCTURE.md](references/RHYTHM-AND-STRUCTURE.md) for all 15 rhythm and cadence tells: rule of three overuse, negative parallelism and tailing negations, aphorism formulas, staccato drama, theatrical takeaways, synonym cycling, false ranges, deferred subjects, self-answered questions, participial tack-ons, anaphora stacks, escalation tails, mic-drop closers, summary echoes, and reflexive concessions (R-02, R-05, R-16, R-36, C-5).

## Honesty & Evidence

### Fabricated Specifics

- **The pattern:** invented numbers, testimonials, names, dates, or features that look realistic but are not real.
- **Why it reads as AI:** a specific-looking fabrication is worse than a vague claim, because it reads as honest while being false. This is the one pattern that is a defect even when it sounds more human.
- **Before:**
  > Trusted by 10,000+ teams. "Antislop cut our review time in half." - Sarah Chen, VP Engineering at [fictional company].
- **After:**
  > If no real customer exists, write no number and no quote. Say what the product does instead. Any real statistic needs a real source (R-17, R-36).
- **Rule:** R-17, R-18, R-36, R-38, C-5.

### Speculative Gap-Filling

- **The pattern:** when the writer does not know a fact, they write a sentence about not knowing it, then invent plausible filler: "the company was likely founded in the 1990s", "she maintains a low profile".
- **Why it reads as AI:** a guess dressed as fact. The model cannot find a source, so it papers over the gap.
- **Before:**
  > While specific details are limited, the founder likely started small and grew through word of mouth.
- **After:**
  > The founding details are not documented in our sources. (Or omit the sentence entirely. State a date only if a source provides one.)
- **Rule:** R-17, R-36.

### Generic Positive Conclusion

- **The pattern:** "The future looks bright", "Exciting times lie ahead", "This is a major step in the right direction".
- **Why it reads as AI:** an upbeat send-off that restates nothing and promises nothing. It pads the ending with optimism instead of information.
- **Before:**
  > The future looks bright for our customers as we continue our journey toward excellence.
- **After:**
  > (Cut the sentence. End on the last concrete fact, or state real plans if they exist.)
- **Rule:** R-36.

### Knowledge-Cutoff Disclaimers

- **The pattern:** model caveats left inside a deliverable: "As of my last update", "As of my knowledge cutoff", "I don't have access to real-time data", "I cannot browse the internet, but".
- **Why it reads as AI:** only a language model talks about its training cutoff. In copy, the disclaimer is a leftover from a chat, and it marks a fact nobody verified.
- **Before:**
  > As of my last update, the API supports three regions.
- **After:**
  > [Verify the number with the user or the source, then state it plainly: "The API supports three regions." If it cannot be verified, leave the number out (R-17).]
- **Rule:** R-02, R-17 (no number without a real source).

## Hygiene & Markdown

Read [references/HYGIENE-AND-MARKDOWN.md](references/HYGIENE-AND-MARKDOWN.md) for all 13 punctuation, formatting, and structure tells: em dashes (R-02 ban, replacements, and R-37 voice-sample handling), boldface overuse, excessive quotation marks, inline-header lists, title case in list elements, emojis in headings, filler phrases, excessive hedging, colon-reveal headings, template section names, bullets for an argument, exclamation stacking, and line-per-sentence posts (R-02, R-05, R-36, R-37).

## What NOT to flag

A clean human writer can hit several patterns above without any AI involvement. Before editing, sanity-check that you are not gutting legitimate prose. These are **not** reliable indicators on their own:

- **Perfect grammar and consistent style.** Many writers are professionals or have been edited. Polish does not equal AI.
- **Mixed casual and formal registers.** This often signals a real person, not a chatbot.
- **"Bland" or "robotic" prose.** AI prose has specific tells. Generic dryness without those tells is just dry writing.
- **Formal vocabulary.** AI overuses *specific* words (see Empty AI Vocabulary), not all fancy words. Do not flatten a precise word just because it sounds brainy.
- **Common transition words in isolation.** One "however" or "additionally" is not a tell. They count only when piled up.
- **Curly quotes alone.** macOS, Word, and most CMSes auto-curl by default. Curly quotes count only when stacked with other tells.
- **Em dashes alone.** Editors and journalists use them. An em dash is evidence only inside a cluster.
- **One short emphatic sentence.** Humans use clipped sentences to land a point. Flag staccato drama only when several fragments appear in a row.
- **Unsourced claims.** Most of the web is unsourced. Lack of citations proves nothing.
- **Secondhand text.** Do not rewrite phrases inside quotations, titles, proper names, or examples where the phrase is being discussed rather than used.

**Look for clusters, not isolated tells.** A single em dash means nothing. Em dashes plus rule of three plus "vibrant tapestry" plus a generic conclusion is a confession. This matches the core's own guidance: Part 1 is a diagnostic scan, not a ban list.

## Signs of human writing (preserve these)

Lean toward leaving the prose alone when you see these. They are evidence of a real person, and over-editing destroys what makes the copy sound human:

- **Specific, unusual, hard-to-fabricate detail.** A real address. A weird quote. LLMs round off specifics; humans hoard them.
- **Mixed feelings and unresolved tension.** "I think this is mostly good, but it bothers me." LLMs default to clean takes.
- **Dated, era-bound references.** Slang, memes, or in-jokes that map to a specific year and subculture.
- **Variety in sentence length.** Real writing alternates short and long. AI writing tends toward an even, mid-length cadence.
- **Genuine asides and self-corrections.** "(I keep wanting to say 'almost' here, but it really was certain.)"

## Voice calibration (optional)

If the user provides a sample of their own writing, match it before rewriting:

1. Read the sample first. Note its sentence lengths, vocabulary, paragraph openings, punctuation, and recurring phrases.
2. Match those habits instead of merely deleting AI patterns. Do not upgrade casual words or regularize deliberate quirks.
3. The sample outranks this skill's style rules, except where R-02 applies. R-02 governs copy the agent authors; a sample that uses em dashes is a direction, so it goes through R-37's conflict protocol, and you match its frequency only if the owner keeps it. R-02 applies in full to any copy the user did not authorize.

Without a sample, use the defaults above. Matching the author beats scrubbing the tell.

## Draft, audit, final

Run this loop before delivering copy:

1. **Draft.** Rewrite the text applying the patterns above. Check that it reads naturally aloud, varies sentence length, prefers specific detail and simple constructions, and keeps the appropriate register.
2. **Audit.** Ask two questions and answer them briefly: "What makes this obviously AI generated?" and "Does it state any fact, name, number, date, or citation that is not in the source?" A fabrication is a defect even when it sounds more human than the vague original.
3. **Final.** Revise to address both answers. Check for em dashes one last time (R-02). A hit means the draft is not done.

## Copywriting Skill Checklist

Run these alongside the core Delivery Gate when the task is copy work. Every line below must be true:

- [ ] No fabricated numbers, testimonials, names, dates, or claims; everything real or a labeled placeholder (R-17, R-18, R-36, R-38)
- [ ] Buzzwords from R-16 and the Empty AI Vocabulary list replaced with specific, evidenced language
- [ ] No em dashes in the output (R-02); if the user's own sample voice uses them, they were surfaced under R-37 and the owner kept them
- [ ] No excessive quotation marks: quotes only where they carry meaning (dialogue, real citations, titles), not as default emphasis (R-36)
- [ ] No all-caps emphasis clauses: emphasis written into the sentence, not shouted with caps (R-36)
- [ ] Every sentence names its actor: no actorless passive, no abstraction given a human verb, where a real subject was available (R-02, R-16)
- [ ] CTAs specific to the action, not generic templates (R-15)
- [ ] No AI-rhythm tells: no forced rule of three, no negative parallelism, no staccato drama, no theatrical takeaways, no aphorism formulas, no false ranges (R-36)
- [ ] No manufactured suspense: no deferred subjects, teaser reveals ("The result?"), self-answered questions, or scene-setting hypotheticals in place of a real example (R-02, R-16)
- [ ] No participial tack-ons adding praise or importance at the end of a sentence, and no mic-drop closers or summary echoes at the end of a paragraph (R-02, R-36, C-5)
- [ ] No chatbot openers, faux-intimate reader address, audience sweeps, straw-man setups, reflexive concessions, or knowledge-cutoff disclaimers (R-02, R-16, R-36)
- [ ] No keynote cadence: no anaphora stacks, escalation tails ("But that's not all"), or exclamation marks on neutral statements (R-02)
- [ ] Plain verbs and real quantities: no copula avoidance ("serves as", "boasts"), nominalized verbs, or vague quantifiers ("a myriad of") (R-02, R-16, R-17)
- [ ] Headings label the content: no colon-reveal titles, no template sections like "Key Takeaways" or "Final Thoughts", arguments written as prose rather than bullets, no line-per-sentence social posts (R-02, R-05)
- [ ] No temporal runway clichés ("in today's fast-paced world", "in an increasingly digital landscape") padding openings (R-16, R-36)
- [ ] List items and bullet points use natural sentence case, not mechanical title case on every word (R-36)
- [ ] Voice present: the copy has a real voice (the user's sample or a clearly chosen tone), not a sterile default (R-37)
- [ ] Read aloud: the copy sounds like a person wrote it, not like a model padded it
