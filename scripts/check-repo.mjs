#!/usr/bin/env node
/**
 * The rules antislop applies to other people's repos, applied to this one.
 * Run it before opening a PR:
 *
 *   node scripts/check-repo.mjs
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { buildIndex, START, END } from './skill-index.mjs'
import { PLUGIN_DOORS } from '../cli/lib/install.mjs'

const DEFAULT_ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')

// Agent skill loaders truncate or drop SKILL.md files past 24 KB.
export const SKILL_SIZE_LIMIT = 24 * 1024

// Temporary caps for the three roadmap-tracked skills pending references/ splits.
// Dropping a skill to <= 24 KB fails until its entry here is deleted.
export const LEGACY_SKILL_SIZE_CAPS = Object.freeze({
  'skills/antislop/SKILL.md': 57344,
  'skills/antislop-copywriting/SKILL.md': 48128,
  'skills/antislop-ui/SKILL.md': 34816,
})

const MANIFESTS = [
  'package.json',
  '.claude-plugin/plugin.json',
  '.claude-plugin/marketplace.json',
  '.codex-plugin/plugin.json',
  '.cursor-plugin/plugin.json',
  '.cursor-plugin/marketplace.json',
  '.qoder-plugin/plugin.json',
  '.kimi-plugin/plugin.json',
  '.agents/plugins/marketplace.json',
  '.omp-plugin/marketplace.json',
  '.antigravity-plugin/plugin.json',
  'plugin.json',
  'cli/package.json',
]

/** The community files GitHub reads. Held to the rules the documents above already follow. */
const COMMUNITY = [
  'CONTRIBUTING.md',
  'CODE_OF_CONDUCT.md',
  '.github/PULL_REQUEST_TEMPLATE.md',
  '.github/ISSUE_TEMPLATE/bug_report.yml',
  '.github/ISSUE_TEMPLATE/rule_gap.yml',
  '.github/ISSUE_TEMPLATE/config.yml',
]

