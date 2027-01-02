import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import assert from 'node:assert/strict'
import { configureMode, readSettings, resolveSettingsPath } from '../lib/settings.mjs'
import {
  AGENTS,
  CORE,
  PLUGIN_DOORS,
  skillSourceDir,
  resolveTargets,
  detectAgents,
  detectConflicts,
  detectDuplicateReads,
  detectPluginDoors,
  installSkills,
  installedVersion,
  updateAll,
  updatePointers,
  VERSION,
} from '../lib/install.mjs'

const skills = ['antislop', 'antislop-ui']

assert.equal(
  resolveSettingsPath({ platform: 'linux', env: {}, home: '/home/ada' }),
  '/home/ada/.config/antislop/settings.json'
)
assert.equal(
  resolveSettingsPath({ platform: 'linux', env: { XDG_CONFIG_HOME: '/tmp/xdg' }, home: '/home/ada' }),
  '/tmp/xdg/antislop/settings.json'
)
assert.equal(
  resolveSettingsPath({ platform: 'linux', env: { XDG_CONFIG_HOME: 'relative/xdg' }, home: '/home/ada' }),
  '/home/ada/.config/antislop/settings.json'
)
assert.equal(
  resolveSettingsPath({ platform: 'linux', env: { XDG_CONFIG_HOME: '' }, home: '/home/ada' }),
  '/home/ada/.config/antislop/settings.json'
)
assert.equal(
  resolveSettingsPath({ platform: 'darwin', env: { XDG_CONFIG_HOME: '/tmp/xdg' }, home: '/Users/ada' }),
  '/Users/ada/.config/antislop/settings.json'
)
assert.equal(
  resolveSettingsPath({ platform: 'darwin', env: {}, home: '/Users/ada' }),
  '/Users/ada/.config/antislop/settings.json'
)
assert.equal(
  resolveSettingsPath({ platform: 'win32', env: { APPDATA: 'C:\\Users\\Ada\\AppData\\Roaming' }, home: 'C:\\Users\\Ada' }),
  'C:\\Users\\Ada\\AppData\\Roaming\\antislop\\settings.json'
)
assert.equal(
  resolveSettingsPath({ platform: 'win32', env: {}, home: 'C:\\Users\\Ada' }),
  'C:\\Users\\Ada\\.config\\antislop\\settings.json'
)

const settingsFile = path.join(process.cwd(), 'preferences', 'settings.json')
assert.match(configureMode([], settingsFile), /ask \(default\)/)
assert.equal(fs.existsSync(settingsFile), false)
for (const mode of ['during', 'after', 'ask']) {
  assert.match(configureMode([mode], settingsFile), new RegExp(`global mode: ${mode}`))
  assert.equal(readSettings(settingsFile).mode, mode)
  assert.match(configureMode([], settingsFile), new RegExp(`global mode: ${mode}`))
}
fs.writeFileSync(settingsFile, '{"other":true,"mode":"during"}')
configureMode(['after'], settingsFile)
assert.deepEqual(readSettings(settingsFile), { other: true, mode: 'after' })
assert.throws(() => configureMode(['invalid'], settingsFile), /Usage:/)
assert.throws(() => configureMode(['during', 'extra'], settingsFile), /Usage:/)
assert.equal(readSettings(settingsFile).mode, 'after')
for (const content of ['{broken', 'null', '[]', '"during"']) {
  fs.writeFileSync(settingsFile, content)
  // The refusal is right, but it has to name the way out: --mode is the only command
  // that can fix this file, so a message with no instruction is a dead end.
  assert.throws(() => configureMode(['during'], settingsFile), /Fix or delete/)
  assert.equal(fs.readFileSync(settingsFile, 'utf8'), content)
}
for (const mode of ['invalid', null, 1]) {
  fs.writeFileSync(settingsFile, JSON.stringify({ mode }))
  assert.throws(() => configureMode([], settingsFile), /Invalid mode/)
  configureMode(['during'], settingsFile)
  assert.equal(readSettings(settingsFile).mode, 'during')
}
console.log('ok   global mode preferences: persistence, validation, and preservation')

const failures = []

/** Prints the line this always printed and records whether it held, so one run
 * reports every break rather than stopping at the first.
 */
const check = (label, actual, expected) => {
  const ok = JSON.stringify(actual) === JSON.stringify(expected)
  console.log(ok ? `ok   ${label}:` : `FAIL ${label}:`, actual, ok ? '' : `(expected ${JSON.stringify(expected)})`)
  if (!ok) failures.push(label)
}

// Fresh state: nothing detected, and the default selection is every agent.
const fresh = detectAgents('project')
check('A detected (fresh project)', fresh, [])
const defaultTargets = resolveTargets('project')
console.log('A default targets:', defaultTargets.map((t) => `${t.agents.map((a) => a.id).join('+')}@${t.path} exists=${t.exists}`).join(' | '))
// Copilot, Kimi Code, Amp, DeepSeek Harness, Muse Code, and Kilo Code share Antigravity's
// folder, and Qwen Code adds a project folder of its own, so seventeen resolve to eleven.
check('A seventeen agents over eleven folders', [AGENTS.length, defaultTargets.length], [17, 11])
check('A copilot and kimi share the antigravity folder', resolveTargets('project', ['antigravity', 'copilot', 'kimi']).length, 1)

// Claude Code only, via explicit selection (old behavior preserved).
const targets = resolveTargets('project', ['claude'])
let written = installSkills({ skills, targets, overwrite: false })
let pointers = updatePointers({ targets, skills })
console.log('B targets:', targets.map((t) => `${t.agents.map((a) => a.id).join('+')}@${t.path} exists=${t.exists}`).join(' | '))
console.log('B written:', written.map((w) => `${w.agents.join('+')}:${w.skill}`).join(', '))
check('B pointers', pointers.map((p) => path.basename(p)), ['CLAUDE.md'])
const pointer = fs.readFileSync(pointers[0], 'utf8')
assert.match(pointer, /explicit session instruction first, then global preference, then ask/)
assert.match(pointer, /A session instruction always wins/)
assert.ok(pointer.includes('antislop active: <mode> (session override).'))
assert.ok(pointer.includes('antislop active: <mode> (global preference).'))
assert.ok(pointer.includes('ask during/after and end the response'))
assert.ok(pointer.includes('only at the start of the final answer, never in progress messages'))
assert.ok(pointer.includes('announce before the first edit and omit it from the final answer'))
assert.ok(pointer.includes('`.claude/skills/antislop/SKILL.md`'))
assert.ok(pointer.includes('`.claude/skills/antislop-ui/SKILL.md`'))

