import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))

export const CORE = 'antislop'

export const VERSION = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf8')).version

/** The release an existing install came from, or null when it predates the VERSION file.
 * Nothing else on disk names it, so without this an update cannot tell the user what
 * they already have.
 */
export function installedVersion(targetPath) {
  const file = path.join(targetPath, CORE, 'VERSION')
  return fs.existsSync(file) ? fs.readFileSync(file, 'utf8').trim() : null
}

// Every row carries the entry file it writes, so a new agent cannot be added
// without one: `entry` is what `updatePointers` needs and nothing else supplies it.
// `readsAlso` lists the other project folders the agent loads skills from besides its
// own, so a duplicate can be named instead of discovered later as a missing skill.
export const AGENTS = [
  { id: 'claude', label: 'Claude Code', dir: '.claude/skills', entry: 'CLAUDE.md' },
  // Antigravity reads a project's .agents/skills, but not the one under the home dir.
  { id: 'antigravity', label: 'Antigravity', dir: '.agents/skills', globalDir: '.gemini/config/skills', entry: 'AGENTS.md' },
  // Codex reads $HOME/.agents/skills at user scope and calls its own $CODEX_HOME/skills
  // the deprecated user location, so a global install belongs in the shared folder. In a
  // project it reads .codex/skills and walks .agents/skills up from the working directory.
  { id: 'codex', label: 'Codex', dir: '.codex/skills', globalDir: '.agents/skills', readsAlso: ['.agents/skills'], entry: 'AGENTS.md' },
  // OpenCode documents ~/.config/opencode for global skills; ~/.opencode is undocumented.
  { id: 'opencode', label: 'OpenCode', dir: '.opencode/skills', globalDir: '.config/opencode/skills', readsAlso: ['.claude/skills', '.agents/skills'], entry: 'AGENTS.md' },
  { id: 'cursor', label: 'Cursor', dir: '.cursor/skills', entry: 'AGENTS.md' },
  // Cline reads .claude/skills as well as its own folder, so the two collide in one
  // project. A global skill outranks a project one here, the reverse of every other row.
  { id: 'cline', label: 'Cline', dir: '.cline/skills', readsAlso: ['.claude/skills'], entry: 'AGENTS.md' },
  // Amp shares the project's .agents/skills but keeps a global folder of its own, and it
  // also loads .claude/skills. Its user path outranks the project one.
  { id: 'amp', label: 'Amp', dir: '.agents/skills', globalDir: '.config/agents/skills', readsAlso: ['.claude/skills'], entry: 'AGENTS.md' },
  { id: 'gemini', label: 'Gemini CLI', dir: '.gemini/skills', entry: 'GEMINI.md' },
  // Hermes reads a project's .hermes/skills and .agents/skills, project tier first.
  { id: 'hermes', label: 'Hermes', dir: '.hermes/skills', readsAlso: ['.agents/skills'], entry: 'AGENTS.md' },
  // Copilot reads the shared .agents/skills folder, so it shares Antigravity's target,
  // and .claude/skills beside it, which is where a Claude Code install lands.
  { id: 'copilot', label: 'GitHub Copilot', dir: '.agents/skills', readsAlso: ['.claude/skills'], entry: 'AGENTS.md' },
  // Kimi Code reads the shared folder at both scopes. Its own .kimi-code/skills is never
  // written here, and $KIMI_CODE_HOME/skills moves with an env var the installer cannot see.
  { id: 'kimi', label: 'Kimi Code', dir: '.agents/skills', entry: 'AGENTS.md' },
  // DeepSeek Harness reads the shared folder at both scopes, like Copilot and Kimi.
  { id: 'deepseek', label: 'DeepSeek Harness', dir: '.agents/skills', entry: 'AGENTS.md' },
  // Muse Code reads the shared folder at both scopes, and a project's .claude/skills and
  // .codex/skills too, with the shared folder outranking the other two.
  { id: 'muse', label: 'Muse Code', dir: '.agents/skills', readsAlso: ['.claude/skills', '.codex/skills'], entry: 'AGENTS.md' },
  // Kilo Code reads the shared folder at both scopes. Its .claude/skills is opt-in
  // compatibility, so it is not counted as a second read here.
  { id: 'kilo', label: 'Kilo Code', dir: '.agents/skills', entry: 'AGENTS.md' },
  // Qoder reads .qoder/skills at both scopes, and it loads AGENTS.md as project rules.
  { id: 'qoder', label: 'Qoder', dir: '.qoder/skills', entry: 'AGENTS.md' },
  // Pi keeps a folder of its own at both scopes and also walks the shared .agents/skills,
  // so choosing it beside any .agents/skills agent fills two folders it reads.
  { id: 'pi', label: 'Pi', dir: '.pi/skills', globalDir: '.pi/agent/skills', readsAlso: ['.agents/skills'], entry: 'AGENTS.md' },
  // Qwen Code reads .qwen/skills in a project and the shared .agents/skills at both
  // scopes, and loads QWEN.md beside AGENTS.md, so its pointer entry is QWEN.md.
  { id: 'qwen', label: 'Qwen Code', dir: '.qwen/skills', globalDir: '.agents/skills', readsAlso: ['.agents/skills'], entry: 'QWEN.md' },
]