// Strip fenced code blocks line-by-line so example HTML/markdown does not look like real links.
function unfenced(text) {
  const out = []
  let mark = null
  let len = 0
  for (const line of text.split(/\r?\n/)) {
    const m = /^\s*(`{3,}|~{3,})/.exec(line)
    if (m) {
      const ch = m[1][0]
      const rest = line.slice(m[0].length)
      if (!mark) {
        // CommonMark 4.5: a backtick fence info string cannot contain another backtick.
        if (ch === '`' && rest.includes('`')) {
          out.push(line)
          continue
        }
        mark = ch
        len = m[1].length
        continue
      }
      if (ch === mark && m[1].length >= len && /^[ \t]*$/.test(rest)) {
        mark = null
        continue
      }
    }
    if (!mark) out.push(line)
  }
  return out.join('\n')
}

const stripInlineCode = (text) => text.replace(/`[^`\n]+`/g, '')

/** GitHub's anchor rule: lowercase, drop punctuation, spaces to hyphens, duplicates numbered. */
function anchorsIn(text) {
  const taken = new Map()
  const out = new Set()
  for (const line of unfenced(text).split(/\r?\n/)) {
    const m = line.match(/^#{1,6}\s+(.+?)\s*#*\s*$/)
    if (!m) continue
    const base = m[1].toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').trim().replace(/\s+/g, '-')
    const seen = taken.get(base) ?? 0
    taken.set(base, seen + 1)
    out.add(seen === 0 ? base : `${base}-${seen}`)
  }
  return out
}

export function createChecks(root = DEFAULT_ROOT) {
  const read = (p) => fs.readFileSync(path.join(root, p), 'utf8')
  // Split on /\r?\n/, not '\n': on a Windows checkout a trailing \r survives and
  // every ^...$ regex below silently stops matching.
  const lines = (p) => read(p).split(/\r?\n/)

  const listSkills = () =>
    fs
      .readdirSync(path.join(root, 'skills'), { withFileTypes: true })
      .filter((e) => e.isDirectory())
      .map((e) => `skills/${e.name}/SKILL.md`)
      .sort()

  const listSkillRefs = () => {
    const refs = []
    for (const skill of listSkills()) {
      const refDir = path.join(root, path.posix.dirname(skill), 'references')
      if (!fs.existsSync(refDir)) continue
      for (const e of fs.readdirSync(refDir, { withFileTypes: true })) {
        if (e.isFile() && e.name.endsWith('.md')) {
          refs.push(`${path.posix.dirname(skill)}/references/${e.name}`)
        }
      }
    }
    return refs.sort()
  }

  /** existsSync misses a case-only rename on macOS; compare the real dir entry. */
  const existsExactly = (target) => {
    const full = path.join(root, target)
    const dir = path.dirname(full)
    if (!fs.existsSync(dir)) return false
    return fs.readdirSync(dir).includes(path.basename(full))
  }

  /** R-02's carve-out, encoded so a new em dash in ordinary prose still fails. */
  function emDashes() {
    const bad = []
    // The rules/ pointers ship to plugin users, so the ban covers them like any other doc.
    const files = [
      'antislop.md',
      'README.md',
      'GUIDE.md',
      'ROADMAP.md',
      'SECURITY.md',
      'rules/antislop.md',
      'rules/antislop.mdc',
      ...COMMUNITY,
      ...listSkills(),
      ...listSkillRefs(),
    ]

    for (const file of files) {
      let section = ''
      lines(file).forEach((line, i) => {
        const heading = line.match(/^#{2,4}\s+(.*)$/)
        if (heading) section = heading[1]
        if (!/[—–]/.test(line)) return

        const exempt =
          // "#### R-02 — Copywriting" and "### C-1 — Intentionality"
          /^#{2,4}\s+(R-\d{2}|C-\d)\s+—\s/.test(line) ||
          // The rule that defines the ban, and the skill section that teaches it.
          /^(R-02|Em Dashes)\b/.test(section) ||
          // The Part 1 table row that shows the pattern.
          /^\|\s*\*\*Em Dash/.test(line) ||
          // The Delivery Gate item that quotes the character it checks for.
          (/^\s*- \[ \]/.test(line) && /\*\(R-02\)\*/.test(line))

        if (!exempt) bad.push(`${file}:${i + 1}: ${line.trim().slice(0, 90)}`)
      })
    }
    return bad
  }

  /** Every rule the core defines must have a Delivery Gate item citing it, and vice versa. */
  function gateCoverage() {
    const core = read('antislop.md')
    const defined = new Set([...core.matchAll(/^#### (R-\d{2}) —/gm)].map((m) => m[1]))
    const gate = core.split('## Delivery Gate (Mandatory)')[1] ?? ''
    const cited = new Set([...gate.matchAll(/\((R-\d{2})\)/g)].map((m) => m[1]))

    const bad = []
    for (const r of [...defined].sort()) {
      if (!cited.has(r)) bad.push(`${r} is defined in Part 2 but no Delivery Gate item cites it`)
    }
    for (const r of [...cited].sort()) {
      if (!defined.has(r)) bad.push(`${r} is cited in the Delivery Gate but Part 2 does not define it`)
    }
    return bad
  }

  /** A skill or reference doc may reference core rules by number. It may not invent one. */
  function skillReferences() {
    const defined = new Set([...read('antislop.md').matchAll(/^#### (R-\d{2}) —/gm)].map((m) => m[1]))
    const bad = []
    for (const file of [...listSkills(), ...listSkillRefs()]) {
      for (const r of new Set([...read(file).matchAll(/\bR-\d{2}\b/g)].map((m) => m[0]))) {
        if (!defined.has(r)) bad.push(`${file} cites ${r}, which antislop.md does not define`)
      }
    }
    return bad
  }

  /** The version is hand-written in every manifest and stamp. They have to agree. */
  function versions() {
    // A malformed file is already reported by the manifest check; do not crash here.
    const json = (p) => {
      try {
        return JSON.parse(read(p))
      } catch {
        return null
      }
    }
    const want = json('cli/package.json')?.version
    if (!want) return ['cli/package.json has no readable version']

    const found = [
      // The lock file carries the version twice, and npm ci will not correct a stale one.
      ['cli/package-lock.json', json('cli/package-lock.json')?.version],
      ['cli/package-lock.json (packages "")', json('cli/package-lock.json')?.packages?.['']?.version],
      // The Cline plugin manifest and, from v3.2.17, the Pi package. Same release.
      ['package.json', json('package.json')?.version],
      ['.claude-plugin/plugin.json', json('.claude-plugin/plugin.json')?.version],
      ['.claude-plugin/marketplace.json', json('.claude-plugin/marketplace.json')?.plugins?.[0]?.version],
      ['.codex-plugin/plugin.json', json('.codex-plugin/plugin.json')?.version],
      ['.cursor-plugin/plugin.json', json('.cursor-plugin/plugin.json')?.version],
      ['.qoder-plugin/plugin.json', json('.qoder-plugin/plugin.json')?.version],
      ['.omp-plugin/marketplace.json', json('.omp-plugin/marketplace.json')?.plugins?.[0]?.version],
      ['.kimi-plugin/plugin.json', json('.kimi-plugin/plugin.json')?.version],
      // The Agent Plugins manifest Hermes reads. Hermes shows this version for the plugin.
      ['plugin.json', json('plugin.json')?.version],
      // The Antigravity plugin manifest.
      ['.antigravity-plugin/plugin.json', json('.antigravity-plugin/plugin.json')?.version],
      // Stamped into every install, so a stale one makes the installer misreport what is on disk.
      ['skills/antislop/VERSION', read('skills/antislop/VERSION').trim()],
      ['cli/lib/banner.mjs', read('cli/lib/banner.mjs').match(/installer v(\d+\.\d+\.\d+)/)?.[1]],
      ['skills/antislop-human/contrast-mcp.py', read('skills/antislop-human/contrast-mcp.py').match(/SERVER_VERSION = "(\d+\.\d+\.\d+)"/)?.[1]],
    ]

    return found
      .filter(([, got]) => got !== want)
      .map(([file, got]) => `${file} says ${got ?? 'nothing'}, cli/package.json says ${want}`)
  }

  /** README and ROADMAP carry the current release headline; catch bumps that forget them. */
  function releaseDocs() {
    let want
    try {
      want = JSON.parse(read('cli/package.json'))?.version
    } catch {
      return []
    }
    if (!want) return []

    const bad = []
    const roadmap = read('ROADMAP.md')
    const latest = roadmap.match(/^Latest version:\s*\[v(\d+\.\d+\.\d+)\]\([^)]*\/tag\/v(\d+\.\d+\.\d+)\)/m)
    if (!latest) {
      bad.push('ROADMAP.md has no readable "Latest version: [vX.Y.Z](.../tag/vX.Y.Z)" line')
    } else if (latest[1] !== want || latest[2] !== want) {
      bad.push(`ROADMAP.md latest version says ${latest[1]} (tag ${latest[2]}), cli/package.json says ${want}`)
    }
    const notesTag = roadmap.match(/\[release notes\]\([^)]*\/tag\/v(\d+\.\d+\.\d+)\)/)
    if (!notesTag) {
      bad.push('ROADMAP.md has no readable "[release notes](.../tag/vX.Y.Z)" link')
    } else if (notesTag[1] !== want) {
      bad.push(`ROADMAP.md release notes link says ${notesTag[1]}, cli/package.json says ${want}`)
    }
    const topRow = roadmap.match(/^\| \[v(\d+\.\d+\.\d+)\]\([^)]*\/tag\/v(\d+\.\d+\.\d+)\)/m)
    if (!topRow) {
      bad.push('ROADMAP.md release history table has no readable top version row')
    } else if (topRow[1] !== want || topRow[2] !== want) {
      bad.push(`ROADMAP.md top history row says ${topRow[1]} (tag ${topRow[2]}), cli/package.json says ${want}`)
    }

    const readmeRoadmap = (read('README.md').split(/^## Roadmap\r?\n/m)[1] ?? '').split(/^## /m)[0]
    const readmeVer = readmeRoadmap.match(/^\*\*v(\d+\.\d+\.\d+)\*\*/m)?.[1]
    if (readmeVer !== want) {
      bad.push(`README.md Roadmap section says ${readmeVer ?? 'nothing'}, cli/package.json says ${want}`)
    }
    return bad
  }

  /** A manifest that does not parse takes its whole install path down. */
  function manifests() {
    const bad = []
    for (const file of MANIFESTS) {
      try {
        JSON.parse(read(file))
      } catch (err) {
        bad.push(`${file} is not valid JSON: ${err.message}`)
      }
    }
    return bad
  }

  /** An agent finds a skill by its frontmatter. Without it the folder is inert. */
  function frontmatter() {
    const bad = []
    for (const file of listSkills()) {
      const head = read(file).split('---')[1] ?? ''
      // [ \t] not \s: \s spans newlines, so an empty value would match the next key.
      if (!/^name:[ \t]*\S/m.test(head)) bad.push(`${file} has no name in its frontmatter`)
      if (!/^description:[ \t]*\S/m.test(head)) bad.push(`${file} has no description in its frontmatter`)
    }
    return bad
  }

  /** Keep every SKILL.md under the 24 KB agent loader budget and ratchet legacy caps down. */
  function skillSizes() {
    const skills = listSkills()
    const bad = []
    for (const file of skills) {
      // Measure LF-normalized UTF-8 bytes so Windows CRLF checkouts match Linux/macOS.
      const size = Buffer.byteLength(read(file).replace(/\r\n/g, '\n'), 'utf8')
      const cap = LEGACY_SKILL_SIZE_CAPS[file]
      if (cap !== undefined) {
        if (size <= SKILL_SIZE_LIMIT) {
          bad.push(`${file} is now ${size} bytes (<= ${SKILL_SIZE_LIMIT}); remove it from LEGACY_SKILL_SIZE_CAPS`)
        } else if (size > cap) {
          bad.push(`${file} is ${size} bytes, exceeding its temporary cap of ${cap} bytes (target: ${SKILL_SIZE_LIMIT})`)
        }
      } else if (size > SKILL_SIZE_LIMIT) {
        bad.push(`${file} is ${size} bytes, exceeding the ${SKILL_SIZE_LIMIT}-byte SKILL.md limit`)
      }
    }
    for (const file of Object.keys(LEGACY_SKILL_SIZE_CAPS)) {
      if (!skills.includes(file)) bad.push(`LEGACY_SKILL_SIZE_CAPS lists ${file}, which does not exist`)
    }
    return bad
  }

  /** A new skill has to be registered in all four places below or it cannot install. */
  function registration() {
    const names = listSkills().map((f) => f.split('/')[1])
    const core = 'antislop'
    const places = [
      ['rules/antislop.md', read('rules/antislop.md')],
      ['rules/antislop.mdc', read('rules/antislop.mdc')],
      ['cli/index.mjs (EXTRA_SKILLS)', read('cli/index.mjs')],
      ['cli/lib/install.mjs (SKILL_LINES)', read('cli/lib/install.mjs')],
    ]

    const bad = []
    for (const name of names) {
      for (const [label, text] of places) {
        // The core is always on, so the picker's optional-extras menu never lists it.
        if (name === core && label.startsWith('cli/index.mjs')) continue
        if (!text.includes(name)) bad.push(`${name} is not registered in ${label}`)
      }
    }
    return bad
  }

  /** The single file names every door by hand, so a new door can ship unnamed there. */
  function doorList() {
    const core = read('antislop.md')
    const intro = core.match(/without it, these are the (\w+):/)
    if (!intro) return ['antislop.md has no "without it, these are the ..." door list']

    // slice(1) drops the empty remainder of the intro line itself.
    const list = core.slice(intro.index + intro[0].length).split(/\r?\n/).slice(1)
    const named = []
    for (const line of list) {
      const m = line.match(/^  - \*\*(.+?)\*\*/)
      if (!m) break
      named.push(m[1])
    }

    const bad = []
    const want = PLUGIN_DOORS.map((d) => d.label)
    for (const label of want) {
      if (!named.includes(label)) bad.push(`the ${label} door is missing from the antislop.md door list`)
    }
    for (const label of named) {
      if (!want.includes(label)) bad.push(`antislop.md names ${label}, which is not a plugin door`)
    }
    // The count is prose, so it drifts silently when a door is added to the list alone.
    const words = { seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12 }
    if (words[intro[1]] !== want.length) {
      bad.push(`antislop.md says "these are the ${intro[1]}" but ${want.length} doors exist`)
    }
    return bad
  }

  /** A rule's tier decides its gate block: Hard Gate 1, Purpose-Gate 2, Quality Locks 4. */
  function tiers() {
    const core = read('antislop.md')
    const part2 = core.split('## Part 2:')[1]?.split('## Part 3:')[0] ?? ''

    const group = {}
    let current = null
    for (const line of part2.split(/\r?\n/)) {
      const g = line.match(/^### Group \d: ([^(]+)/)
      if (g) current = g[1].trim()
      const r = line.match(/^#### (R-\d{2}) —/)
      if (r && current) group[r[1]] = current
    }

    const block = {}
    let currentBlock = null
    for (const line of (core.split('## Delivery Gate (Mandatory)')[1] ?? '').split(/\r?\n/)) {
      const b = line.match(/^### (Block \d):/)
      if (b) currentBlock = b[1]
      for (const m of line.matchAll(/\((R-\d{2})\)/g)) {
        if (!block[m[1]]) block[m[1]] = currentBlock
      }
    }

    const wants = { 'Hard Gate': 'Block 1', 'Purpose-Gate': 'Block 2', 'Quality Locks': 'Block 4' }
    const bad = []
    for (const [rule, grp] of Object.entries(group).sort()) {
      const want = wants[grp]
      const got = block[rule]
      if (want && got && want !== got) bad.push(`${rule} is a ${grp} rule but the gate cites it from ${got}`)
    }
    return bad
  }

  /** A manifest that points at a file that is gone breaks its install path quietly. */
  function manifestPaths() {
    const bad = []
    for (const file of MANIFESTS) {
      let text
      try {
        text = read(file)
      } catch {
        continue
      }
      // cli/package.json describes its own package; the plugin manifests describe the repo root.
      const base = file === 'cli/package.json' ? 'cli' : ''
      for (const m of text.matchAll(/"(\.\/[^"]+)"/g)) {
        const target = m[1].replace(/^\.\//, '')
        // An exports key may name a glob, which has no single file to check.
        if (target.includes('*')) continue
        if (!existsExactly(path.join(base, target))) bad.push(`${file} points at ${m[1]}, which does not exist`)
      }
      // A plugin-root path is absolute only once the agent expands it, so check the tail.
      for (const m of text.matchAll(/"\$\{CLAUDE_PLUGIN_ROOT\}\/([^"]+)"/g)) {
        if (!existsExactly(m[1])) bad.push(`${file} points at \${CLAUDE_PLUGIN_ROOT}/${m[1]}, which does not exist`)
      }
    }
    return bad
  }

  function docLinks() {
    const bad = []
    const files = [
      'README.md',
      'GUIDE.md',
      'ROADMAP.md',
      'SECURITY.md',
      ...COMMUNITY,
      ...listSkills(),
      ...listSkillRefs(),
    ]
    for (const file of files) {
      const scan = stripInlineCode(unfenced(read(file)))
      // Markdown links, plus the raw HTML images and badges the README is built from.
      for (const m of scan.matchAll(/\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"/g)) {
        const rawRef = m[1] ?? m[2]
        const [target, anchor] = rawRef.split('#')
        if (/^(https?:|mailto:)/.test(target)) continue
        // Every table of contents is a list of these, and a renamed heading breaks one silently.
        if (!target) {
          if (anchor && !anchorsIn(read(file)).has(anchor)) {
            bad.push(`${file} links to #${anchor}, which is not a heading in it`)
          }
          continue
        }
        const resolved = path.posix.normalize(path.posix.join(path.posix.dirname(file), target))
        if (resolved.startsWith('..') || path.posix.isAbsolute(target)) {
          bad.push(`${file} links to ${rawRef}, which escapes the repository`)
          continue
        }
        if (!existsExactly(resolved)) {
          bad.push(`${file} links to ${target}, which does not exist`)
          continue
        }
        if (anchor && resolved.endsWith('.md') && !anchorsIn(read(resolved)).has(anchor)) {
          bad.push(`${file} links to ${rawRef}, which is not a heading in ${resolved}`)
        }
      }
    }
    return bad
  }

  /** An unlinked reference file under skills/<name>/references/ is invisible to agents. */
  function referenceLinks() {
    const bad = []
    const bySkill = new Map()
    for (const ref of listSkillRefs()) {
      const skillFile = `${ref.split('/').slice(0, 2).join('/')}/SKILL.md`
      if (!bySkill.has(skillFile)) {
        const dir = path.posix.dirname(skillFile)
        const linked = new Set()
        for (const m of stripInlineCode(unfenced(read(skillFile))).matchAll(/\]\(([^)\s]+)\)/g)) {
          const target = m[1].split('#')[0]
          if (!target || /^(https?:|mailto:)/.test(target)) continue
          linked.add(path.posix.normalize(path.posix.join(dir, target)))
        }
        bySkill.set(skillFile, linked)
      }
      if (!bySkill.get(skillFile).has(ref)) {
        bad.push(`${ref} is not linked from ${skillFile}`)
      }
    }
    return bad
  }

  /** A YAML file that routes people by URL rots the same way a markdown link does. */
  function repoUrls() {
    const bad = []
    const prefix = 'https://github.com/miqdadbadjuber/anti-slop/blob/main/'
    for (const file of COMMUNITY) {
      for (const m of read(file).matchAll(/url:\s*(\S+)/g)) {
        // A URL that leaves this repository is not this check's to resolve.
        if (!m[1].startsWith(prefix)) continue
        const target = m[1].slice(prefix.length)
        if (!existsExactly(target)) bad.push(`${file} points at ${target}, which does not exist`)
      }
    }
    return bad
  }

  /** The WCAG formula and the hex check are duplicated, and only contrast-check.py has a selftest. */
  function contrastTwins() {
    const check = read('skills/antislop-human/contrast-check.py')
    const mcp = read('skills/antislop-human/contrast-mcp.py')
    const constants = ['0.03928', '12.92', '1.055', '0.2126', '0.7152', '0.0722', '0.05']

    const bad = []
    for (const c of constants) {
      if (check.includes(c) !== mcp.includes(c)) {
        bad.push(`the WCAG constant ${c} appears in only one of contrast-check.py and contrast-mcp.py`)
      }
    }

    if (check.includes('[0-9A-Fa-f]{6}') !== mcp.includes('[0-9A-Fa-f]{6}')) {
      bad.push('the hex check appears in only one of contrast-check.py and contrast-mcp.py')
    }

    return bad
  }

  /** The DSH bundle loads from the installed package, so its patch and exports must survive npm pack. */
  function dshBundle() {
    const pkg = JSON.parse(read('cli/package.json'))
    const bad = []
    const patch = pkg.dsh?.bundle?.patch
    if (!patch) return ['cli/package.json declares no dsh.bundle.patch']
    if (!(pkg.files ?? []).includes('dsh/')) bad.push('cli/package.json files does not ship dsh/')

    const patchFile = path.join('cli', patch.replace(/^\.\//, ''))
    if (!existsExactly(patchFile)) return [...bad, `${patchFile} does not exist`]

    const rows = [...read(patchFile).matchAll(/name:\s*'([^']+)'/g)]
    if (rows.length === 0) bad.push(`${patchFile} declares no plugin row`)
    for (const m of rows) {
      const subpath = m[1].startsWith(pkg.name + '/') ? './' + m[1].slice(pkg.name.length + 1) : null
      if (!subpath) {
        bad.push(`${patchFile} names ${m[1]}, which is not a subpath of ${pkg.name}`)
        continue
      }
      const target = pkg.exports?.[subpath]
      if (!target) {
        bad.push(`${patchFile} names ${m[1]}, but ${pkg.name} exports no ${subpath}`)
        continue
      }
      if (!existsExactly(path.join('cli', target.replace(/^\.\//, '')))) {
        bad.push(`${pkg.name} exports ${subpath} to ${target}, which does not exist`)
      }
    }
    return bad
  }

  /** The guide carries a generated catalogue, so a skill that adds a pattern cannot leave it behind. */
  function skillIndex() {
    const guide = read('GUIDE.md').replace(/\r\n/g, '\n')
    const from = guide.indexOf(START)
    const to = guide.indexOf(END)
    if (from === -1 || to === -1) return [`GUIDE.md has no ${START} ... ${END} pair`]

    let generated
    try {
      generated = buildIndex(root)
    } catch (e) {
      return [e.message]
    }
    const shipped = guide.slice(from + START.length, to).replace(/^\n+|\n+$/g, '')
    if (shipped !== generated.replace(/\n+$/, '')) {
      return ['the skill catalogue in GUIDE.md is stale: run node scripts/skill-index.mjs']
    }
    return []
  }

  return [
    // Manifests first: the later checks read them as data.
    ['every manifest is valid JSON', manifests],
    ['no em dash outside the R-02 carve-out', emDashes],
    ['every rule has a Delivery Gate item', gateCoverage],
    ['skills cite only rules that exist', skillReferences],
    ['the version agrees everywhere', versions],
    ['release docs match the current version', releaseDocs],
    ['every skill has usable frontmatter', frontmatter],
    ['every SKILL.md fits its size budget', skillSizes],
    ['every skill is registered everywhere', registration],
    ['every plugin door is named in the single file', doorList],
    ['each rule sits in the gate block its tier implies', tiers],
    ['every manifest path resolves', manifestPaths],
    ['every doc link resolves', docLinks],
    ['every reference file is linked from its skill', referenceLinks],
    ['every URL in a community file resolves', repoUrls],
    ['both contrast implementations use the same formula', contrastTwins],
    ['the DeepSeek Harness bundle resolves', dshBundle],
    ['the skill index in the guide is current', skillIndex],
  ]
}

export function runChecks(root = DEFAULT_ROOT) {
  const checks = createChecks(root)
  let failed = 0
  for (const [label, run] of checks) {
    const problems = run()
    if (problems.length === 0) {
      console.log(`ok   ${label}`)
      continue
    }
    failed += 1
    console.log(`FAIL ${label}`)
    for (const p of problems) console.log(`       ${p}`)
  }

  if (failed > 0) {
    console.error(`\n${failed} of ${checks.length} checks failed`)
    return 1
  }
  console.log(`\nall ${checks.length} checks passed`)
  return 0
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exit(runChecks())
}
