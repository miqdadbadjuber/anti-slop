#!/usr/bin/env node
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

const repoRoot = path.join(path.dirname(fileURLToPath(import.meta.url)), '..')

// Copy tracked project files into a temp workspace so tests mutate real layouts safely.
function cloneFixture() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'antislop-repo-test-'))
  const skip = new Set(['.git', 'node_modules', 'assets', '__pycache__'])
  const copy = (src, dest) => {
    fs.mkdirSync(dest, { recursive: true })
    for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
      if (skip.has(entry.name)) continue
      const from = path.join(src, entry.name)
      const to = path.join(dest, entry.name)
      const rel = path.relative(repoRoot, from).split(path.sep).join('/')
      if (rel === 'cli/skills' || rel === 'cli/README.md' || rel === 'cli/LICENSE') continue
      if (entry.isDirectory()) copy(from, to)
      else fs.copyFileSync(from, to)
    }
  }
  copy(repoRoot, tmp)
  // Keep asset paths present as empty placeholders so manifestPaths and docLinks still resolve.
  for (const rel of [
    'assets/profile.png',
    'assets/antislop-banner.png',
    'assets/antislop-banner-light.png',
    'assets/compare/ui/without.webp',
    'assets/compare/ui/w-all.webp',
    'assets/compare/ui/w-antislop.webp',
    'assets/compare/ui/w-design.webp',
    'assets/compare/copywriting/before.png',
    'assets/compare/copywriting/after.png',
    'assets/compare/human/before.png',
    'assets/compare/human/after.png',
    'assets/compare/layoutmobile/before.png',
    'assets/compare/layoutmobile/after.png',
    'assets/compare/code/before.png',
    'assets/compare/code/after.png',
  ]) {
    const target = path.join(tmp, rel)
    fs.mkdirSync(path.dirname(target), { recursive: true })
    fs.writeFileSync(target, '')
  }
  return tmp
}

function withFixture(fn) {
  const tmp = cloneFixture()
  try {
    return fn(tmp)
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true })
  }
}

test('bump-version rejects invalid version formats', async () => {
  const { bumpVersion } = await import('./bump-version.mjs')
  withFixture((tmp) => {
    for (const bad of ['', 'v4.2.0', '4.2', '4.2.0-rc.1', '4.2.x']) {
      assert.throws(() => bumpVersion(bad, { root: tmp, sync: false }), /X\.Y\.Z/)
    }
  })
})

test('bump-version dry-run reports changes without modifying files', async () => {
  const { bumpVersion } = await import('./bump-version.mjs')
  withFixture((tmp) => {
    const before = fs.readFileSync(path.join(tmp, 'cli/package.json'), 'utf8')
    const result = bumpVersion('4.2.0', { root: tmp, dryRun: true, sync: false })
    assert.equal(result.to, '4.2.0')
    assert.equal(result.updated.length, 15)
    assert.equal(fs.readFileSync(path.join(tmp, 'cli/package.json'), 'utf8'), before)
  })
})