export function skillSourceDir() {
  const bundled = path.join(__dirname, '..', 'skills')
  if (fs.existsSync(bundled)) return bundled
  const repo = path.join(__dirname, '..', '..', 'skills')
  if (fs.existsSync(repo)) return repo
  return null
}

function resolveBase(location) {
  return location === 'global' ? os.homedir() : process.cwd()
}

// Some agents keep global skills outside ~/<dir>, like OpenCode's ~/.config.
function skillPath(agent, location) {
  const dir = location === 'global' ? (agent.globalDir ?? agent.dir) : agent.dir
  return path.join(resolveBase(location), dir)
}

// Agents that share a folder share a target, so the skills are copied once and the
// conflict count matches the folders on disk rather than the agents selected.
export function resolveTargets(location, selected = AGENTS.map((a) => a.id)) {
  const byPath = new Map()
  for (const agent of AGENTS.filter((a) => selected.includes(a.id))) {
    const target = skillPath(agent, location)
    const found = byPath.get(target)
    if (found) found.agents.push(agent)
    else byPath.set(target, { agents: [agent], path: target, exists: fs.existsSync(target) })
  }
  return [...byPath.values()]
}

// Eight rows read more than one project folder, so installing into two of them puts the
// same names in both. Pi and Muse Code settle which copy wins; the rest do not.
export function detectDuplicateReads({ targets, location }) {
  if (location !== 'project') return []
  const paths = new Set(targets.map((t) => t.path))
  const found = []
  for (const t of targets) {
    for (const agent of t.agents) {
      const others = (agent.readsAlso ?? [])
        .map((d) => path.join(resolveBase(location), d))
        .filter((p) => paths.has(p))
      if (others.length > 0) found.push({ agent, paths: [t.path, ...others] })
    }
  }
  return found
}

// Agents whose folder already exists, used to pre-check the picker. A missing
// folder does not mean a missing agent, so the user can still add one.
export function detectAgents(location) {
  return AGENTS.filter((a) => fs.existsSync(path.dirname(skillPath(a, location)))).map((a) => a.id)
}