const conflicts = detectConflicts({ skills, targets })
written = installSkills({ skills, targets, overwrite: false })
check('C conflicts', conflicts.length, 2)
check('C written without overwrite', written.length, 0)
written = installSkills({ skills, targets, overwrite: true })
check('C overwritten', written.length, 2)

// A copy that fails partway, as on a full disk, must leave the installed skill whole.
const coreDir = path.join(targets[0].path, CORE)
const previous = { 'SKILL.md': 'installed body', VERSION: '1.0.0', 'notes.txt': 'local notes' }
for (const [name, body] of Object.entries(previous)) fs.writeFileSync(path.join(coreDir, name), body)
const verifyPrevious = (dir) => {
  for (const [name, body] of Object.entries(previous)) assert.equal(fs.readFileSync(path.join(dir, name), 'utf8'), body)
}
const overwriteCore = () => installSkills({ skills: [CORE], targets, overwrite: true })
const coreFiles = fs.readdirSync(coreDir).sort()
const realCopy = fs.copyFileSync
const visibleSkills = fs.readdirSync(targets[0].path).sort()
let copied = 0
try {
  fs.copyFileSync = (from, to) => {
    if (++copied === 2) {
      assert.deepEqual(fs.readdirSync(targets[0].path).sort(), visibleSkills)
      verifyPrevious(coreDir)
      throw Object.assign(new Error('disk full'), { code: 'ENOSPC' })
    }
    realCopy(from, to)
  }
  assert.throws(overwriteCore, { code: 'ENOSPC' })
} finally {
  fs.copyFileSync = realCopy
}
verifyPrevious(coreDir)
check('C failed overwrite keeps the skill', fs.readdirSync(coreDir).sort(), coreFiles)
const stagingDirs = () => fs.readdirSync(path.dirname(targets[0].path)).filter((n) => n.startsWith('.antislop-staging-'))
check('C failed overwrite leaves no staging folder', stagingDirs(), [])

// Block the incoming copy first, then also block the attempt to restore the old one.
const realRename = fs.renameSync
let savedAt
let blockRestore = false
let restoreError
try {
  fs.renameSync = (from, to) => {
    if (from === coreDir) savedAt = to
    if (to === coreDir && (from !== savedAt || blockRestore)) {
      throw Object.assign(new Error('swap failed'), { code: 'EBUSY' })
    }
    return realRename(from, to)
  }
  assert.throws(overwriteCore, { code: 'EBUSY' })
  verifyPrevious(coreDir)
  check('C failed swap restores the skill without leftover staging', stagingDirs(), [])

  blockRestore = true
  try { overwriteCore() } catch (error) { restoreError = error }
} finally {
  fs.renameSync = realRename
}
const [keptStaging = 'missing'] = stagingDirs()
const backup = path.join(path.dirname(fs.realpathSync(targets[0].path)), keptStaging, `${CORE}-old`)
check('C failed restore keeps the backup', fs.existsSync(backup) && fs.readdirSync(backup).sort(), coreFiles)
check('C failed restore names the backup', Boolean(restoreError?.message.includes(backup)), true)
verifyPrevious(backup)

// A retry installs a fresh release without touching the only recoverable copy.
assert.equal(overwriteCore().length, 1)
assert.equal(installedVersion(targets[0].path), VERSION)
verifyPrevious(backup)
check('C retry preserves only the recovery folder', stagingDirs(), [keptStaging])
fs.rmSync(path.dirname(backup), { recursive: true, force: true })

// Antigravity on a fresh project: .agents/ does not exist yet, install creates it.
const agTargets = resolveTargets('project', ['antigravity'])
console.log('D antigravity targets:', agTargets.map((t) => `${t.agents.map((a) => a.id).join('+')}@${t.path} exists=${t.exists}`).join(' | '), '(exists=false before install)')
const agWritten = installSkills({ skills, targets: agTargets, overwrite: false })
check('D antigravity written', agWritten.length, 2)
const agPointers = updatePointers({ targets: agTargets, skills })
check('D antigravity pointers', agPointers.map((p) => path.basename(p)), ['AGENTS.md'])
check('D .agents/skills/antislop/SKILL.md exists', fs.existsSync(path.join(process.cwd(), '.agents', 'skills', 'antislop', 'SKILL.md')), true)

// OpenCode, Cursor, and Gemini each install and point to their own entry file.
for (const agent of ['opencode', 'cursor', 'gemini']) {
  const t = resolveTargets('project', [agent])
  const w = installSkills({ skills, targets: t, overwrite: false })
  const pointers = updatePointers({ targets: t, skills })
  check(`D2 ${agent} written`, w.length, 2)
  check(`D2 ${agent} pointer`, pointers.map((p) => path.basename(p)), [agent === 'gemini' ? 'GEMINI.md' : 'AGENTS.md'])
  check(`D2 ${agent} folder exists`, fs.existsSync(path.join(process.cwd(), agent === 'gemini' ? '.gemini' : agent === 'cursor' ? '.cursor' : '.opencode', 'skills', 'antislop', 'SKILL.md')), true)
}

