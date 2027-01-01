#!/usr/bin/env node
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { spawnSync } from 'node:child_process'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const worker = path.join(__dirname, 'smoke-worker.mjs')

function tree(dir, prefix = '') {
  const out = []
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      out.push(prefix + entry.name + '/')
      out.push(...tree(p, prefix + '  '))
    } else {
      out.push(prefix + entry.name)
    }
  }
  return out
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-smoke-'))

// Every child gets a throwaway home from launch: Bun's os.homedir() ignores a later HOME
// change, so the worker's global install and --update would write into the real home.
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-home-'))
const env = { ...process.env, HOME: home, USERPROFILE: home }
for (const k of ['KIMI_CODE_HOME', 'CLINE_DIR', 'XDG_DATA_HOME', 'XDG_CONFIG_HOME', 'HERMES_HOME']) delete env[k]

const result = spawnSync(process.execPath, [worker], { cwd: tmp, env, encoding: 'utf8' })
console.log('--- worker output ---')
console.log(result.stdout.trim())
if (result.status !== 0) console.error('worker stderr:', result.stderr)

console.log('\n--- files written to temp project ---')
console.log(tree(tmp).join('\n'))

for (const name of ['CLAUDE.md', 'AGENTS.md', 'GEMINI.md', 'QWEN.md']) {
  const entry = path.join(tmp, name)
  if (!fs.existsSync(entry)) continue
  console.log(`\n--- ${name} ---`)
  console.log(fs.readFileSync(entry, 'utf8'))
}

const coreSkill = path.join(tmp, '.claude', 'skills', 'antislop', 'SKILL.md')
const coreInstalled = fs.existsSync(coreSkill)
console.log('\ncore SKILL.md exists:', coreInstalled)

// Every failure is collected here and decided before cleanup, so a failing run
// still leaves a tidy temp dir behind.
const reasons = []
if (result.status !== 0) reasons.push(`worker exited ${result.status}`)
if (!coreInstalled) reasons.push('core SKILL.md was not installed')

// The wizard needs a terminal. With stdin closed it used to print its prompts, install
// nothing, and still exit 0, so callers saw success. It has to refuse and say why.
// Loading it needs the cli's dependencies, so a bare checkout reports a skip instead.
const cliDeps = fs.existsSync(path.join(__dirname, '..', 'node_modules', '@clack'))
if (cliDeps) {
  const invalidMode = spawnSync(process.execPath, [path.join(__dirname, '..', 'index.mjs'), '--mode', 'invalid'], {
    cwd: tmp,
    env,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  })
  const cleanError = /^antislop: /.test(invalidMode.stderr) && !/\n\s+at /.test(invalidMode.stderr)
  if (invalidMode.status !== 1 || !/Usage: antislop-ai --mode/.test(invalidMode.stderr) || !cleanError) {
    reasons.push('the mode command must exit 1 on one clean line, not a stack trace')
  }
  // --help answers without a terminal, and a mistyped flag is an error,
  // not a fall-through into the interactive installer.
  const runCli = (cliArgs) =>
    spawnSync(process.execPath, [path.join(__dirname, '..', 'index.mjs'), ...cliArgs], {
      cwd: tmp,
      env,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
    })
  const help = runCli(['--help'])
  if (help.status !== 0 || !/Usage: antislop-ai/.test(help.stdout)) {
    reasons.push('--help must print the usage and exit 0')
  }
  for (const badArgs of [['--updte'], ['extra'], ['--version', '--update'], ['--update', 'extra']]) {
    const bad = runCli(badArgs)
    if (bad.status !== 1 || !/unknown argument/.test(bad.stderr)) {
      reasons.push(`${badArgs.join(' ')} must exit 1 as an unknown argument`)
    }
  }
  const noTty = spawnSync(process.execPath, [path.join(__dirname, '..', 'index.mjs')], {
    cwd: tmp,
    env,
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', 'pipe'],
  })
  const refused = noTty.status === 1 && /needs a terminal/.test(noTty.stderr)
  console.log('no-terminal run: exit', noTty.status, '| refused:', refused)
  if (!refused) reasons.push(`a no-terminal run should exit 1 and say why, got exit ${noTty.status}`)

} else {
  console.log('no-terminal run: skipped, cli dependencies are not installed')
}

// cli/skills is a build artifact: prepublishOnly generates it, so a plain checkout has
// none and the plugin below would read a missing folder.
if (!fs.existsSync(path.join(__dirname, '..', 'skills'))) {
  const synced = spawnSync(process.execPath, [path.join(__dirname, 'sync-skills.mjs')], { encoding: 'utf8' })
  if (synced.status !== 0) reasons.push(`could not build cli/skills: ${synced.stderr.trim()}`)
}

// The DSH plugin reads the same folders, so a frontmatter edit can break it without
// any installer change. Load it the way DeepSeek Harness would.
try {
  const mod = await import(pathToFileURL(path.join(__dirname, '..', 'dsh', 'index.js')).href)
  let provider
  mod.apply({
    skills: {
      registerProvider: (make) => {
        provider = make()
      },
    },
  })
  const skills = await provider.list()
  const names = skills.map((s) => s.name).sort()
  const folders = fs
    .readdirSync(path.join(__dirname, '..', 'skills'), { withFileTypes: true })
    .filter((e) => e.isDirectory())
    .map((e) => e.name)
    .sort()
  if (JSON.stringify(names) !== JSON.stringify(folders)) {
    reasons.push(`the DSH plugin lists ${names.join(', ') || 'nothing'}`)
  }
  for (const skill of skills) {
    const body = await provider.get(skill)
    if (!body.content.startsWith('---')) reasons.push(`the DSH plugin read no body for ${skill.name}`)
  }
} catch (err) {
  reasons.push(`the DSH plugin failed: ${err.message}`)
}

fs.rmSync(tmp, { recursive: true, force: true })
fs.rmSync(home, { recursive: true, force: true })
console.log('\ncleaned up temp project.')

if (reasons.length > 0) {
  console.error('\nsmoke test failed: ' + reasons.join('; '))
  process.exit(1)
}
console.log('smoke test passed.')