// The plugin doors keep a copy of their own under a vendor path, and none of those paths
// is documented as a stable interface. These probes only read, and a miss stays silent.
function readJSON(file) {
  try {
    return JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch {
    return null
  }
}

function listDirs(dir) {
  try {
    return fs.readdirSync(dir, { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name)
  } catch {
    return []
  }
}

// A door that cloned the repo carries the VERSION file; one cloned before it shipped
// does not, and an unknown version is reported as unknown rather than guessed.
function cloneVersion(dir) {
  try {
    return fs.readFileSync(path.join(dir, 'skills', CORE, 'VERSION'), 'utf8').trim()
  } catch {
    return null
  }
}

function findClone(dir) {
  return fs.existsSync(dir) ? { path: dir, version: cloneVersion(dir) } : null
}

// A store can keep an old copy beside the new one, and folder order then decided which
// version was reported. The highest version wins; an unknown one sorts below any known.
function newest(copies) {
  copies.sort((a, b) => (a.version ?? '').localeCompare(b.version ?? '', undefined, { numeric: true }))
  return copies.length ? copies[copies.length - 1] : null
}

// Kimi and Oh My Pi name the installed copy after the plugin or the marketplace,
// so the copy is found by what it contains, not by its folder name.
function findCopyUnder(dir) {
  const copies = []
  for (const name of listDirs(dir)) {
    const candidate = path.join(dir, name)
    if (fs.existsSync(path.join(candidate, 'skills', CORE))) {
      copies.push({ path: candidate, version: cloneVersion(candidate) })
      continue
    }
    // A store can nest an install one level deeper, so check that too.
    for (const inner of listDirs(candidate)) {
      const nested = path.join(candidate, inner)
      if (fs.existsSync(path.join(nested, 'skills', CORE))) {
        copies.push({ path: nested, version: cloneVersion(nested) })
      }
    }
  }
  return newest(copies)
}

// Cline stores each install under a hashed path that varies by source type, so
// the copy is found by walking the store instead, skipping dependency folders.
function findNestedCopy(dir, depth, copies = []) {
  for (const name of listDirs(dir)) {
    if (name === 'node_modules' || name === '.git' || name.startsWith('.replace-')) continue
    const candidate = path.join(dir, name)
    if (fs.existsSync(path.join(candidate, 'skills', CORE))) {
      copies.push({ path: candidate, version: cloneVersion(candidate) })
    } else if (depth > 0) {
      findNestedCopy(candidate, depth - 1, copies)
    }
  }
  return newest(copies)
}

// Oh My Pi moves plugin state to $XDG_DATA_HOME once that root is initialized,
// so both places are searched rather than guessing which one is live.
function ompHomes() {
  const homes = []
  if (process.env.XDG_DATA_HOME) homes.push(path.join(process.env.XDG_DATA_HOME, 'omp'))
  homes.push(path.join(os.homedir(), '.omp'))
  return [...new Set(homes)]
}

// The cache folder is <marketplace>___<plugin>___<version>, so the newest
// install is the highest version rather than whatever the filesystem lists first.
function findOmp() {
  for (const home of ompHomes()) {
    const plugins = path.join(home, 'plugins')
    const cache = path.join(plugins, 'cache', 'plugins')
    const cached = newest(
      listDirs(cache)
        .map((name) => ({ name, parts: name.split('___') }))
        .filter((m) => m.parts.length === 3 && m.parts[1] === CORE)
        .map((m) => ({ path: path.join(cache, m.name), version: m.parts[2] })),
    )
    if (cached) return cached
    const copy = findCopyUnder(plugins)
    if (copy) return copy
  }
  return null
}

const claudePlugins = () => path.join(os.homedir(), '.claude', 'plugins', 'installed_plugins.json')

export const PLUGIN_DOORS = [
  {
    id: 'claude',
    label: 'Claude Code',
    update: 'claude plugin update antislop@anti-slop',
    find() {
      const entries = readJSON(claudePlugins())?.plugins?.['antislop@anti-slop']
      if (!Array.isArray(entries)) return null
      const copies = []
      for (const entry of entries) {
        if (!entry || typeof entry !== 'object') continue
        const installPath = entry.installPath ?? claudePlugins()
        const version = entry.version ?? (entry.installPath ? cloneVersion(entry.installPath) : null)
        copies.push({ path: installPath, version })
      }
      return newest(copies)
    },
  },
  {
    id: 'antigravity',
    label: 'Antigravity',
    update: 'agy plugin install https://github.com/miqdadbadjuber/anti-slop',
    find: () => findClone(path.join(os.homedir(), '.gemini', 'config', 'plugins', CORE)),
  },
  {
    id: 'codex',
    label: 'Codex',
    update: 'codex plugin marketplace upgrade anti-slop',
    find() {
      const cache = path.join(os.homedir(), '.codex', 'plugins', 'cache', 'anti-slop', CORE)
      return newest(listDirs(cache).map((version) => ({ path: cache, version })))
    },
  },
  {
    id: 'cursor',
    label: 'Cursor',
    update: 'agent plugin marketplace update https://github.com/miqdadbadjuber/anti-slop',
    find: () => findClone(path.join(os.homedir(), '.cursor', 'plugins', 'local', 'anti-slop')),
  },
  {
    id: 'kimi',
    label: 'Kimi Code',
    update: 'In a Kimi Code session: /plugins install https://github.com/miqdadbadjuber/anti-slop',
    find: () =>
      findCopyUnder(
        path.join(process.env.KIMI_CODE_HOME || path.join(os.homedir(), '.kimi-code'), 'plugins', 'managed'),
      ),
  },
  {
    id: 'cline',
    label: 'Cline',
    update: 'cline plugin install https://github.com/miqdadbadjuber/anti-slop.git --force',
    find: () => {
      const home = process.env.CLINE_DIR || path.join(os.homedir(), '.cline')
      return findNestedCopy(path.join(home, 'plugins', '_installed'), 6)
    },
  },
  {
    id: 'omp',
    label: 'Oh My Pi',
    update: 'omp plugin marketplace update anti-slop\nomp plugin upgrade antislop@anti-slop',
    find: findOmp,
  },
  {
    id: 'qoder',
    label: 'Qoder',
    update: 'In Qoder: Settings > Plugins, import the newer release over antislop',
    find() {
      // Qoder keeps its plugin registry beside the cache, so read the registry rather
      // than guess a folder name: a local import and a marketplace install differ there.
      const registry = readJSON(path.join(os.homedir(), '.qoder', 'plugins', 'installed_plugins_v2.json'))
      const copies = []
      for (const [id, entries] of Object.entries(registry?.plugins ?? {})) {
        if (id.split('@')[0] !== CORE) continue
        for (const entry of entries ?? []) {
          if (!entry?.installPath) continue
          copies.push({ path: entry.installPath, version: entry.version ?? cloneVersion(entry.installPath) })
        }
      }
      return newest(copies)
    },
  },
  {
    id: 'hermes',
    label: 'Hermes',
    update: 'hermes plugins update antislop',
    // Hermes clones a plugin under its home, named after the manifest's name.
    find: () => findClone(path.join(process.env.HERMES_HOME || path.join(os.homedir(), '.hermes'), 'plugins', CORE)),
  },
]

// A door that moves its files breaks its own probe and nothing else: the installer stops
// naming that door instead of failing, which is the whole reason a miss has to be silent.
export function detectPluginDoors() {
  return PLUGIN_DOORS.flatMap((door) => {
    let found = null
    try {
      found = door.find()
    } catch {
      found = null
    }
    return found ? [{ door, ...found }] : []
  })
}

export function detectConflicts({ skills, targets }) {
  const conflicts = []
  for (const t of targets) {
    for (const skill of skills) {
      if (fs.existsSync(path.join(t.path, skill))) {
        conflicts.push({ skill, agents: t.agents.map((a) => a.id), path: path.join(t.path, skill) })
      }
    }
  }
  return conflicts
}

function copyDir(src, dest) {
  fs.rmSync(dest, { recursive: true, force: true })
  fs.mkdirSync(dest, { recursive: true })
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    // README.md is GitHub-facing only; never ship it into a user's agent setup.
    if (entry.name === 'README.md') continue
    const s = path.join(src, entry.name)
    const d = path.join(dest, entry.name)
    if (entry.isDirectory()) copyDir(s, d)
    else fs.copyFileSync(s, d)
  }
}

// Build the new copy beside the skills folder, never in it, so an agent cannot load a half
// copy, then swap it in: a copy that fails (disk full, permissions) leaves the old skill whole.
function replaceDir(src, dest) {
  const skillsDir = path.dirname(dest)
  fs.mkdirSync(skillsDir, { recursive: true })
  // A symlinked skills folder can sit on another disk, where a rename from here would fail.
  const staging = fs.mkdtempSync(path.join(path.dirname(fs.realpathSync(skillsDir)), '.antislop-staging-'))
  const fresh = path.join(staging, `${path.basename(dest)}-new`)
  const old = path.join(staging, `${path.basename(dest)}-old`)
  let keepStaging = false
  try {
    copyDir(src, fresh)
    if (fs.existsSync(dest)) fs.renameSync(dest, old)
    try {
      fs.renameSync(fresh, dest)
    } catch (error) {
      if (fs.existsSync(old)) {
        try {
          fs.renameSync(old, dest)
        } catch {
          // The staging folder now holds the only copy of the old skill, so it has to stay.
          keepStaging = true
          throw new Error(`Could not update ${dest} (${error.message}). Your previous copy is in ${old}. Move it back to ${dest} to restore it.`, { cause: error })
        }
      }
      throw error
    }
  } finally {
    if (!keepStaging) fs.rmSync(staging, { recursive: true, force: true })
  }
}

export function installSkills({ skills, targets, overwrite = false }) {
  const source = skillSourceDir()
  // Fail with the real reason instead of a TypeError from path.join(null, skill).
  if (!source) throw new Error('Could not find the antislop skills. Reinstall the antislop package.')
  const written = []
  for (const t of targets) {
    for (const skill of skills) {
      const src = path.join(source, skill)
      if (!fs.existsSync(src)) continue
      const dest = path.join(t.path, skill)
      if (fs.existsSync(dest) && !overwrite) continue
      replaceDir(src, dest)
      written.push({ skill, agents: t.agents.map((a) => a.id), path: dest })
    }
  }
  return written
}

const POINTER_START = '<!-- antislop:start -->'
const POINTER_END = '<!-- antislop:end -->'

const SKILL_LINES = {
  [CORE]: 'Core filter, UI, copy, or code comments: `antislop`',
  'antislop-ui': 'UI / visual: `antislop-ui`',
  'antislop-copywriting': 'Copy & text: `antislop-copywriting`',
  'antislop-human': 'People: `antislop-human`',
  'antislop-layoutmobile': 'Mobile / responsive: `antislop-layoutmobile`',
  'antislop-code': 'Code comments: `antislop-code`',
  'antislop-pixel': 'Pixel clone or measured design spec: `antislop-pixel`',
}

export const SKILL_NAMES = Object.keys(SKILL_LINES)

// Explicit paths avoid resolving a same-named, older user-level skill. No `@`
// import: the core should only be read when the task needs it.
function pointerBlock(skills, skillPaths) {
  return [
    POINTER_START,
    '## antislop',
    'For UI, copy, people, mobile layout, code comments, or a pixel clone from a reference, read these installed skill files directly (use these paths even if a same-named global skill exists):',
    ...skills.filter((s) => SKILL_LINES[s] && skillPaths.has(s)).map((s) => `- ${SKILL_LINES[s]}: \`${skillPaths.get(s)}\``),
    'Before starting UI, web, copy, or code comment work, follow the core\'s "Two Usage Modes" section in strict order: explicit session instruction first, then global preference, then ask. A session instruction always wins. For a resolved mode, say `antislop active: <mode> (session override).` or `antislop active: <mode> (global preference).` once before presenting findings or making edits, using the actual mode and source. Acknowledging the user\'s request without naming the source does not replace this notice. For a task with no UI, copy, interface, or comment surface, do not load or apply antislop and do not ask the mode question.',
    'Only an explicit choice of antislop during or after selects a session mode. A request to review, audit, or avoid file edits does not select a mode; read the global preference in that case. Another skill\'s mode does not select antislop\'s mode.',
    'If the mode is unresolved, ask during/after and end the response; wait for the answer before any UI review, planning, or concept. For read-only tasks, put the active-mode notice only at the start of the final answer, never in progress messages. For editing tasks, announce before the first edit and omit it from the final answer.',
    'To update antislop later: `npx antislop-ai --update`, or run `npx antislop-ai` and pick Overwrite them.',
    POINTER_END,
  ]
}

// A marker inside a code fence is someone's example, not our block. Fence runs are matched
// by length, and a fence left open at EOF is a typo rather than a boundary.
function scanMarkers(lines) {
  const fenced = new Array(lines.length).fill(false)
  let mark = null
  let len = 0
  let from = -1
  lines.forEach((line, i) => {
    // CommonMark 4.5: fences indent at most 3 spaces, and backtick info strings cannot hold backticks.
    const m = /^ {0,3}(`{3,}|~{3,})/.exec(line)
    if (m) {
      const ch = m[1][0]
      const rest = line.slice(m[0].length)
      if (!mark) {
        if (ch === '~' || !rest.includes('`')) {
          mark = ch
          len = m[1].length
          from = i
          fenced[i] = true
          return
        }
      } else if (ch === mark && m[1].length >= len && /^[ \t]*$/.test(rest)) {
        mark = null
        from = -1
        fenced[i] = true
        return
      }
    }
    fenced[i] = Boolean(mark)
  })
  const unclosedFenceFrom = mark ? from : -1
  if (mark) for (let i = from; i < lines.length; i++) fenced[i] = false

  const starts = []
  const ends = []
  const pairs = []
  let open = -1
  lines.forEach((line, i) => {
    if (fenced[i]) return
    // Keep an unclosed trailing fence untouched when a real block already exists above it.
    if (unclosedFenceFrom !== -1 && i >= unclosedFenceFrom && pairs.length && pairs[0][1] < unclosedFenceFrom) return
    const t = line.trim()
    if (t === POINTER_START) {
      starts.push(i)
      open = i
    } else if (t === POINTER_END) {
      ends.push(i)
      if (open !== -1) {
        pairs.push([open, i])
        open = -1
      }
    }
  })
  return { starts, ends, pairs, unclosedFenceFrom }
}