test('bump-version updates all 15 version files, preserves formatting, and keeps deps untouched', async () => {
  const { bumpVersion } = await import('./bump-version.mjs')
  const { createChecks } = await import('./check-repo.mjs')
  withFixture((tmp) => {
    // Convert one manifest to CRLF to verify line endings survive the bump.
    const pkgPath = path.join(tmp, 'package.json')
    fs.writeFileSync(pkgPath, fs.readFileSync(pkgPath, 'utf8').replace(/\r?\n/g, '\r\n'))

    const lockBefore = JSON.parse(fs.readFileSync(path.join(tmp, 'cli/package-lock.json'), 'utf8'))
    const depBefore = lockBefore.packages['node_modules/@clack/core'].version

    const result = bumpVersion('4.2.0', { root: tmp, sync: false })
    assert.equal(result.updated.length, 15)

    const checks = Object.fromEntries(createChecks(tmp))
    assert.deepEqual(checks['every manifest is valid JSON'](), [])
    assert.deepEqual(checks['the version agrees everywhere'](), [])

    const lockAfter = JSON.parse(fs.readFileSync(path.join(tmp, 'cli/package-lock.json'), 'utf8'))
    assert.equal(lockAfter.version, '4.2.0')
    assert.equal(lockAfter.packages[''].version, '4.2.0')
    assert.equal(lockAfter.packages['node_modules/@clack/core'].version, depBefore)

    // Inline arrays and CRLF line endings must stay intact.
    const pluginRaw = fs.readFileSync(path.join(tmp, 'plugin.json'), 'utf8')
    assert.match(pluginRaw, /"keywords": \["ai-slop"/)
    assert.ok(fs.readFileSync(pkgPath, 'utf8').includes('\r\n'))
  })
})

test('bump-version CLI prints usage on --help and fails cleanly on bad args', () => {
  const script = path.join(repoRoot, 'scripts', 'bump-version.mjs')
  const help = spawnSync(process.execPath, [script, '--help'], { encoding: 'utf8' })
  assert.equal(help.status, 0)
  assert.match(help.stdout, /Usage:/)

  const bad = spawnSync(process.execPath, [script, '--unknown'], { encoding: 'utf8' })
  assert.equal(bad.status, 1)
  assert.doesNotMatch(bad.stderr, /\n\s+at /)
})

test('bump-version syncs cli/skills when sync is enabled and stays atomic on error', async () => {
  const { bumpVersion } = await import('./bump-version.mjs')
  withFixture((tmp) => {
    // A broken target must fail before any file on disk is modified.
    const pkgBefore = fs.readFileSync(path.join(tmp, 'cli/package.json'), 'utf8')
    const bannerPath = path.join(tmp, 'cli/lib/banner.mjs')
    const bannerBefore = fs.readFileSync(bannerPath, 'utf8')
    fs.writeFileSync(bannerPath, 'export const banner = () => ""\n')
    assert.throws(() => bumpVersion('4.2.0', { root: tmp, sync: false }), /banner\.mjs/)
    assert.equal(fs.readFileSync(path.join(tmp, 'cli/package.json'), 'utf8'), pkgBefore)

    fs.writeFileSync(bannerPath, bannerBefore)
    bumpVersion('4.2.0', { root: tmp, sync: true })
    assert.equal(fs.readFileSync(path.join(tmp, 'cli/skills/antislop/VERSION'), 'utf8').trim(), '4.2.0')
    assert.match(
      fs.readFileSync(path.join(tmp, 'cli/skills/antislop-human/contrast-mcp.py'), 'utf8'),
      /SERVER_VERSION = "4\.2\.0"/
    )
  })
})

test('check-repo catches em dashes and undefined rules inside skills/*/references/*.md', async () => {
  const { createChecks } = await import('./check-repo.mjs')
  withFixture((tmp) => {
    const wcag = path.join(tmp, 'skills/antislop-human/references/WCAG.md')
    fs.appendFileSync(wcag, '\nAdded note \u2014 with an em dash.\n')
    const base = path.join(tmp, 'skills/antislop-ui/references/WEB-BASELINE.md')
    fs.appendFileSync(base, '\nSee R-99 for an invented rule.\n')

    const checks = Object.fromEntries(createChecks(tmp))
    assert.ok(checks['no em dash outside the R-02 carve-out']().some((m) => m.includes('WCAG.md')))
    assert.ok(checks['skills cite only rules that exist']().some((m) => m.includes('WEB-BASELINE.md') && m.includes('R-99')))
  })
})

test('check-repo resolves relative links in skills and references while ignoring code fences', async () => {
  const { createChecks } = await import('./check-repo.mjs')
  withFixture((tmp) => {
    const checks = Object.fromEntries(createChecks(tmp))
    assert.deepEqual(checks['every doc link resolves'](), [])

    const skill = path.join(tmp, 'skills/antislop-human/SKILL.md')
    fs.appendFileSync(skill, '\nSee [missing](references/MISSING.md).\n')
    const ref = path.join(tmp, 'skills/antislop-human/references/A11Y-PATTERNS.md')
    fs.appendFileSync(ref, '\nBack to [broken anchor](../SKILL.md#does-not-exist).\n')

    const problems = checks['every doc link resolves']()
    assert.ok(problems.some((m) => m.includes('references/MISSING.md')))
    assert.ok(problems.some((m) => m.includes('../SKILL.md#does-not-exist')))
  })
})

test('check-repo flags unlinked orphan reference files', async () => {
  const { createChecks } = await import('./check-repo.mjs')
  withFixture((tmp) => {
    const orphan = path.join(tmp, 'skills/antislop-ui/references/ORPHAN.md')
    fs.writeFileSync(orphan, '# Orphan\n\nNo skill links here.\n')

    const checks = Object.fromEntries(createChecks(tmp))
    const before = checks['every reference file is linked from its skill']()
    assert.ok(before.some((m) => m.includes('ORPHAN.md')))

    fs.appendFileSync(path.join(tmp, 'skills/antislop-ui/SKILL.md'), '\nSee [references/ORPHAN.md](references/ORPHAN.md).\n')
    assert.deepEqual(checks['every reference file is linked from its skill'](), [])
  })
})

test('check-repo enforces 24 KB skill budget and self-ratchets legacy caps', async () => {
  const { createChecks, SKILL_SIZE_LIMIT } = await import('./check-repo.mjs')
  withFixture((tmp) => {
    const checks = Object.fromEntries(createChecks(tmp))
    assert.deepEqual(checks['every SKILL.md fits its size budget'](), [])

    // Standard skill cannot cross 24 KB.
    const codeSkill = path.join(tmp, 'skills/antislop-code/SKILL.md')
    fs.writeFileSync(codeSkill, 'a'.repeat(SKILL_SIZE_LIMIT + 1))
    assert.ok(checks['every SKILL.md fits its size budget']().some((m) => m.includes('antislop-code/SKILL.md')))

    // Legacy capped skill cannot exceed its cap, and shrinking <= 24 KB forces removing its cap.
    const uiSkill = path.join(tmp, 'skills/antislop-ui/SKILL.md')
    fs.writeFileSync(uiSkill, 'b'.repeat(60000))
    assert.ok(checks['every SKILL.md fits its size budget']().some((m) => m.includes('antislop-ui/SKILL.md')))

    fs.writeFileSync(uiSkill, '---\nname: antislop-ui\ndescription: short\n---\n# antislop-ui\n')
    assert.ok(
      checks['every SKILL.md fits its size budget']().some(
        (m) => m.includes('antislop-ui/SKILL.md') && m.includes('LEGACY_SKILL_SIZE_CAPS')
      )
    )
  })
})

test('check-repo checks README and ROADMAP current release version agreement', async () => {
  const { bumpVersion } = await import('./bump-version.mjs')
  const { createChecks } = await import('./check-repo.mjs')
  withFixture((tmp) => {
    const checks = Object.fromEntries(createChecks(tmp))
    assert.deepEqual(checks['release docs match the current version'](), [])

    bumpVersion('4.2.0', { root: tmp, sync: false })
    const problems = checks['release docs match the current version']()
    assert.ok(problems.some((m) => m.includes('README.md')))
    assert.ok(problems.some((m) => m.includes('ROADMAP.md')))
  })
})
