#!/usr/bin/env node
/**
 * Bump the antislop release version across every version-bearing file in one step.
 *
 *   node scripts/bump-version.mjs <X.Y.Z> [--dry-run] [--no-sync]
 */
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const DEFAULT_ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')
const SEMVER_RE = /^\d+\.\d+\.\d+$/

export const VERSION_FILES = [
  'cli/package.json',
  'cli/package-lock.json',
  'package.json',
  '.claude-plugin/plugin.json',
  '.claude-plugin/marketplace.json',
  '.codex-plugin/plugin.json',
  '.cursor-plugin/plugin.json',
  '.qoder-plugin/plugin.json',
  '.omp-plugin/marketplace.json',
  '.kimi-plugin/plugin.json',
  'plugin.json',
  '.antigravity-plugin/plugin.json',
  'skills/antislop/VERSION',
  'cli/lib/banner.mjs',
  'skills/antislop-human/contrast-mcp.py',
]

function replaceOnce(text, pattern, replacement, label) {
  const matches = [...text.matchAll(new RegExp(pattern.source, pattern.flags.includes('g') ? pattern.flags : pattern.flags + 'g'))]
  if (matches.length !== 1) {
    throw new Error(`${label}: expected 1 version match, found ${matches.length}`)
  }
  return text.replace(pattern, replacement)
}

function updateJsonSingleVersion(rel, raw, next, getVersion) {
  const updated = replaceOnce(raw, /("version"\s*:\s*")\d+\.\d+\.\d+(")/, `$1${next}$2`, rel)
  const parsed = JSON.parse(updated)
  if (getVersion(parsed) !== next) {
    throw new Error(`${rel}: updated JSON version did not resolve to ${next}`)
  }
  return updated
}

// Walk balanced braces while skipping JSON string literals to bound a nested object.
function findObjectEnd(text, openBraceIdx, label) {
  let depth = 0
  let inString = false
  let escaped = false
  for (let i = openBraceIdx; i < text.length; i++) {
    const ch = text[i]
    if (inString) {
      if (escaped) escaped = false
      else if (ch === '\\') escaped = true
      else if (ch === '"') inString = false
      continue
    }
    if (ch === '"') inString = true
    else if (ch === '{') depth += 1
    else if (ch === '}') {
      depth -= 1
      if (depth === 0) return i + 1
    }
  }
  throw new Error(`${label}: unterminated object`)
}