// Only drop a duplicate pair's body when it sits outside any unclosed fence,
// is not indented code, and opens with a real antislop pointer header.
function isManagedDuplicate(lines, s, e, unclosedFenceFrom) {
  if (unclosedFenceFrom !== -1 && e >= unclosedFenceFrom) return false
  const indented = /^(?: {4}| {0,3}\t)/
  if (indented.test(lines[s]) || indented.test(lines[e])) return false
  const header = lines.slice(s + 1, e).find((l) => l.trim() !== '') ?? ''
  if (indented.test(header)) return false
  const first = header.trim()
  return first === '## antislop' || /^@(?:[^\s]*\/)?antislop\/SKILL\.md$/.test(first)
}

function writeBlock(entry, block) {
  const existing = fs.existsSync(entry) ? fs.readFileSync(entry, 'utf8') : ''
  // Follow the file's dominant ending. Keying on "contains any CRLF" would flip a
  // mostly-LF file, which is the damage this is here to avoid.
  const crlf = (existing.match(/\r\n/g) || []).length
  const eol = crlf > (existing.match(/\n/g) || []).length - crlf ? '\r\n' : '\n'
  const lines = existing.split(/\r?\n/)
  const { starts, ends, pairs, unclosedFenceFrom } = scanMarkers(lines)

  // Only marker lines, the primary closed block, and duplicate antislop blocks are removed:
  // an unclosed start never swallows user prose, and unknown blocks keep their bodies.
  const removed = new Set([...starts, ...ends])
  if (pairs.length) {
    const [firstStart, firstEnd] = pairs[0]
    for (let i = firstStart; i <= firstEnd; i++) removed.add(i)
    for (const [s, e] of pairs.slice(1)) {
      if (!isManagedDuplicate(lines, s, e, unclosedFenceFrom)) continue
      for (let i = s; i <= e; i++) removed.add(i)
      // Collapse one blank seam around duplicate blocks removed below the primary one.
      if (e + 1 < lines.length && lines[s - 1]?.trim() === '' && lines[e + 1]?.trim() === '') {
        removed.add(e + 1)
      }
    }
  }

  const insertAt = pairs.length ? pairs[0][0] : lines.length
  const head = lines.slice(0, insertAt).filter((_, i) => !removed.has(i))
  const tail = lines.slice(insertAt).filter((_, i) => !removed.has(insertAt + i))

  // Tidy the two seams only: a /\n{3,}/g sweep over the whole document would also
  // collapse blank lines the author wrote inside their code fences.
  while (head.length && head[head.length - 1].trim() === '') head.pop()
  while (tail.length && tail[0].trim() === '') tail.shift()

  const body = [...head, '', ...block, ...(tail.length ? ['', ...tail] : [])]
    .join(eol)
    .replace(/^\r?\n+/, '')
    .trimEnd()

  fs.writeFileSync(entry, body + eol)
}

