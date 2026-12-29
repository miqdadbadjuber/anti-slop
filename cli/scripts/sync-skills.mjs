import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const repoRoot = path.join(__dirname, '..', '..')
const repoSkills = path.join(repoRoot, 'skills')
const cliSkills = path.join(__dirname, '..', 'skills')

const CORE_FRONTMATTER = [
  '---',
  'name: antislop',
  'description: "Anti Slop: Rules for AI Coding Agents. Use when a task generates, edits, or reviews UI, web pages, user-facing copy, or code comments. Not for backend, data, infrastructure, or test-only work."',
  // Muse drops a whole plugin over the space-separated form the spec shows; Claude Code takes commas.
  'allowed-tools: Read, Write, Edit, Glob, Grep',
  '---',
  '',
].join('\n')

const version = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf8')).version

const coreBody = fs.readFileSync(path.join(repoRoot, 'antislop.md'), 'utf8')
  .replace(/\r\n/g, '\n')
  .trim()

// Snyk W012: a shipped skill must not tell the agent to download its own instructions.
if (/https?:\/\/raw\.githubusercontent\.com/.test(coreBody)) {
  throw new Error('antislop.md carries a runtime download URL; remove it before syncing (Snyk W012)')
}

// The wizard installs the single-file route. Every route that ships this SKILL.md has already
// placed the folders, so the wizard would only cost context there; update steps move to references/.
const WIZARD_AND_UPDATE =
  /^## First-Run Install Wizard\n[\s\S]*?(^### Already installed, and the user asks how to update\n[\s\S]*?)(?=\n---\n\n## Two Usage Modes\b)/m
