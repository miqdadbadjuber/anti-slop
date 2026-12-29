# Updating antislop

> Generated from `antislop.md` by `cli/scripts/sync-skills.mjs`. Linked from [SKILL.md](../SKILL.md).

## Already installed, and the user asks how to update

antislop never updates itself, and nothing announces a new release. Answer from the route the user installed with, and say which route you are assuming when you cannot tell. `npx antislop-ai --update` is the shortest path for the first two routes: it replaces every antislop folder it finds, at project and global scope, prints the release it replaced, and asks nothing.

- **The installer** (`npx antislop-ai`): run it again, answer as before, and pick **Overwrite them**. It prints the version already on disk next to the version it carries, so nothing has to be compared by hand. *Keep what is there* installs nothing.
- **The skills directory** (`npx skills add miqdadbadjuber/anti-slop`): run `npx skills update`, which asks which scope to update unless you pass `-p` or `-g`. An installer folder and a skills-directory folder hold the same files, so `--update` covers this route as well.
- **A plugin door**: each agent keeps its own copy, and `--update` cannot reach those. The installer names the command for any door it finds installed; without it, these are the nine:
  - **Claude Code**: `claude plugin update antislop@anti-slop`
  - **Antigravity**: `agy plugin install https://github.com/miqdadbadjuber/anti-slop`
  - **Codex**: `codex plugin marketplace upgrade anti-slop`
  - **Cursor**: `agent plugin marketplace update https://github.com/miqdadbadjuber/anti-slop`
  - **Kimi Code**: `/plugins install https://github.com/miqdadbadjuber/anti-slop`
  - **Cline**: `cline plugin install https://github.com/miqdadbadjuber/anti-slop.git --force`
  - **Oh My Pi**: `omp plugin marketplace update anti-slop` then `omp plugin upgrade antislop@anti-slop`
  - **Qoder**: import the newer release over antislop in **Settings > Plugins**
  - **Hermes**: `hermes plugins update antislop`. Hermes also applies plugin updates on its own unless `plugins.auto_apply` is off
- **The Pi package** (`pi install git:github.com/miqdadbadjuber/anti-slop`): run `pi update --extensions`. The declaration lives in Pi's settings file rather than in a folder, so `--update` cannot see it.
- **This file alone**: download it again and replace the copy.

The folder this skill sits in holds a `VERSION` file naming the release it came from, unless it was installed before that file shipped. The current release is on the repo's releases page.

Skills load when a session starts, so the session asking the question keeps the old rules either way. Say so, and tell the user to start a new one.
