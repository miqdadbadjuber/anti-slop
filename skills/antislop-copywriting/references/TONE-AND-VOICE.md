# Tone & Voice Patterns

> Reference for `antislop-copywriting`. Linked from [SKILL.md](../SKILL.md).

## Tone & Voice

### Empty AI Vocabulary

- **The pattern:** verbs and abstract nouns stacked to sound impressive without saying anything: *unlock, elevate, empower, delve, showcase, testament, landscape (abstract), journey, robust, game-changer, next-level, seamless, cutting-edge, revolutionary*.
- **Why it reads as AI:** these words appear far more often in machine-written text. They signal intent to impress, not intent to inform, and they are the fastest way to mark a page as AI-generated.
- **Before:**
  > Unlock the power of seamless collaboration to elevate your team's journey to the next level.
- **After:**
  > Work with your team in one shared space.
- **Rule:** R-16 (buzzwords), R-36 (no fabricated claims).

### Significance Inflation

- **The pattern:** "the future of X", "marking a pivotal moment", "a testament to", "revolutionizing", "a new era of".
- **Why it reads as AI:** the claim has no evidence behind it, and the sentence reads the same no matter what the product does. It is ceremony where content should be.
- **Before:**
  > Our platform is marking a pivotal moment in the evolution of team productivity, ushering in a new era of work.
- **After:**
  > Our platform cuts the time your team spends on status meetings.
- **Rule:** R-36 (no fabricated claims), C-5 (evidence over claims).

### Empty Claims and Social Proof with No Evidence

- **The pattern:** "Trusted by thousands of teams", "industry-leading", "world-class", "loved by customers everywhere", with nothing named or verifiable.
- **Why it reads as AI:** a trust claim without evidence is a confession. It fills the space a real customer name, a real number, or a real use case should occupy.
- **Before:**
  > Trusted by thousands of teams worldwide. Industry-leading technology loved by customers everywhere.
- **After:**
  > Used by the support teams at [customer names, only if real]. If there are no real customers to name, cut the claim entirely.
- **Rule:** R-17 (data and numbers), R-18 (testimonials), R-36 (no fabricated claims), C-5.

### Weasel Attributions

- **The pattern:** "Experts say", "industry observers", "people report", "leading analysts believe", with no one named.
- **Why it reads as AI:** the attribution exists to make an unsourced claim feel authoritative. If the authority is real, name it; if not, the claim does not get a costume.
- **Before:**
  > Experts say this approach dramatically improves conversion.
- **After:**
  > [Name the source or cut the sentence. Example with a real source: "In a 2024 study by [named firm], this approach improved conversion by [real figure]."]
- **Rule:** R-36, C-5.

### Persuasive Authority Tropes

- **The pattern:** "at its core", "the real question is", "what really matters", "fundamentally", "the deeper issue", "the heart of the matter".
- **Why it reads as AI:** these phrases pretend to cut through noise to a deeper truth, then restate an ordinary point with extra ceremony.
- **Before:**
  > At its core, what really matters is whether your team can move faster.
- **After:**
  > Whether your team can move faster depends on how quickly you can merge changes.
- **Rule:** R-36.

### Chatbot Closers

- **The pattern:** "I hope this helps!", "Let me know if you have any questions", "Would you like me to expand on this?", "You're welcome!".
- **Why it reads as AI:** these are conversation artifacts, not copy. They appear when model chat output is pasted straight into a deliverable.
- **Before:**
  > Here is an overview of our pricing. I hope this helps! Let me know if you'd like me to break down any tier.
- **After:**
  > Here is our pricing. The Starter tier includes three seats and community support.
- **Rule:** R-36.

### Fake-Candid Openers

- **The pattern:** "Honestly?", "Let's be honest", "Here's the thing", "Real talk", as a theatrical pause before an ordinary point.
- **Why it reads as AI:** a person being honest usually just says the thing. The pause-and-reveal is manufactured intimacy.
- **Before:**
  > Is it worth the price? Honestly? It depends on how often you'll use it.
- **After:**
  > Whether it is worth the price depends on how often you'll use it.
- **Rule:** R-36.

### Signposting Announcements

- **The pattern:** "Let's dive in", "Here's what you need to know", "In this article we'll explore", "Without further ado".
- **Why it reads as AI:** announcing what you are about to do instead of doing it is meta-commentary. It slows the reader and gives the text a tutorial-script feel.
- **Before:**
  > Let's dive into how caching works in Next.js. Here's what you need to know.
- **After:**
  > Next.js caches data at multiple layers, including request memoization, the data cache, and the router cache.
- **Rule:** R-36.

### Temporal Runway Clichés

