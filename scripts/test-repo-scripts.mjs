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
  const skip = new Set(['.git', 'node_modules', 'assets', '__pycache__', 'docs', '.antislop-pixel'])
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
  // Mirror assets/ as empty placeholders so manifestPaths and docLinks resolve without copying binaries.
  const mirrorEmpty = (src, dest) => {
    fs.mkdirSync(dest, { recursive: true })
    for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
      const from = path.join(src, entry.name)
      const to = path.join(dest, entry.name)
      if (entry.isDirectory()) mirrorEmpty(from, to)
      else fs.writeFileSync(to, '')
    }
  }
  const assetsDir = path.join(repoRoot, 'assets')
  if (fs.existsSync(assetsDir)) mirrorEmpty(assetsDir, path.join(tmp, 'assets'))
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

test('bump-version CLI prints usage on --help, lists only changed files in --dry-run, and fails cleanly on bad args', () => {
  const script = path.join(repoRoot, 'scripts', 'bump-version.mjs')
  const current = JSON.parse(fs.readFileSync(path.join(repoRoot, 'cli/package.json'), 'utf8')).version

  const help = spawnSync(process.execPath, [script, '--help'], { encoding: 'utf8' })
  assert.equal(help.status, 0)
  assert.match(help.stdout, /Usage:/)

  const noop = spawnSync(process.execPath, [script, current, '--dry-run'], { encoding: 'utf8' })
  assert.equal(noop.status, 0)
  assert.match(noop.stdout, /\(0 changed\)/)
  assert.doesNotMatch(noop.stdout, /cli\/package\.json/)

  const bad = spawnSync(process.execPath, [script, '--unknown'], { encoding: 'utf8' })
  assert.equal(bad.status, 1)
  assert.doesNotMatch(bad.stderr, /\n\s+at /)
})

test('bump-version handles workspace sibling entries in package-lock.json before node_modules', async () => {
  const { bumpVersion } = await import('./bump-version.mjs')
  withFixture((tmp) => {
    const lockPath = path.join(tmp, 'cli/package-lock.json')
    const raw = fs.readFileSync(lockPath, 'utf8')
    // Insert a local workspace entry ahead of node_modules/ so boundary detection must parse braces.
    const withLocal = raw.replace(
      '    "node_modules/@clack/core": {',
      '    "packages/helper": {\n      "name": "helper",\n      "version": "1.0.0"\n    },\n    "node_modules/@clack/core": {'
    )
    assert.notEqual(withLocal, raw)
    fs.writeFileSync(lockPath, withLocal)

    bumpVersion('4.2.0', { root: tmp, sync: false })
    const after = JSON.parse(fs.readFileSync(lockPath, 'utf8'))
    assert.equal(after.version, '4.2.0')
    assert.equal(after.packages[''].version, '4.2.0')
    assert.equal(after.packages['packages/helper'].version, '1.0.0')
  })
})

test('bump-version syncs cli/skills and rolls back version files if sync fails', async () => {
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

    // A mid-sync failure after writing cli/skills and cli/README.md must roll back every output.
    const licensePath = path.join(tmp, 'LICENSE')
    const licenseBefore = fs.readFileSync(licensePath, 'utf8')
    fs.rmSync(licensePath)
    assert.throws(() => bumpVersion('4.2.0', { root: tmp, sync: true }), /sync-skills\.mjs failed/)
    assert.equal(fs.readFileSync(path.join(tmp, 'cli/package.json'), 'utf8'), pkgBefore)
    assert.equal(fs.readFileSync(bannerPath, 'utf8'), bannerBefore)
    assert.equal(fs.existsSync(path.join(tmp, 'cli/skills')), false)
    assert.equal(fs.existsSync(path.join(tmp, 'cli/README.md')), false)
    fs.writeFileSync(licensePath, licenseBefore)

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
    fs.appendFileSync(skill, '\n```inline``` and [missing](references/MISSING.md).\n')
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
    const copySkill = path.join(tmp, 'skills/antislop-copywriting/SKILL.md')
    fs.writeFileSync(copySkill, 'b'.repeat(60000))
    assert.ok(checks['every SKILL.md fits its size budget']().some((m) => m.includes('antislop-copywriting/SKILL.md')))

    fs.writeFileSync(copySkill, '---\nname: antislop-copywriting\ndescription: short\n---\n# antislop-copywriting\n')
    assert.ok(
      checks['every SKILL.md fits its size budget']().some(
        (m) => m.includes('antislop-copywriting/SKILL.md') && m.includes('LEGACY_SKILL_SIZE_CAPS')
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

    // A malformed release notes link must fail even when the headline version matches.
    const roadmapPath = path.join(tmp, 'ROADMAP.md')
    const roadmapBefore = fs.readFileSync(roadmapPath, 'utf8')
    fs.writeFileSync(roadmapPath, roadmapBefore.replace(/(\[release notes\]\([^)]*)\/tag\/(v\d+\.\d+\.\d+\))/, '$1/$2'))
    assert.ok(checks['release docs match the current version']().some((m) => m.includes('release notes')))
    fs.writeFileSync(roadmapPath, roadmapBefore)

    bumpVersion('4.2.0', { root: tmp, sync: false })
    const problems = checks['release docs match the current version']()
    assert.ok(problems.some((m) => m.includes('README.md')))
    assert.ok(problems.some((m) => m.includes('ROADMAP.md')))
  })
})

test('skill-index collects patterns from linked references/*.md in section order and ignores unlinked refs', async () => {
  const { buildIndex } = await import('./skill-index.mjs')
  withFixture((tmp) => {
    const refDir = path.join(tmp, 'skills/antislop-code/references')
    fs.mkdirSync(refDir, { recursive: true })
    fs.writeFileSync(
      path.join(refDir, 'EXTRA.md'),
      '# Extra\n\n## Comments That Add Nothing\n\n### Linked Pattern\n\n- **Tell:** linked pattern.\n'
    )
    fs.writeFileSync(
      path.join(refDir, 'MULTI.md'),
      '# Multi\n\n## Alpha\n\n### Alpha One\n\n- **The pattern:** alpha.\n\n## Beta\n\n### Beta One\n\n- **Tell:** beta.\n'
    )
    fs.writeFileSync(
      path.join(refDir, 'UNLINKED.md'),
      '# Unlinked\n\n## Hidden\n\n### Should Not Appear\n\n- **Tell:** hidden.\n'
    )

    const skillPath = path.join(tmp, 'skills/antislop-code/SKILL.md')
    fs.writeFileSync(
      skillPath,
      [
        '---',
        'name: antislop-code',
        'description: test',
        '---',
        '# antislop-code',
        '',
        '## Comments That Add Nothing',
        '',
        'See [references/EXTRA.md](references/EXTRA.md).',
        '',
        '## Alpha',
        '',
        'See [references/MULTI.md#alpha](references/MULTI.md#alpha).',
        '',
        '## Beta',
        '',
        'See [references/MULTI.md#beta](references/MULTI.md#beta).',
        '',
      ].join('\n')
    )

    const index = buildIndex(tmp)
    assert.match(index, /\| Comments That Add Nothing \| Linked Pattern \|/)
    assert.match(index, /\| Alpha \| Alpha One \|/)
    assert.match(index, /\| Beta \| Beta One \|/)
    assert.doesNotMatch(index, /Should Not Appear/)
    assert.ok(index.indexOf('| Alpha |') < index.indexOf('| Beta |'))
  })
})