function updatePackageLock(rel, raw, next) {
  const before = JSON.parse(raw)
  const packagesIdx = raw.indexOf('"packages"')
  if (packagesIdx === -1) throw new Error(`${rel}: missing "packages" section`)

  // Update top-level version before "packages", then packages[""].version inside its own braces.
  const head = replaceOnce(raw.slice(0, packagesIdx), /("version"\s*:\s*")\d+\.\d+\.\d+(")/, `$1${next}$2`, `${rel} (root)`)
  const rest = raw.slice(packagesIdx)
  const rootPkg = rest.match(/[ \t]*"":\s*\{/)
  if (!rootPkg) throw new Error(`${rel}: missing packages[""] entry`)

  const rootStart = rootPkg.index
  const openBrace = rootStart + rootPkg[0].length - 1
  const rootEnd = findObjectEnd(rest, openBrace, `${rel} (packages "")`)
  const rootBlock = replaceOnce(rest.slice(rootStart, rootEnd), /("version"\s*:\s*")\d+\.\d+\.\d+(")/, `$1${next}$2`, `${rel} (packages "")`)

  const updated = head + rest.slice(0, rootStart) + rootBlock + rest.slice(rootEnd)
  const after = JSON.parse(updated)
  if (after.version !== next || after.packages?.['']?.version !== next) {
    throw new Error(`${rel}: updated lockfile versions did not resolve to ${next}`)
  }
  for (const [key, entry] of Object.entries(before.packages ?? {})) {
    if (key === '') continue
    if (after.packages?.[key]?.version !== entry?.version) {
      throw new Error(`${rel}: unexpectedly changed dependency version for ${key}`)
    }
  }
  if (JSON.stringify(after.packages?.['']?.dependencies) !== JSON.stringify(before.packages?.['']?.dependencies)) {
    throw new Error(`${rel}: unexpectedly changed root dependencies`)
  }
  return updated
}

function updateFileContent(rel, raw, next) {
  if (rel === 'cli/package-lock.json') return updatePackageLock(rel, raw, next)
  if (rel === '.claude-plugin/marketplace.json' || rel === '.omp-plugin/marketplace.json') {
    return updateJsonSingleVersion(rel, raw, next, (j) => j.plugins?.[0]?.version)
  }
  if (rel.endsWith('.json')) {
    return updateJsonSingleVersion(rel, raw, next, (j) => j.version)
  }
  if (rel === 'skills/antislop/VERSION') {
    const eol = raw.includes('\r\n') ? '\r\n' : '\n'
    return `${next}${eol}`
  }
  if (rel === 'cli/lib/banner.mjs') {
    return replaceOnce(raw, /(installer v)\d+\.\d+\.\d+/, `$1${next}`, rel)
  }
  if (rel === 'skills/antislop-human/contrast-mcp.py') {
    return replaceOnce(raw, /(SERVER_VERSION = ")\d+\.\d+\.\d+(")/, `$1${next}$2`, rel)
  }
  throw new Error(`Unsupported version target: ${rel}`)
}

const SYNC_OUTPUTS = [
  'skills/antislop/SKILL.md',
  'skills/antislop/references',
  'cli/skills',
  'cli/README.md',
  'cli/LICENSE',
]

// Snapshot sync-skills.mjs outputs before invoking it so a mid-sync failure rolls back cleanly.
function snapshotOutputs(root) {
  const backupDir = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-bump-backup-'))
  let entries
  try {
    entries = SYNC_OUTPUTS.map((rel, i) => {
      const full = path.join(root, rel)
      const existed = fs.existsSync(full)
      const backup = path.join(backupDir, String(i))
      if (existed) fs.cpSync(full, backup, { recursive: true })
      return { full, existed, backup }
    })
  } catch (err) {
    fs.rmSync(backupDir, { recursive: true, force: true })
    throw err
  }
  return {
    restore() {
      for (const e of entries) {
        try {
          fs.rmSync(e.full, { recursive: true, force: true })
          if (e.existed) fs.cpSync(e.backup, e.full, { recursive: true })
        } catch {}
      }
    },
    cleanup() {
      fs.rmSync(backupDir, { recursive: true, force: true })
    },
  }
}

export function bumpVersion(next, { root = DEFAULT_ROOT, dryRun = false, sync = true } = {}) {
  if (typeof next !== 'string' || !SEMVER_RE.test(next)) {
    throw new Error(`Invalid version ${JSON.stringify(next)}: expected X.Y.Z (for example 4.2.0)`)
  }

  const from = JSON.parse(fs.readFileSync(path.join(root, 'cli/package.json'), 'utf8')).version
  // Stage every update in memory first so a parse error never leaves a half-bumped tree.
  const planned = VERSION_FILES.map((rel) => {
    const full = path.join(root, rel)
    const raw = fs.readFileSync(full, 'utf8')
    const content = updateFileContent(rel, raw, next)
    return { rel, full, raw, content, changed: content !== raw }
  })

  let syncOutput = ''
  if (!dryRun) {
    const written = []
    const syncBackup = sync ? snapshotOutputs(root) : null
    try {
      for (const item of planned) {
        if (!item.changed) continue
        written.push(item)
        fs.writeFileSync(item.full, item.content, 'utf8')
      }
      if (sync) {
        const syncScript = path.join(root, 'cli', 'scripts', 'sync-skills.mjs')
        const res = spawnSync(process.execPath, [syncScript], { cwd: root, encoding: 'utf8' })
        if (res.error) throw res.error
        if (res.status !== 0) {
          const detail = (res.stderr || res.stdout || '').trim().split(/\r?\n/).find(Boolean)
          throw new Error(`cli/scripts/sync-skills.mjs failed${detail ? `: ${detail}` : ''}`)
        }
        syncOutput = (res.stdout || '').trim()
      }
    } catch (err) {
      // Restore version files and any partial sync-skills.mjs outputs on failure.
      if (syncBackup) syncBackup.restore()
      for (const item of written) {
        try {
          fs.writeFileSync(item.full, item.raw, 'utf8')
        } catch {}
      }
      throw err
    } finally {
      if (syncBackup) syncBackup.cleanup()
    }
  }

  return {
    from,
    to: next,
    dryRun,
    syncOutput,
    updated: planned.map((p) => p.rel),
    changed: planned.filter((p) => p.changed).map((p) => p.rel),
  }
}

function usage() {
  return [
    'Usage: node scripts/bump-version.mjs <X.Y.Z> [--dry-run] [--no-sync]',
    '',
    'Bumps all 15 version-bearing files and runs cli/scripts/sync-skills.mjs.',
    '  --dry-run  Print the files that would be updated without writing anything.',
    '  --no-sync  Skip cli/scripts/sync-skills.mjs after updating version files.',
    '  --help     Show this help message.',
  ].join('\n')
}

function main(argv) {
  let dryRun = false
  let sync = true
  const positional = []

  for (const arg of argv) {
    if (arg === '--help' || arg === '-h') {
      console.log(usage())
      return 0
    }
    if (arg === '--dry-run') dryRun = true
    else if (arg === '--no-sync') sync = false
    else if (arg.startsWith('-')) throw new Error(`Unknown flag: ${arg}. Run with --help for usage.`)
    else positional.push(arg)
  }

  if (positional.length !== 1) {
    throw new Error('Expected one version argument (X.Y.Z). Run with --help for usage.')
  }

  const res = bumpVersion(positional[0], { dryRun, sync })
  const verb = dryRun ? 'Would bump' : 'Bumped'
  console.log(`${verb} ${res.from} -> ${res.to} across ${res.updated.length} files (${res.changed.length} changed).`)
  if (dryRun) {
    for (const f of res.changed) console.log(`  ${f}`)
  } else {
    if (res.syncOutput) console.log(res.syncOutput)
    console.log('Next: update the release summary in README.md and ROADMAP.md, then run `node scripts/check-repo.mjs`.')
  }
  return 0
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    process.exit(main(process.argv.slice(2)))
  } catch (err) {
    console.error(`bump-version: ${err.message}`)
    process.exit(1)
  }
}