// Cline keeps a folder of its own and reads .claude/skills beside it, so both fill up.
const clineProject = resolveTargets('project', ['cline'])
check('D8 cline project target', clineProject[0].path, path.join(process.cwd(), '.cline', 'skills'))
check('D8 cline global target', resolveTargets('global', ['cline'])[0].path, path.join(os.homedir(), '.cline', 'skills'))
check('D8 cline written', installSkills({ skills, targets: clineProject, overwrite: false }).length, 2)
check('D8 cline pointer', updatePointers({ targets: clineProject, skills }).map((p) => path.basename(p)), ['AGENTS.md'])
check('D8 cline folder exists', fs.existsSync(path.join(process.cwd(), '.cline', 'skills', 'antislop', 'SKILL.md')), true)

// Amp shares the project's .agents/skills, which the Antigravity block already filled,
// but its global folder is a different path.
const ampProject = resolveTargets('project', ['amp'])
check('D9 amp shares the agents folder', ampProject[0].path, path.join(process.cwd(), '.agents', 'skills'))
check('D9 amp global target', resolveTargets('global', ['amp'])[0].path, path.join(os.homedir(), '.config', 'agents', 'skills'))
check('D9 amp writes nothing twice', installSkills({ skills, targets: ampProject, overwrite: false }).length, 0)
check('D9 amp pointer', updatePointers({ targets: ampProject, skills }).map((p) => path.basename(p)), ['AGENTS.md'])

// Pi keeps a folder of its own at both scopes, and walks the shared .agents/skills
// beside it, which the Antigravity block already filled.
const piProject = resolveTargets('project', ['pi'])
check('D10 pi project target', piProject[0].path, path.join(process.cwd(), '.pi', 'skills'))
check('D10 pi global target', resolveTargets('global', ['pi'])[0].path, path.join(os.homedir(), '.pi', 'agent', 'skills'))
check('D10 pi written', installSkills({ skills, targets: piProject, overwrite: false }).length, 2)
check('D10 pi pointer', updatePointers({ targets: piProject, skills }).map((p) => path.basename(p)), ['AGENTS.md'])
check('D10 pi folder exists', fs.existsSync(path.join(process.cwd(), '.pi', 'skills', 'antislop', 'SKILL.md')), true)
// Pi loads the shared folder too, so Pi plus Antigravity holds the same names twice.
check('D10 pi duplicate read named', detectDuplicateReads({ targets: resolveTargets('project', ['antigravity', 'pi']), location: 'project' }).map((d) => [d.agent.id, d.paths.length]), [['pi', 2]])

// Qwen Code keeps a project folder of its own, reads the shared .agents/skills at
// both scopes, and loads QWEN.md beside AGENTS.md, so its pointer entry is QWEN.md.
const qwenProject = resolveTargets('project', ['qwen'])
check('D13 qwen project target', qwenProject[0]?.path, path.join(process.cwd(), '.qwen', 'skills'))
check('D13 qwen global target', resolveTargets('global', ['qwen'])[0]?.path, path.join(os.homedir(), '.agents', 'skills'))
check('D13 qwen shares the global agents folder', resolveTargets('global', ['kimi', 'qwen']).length, 1)
check('D13 qwen written', installSkills({ skills, targets: qwenProject, overwrite: false }).length, 2)
check('D13 qwen pointer', updatePointers({ targets: qwenProject, skills }).map((p) => path.basename(p)), ['QWEN.md'])
check('D13 qwen folder exists', fs.existsSync(path.join(process.cwd(), '.qwen', 'skills', 'antislop', 'SKILL.md')), true)
check('D13 qwen duplicate read named', detectDuplicateReads({ targets: resolveTargets('project', ['kimi', 'qwen']), location: 'project' }).map((d) => [d.agent.id, d.paths.length]), [['qwen', 2]])

// Hermes reads a project's .hermes/skills, and ~/.hermes/skills for a global install.
const hermesProject = resolveTargets('project', ['hermes'])
const hermesGlobal = resolveTargets('global', ['hermes'])
check('D3 hermes project target', hermesProject[0].path, path.join(process.cwd(), '.hermes', 'skills'))
check('D3 hermes global target', hermesGlobal[0].path, path.join(os.homedir(), '.hermes', 'skills'))
const hermesWritten = installSkills({ skills, targets: hermesProject, overwrite: false })
check('D3 hermes written into the project', hermesWritten.length, 2)
check('D3 hermes detected in project', detectAgents('project').includes('hermes'), true)

// OpenCode splits its scopes: project folder for a project install, ~/.config for global.
const ocProject = resolveTargets('project', ['opencode'])
const ocGlobal = resolveTargets('global', ['opencode'])
check('D4 opencode project target', ocProject[0].path, path.join(process.cwd(), '.opencode', 'skills'))
check('D4 opencode global target', ocGlobal[0].path, path.join(os.homedir(), '.config', 'opencode', 'skills'))

// Antigravity reads a project's .agents/skills but not the one under the home dir.
const agGlobal = resolveTargets('global', ['antigravity'])
check('D5 antigravity project target', resolveTargets('project', ['antigravity'])[0].path, path.join(process.cwd(), '.agents', 'skills'))
check('D5 antigravity global target', agGlobal[0].path, path.join(os.homedir(), '.gemini', 'config', 'skills'))

// Kimi Code has no folder of its own here: both scopes are the shared .agents/skills.
check('D7 kimi project target', resolveTargets('project', ['kimi'])[0].path, path.join(process.cwd(), '.agents', 'skills'))

// Muse Code writes the shared folder at both scopes, and reads the Claude and Codex ones too.
check('D11 muse project target', resolveTargets('project', ['muse'])[0].path, path.join(process.cwd(), '.agents', 'skills'))
check('D11 muse global target', resolveTargets('global', ['muse'])[0].path, path.join(os.homedir(), '.agents', 'skills'))
check('D11 muse duplicate read named', detectDuplicateReads({ targets: resolveTargets('project', ['claude', 'muse']), location: 'project' }).map((d) => [d.agent.id, d.paths.length]), [['muse', 2]])

// Kilo Code writes the shared folder at both scopes and reads AGENTS.md in a project.
check('D12 kilo project target', resolveTargets('project', ['kilo'])[0].path, path.join(process.cwd(), '.agents', 'skills'))
check('D12 kilo global target', resolveTargets('global', ['kilo'])[0].path, path.join(os.homedir(), '.agents', 'skills'))
check('D12 kilo pointer', updatePointers({ targets: resolveTargets('project', ['kilo']), skills }).map((p) => path.basename(p)), ['AGENTS.md'])