// From the home folder the project scope is the global one, and an entry file written
// there (~/CLAUDE.md, ~/AGENTS.md) is loaded by agents in every project under it.
export function atHome() {
  try {
    return fs.realpathSync(process.cwd()) === fs.realpathSync(os.homedir())
  } catch {
    return false // a HOME that does not exist, as in some CI containers
  }
}

export function updatePointers({ targets, skills }) {
  if (atHome()) return []
  const entries = new Map()
  const addFrom = (target, skillList, allowNewEntry) => {
    if (!fs.existsSync(path.join(target.path, CORE))) return
    for (const a of target.agents) {
      if (!entries.has(a.entry)) {
        if (!allowNewEntry) continue
        entries.set(a.entry, new Map())
      }
      const skillPaths = entries.get(a.entry)
      for (const skill of skillList) {
        const file = path.join(target.path, skill, 'SKILL.md')
        if (!skillPaths.has(skill) && fs.existsSync(file)) {
          skillPaths.set(skill, path.relative(process.cwd(), file).split(path.sep).join('/'))
        }
      }
    }
  }

  // Passed targets take path priority, then preserve other skills already on disk for the same entry files.
  const allSkills = [...new Set([...SKILL_NAMES, ...skills])]
  for (const t of targets) addFrom(t, skills, true)
  for (const t of targets) addFrom(t, allSkills, false)
  for (const t of resolveTargets('project')) addFrom(t, allSkills, false)

  const written = []
  for (const [name, skillPaths] of entries) {
    const entry = path.join(process.cwd(), name)
    writeBlock(entry, pointerBlock(allSkills, skillPaths))
    written.push(entry)
  }
  return written
}