const CRAFT_AND_PARTS =
  /(^## The Craftsmanship Standard\n[\s\S]*?)\n---\n\n(^## Part 1: AI Slop Patterns \(Warning Signs\)\n[\s\S]*?)\n---\n\n(^## Part 2: Mandatory Rules \(R-01 to R-40, grouped\)\n[\s\S]*?)\n---\n\n(^## Part 3: Liveliness Toolkit\n[\s\S]*?)\n(^## Functional Patterns\n[\s\S]*?)\n---\n\n(?=^## Delivery Gate \(Mandatory\))/m

const wizardMatch = coreBody.match(WIZARD_AND_UPDATE)
if (!wizardMatch) throw new Error('antislop.md: install wizard or update headings not found')

const partsMatch = coreBody.match(CRAFT_AND_PARTS)
if (!partsMatch) throw new Error('antislop.md: expected core sections (Craftsmanship, Part 1-3, Functional Patterns, Delivery Gate) not found')

const [, updateRaw] = wizardMatch
const [, craftRaw, part1Raw, part2Raw, part3Raw, functionalRaw] = partsMatch

function summarizeRuleTiers(part2) {
  const groups = []
  let current = null
  for (const line of part2.split('\n')) {
    const g = line.match(/^### (Group \d+: .+)$/)
    if (g) {
      current = { heading: g[1].trim(), rules: [] }
      groups.push(current)
      continue
    }
    const r = line.match(/^#### (R-\d{2})\b/)
    if (r && current) current.rules.push(r[1])
  }
  if (groups.length !== 3) {
    throw new Error(`antislop.md: expected 3 rule groups in Part 2, found ${groups.length}`)
  }
  return groups.map((g) => `- **${g.heading}:** ${g.rules.join(', ')}`).join('\n')
}

const coreRefsDir = path.join(repoSkills, 'antislop', 'references')
fs.rmSync(coreRefsDir, { recursive: true, force: true })
fs.mkdirSync(coreRefsDir, { recursive: true })

const refHeader = (title) =>
  `# ${title}\n\n> Generated from \`antislop.md\` by \`cli/scripts/sync-skills.mjs\`. Linked from [SKILL.md](../SKILL.md).\n\n`

fs.writeFileSync(
  path.join(coreRefsDir, 'UPDATING.md'),
  refHeader('Updating antislop') + updateRaw.replace(/^### /, '## ').trim() + '\n'
)
fs.writeFileSync(
  path.join(coreRefsDir, 'SLOP-PATTERNS.md'),
  refHeader('AI Slop Patterns (Warning Signs)') + part1Raw.trim() + '\n'
)
fs.writeFileSync(
  path.join(coreRefsDir, 'RULES.md'),
  refHeader('Core Rules, Craftsmanship Standard, and Functional Patterns') +
    [craftRaw.trim(), part2Raw.trim(), functionalRaw.trim()].join('\n\n---\n\n') +
    '\n'
)

const updateStub = [
  '## Updating antislop',
  '',
  'If the user asks how to update antislop, read [references/UPDATING.md](references/UPDATING.md) for the exact command per install route and plugin door.',
  '',
].join('\n')

const part1And2Stub = [
  '## Part 1: AI Slop Patterns (Warning Signs)',
  '',
  'Diagnostic scan tables (not a ban list) covering visual, layout, copywriting, decorative, functional, identity, and accessibility tells live in [references/SLOP-PATTERNS.md](references/SLOP-PATTERNS.md).',
  '',
  '## Part 2: Mandatory Rules (R-01 to R-40, grouped)',
  '',
  'All 40 rules, the Craftsmanship Standard (C-1 to C-5), and Functional Patterns apply in full. Read [references/RULES.md](references/RULES.md) for full rule definitions and carve-outs; every rule check is enforced below in the Delivery Gate.',
  '',
  summarizeRuleTiers(part2Raw),
  '',
  '---',
  '',
  part3Raw.trim(),
  '',
  '---',
  '',
  '',
].join('\n')

const skillBody = coreBody
  .replace(WIZARD_AND_UPDATE, updateStub)
  .replace(CRAFT_AND_PARTS, part1And2Stub)

fs.writeFileSync(path.join(repoSkills, 'antislop', 'SKILL.md'), CORE_FRONTMATTER + skillBody + '\n')

// An installed copy is a snapshot with nothing in it that names the release it came from,
// so an update could not say what was on disk. Every install route copies this folder.
fs.writeFileSync(path.join(repoSkills, 'antislop', 'VERSION'), version + '\n')

// Python leaves a __pycache__ beside the contrast checker; it must not reach the tarball.
fs.rmSync(cliSkills, { recursive: true, force: true })
fs.cpSync(repoSkills, cliSkills, {
  recursive: true,
  filter: (src) => path.basename(src) !== '__pycache__',
})

// npm only ships a README and LICENSE found in cli/, so the package page and Socket saw none.
// Relative links point at files that are not in the tarball, so aim them at the repo.
const REPO = 'https://github.com/miqdadbadjuber/anti-slop'
const readme = fs.readFileSync(path.join(repoRoot, 'README.md'), 'utf8')
  .replace(/src="(?:\.\/)?(?!https?:|#)([^"]+)"/g, `src="${REPO}/raw/main/$1"`)
  .replace(/href="(?:\.\/)?(?!https?:|#|mailto:)([^"]+)"/g, `href="${REPO}/blob/main/$1"`)
  .replace(/\]\((?:\.\/)?(?!https?:|#|mailto:)([^)]+)\)/g, `](${REPO}/blob/main/$1)`)
fs.writeFileSync(path.join(__dirname, '..', 'README.md'), readme)
fs.copyFileSync(path.join(repoRoot, 'LICENSE'), path.join(__dirname, '..', 'LICENSE'))

// A Windows checkout hands back CRLF, and a shipped skill would then carry "name: x\r"
// into any registry that splits on \n alone. Ship LF whatever the checkout did.
const TEXT = new Set(['.md', '.py', '.json', '.txt', '.mjs'])
let normalised = 0
const normalise = (dir) => {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, e.name)
    if (e.isDirectory()) {
      normalise(file)
      continue
    }
    if (!TEXT.has(path.extname(e.name))) continue
    const buf = fs.readFileSync(file)
    if (!buf.includes(0x0d)) continue
    fs.writeFileSync(file, buf.toString('utf8').replace(/\r\n/g, '\n'), 'utf8')
    normalised++
  }
}
normalise(cliSkills)

console.log(
  `Regenerated skills/antislop/SKILL.md, references/, and VERSION (${version}) and synced to cli/skills/` +
    (normalised ? ` (${normalised} file(s) normalised to LF)` : '')
)