// Qoder keeps a folder of its own at both scopes and reads AGENTS.md in a project.
const qoderProject = resolveTargets('project', ['qoder'])
check('D13 qoder project target', qoderProject[0].path, path.join(process.cwd(), '.qoder', 'skills'))
check('D13 qoder global target', resolveTargets('global', ['qoder'])[0].path, path.join(os.homedir(), '.qoder', 'skills'))
check('D13 qoder written', installSkills({ skills, targets: qoderProject, overwrite: false }).length, 2)
check('D13 qoder pointer', updatePointers({ targets: qoderProject, skills }).map((p) => path.basename(p)), ['AGENTS.md'])
check('D13 qoder folder exists', fs.existsSync(path.join(process.cwd(), '.qoder', 'skills', 'antislop', 'SKILL.md')), true)

// updatePointers has no other source for the entry file, so no row may omit it.
check('D6 every agent names an entry file', AGENTS.filter((a) => !a.entry).map((a) => a.id), [])

// Hermes reads a project's AGENTS.md, so a project install of it must write the pointer.
check('D6 hermes writes a project pointer', updatePointers({ targets: hermesProject, skills }).map((p) => path.basename(p)), ['AGENTS.md'])

// Detection now sees the agents that were installed.
const after = detectAgents('project')
check('E detected after installs', [...after].sort(), ['amp', 'antigravity', 'claude', 'cline', 'copilot', 'cursor', 'deepseek', 'gemini', 'hermes', 'kilo', 'kimi', 'muse', 'opencode', 'pi', 'qoder', 'qwen'])

// OpenCode reads .claude/skills and .agents/skills too, so a project that installs into
// two of them holds the same names twice and OpenCode picks between them unpredictably.
const dupReads = detectDuplicateReads({ targets: resolveTargets('project', ['claude', 'opencode']), location: 'project' })
check('E duplicate read named', dupReads.map((d) => [d.agent.id, d.paths.length]), [['opencode', 2]])
check('E one folder alone is not a duplicate', detectDuplicateReads({ targets: resolveTargets('project', ['opencode']), location: 'project' }), [])
// Cline reads .claude/skills beside its own folder, so Claude Code plus Cline collides.
check('E cline duplicate read named', detectDuplicateReads({ targets: resolveTargets('project', ['claude', 'cline']), location: 'project' }).map((d) => [d.agent.id, d.paths.length]), [['cline', 2]])
// Amp loads .claude/skills beside the shared folder, so Claude Code plus Amp collides too.
check('E amp duplicate read named', detectDuplicateReads({ targets: resolveTargets('project', ['claude', 'amp']), location: 'project' }).map((d) => [d.agent.id, d.paths.length]), [['amp', 2]])
// Copilot reads .claude/skills beside the shared folder, so Claude Code plus Copilot collides.
check('E copilot duplicate read named', detectDuplicateReads({ targets: resolveTargets('project', ['claude', 'copilot']), location: 'project' }).map((d) => [d.agent.id, d.paths.length]), [['copilot', 2]])
check('E global scope is not checked', detectDuplicateReads({ targets: resolveTargets('global', ['claude', 'opencode']), location: 'global' }), [])

// Codex's global scope is the shared folder, not ~/.codex/skills, which Codex calls deprecated.
// Kimi Code lands there too, so the grouping has to hold at global scope as well.
const globalTargets = resolveTargets('global', ['claude', 'codex', 'kimi'])
check('F global targets', globalTargets.map((t) => `${t.agents.map((a) => a.id).join('+')}@${t.path}`), [
  `claude@${path.join(os.homedir(), '.claude', 'skills')}`,
  `codex+kimi@${path.join(os.homedir(), '.agents', 'skills')}`,
])

// Copies are identical and the pointer block dedupes.
// A shared entry file must point to an installed copy, even with several agents.
const sharedTargets = resolveTargets('project', ['codex', 'opencode'])
installSkills({ skills, targets: sharedTargets, overwrite: false })
updatePointers({ targets: sharedTargets, skills })
const sharedPointer = fs.readFileSync('AGENTS.md', 'utf8')
for (const skill of skills) {
  const installedPath = `.codex/skills/${skill}/SKILL.md`
  assert.ok(sharedPointer.includes(`\`${installedPath}\``))
  assert.equal(fs.readFileSync(installedPath, 'utf8'), fs.readFileSync(path.join(skillSourceDir(), skill, 'SKILL.md'), 'utf8'))
}

const src = fs.readFileSync(path.join(skillSourceDir(), 'antislop-ui', 'SKILL.md'), 'utf8')
const dst = fs.readFileSync(path.join(process.cwd(), '.claude', 'skills', 'antislop-ui', 'SKILL.md'), 'utf8')
check('G antislop-ui SKILL.md identical', src === dst, true)

// antislop-pixel ships nested scripts/ and requirements.txt; verify recursive install preserves them.
const pxDir = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-px-'))
const prevDir = process.cwd()
try {
  process.chdir(pxDir)
  installSkills({ skills: [CORE, 'antislop-pixel'], targets: resolveTargets('project', ['claude']), overwrite: false })
  check('G antislop-pixel nested scripts copied', fs.existsSync(path.join(pxDir, '.claude', 'skills', 'antislop-pixel', 'scripts', 'doctor.py')), true)
  check('G antislop-pixel requirements copied', fs.existsSync(path.join(pxDir, '.claude', 'skills', 'antislop-pixel', 'requirements.txt')), true)
} finally {
  process.chdir(prevDir)
  fs.rmSync(pxDir, { recursive: true, force: true })
}

// The conflict prompt reports the release on disk from this file alone.
check('G installed version is stamped', installedVersion(targets[0].path), VERSION)
check('G no install means no version', installedVersion(path.join(process.cwd(), 'nowhere')), null)

