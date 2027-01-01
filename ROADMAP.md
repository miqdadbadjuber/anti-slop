# Roadmap

Release status, planned work, and full release history for antislop. See [README.md](README.md) for an overview and [GUIDE.md](GUIDE.md) for installation and usage.

## Current release

Latest version: [v4.1.11](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.11) (core filter and six additive skills). See the [release notes](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.11) for changes.

## Planned

Items below are listed by priority rather than tied to fixed version numbers, so maintenance and community fixes can ship at any time.

- **Smaller SKILL.md files via references/.** Move long example catalogues out of antislop, antislop-copywriting, and antislop-ui so each SKILL.md stays under the 24 KB agent loader limit while antislop.md remains complete.
- **Faster antislop-pixel runs.** Measure how browser reuse and cached reference measurements affect verification time across Screenshot, Live Link, and Screen Recording modes without relaxing gate thresholds.

## Release history

All 66 releases, newest first, linked to their [GitHub release notes](https://github.com/miqdadbadjuber/anti-slop/releases).

| Version | Summary |
|---------|---------|
| [v4.1.11](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.11) | CLI --help and strict arg checks, Linux XDG_CONFIG_HOME settings support, and repo guardrails. |
| [v4.1.10](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.10) | Community fixes (3 PRs): CLI pointer safety, pixel input validation, and browser/cache reuse. |
| [v4.1.9](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.9) | Add flex-row long string and narrow-screen data table patterns to antislop-layoutmobile. |
| [v4.1.8](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.8) | Add modal focus trap/restore and mobile input zoom/keyboard patterns to antislop-human. |
| [v4.1.7](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.7) | Antigravity always-on rule trigger, full plugin metadata, and all nine Python test suites in CI. |
| [v4.1.6](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.6) | Off-screen diff mask clamping, freeze relative URL/srcset resolution, and CLI pointer fixes. |
| [v4.1.5](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.5) | Live Link baseURI and per-state masks, measure/record --crop checks, and CI regression tests. |
| [v4.1.4](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.4) | Hermes plugin door via root plugin.json, Antigravity manifest moved to .antigravity-plugin/. |
| [v4.1.3](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.3) | Community maintenance (12 PRs): atomic overwrites, contrast MCP errors, and ten pixel fixes. |
| [v4.1.2](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.2) | Add Changelog Comments and Excuse Comments patterns to antislop-code (R-31). |
| [v4.1.1](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.1) | Add Nested Boxes and Placebo Controls UI patterns to core and antislop-ui (R-26). |
| [v4.1.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.1.0) | Scoped Delivery Gate (full vs bounded edits) and token-ready design.md with :root CSS tokens. |
| [v4.0.2](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.0.2) | Core scoped to UI, web, and copy tasks; antislop-ui pixel handoff; render.py URL support. |
| [v4.0.1](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.0.1) | antislop-pixel security fixes: offline CSS cache, WinRT OCR without PowerShell, safer states. |
| [v4.0.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v4.0.0) | Add antislop-pixel skill for reference website builds and measured design.md extraction. |
| [v3.2.33](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.33) | Community maintenance: CI matrix docs aligned, skill docs fixed, and 23 copywriting patterns. |
| [v3.2.32](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.32) | Qwen Code installer target (.qwen/skills, QWEN.md pointer, shared global .agents/skills). |
| [v3.2.31](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.31) | Qoder installer target, .qoder-plugin door, plugin copy detection, and door-list check. |
| [v3.2.30](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.30) | Kilo Code installer target, Scaffold Sidebar UI pattern, and @clack/prompts update. |
| [v3.2.29](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.29) | Muse Code added as ninth plugin door and installer target on shared .agents/skills. |
| [v3.2.28](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.28) | DeepSeek Harness added as eighth plugin door via a DSH bundle in antislop-ai. |
| [v3.2.27](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.27) | Contrast MCP rejects non-3/6-digit hex values instead of passing malformed alpha colors. |
| [v3.2.26](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.26) | Three copywriting patterns: temporal runway clichés, theatrical takeaways, list title case. |
| [v3.2.25](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.25) | Cleaner Node 20.12 error, home-folder pointer guard, and npm README/LICENSE packaging. |
| [v3.2.24](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.24) | Two Hard Gate rules: R-39 (accessible semantics/affordances) and R-40 (code performance). |
| [v3.2.23](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.23) | Plugin probes report newest copy, numeric Codex version sorting, and home --update guard. |
| [v3.2.22](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.22) | Installer probes all seven plugin doors (adding Kimi, Cline, Oh My Pi), and macOS CI. |
| [v3.2.21](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.21) | Contrast checker evaluates WCAG thresholds from the unrounded ratio before rounding. |
| [v3.2.20](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.20) | Opt-in saved usage-mode preference (--mode during/after) with per-session override. |
| [v3.2.19](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.19) | Community files, rewritten README and GUIDE, and generated skill pattern catalogue. |
| [v3.2.18](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.18) | Oh My Pi plugin door via .omp-plugin/marketplace.json, verified on a real install. |
| [v3.2.17](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.17) | Pi installer target and root package.json package door, verified on a real install. |
| [v3.2.16](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.16) | One-command --update across all skill folders and plugin-door detection for four stores. |
| [v3.2.15](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.15) | Amp installer target using shared .agents/skills (project) and ~/.config/agents/skills. |
| [v3.2.14](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.14) | Cline installer target (.cline/skills) and native plugin door. |
| [v3.2.13](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.13) | On-disk VERSION file for update comparisons and Markdown fence scanner fix. |
| [v3.2.12](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.12) | Kimi Code installer target on shared .agents/skills and .kimi-plugin manifest. |
| [v3.2.11](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.11) | Codex global path moved to ~/.agents/skills, shared-folder fix, and star history chart. |
| [v3.2.10](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.10) | GitHub Copilot installer target, deduplicated shared-folder copies, and R-02/R-37 scoping. |
| [v3.2.9](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.9) | Hermes project scope (.hermes/skills) and task-focused install documentation rewrite. |
| [v3.2.8](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.8) | Antigravity global path fix, safer entry-file pointer writer, and no-TTY installer guard. |
| [v3.2.7](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.7) | Three patterns (Two-State Layout, Over-Explained Comment, Status Dot), OpenCode, R-37. |
| [v3.2.6](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.6) | Five-PR community round: adaptive MCP launcher, safer pointer writes, CI checks, smoke test. |
| [v3.2.5](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.5) | Cursor plugin door (.cursor-plugin, .mdc rule) and Codex plugin app identity assets. |
| [v3.2.4](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.4) | R-35 tightened into a click-through smoke test requiring recorded evidence per element. |
| [v3.2.3](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.3) | Codex plugin door (.codex-plugin/plugin.json) and marketplace index pointing to skills/. |
| [v3.2.2](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.2) | Antigravity plugin door via root plugin.json and rules/antislop.md session pointer. |
| [v3.2.1](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.1) | Five UI slop patterns (bento grids, fake terminals, stripes, icons, demos) and extensions. |
| [v3.2.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.2.0) | Installer expanded to seven agents (adding OpenCode, Cursor, Gemini CLI, Hermes). |
| [v3.1.3](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.1.3) | Explicit DESIGN.md data-vs-instructions security boundary and SECURITY.md explainer. |
| [v3.1.2](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.1.2) | Installer prompts for target agent and creates missing folders; per-skill READMEs removed. |
| [v3.1.1](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.1.1) | Installer stops copying per-skill READMEs and wizard drops commands to clear Socket warning. |
| [v3.1.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.1.0) | Add antislop-code skill for AI-slop comments and ship per-skill READMEs. |
| [v3.0.2](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.0.2) | Per-agent pointer fix (#13), adaptive Python launcher, app UI and copy voice patterns. |
| [v3.0.1](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.0.1) | Snyk W012 fix (no runtime curl in packaged core), npm author set to antislop, docs cleanup. |
| [v3.0.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v3.0.0) | Packaged as Agent Skills, Claude Code plugin, antislop-ai CLI, contrast MCP tool, MIT license. |
| [v2.5.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.5.0) | Add antislop-layoutmobile skill (responsive reflow, mobile nav) and two copy patterns. |
| [v2.4.2](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.4.2) | Community fixes: skill checklist polarity corrected (#10) and documentation cleanup. |
| [v2.4.1](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.4.1) | Plain-English guide.md added, wizard URLs re-pinned, and first community bug fixes. |
| [v2.4.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.4.0) | Add antislop-human skill for contrast, keyboard, focus, states, and the contrast checker. |
| [v2.3.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.3.0) | Add antislop-copywriting skill with 26 AI-writing patterns across four sections. |
| [v2.2.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.2.0) | Core plus additive skill architecture, First-Run Install Wizard, and antislop-ui skill. |
| [v2.1.1](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.1.1) | English-only product: Indonesian mirrors removed and brand unified to lowercase antislop. |
| [v2.1.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.1.0) | Session usage modes (During / After) to guide new builds or audit existing work. |
| [v2.0.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v2.0.0) | Liveliness Toolkit, three rule tiers (Purpose-Gate), Design Read, 4-block gate, DESIGN.md. |
| [v1.0.0](https://github.com/miqdadbadjuber/anti-slop/releases/tag/v1.0.0) | Filter positioning, Craftsmanship Standard (C-1..C-5), R-33..R-36, Delivery Gate, ID mirror. |
