#!/usr/bin/env node
/**
 * Builds the per-skill catalogue that GUIDE.md carries, from the skills themselves.
 *
 *   node scripts/skill-index.mjs
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')

export const START = '<!-- antislop:skills:start -->'
export const END = '<!-- antislop:skills:end -->'

// One plain-English line per skill, and the order the guide lists them in. The frontmatter
// description is written for an agent to match on, not for a person to read.
const NOTES = {
  antislop:
    'The core, loaded for UI, copy, or code comment work. All 40 rules and the Delivery Gate live here, so every matching task gets them whether or not you pick anything else. The six skills below add depth to it.',
  'antislop-ui':
    'Load it when the AI builds or restyles anything you can see: color, layout, cards, buttons, motion. Sized media and load priority are built in.',
  'antislop-copywriting':
    'Load it when the AI writes or edits text: headlines, buttons, emails, or a page of prose. It removes the excited, empty voice and the made-up numbers.',
  'antislop-human':
    'Load it when real people have to use the result. Readable colors, keyboard use, visible focus, button states, the pointer cursor and other interaction affordances, WCAG 2.2 references, and the contrast checker.',
  'antislop-layoutmobile':
    'Load it when the same page has to work on a phone and on a desktop. Reflow, breakpoints, overflow, tap targets, mobile navigation.',
  'antislop-code':
    'Load it when the AI writes or reviews code comments. It removes the ones an AI adds out of habit and keeps the ones that carry information.',
  'antislop-pixel':
    'Load it when the user wants a page reproduced from a reference, or a measured design spec from one. It takes a screenshot, a live link, or a recording and returns HTML and CSS, or design.md.',
}

// A pattern entry opens with one of these labels; every other heading under a skill is prose.
const ENTRY = /^\s*-\s*\*\*(?:Tell|The pattern):\*\*/m
const stripInlineCode = (text) => text.replace(/`[^`\n]+`/g, '')

// Strip fenced code blocks line-by-line so example headings or links inside fences are ignored.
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

const slugify = (title) =>
  title.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').trim().replace(/\s+/g, '-')

const blocksOf = (body, level) => body.split(new RegExp(`^${level} `, 'm')).slice(1)

const patternsIn = (section) =>
  blocksOf(section, '###')
    .filter((block) => ENTRY.test(block))
    .map((block) => block.split('\n')[0].trim())

// Follow relative links into references/*.md so moved pattern catalogues stay indexed in GUIDE.md.
function refPatterns(skillDir, section, title) {
  const found = []
  for (const m of stripInlineCode(section).matchAll(/\]\(([^)\s]+)\)/g)) {
    const [target, anchor] = m[1].split('#')
    if (!target || /^(https?:|mailto:)/.test(target)) continue
    const norm = path.posix.normalize(target)
    if (!norm.startsWith('references/') || !norm.endsWith('.md')) continue
    const file = path.join(skillDir, norm)
    if (!fs.existsSync(file)) continue

    const refBody = unfenced(fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n'))
    const sections = blocksOf(refBody, '##')
    if (anchor) {
      const seen = new Map()
      for (const sec of sections) {
        const base = slugify(sec.split('\n')[0].trim())
        const idx = seen.get(base) ?? 0
        seen.set(base, idx + 1)
        const id = idx === 0 ? base : `${base}-${idx}`
        if (id === anchor) found.push(...patternsIn(sec))
      }
    } else if (sections.length) {
      const exact = sections.filter((s) => s.split('\n')[0].trim() === title)
      for (const sec of exact.length ? exact : sections) found.push(...patternsIn(sec))
    } else {
      found.push(...patternsIn(refBody))
    }
  }
  return found
}

const HEAD = '| What it covers | The patterns it names |\n|----------------|-----------------------|'

export function buildIndex(baseRoot = root) {
  const names = fs
    .readdirSync(path.join(baseRoot, 'skills'), { withFileTypes: true })
    .filter((e) => e.isDirectory())
    .map((e) => e.name)

  const unlisted = names.filter((n) => !NOTES[n])
  if (unlisted.length) throw new Error(`scripts/skill-index.mjs has no intro for: ${unlisted.join(', ')}`)
  const gone = Object.keys(NOTES).filter((n) => !names.includes(n))
  if (gone.length) throw new Error(`scripts/skill-index.mjs describes a skill that is gone: ${gone.join(', ')}`)

  const out = []
  for (const name of Object.keys(NOTES)) {
    const skillDir = path.join(baseRoot, 'skills', name)
    const raw = fs.readFileSync(path.join(skillDir, 'SKILL.md'), 'utf8').replace(/\r\n/g, '\n')
    const rows = []
    for (const section of blocksOf(unfenced(raw), '##')) {
      const title = section.split('\n')[0].trim()
      const found = [...new Set([...patternsIn(section), ...refPatterns(skillDir, section, title)])]
      if (found.length) rows.push(`| ${title} | ${found.join(', ')} |`)
    }
    out.push(`### ${name}`, '', NOTES[name], '')
    if (rows.length) out.push(HEAD, ...rows, '')
  }
  return out.join('\n').replace(/\n{3,}/g, '\n\n').trimEnd() + '\n'
}

// Run directly to write it into the guide; imported by check-repo to prove the guide is current.
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const file = path.join(root, 'GUIDE.md')
  const guide = fs.readFileSync(file, 'utf8')
  const from = guide.indexOf(START)
  const to = guide.indexOf(END)
  if (from === -1 || to === -1) throw new Error(`GUIDE.md has no ${START} ... ${END} pair`)
  const eol = guide.includes('\r\n') ? '\r\n' : '\n'
  const block = buildIndex().replace(/\n/g, eol)
  fs.writeFileSync(file, guide.slice(0, from + START.length) + eol + block + guide.slice(to))
  console.log('Regenerated the skill catalogue in GUIDE.md')
}