- **The pattern:** opening a piece, section, or paragraph with a sweeping temporal generalization: "In today's fast-paced world", "In an era of rapid technological disruption", "In today's ever-evolving digital landscape", "In an increasingly connected world".
- **Why it reads as AI:** it is empty runway. It establishes a broad, indisputable setting before saying an ordinary thing, padding word count and delaying the real subject. Real writers start directly with the subject itself.
- **Before:**
  > In today's fast-paced digital landscape, engineering teams struggle to keep internal documentation fresh and accurate.
- **After:**
  > Engineering teams struggle to keep internal documentation fresh and accurate.
- **Rule:** R-16, R-36.

### All-Caps Emphasis

- **The pattern:** a whole sentence, clause, or phrase in ALL CAPS inside a paragraph to shout emphasis: "The launch is ready and WE NEED TO MOVE NOW before the window closes."
- **Why it reads as AI:** caps-as-emphasis is a blunt instrument the model reaches for to manufacture urgency instead of writing emphasis into the sentence. In long text it reads as shouting, and it flattens the real peaks by making everything loud.
- **Before:**
  > This is our last chance to win this customer, and WE MUST ACT IMMEDIATELY before they choose a competitor.
- **After:**
  > This is our last chance to win this customer. If we do not respond today, they will choose a competitor.
- **Rule:** R-36. (R-06 covers uppercase labels with wide tracking as a design choice; this pattern is the prose case: caps inside a paragraph doing the emphasis work.)
- **Not a ban:** a genuine headline, a deliberately shouted line in a voice that shouts, or a single all-caps word used once as an accent can keep its caps. The tell is caps used sentence after sentence to do the emphasis the words should do. Minimize, do not strip every cap.

### Actorless Passive

- **The pattern:** the passive voice with the actor deleted: "the decision was made to sunset the free tier", "the pricing page has been updated", "mistakes were made".
- **Why it reads as AI:** the model does not know who acted, so it writes around it. The team that shipped the thing does know, and says so. Deleting the actor also quietly removes accountability from the sentence, which is why the shape survives in corporate copy and nowhere else.
- **Before:**
  > The pricing page was updated to reflect the new tiers.
- **After:**
  > We rewrote the pricing page to show the new tiers.
- **Rule:** R-02 (text must feel natural and human).
- **Not a ban:** passive is the right choice when the actor is unknown, irrelevant, or deliberately withheld ("the server was restarted at 03:00"), and when the object is the real subject of the paragraph. The tell is passive chosen by default, page after page, with an actor that was available the whole time.

### Inanimate Subject, Human Verb

- **The pattern:** an abstraction given agency: "the data tells us", "the design decides", "the complaint becomes a fix", "the roadmap wants to focus on retention".
- **Why it reads as AI:** it sounds active while naming nobody, so it passes a passive-voice check and still hides the actor. It also flatters the product, since a dashboard that "understands" is doing something no dashboard does.
- **Before:**
  > The dashboard understands what your team needs and surfaces the right numbers.
- **After:**
  > The dashboard opens on the three metrics your team checks every morning.
- **Rule:** R-02, R-16 (specific language over claims).
- **Not a ban:** ordinary product verbs are fine, and so are established idioms. "The report shows", "the form submits", "the filter narrows the list" describe what the thing does. The tell is a verb that needs a mind behind it: understands, knows, decides, wants, believes, cares.

### Chatbot Openers

- **The pattern:** "Great question!", "Certainly!", "Absolutely!", "I'd be happy to help!", or praise for the reader's idea before any answer to it.
- **Why it reads as AI:** these are conversation artifacts, the same as Chatbot Closers at the other end of the reply. They appear when model chat output is pasted straight into a deliverable, and praise with no reason attached reads as flattery.
- **Before:**
  > Great question! Choosing the right plan can feel overwhelming, but I'm happy to walk you through it. The Starter plan covers three seats.
- **After:**
  > The Starter plan covers three seats.
- **Rule:** R-02 (text must feel natural and human).

### Teaser Reveals

- **The pattern:** a one-word question or a label with a colon, placed to unveil an ordinary point: "The result?", "The kicker:", "The best part?", "Spoiler:", "Plot twist:".
- **Why it reads as AI:** it manufactures suspense around a fact that needs none. The reader is made to wait one beat for something the sentence before it could have said.
- **Before:**
  > We moved the build to a single cache layer. The result? Deploys that finish in under a minute.
- **After:**
  > After we moved the build to a single cache layer, deploys finish in under a minute.
- **Rule:** R-02 (text must feel natural and human).
- **Not a ban:** a colon that introduces a list, a definition, or a quotation is punctuation. The tell is a question mark or colon that stages a pause before a point that could simply be stated.

### Scene-Setting Hypotheticals