updatePointers({ targets, skills })
const entry = fs.readFileSync(path.join(process.cwd(), 'CLAUDE.md'), 'utf8')
check('H blocks after a second run', (entry.match(/antislop:start/g) || []).length, 1)

// The entry file belongs to the author. Each fixture below used to be damaged.
const entryPath = path.join(process.cwd(), 'CLAUDE.md')
const write = (text) => fs.writeFileSync(entryPath, text)
const read = () => fs.readFileSync(entryPath, 'utf8')

write('# Mine\r\n\r\nNotes.\r\n')
updatePointers({ targets, skills })
check('I CRLF kept', read().includes('\r\n<!-- antislop:start -->'), true)
check('I bare LF count', (read().match(/(?<!\r)\n/g) || []).length, 0)

write('# Mine\n\n```md\n<!-- antislop:start -->\n<!-- antislop:end -->\n```\n')
updatePointers({ targets, skills })
check('I fenced example untouched', read().includes('```md\n<!-- antislop:start -->\n<!-- antislop:end -->\n```'), true)
check('I real block added beside it', (read().match(/antislop:start/g) || []).length, 2)

write('# Mine\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
const stable = read()
updatePointers({ targets, skills })
check('I orphan marker does not grow', read() === stable, true)
check('I orphan marker is gone', (read().match(/antislop:end/g) || []).length, 1)

// A fence left open at EOF is a typo, not a boundary: the block lands inside it and has
// to be found again, or every run appends another copy.
write('# Mine\n\nNotes:\n\n```bash\nnpm i\n')
updatePointers({ targets, skills })
const fenced = read()
updatePointers({ targets, skills })
updatePointers({ targets, skills })
check('J unclosed fence stable', read() === fenced, true)
check('J unclosed fence keeps code', read().includes('npm i'), true)
check('J unclosed fence one block', (read().match(/antislop:start/g) || []).length, 1)

// An unclosed fence below a real block keeps its example markers and body untouched.
write('# Mine\n\n<!-- antislop:start -->\nold block\n<!-- antislop:end -->\n\n```md\n<!-- antislop:start -->\nKeep example.\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
check('J unclosed fence below real block keeps example', read().includes('```md\n<!-- antislop:start -->\nKeep example.\n<!-- antislop:end -->'), true)
check('J unclosed fence below real block replaces real block', read().includes('old block'), false)
check('J unclosed fence below real block keeps two starts', (read().match(/antislop:start/g) || []).length, 2)
const afterUnclosedBelow = read()
updatePointers({ targets, skills })
check('J unclosed fence below real block is idempotent', read() === afterUnclosedBelow, true)

// Indented code examples keep their bodies intact even with an antislop header.
for (const [label, indent] of [['four-space', '    '], ['tab', '\t']]) {
  write(`# Mine\n\n<!-- antislop:start -->\nold block\n<!-- antislop:end -->\n\n${indent}<!-- antislop:start -->\n${indent}## antislop\n${indent}Keep ${label} example.\n${indent}<!-- antislop:end -->\n`)
  updatePointers({ targets, skills })
  check(`J ${label} indented example keeps body`, read().includes(`Keep ${label} example.`), true)
  check(`J ${label} indented example replaces real block`, read().includes('old block'), false)
  const afterIndented = read()
  updatePointers({ targets, skills })
  check(`J ${label} indented example is idempotent`, read() === afterIndented, true)
}

// A mistyped end marker is the author's text, so the block is appended, not swapped in.
write('# Mine\n\n<!-- antislop:start -->\nold\n<!-- antislop:End -->\n\n## Notes\nKeep this line.\n')
updatePointers({ targets, skills })
check('J mistyped end keeps the tail', read().includes('Keep this line.'), true)
check('J mistyped end one block', (read().match(/antislop:start/g) || []).length, 1)

// An unclosed start above a real block must not swallow the author's text between them.
write('# Mine\n\n<!-- antislop:start -->\n\n## Notes\nKeep this line.\n\n<!-- antislop:start -->\nold block\n<!-- antislop:end -->\n\n## Footer\nKeep footer.\n')
updatePointers({ targets, skills })
check('J orphan start before real block keeps notes', read().includes('## Notes\nKeep this line.'), true)
check('J orphan start before real block keeps footer', read().includes('## Footer\nKeep footer.'), true)
check('J orphan start before real block replaces old block', read().includes('old block'), false)
check('J orphan start before real block settles to one', (read().match(/antislop:start/g) || []).length, 1)
const afterOrphanStart = read()
updatePointers({ targets, skills })
check('J orphan start before real block is idempotent', read() === afterOrphanStart, true)

// Multiple orphan markers above a real block keep all author prose intact.
write('# Mine\n<!-- antislop:end -->\nKeep A.\n<!-- antislop:start -->\nKeep B.\n<!-- antislop:start -->\nKeep C.\n<!-- antislop:start -->\nold block\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
check('J multiple orphans before real block keep prose', ['Keep A.', 'Keep B.', 'Keep C.'].every((s) => read().includes(s)), true)
check('J multiple orphans before real block replace old block', read().includes('old block'), false)
check('J multiple orphans before real block settle to one', (read().match(/antislop:start/g) || []).length, 1)

// A longer fence run is not closed by a shorter one inside the example.
write('# Mine\n\n````md\n```md\n<!-- antislop:start -->\n<!-- antislop:end -->\n```\n````\n')
updatePointers({ targets, skills })
check('J four-backtick example untouched', read().includes('````md\n```md\n<!-- antislop:start -->'), true)

// A fence-like line with trailing text is code, not a closing fence.
for (const fence of ['```', '~~~']) {
  const example = `${fence}md\n${fence}js\n<!-- antislop:start -->\nKeep this example.\n<!-- antislop:end -->\n${fence}`
  write(`# Mine\n\n${example}\n`)
  updatePointers({ targets, skills })
  check(`J ${fence} with info string keeps the example`, read().includes(example), true)
  check(`J ${fence} real block added outside the example`, (read().match(/antislop:start/g) || []).length, 2)
  const first = read()
  updatePointers({ targets, skills })
  check(`J ${fence} example stays intact on reinstall`, read() === first, true)
}

// A stray end marker below the block is ours too, and must not survive.
write('# Mine\n<!-- antislop:start -->\nold\n<!-- antislop:end -->\nTail text\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
check('J stray end below cleared', (read().match(/antislop:end/g) || []).length, 1)
check('J text below the block kept', read().includes('Tail text'), true)

// Dominant line ending wins, so two CRLF lines do not flip a mostly-LF file.
write('# Mine\n' + 'line\n'.repeat(10) + 'a\r\nb\r\n')
updatePointers({ targets, skills })
check('J mostly-LF stays LF', (read().match(/\r\n/g) || []).length, 0)

// A second marker pair leaves a stray start behind unless every marker line is cleared.
write('# Mine\n<!-- antislop:start -->\nX\n<!-- antislop:end -->\nKeep this too.\n<!-- antislop:start -->\nY\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
check('J duplicate pair settles to one', (read().match(/antislop:start/g) || []).length, 1)
check('J duplicate pair keeps text', read().includes('Keep this too.'), true)

// Duplicate antislop pointer blocks drop stale bodies and collapse one blank seam.
write('# Mine\n\n<!-- antislop:start -->\n## antislop\nold one\n<!-- antislop:end -->\n\nKeep middle.\n\n<!-- antislop:start -->\n## antislop\nold two\n<!-- antislop:end -->\n\nKeep footer.\n')
updatePointers({ targets, skills })
check('J duplicate managed pair keeps prose and seam', read().includes('Keep middle.\n\nKeep footer.'), true)
check('J duplicate managed pair drops stale bodies', !read().includes('old one') && !read().includes('old two'), true)
const afterDupPair = read()
updatePointers({ targets, skills })
check('J duplicate managed pair is idempotent', read() === afterDupPair, true)

// An orphan start between two real pointer blocks keeps prose after it and drops both stale blocks.
write('# Mine\n<!-- antislop:start -->\n## antislop\nold one\n<!-- antislop:end -->\nKeep A.\n<!-- antislop:start -->\nKeep B.\n<!-- antislop:start -->\n## antislop\nold two\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
check('J combined orphan and duplicate keeps prose', ['Keep A.', 'Keep B.'].every((s) => read().includes(s)), true)
check('J combined orphan and duplicate drops both old blocks', !read().includes('old one') && !read().includes('old two'), true)
check('J combined orphan and duplicate settles to one', (read().match(/antislop:start/g) || []).length, 1)

// Non-antislop paths and indented code bodies inside duplicate markers keep their bodies.
write('# Mine\n<!-- antislop:start -->\n## antislop\nold one\n<!-- antislop:end -->\n<!-- antislop:start -->\n@skills/not-antislop/SKILL.md\n<!-- antislop:end -->\n<!-- antislop:start -->\n    ## antislop\n    Keep indented body.\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
check('J duplicate non-antislop path keeps body', read().includes('@skills/not-antislop/SKILL.md'), true)
check('J duplicate indented header keeps body', read().includes('Keep indented body.'), true)

// Leading inline backtick code spans do not open a fence (CommonMark 4.5).
write('# Mine\n\n```antislop```\n\n<!-- antislop:start -->\n## antislop\nold one\n<!-- antislop:end -->\n\nKeep middle.\n\n<!-- antislop:start -->\n## antislop\nold two\n<!-- antislop:end -->\n')
updatePointers({ targets, skills })
check('J inline backtick span keeps prose', read().includes('```antislop```') && read().includes('Keep middle.'), true)
check('J inline backtick span drops duplicate block', !read().includes('old one') && !read().includes('old two'), true)
check('J inline backtick span settles to one block', (read().match(/antislop:start/g) || []).length, 1)

// Four-space and tab indented fence-like lines are indented code, not fences.
for (const [label, indent] of [['four-space', '    '], ['tab', '\t']]) {
  write(`# Mine\n\n<!-- antislop:start -->\n## antislop\nold one\n<!-- antislop:end -->\n\n${indent}\`\`\`md\n${indent}snippet\n\n<!-- antislop:start -->\n## antislop\nold two\n<!-- antislop:end -->\n`)
  updatePointers({ targets, skills })
  check(`J ${label} indented fence line keeps snippet`, read().includes(`${indent}\`\`\`md\n${indent}snippet`), true)
  check(`J ${label} indented fence line drops duplicate block`, !read().includes('old one') && !read().includes('old two'), true)
  check(`J ${label} indented fence line settles to one block`, (read().match(/antislop:start/g) || []).length, 1)
}

// A closing fence indented by four spaces stays inside the open fence.
const indentedCloseExample = '```md\n    ```\n<!-- antislop:start -->\nKeep fenced example.\n<!-- antislop:end -->\n```'
write(`# Mine\n\n${indentedCloseExample}\n`)
updatePointers({ targets, skills })
check('J four-space closing fence keeps example intact', read().includes(indentedCloseExample), true)
check('J four-space closing fence adds real block outside', (read().match(/antislop:start/g) || []).length, 2)

// --update replaces what is already on disk, keeps each folder's skill selection, and
// names the release it replaced. The scope list keeps a test out of the home directory.
const present = resolveTargets('project').filter((t) => fs.existsSync(path.join(t.path, CORE)))
check('K update finds the installed folders', present.length > 0, true)
const upd = updateAll({ locations: ['project'] })
check('K update reports every folder it found', upd.results.length, present.length)
check('K update lands on this release', upd.results.every((r) => r.to === VERSION), true)
check('K update keeps the skill selection', upd.results.every((r) => r.skills.includes(CORE)), true)
check('K update writes a pointer', upd.pointers.length > 0, true)
check('K pointer carries the update line', fs.readFileSync(path.join(process.cwd(), 'AGENTS.md'), 'utf8').includes('antislop-ai --update'), true)
const again = updateAll({ locations: ['project'] })
check('K update is repeatable', again.results.map((r) => r.from), upd.results.map((r) => r.to))

// A clean directory has nothing to replace, and saying so is the whole answer.
const clean = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-clean-'))
const here = process.cwd()
process.chdir(clean)
check('K update says nothing when nothing is installed', updateAll({ locations: ['project'] }).results.length, 0)
check('K update writes no pointer when nothing is installed', updateAll({ locations: ['project'] }).pointers.length, 0)
process.chdir(here)
fs.rmSync(clean, { recursive: true, force: true })

// --update can combine folders with different extras. Every pointer must resolve,
// and a separate entry file must not list another agent's unavailable extras.
const mixed = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-mixed-'))
try {
  process.chdir(mixed)
  installSkills({ skills: [CORE], targets: resolveTargets('project', ['codex']), overwrite: false })
  installSkills({ skills: [CORE, 'antislop-ui'], targets: resolveTargets('project', ['opencode']), overwrite: false })
  installSkills({ skills: [CORE, 'antislop-copywriting'], targets: resolveTargets('project', ['claude']), overwrite: false })
  updateAll({ locations: ['project'] })
  const shared = fs.readFileSync('AGENTS.md', 'utf8')
  const separate = fs.readFileSync('CLAUDE.md', 'utf8')
  assert.ok(shared.includes('`.codex/skills/antislop/SKILL.md`'))
  assert.ok(shared.includes('`.opencode/skills/antislop-ui/SKILL.md`'))
  assert.equal(shared.includes('antislop-copywriting'), false)
  assert.ok(separate.includes('`.claude/skills/antislop-copywriting/SKILL.md`'))
  assert.equal(separate.includes('antislop-ui'), false)
  for (const pointer of [shared, separate]) {
    for (const match of pointer.matchAll(/`([^`]+\/SKILL\.md)`/g)) assert.ok(fs.existsSync(match[1]))
  }
  console.log('ok   K mixed selections retain valid per-skill paths and separate entry files')
} finally {
  process.chdir(here)
  fs.rmSync(mixed, { recursive: true, force: true })
}

// Adding a skill later or installing another agent on the same entry file must keep
// previously installed skills listed in that entry file without touching other entries.
const preserve = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-preserve-'))
try {
  process.chdir(preserve)
  const claudeTargets = resolveTargets('project', ['claude'])
  installSkills({ skills: [CORE, 'antislop-ui'], targets: claudeTargets, overwrite: false })
  updatePointers({ targets: claudeTargets, skills: [CORE, 'antislop-ui'] })
  installSkills({ skills: [CORE, 'antislop-human'], targets: claudeTargets, overwrite: false })
  updatePointers({ targets: claudeTargets, skills: [CORE, 'antislop-human'] })
  const claudePointer = fs.readFileSync('CLAUDE.md', 'utf8')
  check(
    'K incremental install keeps earlier skills in pointer',
    ['antislop', 'antislop-ui', 'antislop-human'].every((s) => claudePointer.includes(`\`.claude/skills/${s}/SKILL.md\``)),
    true
  )

  const shared = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-shared-'))
  try {
    process.chdir(shared)
    const opencodeTargets = resolveTargets('project', ['opencode'])
    const cTargets = resolveTargets('project', ['claude'])
    const codexTargets = resolveTargets('project', ['codex'])
    installSkills({ skills: [CORE, 'antislop-ui'], targets: opencodeTargets, overwrite: false })
    installSkills({ skills: [CORE, 'antislop-copywriting'], targets: cTargets, overwrite: false })
    installSkills({ skills: [CORE, 'antislop-code'], targets: codexTargets, overwrite: false })
    const touched = updatePointers({ targets: codexTargets, skills: [CORE, 'antislop-code'] })
    const agentsPointer = fs.readFileSync('AGENTS.md', 'utf8')
    check('K shared-entry install only touches its own entry file', touched.map((p) => path.basename(p)), ['AGENTS.md'])
    check(
      'K shared-entry install preserves sibling agent skills',
      [
        agentsPointer.includes('`.codex/skills/antislop/SKILL.md`'),
        agentsPointer.includes('`.opencode/skills/antislop-ui/SKILL.md`'),
        agentsPointer.includes('`.codex/skills/antislop-code/SKILL.md`'),
        agentsPointer.includes('antislop-copywriting'),
      ],
      [true, true, true, false]
    )
  } finally {
    process.chdir(preserve)
    fs.rmSync(shared, { recursive: true, force: true })
  }
} finally {
  process.chdir(here)
  fs.rmSync(preserve, { recursive: true, force: true })
}

// A door dropped from the list stops being named after an install, and nothing else notices.
check(
  'K all nine plugin doors are probed',
  PLUGIN_DOORS.map((d) => d.id).sort(),
  ['antigravity', 'claude', 'cline', 'codex', 'cursor', 'hermes', 'kimi', 'omp', 'qoder']
)

// A door row without a command would print a blank line where the answer belongs.
check('K every plugin door names itself and its command', PLUGIN_DOORS.filter((d) => !d.id || !d.label || !d.update).map((d) => d.id), [])

// A store holding an old copy beside the new one used to report whichever folder listed
// first. The old copy is named to list first, so only a version sort reports 3.2.22.
// The home is the throwaway one smoke-test.mjs launched this worker with. Writing here
// outside that run would touch a real install, so refuse instead.
const fakeHome = os.homedir()
const inTmp = path.relative(fs.realpathSync(os.tmpdir()), fs.realpathSync(fakeHome))
if (inTmp.startsWith('..') || path.isAbsolute(inTmp)) {
  console.error(`refusing to write into ${fakeHome}: run this worker through smoke-test.mjs`)
  process.exit(1)
}
try {
  const copy = (dir, version) => {
    fs.mkdirSync(path.join(fakeHome, dir, 'skills', CORE), { recursive: true })
    fs.writeFileSync(path.join(fakeHome, dir, 'skills', CORE, 'VERSION'), version + '\n')
  }
  for (const [name, version] of [['aa-old', '3.2.9'], ['zz-new', '3.2.22']]) {
    copy(path.join('.kimi-code', 'plugins', 'managed', name), version)
    copy(path.join('.cline', 'plugins', '_installed', name, 'hash'), version)
    copy(path.join('.omp', 'plugins', name), version)
    fs.mkdirSync(path.join(fakeHome, '.codex', 'plugins', 'cache', 'anti-slop', CORE, version), { recursive: true })
  }
  // Qoder names a copy through its registry, so the door reads the registry, not the folder.
  const qoderCopy = path.join(fakeHome, '.qoder', 'plugins', 'cache', 'local', CORE, '3.2.22')
  copy(path.join('.qoder', 'plugins', 'cache', 'local', CORE, '3.2.22'), '3.2.22')
  fs.writeFileSync(
    path.join(fakeHome, '.qoder', 'plugins', 'installed_plugins_v2.json'),
    JSON.stringify({ version: 2, plugins: { [`${CORE}@local`]: [{ scope: 'user', installPath: qoderCopy, version: '3.2.22' }] } })
  )
  // Hermes clones the plugin into its home under the manifest name, one copy only.
  copy(path.join('.hermes', 'plugins', CORE), '3.2.22')
  check(
    'L plugin doors report the newest copy in a store',
    detectPluginDoors().map((d) => `${d.door.id} ${d.version}`).sort(),
    ['cline 3.2.22', 'codex 3.2.22', 'hermes 3.2.22', 'kimi 3.2.22', 'omp 3.2.22', 'qoder 3.2.22']
  )

  // Qoder's registry can list an older copy first and an entry that predates the
  // version field, so the VERSION file is the fallback and the newest known wins.
  const qoderRegistry = path.join(fakeHome, '.qoder', 'plugins', 'installed_plugins_v2.json')
  const qoderOld = path.join(fakeHome, '.qoder', 'plugins', 'cache', 'local', CORE, '3.2.9')
  copy(path.join('.qoder', 'plugins', 'cache', 'local', CORE, '3.2.9'), '3.2.9')
  fs.writeFileSync(
    qoderRegistry,
    JSON.stringify({ version: 2, plugins: { [`${CORE}@local`]: [
      { scope: 'user', installPath: qoderOld, version: '3.2.9' },
      { scope: 'user', installPath: qoderCopy },
    ] } })
  )
  check('L qoder door falls back to the VERSION file and names the newest', detectPluginDoors().find((d) => d.door.id === 'qoder')?.version, '3.2.22')

  // A marketplace install lands under another registry key, and another plugin's
  // entry must not be read as ours however new it is.
  const qoderMarket = path.join(fakeHome, '.qoder', 'plugins', 'cache', 'qoder-marketplace', CORE, '3.2.23')
  copy(path.join('.qoder', 'plugins', 'cache', 'qoder-marketplace', CORE, '3.2.23'), '3.2.23')
  fs.writeFileSync(
    qoderRegistry,
    JSON.stringify({ version: 2, plugins: {
      [`${CORE}@local`]: [{ scope: 'user', installPath: qoderCopy, version: '3.2.22' }],
      [`${CORE}@qoder-marketplace`]: [{ scope: 'user', installPath: qoderMarket, version: '3.2.23' }],
      'unrelated@local': [{ scope: 'user', installPath: qoderMarket, version: '9.9.9' }],
    } })
  )
  check('L qoder door reads marketplace installs and ignores other plugins', detectPluginDoors().find((d) => d.door.id === 'qoder')?.version, '3.2.23')

  // A corrupt registry is a silent miss, not a crash that takes the other doors down.
  fs.writeFileSync(qoderRegistry, '{not json')
  check('L qoder door stays silent on a corrupt registry', detectPluginDoors().some((d) => d.door.id === 'qoder'), false)

  // Claude Code keeps an array of installs per plugin ID, so pick the newest known copy.
  const claudeRegistry = path.join(fakeHome, '.claude', 'plugins', 'installed_plugins.json')
  const claudeOld = path.join(fakeHome, '.claude', 'plugins', 'cache', 'anti-slop', CORE, '3.2.9')
  const claudeNew = path.join(fakeHome, '.claude', 'plugins', 'cache', 'anti-slop', CORE, '3.2.22')
  copy(path.join('.claude', 'plugins', 'cache', 'anti-slop', CORE, '3.2.9'), '3.2.9')
  copy(path.join('.claude', 'plugins', 'cache', 'anti-slop', CORE, '3.2.22'), '3.2.22')
  fs.writeFileSync(
    claudeRegistry,
    JSON.stringify({ version: 2, plugins: { 'antislop@anti-slop': [
      { scope: 'project', installPath: claudeOld, version: '3.2.9' },
      { scope: 'user', installPath: claudeNew },
    ] } })
  )
  const claudeFound = detectPluginDoors().find((d) => d.door.id === 'claude')
  check('L claude door falls back to VERSION and picks the newest copy', [claudeFound?.version, claudeFound?.path], ['3.2.22', claudeNew])
  fs.writeFileSync(claudeRegistry, '{not json')
  check('L claude door stays silent on a corrupt registry', detectPluginDoors().some((d) => d.door.id === 'claude'), false)
  fs.rmSync(claudeRegistry, { force: true })

  // Run from home, --update must treat it as the global scope only.
  installSkills({ skills: [CORE], targets: resolveTargets('global', ['claude']), overwrite: false })
  process.chdir(fakeHome)
  check('L update from home touches each folder once', updateAll().results.map((r) => r.location), ['global'])
  check('L update from home writes no pointer', fs.existsSync(path.join(fakeHome, 'CLAUDE.md')), false)
  check('L install from home writes no pointer', updatePointers({ targets: resolveTargets('project', ['claude']), skills: [CORE] }), [])
} finally {
  process.chdir(here)
}

if (failures.length > 0) {
  console.error(`\n${failures.length} check(s) failed: ${failures.join(', ')}`)
  process.exit(1)
}
console.log('\nall checks passed')