// `--update` replaces every antislop folder already on this machine, at both scopes and
// with no prompts. Each folder keeps the skill selection it was installed with. The scope
// list is a parameter so a test never writes into the home directory it runs under.
export function updateAll({ locations = ['project', 'global'] } = {}) {
  const results = []
  const projectTargets = []
  const projectSkills = new Set()

  // From home, each folder would be updated a second time as a project folder.
  const home = atHome()

  for (const location of locations) {
    if (location === 'project' && home) continue
    for (const target of resolveTargets(location)) {
      if (!fs.existsSync(path.join(target.path, CORE))) continue
      const skills = SKILL_NAMES.filter((s) => fs.existsSync(path.join(target.path, s)))
      if (skills.length === 0) continue
      const from = installedVersion(target.path)
      installSkills({ skills, targets: [target], overwrite: true })
      results.push({ location, path: target.path, agents: target.agents.map((a) => a.id), skills, from, to: VERSION })
      if (location === 'project') {
        projectTargets.push(target)
        for (const s of skills) projectSkills.add(s)
      }
    }
  }

  // One block per entry file, so the union of every project folder's skills is the list.
  const pointers = projectTargets.length > 0
    ? updatePointers({ targets: projectTargets, skills: [...projectSkills] })
    : []
  return { results, pointers }
}