- **The pattern:** an opening that asks the reader to imagine a situation before the real subject arrives: "Picture this:", "Imagine a world where", "Let's say you're a busy founder".
- **Why it reads as AI:** the invented scene stands in for a real example the writer does not have. It is generic enough to fit any product, and it delays the subject.
- **Before:**
  > Picture this: it's Monday morning, your inbox is overflowing, and your team is waiting on you. Our inbox view sorts the messages that block a teammate to the top.
- **After:**
  > The inbox view sorts the messages that block a teammate to the top.
- **Rule:** R-02, R-16 (specific language over claims).
- **Not a ban:** a real scenario the user supplied, or a worked example with concrete details, can open a piece. The tell is a hypothetical that carries no detail the reader could not have imagined alone.

### Faux-Intimate Reader Address

- **The pattern:** lines that claim to know what the reader is thinking or has lived: "You might be wondering", "We've all been there", "Sound familiar?", "If you're like most people".
- **Why it reads as AI:** the writer has no idea what the reader is wondering. The line simulates rapport, then answers a question nobody asked.
- **Before:**
  > You might be wondering how this works with your existing tools. We've all been there. It imports projects from Jira and Linear.
- **After:**
  > It imports projects from Jira and Linear.
- **Rule:** R-02 (text must feel natural and human).

### Audience Sweep

- **The pattern:** "Whether you're a seasoned pro or just starting out", "Whether you run a startup or an enterprise", used to claim the product is for everyone.
- **Why it reads as AI:** naming both ends of a scale avoids naming the real audience. Copy addressed to everyone reads the same on every product page.
- **Before:**
  > Whether you're a seasoned developer or just getting started, our CLI has you covered.
- **After:**
  > [Name the audience the user gave, for example: "The CLI is for developers who deploy more than once a day." If no audience was given, cut the clause and say what the CLI does.]
- **Rule:** R-16 (specific language over claims).

### Straw-Man Setup

- **The pattern:** an unnamed group invented so the copy can disagree with it: "Many people think X. But the reality is Y.", "Conventional wisdom says", "Most teams get this wrong".
- **Why it reads as AI:** the opponent exists only to be knocked down, which lets an ordinary claim pose as a correction. Nobody is named, so nothing can be checked.
- **Before:**
  > Most people think onboarding is about tutorials. The truth is, it's about momentum.
- **After:**
  > [State the claim directly and source it. Example with a real source: "In [named study], new users who finished one task in the first session were more likely to return." With no source, state it as the team's own observation.]
- **Rule:** R-36 (no fabricated claims), C-5 (evidence over claims).
- **Not a ban:** correcting a misconception that is real and named (a cited survey, the user's own stated belief, a documented myth) is ordinary writing.

### Copula Avoidance

- **The pattern:** "serves as", "stands as", "functions as", "boasts", "offers", "represents" used where "is" or "has" would do.
- **Why it reads as AI:** models avoid the plain verbs "is" and "has" and reach for grander substitutes. The sentence gets longer and more ceremonial without saying more.
- **Before:**
  > The dashboard serves as a central hub for reports and boasts filters for date, owner, and status.
- **After:**
  > The dashboard is where reports live. It has filters for date, owner, and status.
- **Rule:** R-02 (text must feel natural and human).
- **Not a ban:** the literal senses stay. A lawyer represents a client, a relay functions as a switch, a store offers a discount. The tell is the verb standing in for a plain "is" or "has", sentence after sentence.

### Vague Quantifiers

- **The pattern:** "countless", "a myriad of", "a plethora of", "numerous", "a wide range of" standing in for a number or a list the writer does not have.
- **Why it reads as AI:** the quantity sounds large and commits to nothing. It is the soft form of Fabricated Specifics: no false number, but no real one either.
- **Before:**
  > Choose from a myriad of integrations to streamline countless workflows.
- **After:**
  > [Name the real ones, for example: "It connects to Slack, GitHub, and Google Drive." If the list is not in the source, ask for it or write "It connects to the tools listed on the integrations page."]
- **Rule:** R-16, R-17 (no number without a real source).

### Nominalized Verbs

- **The pattern:** an action turned into a noun and propped up with a weak verb: "conduct an analysis of", "perform the implementation of", "provide assistance with", "carry out an evaluation of".
- **Why it reads as AI:** it is the formal register a model defaults to when it wants to sound official. Two or three in a paragraph make product copy read like a procurement document.
- **Before:**
  > Our team will conduct an analysis of your setup and provide assistance with the implementation.
- **After:**
  > We will review your setup and help you install it.
- **Rule:** R-02 (text must feel natural and human).
- **Not a ban:** a noun that names a real thing stays ("the analysis is attached", "the migration takes an hour"). The tell is a weak verb plus a noun where one verb would do.
