# The antislop guide

antislop is a set of rules and optional skills for the AI assistant you already use. It helps prevent generic UI, copy, and code comments.

Use this guide to choose an installation route and follow its install, update, or removal steps. If you are new to antislop, start with [What is antislop?](#what-is-antislop). If you already know what you need, jump to [Choose an installation route](#choose-an-installation-route).

## Table of Contents

- [About antislop](#what-is-antislop)
  - [What is slop?](#what-is-slop)
  - [What you can use it for](#what-you-can-use-it-for)
- [Install, update, and remove](#install-update-and-remove)
  - [Choose an installation route](#choose-an-installation-route)
  - [Before you start](#before-you-start)
  - [The installer](#the-installer)
  - [The skills directory](#the-skills-directory)
  - [Agent plugins](#agent-plugins)
    - [Claude Code plugin](#claude-code-plugin)
    - [Antigravity plugin](#antigravity-plugin)
    - [Codex plugin](#codex-plugin)
    - [Cursor plugin](#cursor-plugin)
    - [Kimi Code plugin](#kimi-code-plugin)
    - [Cline plugin](#cline-plugin)
    - [Oh My Pi plugin](#oh-my-pi-plugin)
    - [DeepSeek Harness plugin](#deepseek-harness-plugin)
    - [Muse Code plugin](#muse-code-plugin)
    - [Qoder plugin](#qoder-plugin)
    - [Hermes plugin](#hermes-plugin)
    - [AtomCode plugin](#atomcode-plugin)
  - [The Pi package](#the-pi-package)
  - [The single file](#the-single-file)
  - [On a phone](#on-a-phone)
- [Skills](#skills)
- [Reference](#reference)
  - [Which version do I have?](#which-version-do-i-have)
  - [Usage modes](#usage-modes)
  - [Where each agent reads antislop from](#where-each-agent-reads-antislop-from)
  - [What is a skill?](#what-is-a-skill)
  - [What antislop does not do](#what-antislop-does-not-do)
- [Troubleshooting](#something-is-wrong)
- [Where is this going?](#where-is-this-going)
- [Contributing](#contributing)

## What is antislop?

A rulebook the assistant reads when a task touches UI, web pages, user-facing copy, or code comments, plus optional skills that go deeper into one kind of work.

- **40 rules in three tiers.** Hard Gate rules are absolute. The other two ask whether a choice has a purpose, and reject technique that has none.
- **A Delivery Gate.** Before anything ships, the assistant runs a mandatory PASS/FAIL report you can check.
- **A Liveliness Toolkit.** Three dials and a Design Read, so the result comes out alive rather than merely clean.
- **Seven skills.** One core that loads for UI, copy, or code comment work, plus six that load only when a task needs them.
- **Two usage modes.** During guides the work as it is built. After audits work you already have and lists what to fix.

It is a filter, not a style guide: it never picks your colors, fonts, or layout. Direction stays yours, in a `DESIGN.md` you write or in what you tell the assistant.

## What is slop?

Slop is the default AI look and sound:

- The same color-fading banner at the top, the same rounded cards, the same "Unlock the power of..." headline.
- Text that sounds excited and says nothing.
- Pages that look fine in a screenshot but fail real people: text that blends into its background, keyboard-only users locked out.

If you have used AI to build a page or write a line of copy, you have seen slop. antislop exists to remove it.

## What you can use it for

Any AI output that can get sloppy benefits:

- Build a new page or app: layout, color, structure, animation.
- Write or rewrite copy: headlines, buttons, emails, and tone that do not sound AI-made.
- Keep the page usable by people: readable colors, keyboard use, clear focus, button states.
- Clean up code comments: remove the generic AI ones, keep the ones that matter.
- Check work you already have: it lists what to fix.

The core file covers all of it. Skills (see [What is a skill?](#what-is-a-skill)) go deeper into one concern when you want more.

## Install, update, and remove

Choose one route below. Each section explains how to install, update, and remove antislop with that route. The installer and skills directory copy files; plugins and the Pi package use their own managers; the single-file route works with any AI that can read text.

| Route | What it does | Works on |
|-------|--------------|----------|
| The installer | Copies the skill folders into your project or your home folder | Eighteen agents, no setup beyond a terminal |
| The skills directory | Copies the same folders using the skills.sh tool | The agents that directory supports |
| Twelve plugin doors | Loads antislop straight from this repository, nothing copied | Claude Code, Antigravity, Codex, Cursor, Qoder, Kimi Code, Cline, Oh My Pi, DeepSeek Harness, Muse Code, Hermes, AtomCode |
| The Pi package | Loads antislop through Pi's own package manager, nothing copied | Pi |
| The single file | One Markdown file you hand to any AI | Anything that reads text, including a phone |

The twelve plugin routes are listed individually below. Pick one route to avoid maintaining duplicate installations. Unless a route says otherwise, updates are manual.

After installing or updating, start a new agent session. Skills load when a session starts, so an open session continues using the version it already loaded.

### Choose an installation route

| If you want to... | Choose |
|-------------------|--------|
| Install for one project or across projects, with agent detection | [The installer](#the-installer) |
| Copy skill folders using the skills.sh tool | [The skills directory](#the-skills-directory) |
| Install through your agent's plugin manager | One of the [agent plugins](#agent-plugins) |
| Let Pi manage the package | [The Pi package](#the-pi-package) |
| Use antislop in a chat app or on a phone | [The single file](#the-single-file) |

The installer supports eighteen agents, including OpenCode, Amp, Gemini CLI, Hermes, GitHub Copilot, Kilo Code, Qoder, Qwen Code, and AtomCode. It is the only route here that detects installed agents. The skills directory copies the same folders without writing a session pointer. Plugin routes use the agent's own manager and load from this repository.

### Before you start

Most routes need a terminal, the window where you type commands instead of clicking. If you do not have one, or you cannot install software on this machine, go straight to [The single file](#the-single-file).

Here is how to open a terminal:

- Windows: press the Start button, type `powershell`, and open it.
- macOS: press Cmd and Space together, type `terminal`, and press Enter.
- Linux: open your terminal.

The installer and skills directory routes need Node.js 20.12 or newer. Check it by typing this and pressing Enter:

```bash
node -v
```

If you see `v20.12.0` or a higher number, such as `v22.11.0`, you are ready. An older version stops the installer before it starts, so update Node first. If you see an error instead, install Node from [nodejs.org](https://nodejs.org), then close and reopen the terminal.

### The installer

*Copies the skill folders into the folder you choose, and writes the pointer that reloads antislop every session.*

It covers eighteen agents and detects which ones you have.

#### Install

1. Go to your project folder. The terminal starts in your home folder, so tell it where your project is:

   ```bash
   cd ~/projects/my-site
   ```

   Use your real path. On Windows it might look like `cd C:\Users\You\projects\my-site`. If you would rather not type it, type `cd ` with a space after it and drag the folder into the terminal window, which fills the path in for you.

   Not sure it worked? Type `ls` (macOS and Linux) or `dir` (Windows) and press Enter. You should see your project's files.

2. Run the installer.

   ```bash
   npx antislop-ai
   ```

   The first run downloads antislop, so give it a few seconds.

3. Answer four questions. Use the arrow keys to move, Space to select, and Enter to confirm.

   - Extra skills to install. The core is already on and always included. Pick the extra skills that match your work, or pick none. See [What is a skill?](#what-is-a-skill) if you are not sure.
   - Install location. `This project` writes into the folder you are standing in and adds the pointer that reloads antislop in every session. `Everywhere` writes into your home folder and covers all your projects, with no pointer. Choose `This project` the first time.
   - Which agent(s). It pre-checks the agents it found in your project. Pick yours. If yours is not pre-checked, pick it anyway; the installer creates the folder.
   - Install N skill(s) now? Yes.

4. Check what it printed.

   ```
   ◇ Pointer written to AGENTS.md
   └ Installed 2 skill(s) into 1 agent folder(s).
   antislop is ready. The next agent session loads it.
   ```

5. Start a new agent session. antislop loads when a session starts, so the window you already have open will not see it. Close it and open it again.

   To confirm it is loaded, ask your agent something only the rules would answer, such as "what does antislop's R-02 say?" If it answers from the rules, you are done.

#### Update

The installer copies files, so your project holds a snapshot. There are two ways to replace it, and the first covers the skills directory route as well, because both write the same folders into the same places and nothing on disk records which one you used:

```bash
npx antislop-ai --update
```

It looks in the current project and in your home directory, replaces every antislop folder it finds, keeps the skill selection each folder was installed with, and prints the release it replaced next to the one it wrote. It asks nothing, so it is also the one to use in a script.

The second way is to run the install command again:

```bash
npx antislop-ai
```

Answer the questions exactly as you did the first time. When it reaches folders you already have, it prints what it found before asking anything:

```
▲ Already here: antislop 3.2.29. This installer carries 4.1.10.
```

Then it asks one extra question:

- `Overwrite them` replaces your copies with the version it just downloaded. This is the update.
- `Keep what is there` leaves your old files alone and installs nothing.

Pick `Overwrite them`. Nothing of yours is at risk: the installer only writes inside the skill folders it created, and its pointer block is replaced in place rather than added a second time, so running it ten times leaves one block and not ten. If you pick `Keep what is there` by mistake, nothing breaks; you are simply still on the old version, and the installer says so.

To see which version the installer would fetch before you run it:

```bash
npx antislop-ai --version
```

#### Remove

Two things to delete.

1. The skill folders it copied. Each looks like `antislop` or `antislop-something`, sitting inside your agent's skills folder (`.claude/skills/`, `.agents/skills/`, and so on; see [Where each agent reads antislop from](#where-each-agent-reads-antislop-from)). Delete only those folders.
2. The pointer block in your entry file. Open `AGENTS.md`, `CLAUDE.md`, or `GEMINI.md`, find the part between `<!-- antislop:start -->` and `<!-- antislop:end -->`, and delete it including those two marker lines. If that file holds nothing else, delete the file.

Nothing else was added to your project.

### The skills directory

*The same folders the installer writes, copied by skills.sh instead, and with no questions.*

[skills.sh](https://skills.sh/miqdadbadjuber/anti-slop) is an open directory of agent skills, and antislop is listed there. This route uses that directory's own tool.

#### Install

```bash
npx skills add miqdadbadjuber/anti-slop
```

Add `-g` for a global install, `--skill <name>` for one skill, or `--skill '*'` for every skill. Run `--list` first to see what is available.

What it does not do is write the pointer that reloads antislop every session. If you want that pointer as well, run `npx antislop-ai` afterwards, pick the same skills and the same agent, and choose `Keep what is there` when it says the folders already exist. That keeps the copies you already have and adds only the pointer.

#### Update

The directory's own tool updates what it installed:

```bash
npx skills update
```

It asks which scope to update. `-p` narrows that to this project, `-g` to the global copies, and `-y` skips the question.

`npx antislop-ai --update` covers this route too, for the reason given under [The installer](#the-installer).

#### Remove

```bash
npx skills remove
```

With no skill names it shows a selection menu, `--all` takes every skill it installed, and `-g` removes the global copies rather than the ones in this project.

This route writes the same folders the installer writes and no pointer, so removing them by hand works too: that is the first of the two steps listed under [The installer](#the-installer). There is no pointer block to remove.

### Agent plugins

Use the plugin route for the agent you run. Each plugin has its own install, update, and removal commands. These routes do not copy antislop into your project.

#### Claude Code plugin

*Loads antislop through Claude Code's own plugin system. Nothing is copied into your project.*

#### Install

In a Claude Code session, run these two:

```text
/plugin marketplace add https://github.com/miqdadbadjuber/anti-slop
/plugin install antislop@anti-slop
```

#### Update

Claude Code switches automatic updates off for third-party marketplaces, so this one is manual:

```bash
claude plugin update antislop@anti-slop
```

If you would rather it updated itself, open `/plugin`, go to Marketplaces, select `anti-slop`, and enable auto-update. Either way, Claude Code keeps its own copy of the plugin under `~/.claude/plugins/cache/`, so restart it or run `/reload-plugins` for the new version to take effect.

#### Remove

```text
/plugin uninstall antislop@anti-slop
```

Adding the marketplace and installing the plugin are two separate steps, so removing the plugin leaves the marketplace behind. `/plugin marketplace remove anti-slop` removes that too, and it also uninstalls any plugin that came from it.

#### Antigravity plugin

*Loads antislop through Antigravity's own plugin system. Nothing is copied into your project.*

#### Install

```bash
agy plugin install https://github.com/miqdadbadjuber/anti-slop
```

Its `rules/` component loads antislop in every session, so there is no pointer to write and nothing else to do.

#### Update

Antigravity has no plugin update command, so run the same install command again. It clones fresh and replaces the plugin folder:

```bash
agy plugin install https://github.com/miqdadbadjuber/anti-slop
```

#### Remove

```bash
agy plugin uninstall antislop
```

`agy plugin disable antislop` switches it off without deleting it. The plugin lives in `~/.gemini/config/plugins/antislop/`.

#### Codex plugin

*Loads antislop through Codex's own plugin system. Nothing is copied into your project.*

#### Install

```bash
codex plugin marketplace add miqdadbadjuber/anti-slop
codex plugin add antislop@anti-slop
```

#### Update

```bash
codex plugin marketplace upgrade anti-slop
```

That one command is both the marketplace refresh and the plugin update, because the plugin installs from a folder inside the same repository. There is no `codex plugin update`.

#### Remove

```bash
codex plugin remove antislop@anti-slop
```

#### Cursor plugin

*Loads antislop through Cursor's own plugin marketplace. Nothing is copied into your project.*

#### Install

Add the repository as a plugin marketplace with the Cursor Agent CLI:

```bash
agent plugin marketplace add https://github.com/miqdadbadjuber/anti-slop
```

Then, inside Cursor, open Customize in the sidebar, find antislop, and select Install, choosing project or user scope. From the dashboard, Dashboard → Plugins → Add Marketplace → Import from Repo does the same.

#### Update

Cursor indexes the marketplace on its own side, so a new version arrives when that index refreshes:

```bash
agent plugin marketplace update https://github.com/miqdadbadjuber/anti-slop
```

In the dashboard you can also enable Auto Refresh for the marketplace, or press Refresh by hand. Cursor re-indexes a marketplace at most once every ten minutes. If new plugins were added to the repo, re-importing the repository URL is what picks them up.

#### Remove

Cursor documents no plugin uninstall command, so remove the plugin from the Customize panel. To drop the marketplace as well:

```bash
agent plugin marketplace remove anti-slop
```

#### Kimi Code plugin

*Loads antislop through Kimi Code's own plugin system. Nothing is copied into your project.*

#### Install

In a Kimi Code session:

```text
/plugins install https://github.com/miqdadbadjuber/anti-slop
```

The URL resolves to the latest release. Plugin changes do not reach the session you ran the command in, so run `/reload` or `/new` afterwards. Kimi Code installs plugins per user, and has no project scope for them, so one install covers every project. Its `systemPromptPath` loads the antislop pointer in every session, so there is nothing else to do.

#### Update

Kimi Code has no plugin update command, so run the same install command again:

```text
/plugins install https://github.com/miqdadbadjuber/anti-slop
```

`/plugins` then Enter on the antislop row in the Installed tab does the same. Either way, run `/reload` or `/new` after it.

#### Remove

```text
/plugins remove antislop
```

It asks for confirmation. `/plugins disable antislop` switches it off without removing it. Removing only deletes the installation record, so the copy under `$KIMI_CODE_HOME/plugins/managed/antislop/` (default `~/.kimi-code/plugins/managed/antislop/`) stays on disk until you delete it.

#### Cline plugin

*Loads antislop through the Cline CLI's own plugin system. Nothing is copied into your project.*

#### Install

```bash
cline plugin install https://github.com/miqdadbadjuber/anti-slop.git
```

The plugin registers no tools and no hooks. Its whole payload is the `skills/` folder it bundles, which Cline discovers when the plugin is installed, so there is no pointer to write and nothing is copied into your project.

> **Before you pick this one.** Cline's own documentation limits plugins to the SDK, the CLI, and Kanban, and states that the feature does not apply to the VS Code and JetBrains extensions. So this door is for a Cline CLI install. If you run Cline inside an editor, use [The installer](#the-installer) instead: it writes the same skills into `.cline/skills/`, which both the CLI and the extensions read.

#### Update

Cline replaces an existing install only when you say so, so the update carries `--force`:

```bash
cline plugin install https://github.com/miqdadbadjuber/anti-slop.git --force
```

Without it, Cline keeps what is installed and tells you so.

#### Remove

Cline's documentation page covers only `cline plugin install`, but the CLI ships the other half:

```bash
cline plugin uninstall antislop
```

`remove` and `rm` are aliases, and `--cwd .` makes Cline search the project's `.cline/plugins/` before the global one. If your CLI does not have the command yet, delete the folder that holds antislop's `skills/` under `~/.cline/plugins/_installed/` instead; the folder name carries a source hash, so open it and check before deleting. Nothing was copied into your project, so either way that is the whole removal.

#### Oh My Pi plugin

*Loads antislop through Oh My Pi's own plugin system. Nothing is copied into your project.*

#### Install

Oh My Pi reads the catalog this repository keeps at `.omp-plugin/marketplace.json`, and it resolves the plugin's manifest from there: `.claude-plugin/plugin.json`, the same file the Claude Code door uses, is what points at the `skills/` folder. Add the marketplace once, then install the plugin:

```bash
omp plugin marketplace add miqdadbadjuber/anti-slop
omp plugin install antislop@anti-slop
```

Or from inside an active Oh My Pi session:

```text
/marketplace add miqdadbadjuber/anti-slop
/marketplace install antislop@anti-slop
```

#### Update

```bash
omp plugin marketplace update anti-slop
omp plugin upgrade antislop@anti-slop
```

#### Remove

```bash
omp plugin uninstall antislop@anti-slop
```

To drop the marketplace as well:

```bash
omp plugin marketplace remove anti-slop
```

#### DeepSeek Harness plugin

*Loads antislop through DeepSeek Harness's own plugin manager. Nothing is copied into your project.*

##### Install

Open **Plugins**, choose **Add plugin**, paste this package name, and select **Install**:

```text
antislop-ai
```

That is the desktop route, and the desktop app carries its own package manager, so there is nothing to install first.

From a terminal instead, name the profile you use. A CLI install needs pnpm on your PATH:

```bash
dsh plugin --profile desktop add antislop-ai
```

pnpm holds back a package published in the last 24 hours, so an install made on release day can land on the previous version. Name the version to take the newest one, for example `antislop-ai@4.1.10`.

The plugin registers all seven skills as bundled skills. A folder install of the same skill outranks it, so pick one route per agent.

##### Update

DeepSeek Harness lists an update when a newer `antislop-ai` is on npm, and the same 24-hour hold applies. If the button is not there, remove the plugin and add it again, naming the version:

```bash
dsh plugin --profile desktop remove antislop-ai
dsh plugin --profile desktop add antislop-ai@4.1.10
```

##### Remove

```bash
dsh plugin --profile desktop remove antislop-ai
```

In the desktop app, use the plugin menu on the Plugins page. Removing the bundle leaves a folder-based install alone.

#### Muse Code plugin

*Loads antislop through Muse Code's own plugin manager. Nothing is copied into your project.*

##### Install

Muse Code keeps its plugin system behind an opt-in flag, so set it first in the shell you use. Every command below needs that same shell. On macOS, Linux, or Git Bash:

```bash
export MUSE_EXPERIMENTAL_PLUGINS=1
```

On Windows, in PowerShell:

```powershell
$env:MUSE_EXPERIMENTAL_PLUGINS = "1"
```

Then add the marketplace and install the plugin:

```bash
muse plugins marketplace add anti-slop miqdadbadjuber/anti-slop
muse plugins install antislop@anti-slop
```

Skills load without another step. The contrast MCP server does not, so approve the plugin to enable it:

```bash
muse plugins approve antislop
```

The repository becomes a marketplace named `anti-slop`, and the plugin inside it is `antislop`. Muse Code labels this plugin system experimental, so a later release may change the flag or the commands.

##### Update

```bash
muse plugins marketplace update anti-slop
muse plugins update antislop
muse plugins approve antislop
```

A changed package resets the approval, so the last line is needed again after every update.

##### Remove

```bash
muse plugins remove antislop
```

To drop the marketplace as well:

```bash
muse plugins marketplace remove anti-slop
```

#### Qoder plugin

*Loads antislop through Qoder's own plugin system. Nothing is copied into your project.*

##### Install

Qoder imports a plugin from a local folder, so clone this repository first:

```bash
git clone https://github.com/miqdadbadjuber/anti-slop.git
```

Then open **Settings > Plugins** in Qoder, click **+ Create Plugin**, and choose the import-from-local-folder option. Point it at the folder you cloned. Qoder reads `.qoder-plugin/plugin.json`, which declares `skills/`, so all seven skills load from the plugin.

The plugin keeps its own copy under `~/.qoder/plugins/cache/`, so nothing is added to your project and there is no pointer to write.

Qoder's documentation also names the skills.sh tool as an install route for it:

```bash
npx skills add miqdadbadjuber/anti-slop -a qoder
```

Pick one route per agent. If you want the folders in your project or home directory instead, [The installer](#the-installer) writes `.qoder/skills/` and `~/.qoder/skills/`.

##### Update

Import the newer release over the installed plugin: pull the clone, then import the same folder again in **Settings > Plugins**. `npx antislop-ai --update` names the plugin copy it finds and prints this route's update line, but the plugin store is Qoder's to replace. Start a new session afterwards.

##### Remove

Open **Settings > Plugins**, find antislop, and remove it. That deletes the store copy. A folder install made with [The installer](#the-installer) is separate and stays until you delete `.qoder/skills/` or `~/.qoder/skills/`.

#### Hermes plugin

*Loads antislop through Hermes's own plugin manager. Nothing is copied into your project.*

##### Install

```bash
hermes plugins install miqdadbadjuber/anti-slop
hermes plugins enable antislop
```

Hermes reads the root `plugin.json`, an [Agent Plugins](https://agent-plugins.org/) 1.0.0 manifest, and loads the seven folders under `skills/`. A package in this format installs disabled, so the second command turns it on. The skills are named after the plugin: `antislop:antislop`, `antislop:antislop-ui`, and so on. Hermes lists them in its skill index, so they load by description like any other skill. Start a new session afterwards.

The clone lives in `~/.hermes/plugins/antislop/`. Pick one route per agent: if [The installer](#the-installer) already wrote `~/.hermes/skills/` or `.hermes/skills/`, remove those folders, or each skill loads twice under two names.

##### Update

Hermes updates plugins on its own: once a day it checks the repository and pulls a new release, and the next chat you open names what changed. To update now instead:

```bash
hermes plugins update antislop
```

`hermes plugins auto-update off` turns the unattended updates off. `npx antislop-ai --update` names the plugin copy it finds and prints this command, but the clone is Hermes's to replace.

##### Remove

```bash
hermes plugins remove antislop
```

#### AtomCode plugin

*Loads antislop through AtomCode's own plugin system. Nothing is copied into your project.*

##### Install

```bash
atomcode plugin marketplace add https://github.com/miqdadbadjuber/anti-slop
atomcode plugin install antislop@anti-slop
```

AtomCode reads the same `.claude-plugin/` files as the Claude Code door, so it needs no manifest of its own. The skills are named after the plugin: `antislop:antislop`, `antislop:antislop-ui`, and so on. Start a new session afterwards.

AtomCode takes skills, commands, and hooks from a plugin, so the contrast MCP server does not start on this route. The contrast script inside `antislop-human` is still there. No pointer is written either, so antislop loads by its description.

The clone lives in `~/.atomcode/plugins/marketplaces/anti-slop/`. Pick one route per agent: if [The installer](#the-installer) already wrote `.atomcode/skills/` or `~/.atomcode/skills/`, remove those antislop folders, or each skill loads twice under two names.

##### Update

AtomCode refreshes its marketplaces on its own, at most once a day, when its terminal UI starts. To update now instead:

```bash
atomcode plugin marketplace update anti-slop
```

That one command also updates the plugin, because AtomCode loads it from the marketplace clone. `npx antislop-ai --update` names the plugin copy it finds and prints this command, but the clone is AtomCode's to replace.

##### Remove

```bash
atomcode plugin uninstall antislop@anti-slop
atomcode plugin marketplace remove anti-slop
```

The order matters: AtomCode refuses to remove a marketplace while a plugin from it is installed.

### The Pi package

*Pi fetches and installs the skills itself, from the `pi` key in this repository's root `package.json`.*

It is the one route here that is not a plugin and not a folder copy.

#### Install

```bash
pi install git:github.com/miqdadbadjuber/anti-slop
```

That writes the package declaration to `~/.pi/agent/settings.json`, so it covers every project. Add `-l` to write it to this project's `.pi/settings.json` instead, where it covers this repository only.

> **Pi will ask you to trust the project.** Everything Pi loads out of a project is gated behind that decision, including the skills, and it has no command for granting it the way Hermes does. Pi asks on the first run; `/trust` saves your answer for later sessions, and `--approve` answers it once for an automated run. Context files are the exception, so `AGENTS.md` loads either way.

Pi also reads the shared `.agents/skills/` folder at both scopes, so the installer reaches it too. If you would rather not have Pi hold a package declaration of its own, that is the route to use.

#### Update

Let Pi reconcile what it has installed, which covers antislop and anything else you added:

```bash
pi update --extensions
```

Running the install command again works as well. Nothing is copied into your project by this route, so there is no folder to replace and no pointer to refresh. If you installed with `-l`, the declaration is in this project's `.pi/settings.json` and loads after project trust is granted.

#### Remove

```bash
pi remove git:github.com/miqdadbadjuber/anti-slop
```

That deletes the entry from Pi's `packages` list, in `~/.pi/agent/settings.json` or in this project's `.pi/settings.json` if you installed with `-l`. `pi list` shows what Pi still has configured. Nothing was copied into your project by this route, so that is the whole removal.

### The single file

*One Markdown file you hand to any AI. No terminal needed, and nothing installed.*

Use this when you have no terminal, or when your AI is a chat window you cannot run commands in. `antislop.md` is plain text, so any AI can read it.

#### Install

1. Download `antislop.md` once. Two ways:
   - From the browser: open the repository page [here](https://github.com/miqdadbadjuber/anti-slop), open `antislop.md`, and click the Download button.
   - From the terminal:

     ```bash
     curl -o antislop.md https://raw.githubusercontent.com/miqdadbadjuber/anti-slop/main/antislop.md
     ```

2. Give the file to your AI, then tell it what you want.

   If your AI works with files (Claude Code, Codex, Cursor, and similar), save the file in the same folder as your work. Not sure which folder? Ask your AI where to put it. If your AI is a chat window (ChatGPT on the web, and similar), open `antislop.md` in a text editor, copy everything, and paste it into the chat.

   Then say:

   > Read `antislop.md` and follow its install instructions. I want the UI and copywriting skill.

   If you pasted the contents instead of giving the file, say: "Follow the install instructions I pasted. I want the UI and copywriting skill." The AI follows the instructions and sets antislop up. Say "core only" to skip skills.

3. Answer the wizard's questions. It confirms which skills you want and asks when antislop should apply: while the AI is working (during), or after the work is done, to check it (after). Pick "during" for new work. With no saved preference, the agent keeps asking in every new session. To opt out, run `npx antislop-ai --mode during` (or `after`) if you have a terminal; `--mode ask` restores the question and `--mode` alone shows the setting. The shared setting lives in `~/.config/antislop/settings.json` on Linux and macOS, and `%APPDATA%\antislop\settings.json` on Windows, falling back to `~/.config` if `%APPDATA%` is unset. The skill announces the active mode and its source; an explicit mode requested in chat overrides the saved preference for that session.

#### Update

Download the file again and replace your copy. There is nothing else to update, since this route installs no folders.

#### Remove

Delete the `antislop.md` file you downloaded. If you attached it to a chat project instead of keeping it as a file, remove it from that project's reference material.

### On a phone

*The single file route, plus the one question a phone adds: how to hand the file to the app.*

The installer, the skills directory, and the plugin doors all need a terminal, so none of them runs on a phone. Updating and removing are the same as [The single file](#the-single-file).

- Claude Projects, ChatGPT Projects, and Gemini Gems all accept a file as reference material, and all three work on a phone. Download `antislop.md`, attach it to the project, and add a short instruction telling the AI to follow it. This is the simplest route and the one to try first. A file this size is far below every limit these products publish.
- Claude Skills is the second option, and the one that behaves most like a real install. Claude can take antislop as a skill, and skills run in the Claude apps. The upload screen is on the web, so do this part at a computer: turn on code execution under Settings and Capabilities, then go to Customize and add a skill. Each antislop skill is a folder holding a `SKILL.md`, so zip the folder with the folder itself at the top level and upload that. Upload the core (`antislop`) as well, because the other skills reference the core rules by number instead of repeating them.
- One honest difference. In a coding agent, antislop arrives as a skill, which is an instruction the agent is built to follow. In a chat app it arrives as reference material the AI is meant to follow. It is context, not a gate, and no chat app runs the Delivery Gate for you. The rules still do real work on tone and structure, but nothing enforces them.
- Do not try to install it from a terminal on a phone. Android has Termux and it can run Node, but it is officially experimental. On iOS there is no supported way at all.

## Skills

The core loads for UI, copy, or code comment work. The six skills load only when your task needs them. Here is what each one does, so you can see what you are getting before you install.

<!-- antislop:skills:start -->
### antislop

The core, loaded for UI, copy, or code comment work. All 40 rules and the Delivery Gate live here, so every matching task gets them whether or not you pick anything else. The six skills below add depth to it.

### antislop-ui

Load it when the AI builds or restyles anything you can see: color, layout, cards, buttons, motion. Sized media and load priority are built in.

| What it covers | The patterns it names |
|----------------|-----------------------|
| Visual & Color | Generic Blue-Purple Gradient, Excessive Glassmorphism, Excessive Border Radius, Overly Soft Shadows, Glow Everywhere, Background Grid, Dark Mode Default for No Reason, Too Many Colors in the Palette, Excessive Accent Color, Sterile Default |
| Layout & Components | Monotonous Template Layout, Copy-Paste Feature Cards, Nested Boxes, Bento Grid, Uniform Spacing, "How It Works" Always 3 Steps, "Trusted By" Logo Bar, "Most Popular" Pricing Card, Demo Without a Product, 4-Column Template Footer, Uniform Section Rhythm |
| Decorative Elements | Generic AI Icons, Lucide Icons, Emoji as Decoration, Small Arrows on Every Button, Colored Left Stripe, AI Capsule Badges, Eyebrow Badge Above the Headline, Decorative Status Dot, Generic AI Typography, Fake Terminal Window, Illustrations With No Connection |
| Structural & Flow | Dead Navigation, Non-Functional Controls, Placebo Controls, Sections That Fill a Template |
| App & Dashboard | Default Dashboard Shell, Scaffold Sidebar, Stat Cards With Invented Numbers, Filler Activity Feed, Charts Without a Question, Generic Table Columns, Filler Data in Fields and Columns, Placeholder Empty and Loading States |
| Motion | Endless Pulses and Loops, Template Animations Stacked |
| Performance | Unsized Media That Shifts the Layout, Hero Image Loaded Like Any Other Image, Render-Blocking Third-Party Script |
| Page Basics | Web Baseline Checklist |

### antislop-copywriting

Load it when the AI writes or edits text: headlines, buttons, emails, or a page of prose. It removes the excited, empty voice and the made-up numbers.

| What it covers | The patterns it names |
|----------------|-----------------------|
| Tone & Voice | Empty AI Vocabulary, Significance Inflation, Empty Claims and Social Proof with No Evidence, Weasel Attributions, Persuasive Authority Tropes, Chatbot Closers, Fake-Candid Openers, Signposting Announcements, Temporal Runway Clichés, All-Caps Emphasis, Actorless Passive, Inanimate Subject, Human Verb, Chatbot Openers, Teaser Reveals, Scene-Setting Hypotheticals, Faux-Intimate Reader Address, Audience Sweep, Straw-Man Setup, Copula Avoidance, Vague Quantifiers, Nominalized Verbs |
| Rhythm & Structure | Rule of Three Overuse, Negative Parallelism and Tailing Negations, Aphorism Formulas, Staccato Drama, Theatrical Takeaways, Synonym Cycling, False Ranges, Deferred Subject, Self-Answered Questions, Participial Tack-Ons, Anaphora Stacks, Escalation Tails, Mic-Drop Closers, Summary Echo, Reflexive Concession |
| Honesty & Evidence | Fabricated Specifics, Speculative Gap-Filling, Generic Positive Conclusion, Knowledge-Cutoff Disclaimers |
| Hygiene & Markdown | Em Dashes, Boldface Overuse, Excessive Quotation Marks, Inline-Header Lists, Title Case in List Elements, Emojis in Headings, Filler Phrases, Excessive Hedging, Colon-Reveal Headings, Template Section Names, Bullets for an Argument, Exclamation Stacking, Line-Per-Sentence Posts |

### antislop-human

Load it when real people have to use the result. Readable colors, keyboard use, visible focus, button states, the pointer cursor and other interaction affordances, WCAG 2.2 references, and the contrast checker.

| What it covers | The patterns it names |
|----------------|-----------------------|
| Color & Contrast | Low-Contrast Text, Text Over a Photo or Gradient, The Grey-on-Grey Hallucination, Non-Text Contrast |
| Keyboard | Removed Focus Outline, Mouse-Only Patterns, Broken Tab Order, Modal and Drawer Focus Leak |
| Focus & States | Weak or Invisible Focus Indicator, Color-Only Feedback, Missing UI States |
| Zoom & Mobile Use | Text That Cannot Zoom, Mobile Keyboard Covers the Form, Input Auto-Zoom and Wrong Mobile Keyboard |
| Interaction Affordances | Clickable Without a Pointer Cursor, Div or Span Pretending to Be a Control, Icon-Only Control With No Name, No Hover, Active, or Disabled State, Motion That Ignores the User Setting, Form Field Without a Real Label, Missing Page-Level Semantics (whole documents only) |

### antislop-layoutmobile

Load it when the same page has to work on a phone and on a desktop. Reflow, breakpoints, overflow, tap targets, mobile navigation.

| What it covers | The patterns it names |
|----------------|-----------------------|
| Breakpoints | Desktop-Only Layout, Breakpoint Driven by Device List, Mobile Styled Last, Two-State Layout |
| Scale & Sizing | Desktop-Sized Everything, Fixed Pixel Type, 100vh Sections, Huge Empty Padding |
| Grids & Stacking | Columns That Don't Collapse, Fixed-Width Grid, Forced 12-Column |
| Overflow | Horizontal Scroll Leak, Overflow Hidden Clipping, Fixed-Width Children, Long Strings Crushing Flex Siblings, Uncontained Data Tables on Narrow Screens |
| Tap Targets | Under-Sized Targets, Targets Too Close, Hover-Only Interactions |
| Mobile Navigation | Nav That Stays Desktop, The Bare Hamburger, Bottom Nav That Eats Content, Sticky Nav Steals the Screen |

### antislop-code

Load it when the AI writes or reviews code comments. It removes the ones an AI adds out of habit and keeps the ones that carry information.

| What it covers | The patterns it names |
|----------------|-----------------------|
| Comments That Add Nothing | Decorative Separators, Restating the Obvious, Workflow Narration, Empty Labels, Vague Placeholders, Signature Echo, Decorative Emoji, End Markers, Changelog Comments, Excuse Comments |
| How It Should Read | The Over-Explained Comment, Line-by-Line Narration, Stiff or Loud Wording |

### antislop-pixel

Load it when the user wants a page reproduced from a reference, or a measured design spec from one. It takes a screenshot, a live link, or a recording and returns HTML and CSS, or design.md.
<!-- antislop:skills:end -->

## Reference

The rest of this guide is things you look up rather than steps you follow.

### Which version do I have?

Nothing notifies you that a new version is out. Two places always carry the current one: the [releases page](https://github.com/miqdadbadjuber/anti-slop/releases) and the version badge at the top of the [README](README.md).

To find out what you have, open the installed `antislop` folder and read its `VERSION` file, which names the release it came from. Or ask your agent "which antislop version is installed?" and it reads the file for you. A folder with no `VERSION` file predates that file, so it is old enough to update without checking anything else. The installer route can skip this entirely, because it prints both versions itself.

### Usage modes

antislop runs one of two ways, and by default the agent asks which on the first UI task in a session. Tasks with no UI, copy, or interface surface do not trigger the question. **During** guides the work as it is built and closes with the Delivery Gate report. **After** audits work you already have and lists what to fix.

To stop that question, save a preference once:

```bash
npx antislop-ai --mode during
```

`after` saves the other mode, `ask` restores the question in every session, and `--mode` on its own prints the setting. The preference is shared, so one command covers every agent and every project. It lives in `~/.config/antislop/settings.json` on Linux and macOS and in `%APPDATA%\antislop\settings.json` on Windows. A mode you ask for in the current chat still wins for that session and never changes the saved one. If your agent can write files, asking it to remember a mode works too.

### Where each agent reads antislop from

The installer writes into the folder your agent reads. This is what it writes and where:

| Agent | Reads antislop from |
|-------|---------------------|
| Claude Code | `.claude/skills/` |
| Codex | `.codex/skills/` |
| Antigravity | `.agents/skills/` |
| OpenCode | `.opencode/skills/` |
| Cursor | `.cursor/skills/` |
| Cline | `.cline/skills/` |
| Amp | `.agents/skills/` |
| Gemini CLI | `.gemini/skills/` |
| Hermes | `.hermes/skills/` |
| GitHub Copilot | `.agents/skills/` |
| Kimi Code | `.agents/skills/` |
| DeepSeek Harness | `.agents/skills/` |
| Muse Code | `.agents/skills/` |
| Kilo Code | `.agents/skills/` |
| Qoder | `.qoder/skills/` |
| Pi | `.pi/skills/` |
| Qwen Code | `.qwen/skills/` |
| AtomCode | `.atomcode/skills/` |

#### Global installs differ for six agents

A global install writes the same folder under your home directory, with six exceptions.

- OpenCode documents its global skills folder as `~/.config/opencode/skills/`, so the installer writes there rather than to `~/.opencode/skills/`, which OpenCode still reads but does not document.
- Antigravity reads a project's `.agents/skills/`, but under your home directory it reads `~/.gemini/config/skills/` and not `~/.agents/skills/`, so the installer writes there on a global install.
- Codex goes the other way: it marks its own `~/.codex/skills/` as the deprecated user location and documents `~/.agents/skills/` in its place, so a global Codex install writes the shared folder.
- Amp documents `~/.config/agents/skills/` as its user-level folder, so a global install writes there and not to `~/.agents/skills/`, which Amp still reads at a lower rank.
- Pi is the fifth: a project install writes `.pi/skills/`, and `~/.pi/agent/skills/` at user level, which is not the shared folder either.
- Qwen Code is the sixth: a project install writes `.qwen/skills/`, and a global install writes the shared `~/.agents/skills/`, which Qwen reads at both scopes without configuration.

Copilot, OpenCode, Kimi Code, Pi, DeepSeek Harness, Muse Code, Kilo Code, Qwen Code, and AtomCode read that home-level folder too, so a global install reaches them through the folder name a project install uses.

#### Eight agents share one folder

Antigravity, Copilot, Kimi Code, Amp, DeepSeek Harness, Muse Code, Kilo Code, and Qwen Code all read `.agents/skills/`. Copilot also reads `.github/skills/` and `.claude/skills/`, and Kimi Code also reads `.kimi-code/skills/`, but there is no reason to write a second copy, so picking them together installs once.

Kilo Code also documents a `.kilo/skills/` folder of its own, and it loads `.claude/skills/` when Claude Code Compatibility is enabled, which is off by default. The installer writes only the shared folder, which Kilo loads by default. If you already keep skills in `.kilo/skills/`, do not copy antislop there as well: Kilo does not document which copy wins.

Cline is the exception to the pattern: its own folder is `.cline/skills/`, and it reads `.claude/skills/` beside it, so there is a real second copy to worry about. Amp sits in both groups, because it shares the folder above and also reads `.claude/skills/`. Pi belongs to the second group only: its own folder is `.pi/skills/`, and it reads `.agents/skills/` beside it. Qwen Code sits in both groups as well: its own folder is `.qwen/skills/`, and it reads `.agents/skills/` beside it. AtomCode belongs to the second group only, like Pi: its own folder is `.atomcode/skills/`, and it reads `.agents/skills/` and `.claude/skills/` beside it.

#### Ten agents read more than one folder, and that is a problem

OpenCode loads skills from `.opencode/skills/`, `.claude/skills/`, and `.agents/skills/`, and its documentation asks that skill names be unique across every location while never saying which copy wins if they are not. Codex walks `.agents/skills/` up from the working directory, Hermes reads both `.hermes/skills/` and `.agents/skills/`, Cline and Amp each load `.claude/skills/` beside their own folder, Copilot loads `.claude/skills/` beside the shared `.agents/skills/`, Muse Code loads both that folder and `.codex/skills/` beside the shared one, Pi loads `.agents/skills/` beside its own, Qwen Code loads `.agents/skills/` beside `.qwen/skills/`, and AtomCode loads both `.claude/skills/` and `.agents/skills/` beside `.atomcode/skills/`.

So a collision takes two selections: OpenCode, Cline, Amp, Copilot, Muse Code, or AtomCode beside Claude Code; Muse Code beside Codex; or Codex, Hermes, Pi, Qwen Code, or AtomCode beside any of Antigravity, Copilot, Kimi Code, Amp, DeepSeek Harness, Muse Code, or Kilo Code; or OpenCode beside any of those. The same skill names then land in two folders that one agent reads. The installer names that when it happens, and the fix is to remove the copy you do not need, usually the `.opencode/skills/` one, since OpenCode reads the other folder by its own documentation.

Two of the ten also resolve a collision that comes from scope rather than from two folders, and they resolve it the unusual way round: Cline and Amp both let a global skill outrank a project skill of the same name, so a stale global install silently wins over a fresh project one. Their own documentation is the source for that. Pi settles a collision of its own, in the opposite direction: project `.pi/skills/` outranks both the shared `.agents/skills/` and the user-level `~/.pi/agent/skills/`, which its own loader was read for. Muse Code settles one the same way round: it reads `.agents/skills/` first, then `.codex/skills/`, then `.claude/skills/`, so the shared copy wins. AtomCode settles one too: `.atomcode/skills/` outranks `.agents/skills/`, which outranks `.claude/skills/`, and a project skill outranks a global one. The other agents here do not settle it.

#### The pointer file each agent reads

On a project install the installer also writes the pointer that reloads antislop every session: into the project's `AGENTS.md` for Codex, Antigravity, OpenCode, Cursor, Cline, Amp, Hermes, Copilot, Kimi Code, Pi, DeepSeek Harness, Muse Code, Kilo Code, Qoder, and AtomCode, into `CLAUDE.md` for Claude Code, into `GEMINI.md` for Gemini CLI, and into `QWEN.md` for Qwen Code.

Qwen Code loads `QWEN.md` and `AGENTS.md` together, so its pointer goes into `QWEN.md`: one block per file, even when another agent's install also writes `AGENTS.md` in the same project.

For OpenCode that is the whole mechanism: it loads the skill folders from `.opencode/skills/` and reads the pointer from `AGENTS.md`, which was verified against the opencode CLI.

#### Claude Code reads AGENTS.md too, since v2.1.277

antislop still writes `CLAUDE.md` for it, because the two are not equal: Claude reads `AGENTS.md` only when no `CLAUDE.md` or `CLAUDE.local.md` exists in the working directory or any directory above it. In a project that has one, an `AGENTS.md`-only pointer would be ignored without an error. The setting under Project instructions in `/config` can change that, and `AGENTS.md` is not read at all on Bedrock, Vertex, or Foundry.

#### AtomCode loads one instruction file per project

It takes the first of `.atomcode.md`, `ATOMCODE.md`, `AGENTS.md`, and `CLAUDE.md`. In a project that has one of the first two, the pointer in `AGENTS.md` is not loaded, and antislop loads by its description alone. Copy the pointer block into that file if you want it in every session.

The order matters the other way too. If your project only has `CLAUDE.md`, the installer creates `AGENTS.md` for the pointer, and AtomCode then reads that file instead of `CLAUDE.md`. The installer warns you when this happens. Copy the rules AtomCode needs into `AGENTS.md`.

Project skills load without a trust step. The `allowed-tools` line in a project skill does nothing until you run `atomcode trust` there, so AtomCode asks for approval as usual.

The installer does not follow `ATOMCODE_HOME`. If you set it, use [the plugin](#atomcode-plugin) instead of a global install.

#### Hermes needs one more step

Hermes reads a project's `.hermes/skills/`, and a project's skills outrank your global ones, but it will not load skills out of a cloned repository until you say that repository is yours. After a project install, run this once in that project:

```bash
hermes skills trust
```

It prints the folder it trusted and how many skills will now load. Hermes tells you this itself, with a banner naming the command, so a forgotten step is loud rather than silent. Run `hermes skills untrust` to take it back.

> **One caveat on versions.** Project skills are a newer Hermes feature. The official installer tracks the newest code and has it. The `hermes-agent` package on PyPI is older and does not, so if `hermes skills trust` is not a command your Hermes knows, either update Hermes or install antislop globally instead.

#### Pi needs one more step, and it is not the same one

Pi gates everything it loads out of a project, including `.pi/skills/` and the shared `.agents/skills/`, behind a trust decision. Unlike Hermes, Pi has no command for granting it: Pi asks on the first run and remembers the answer once you give it, `/trust` saves that answer for later sessions, and `--approve` answers it once for a single automated run. The setting `defaultProjectTrust` decides what happens when Pi cannot ask, in print, JSON, or RPC mode.

Context files are not gated, so the `AGENTS.md` pointer loads either way. That is the part worth knowing: the skills stay dark until you answer, while the pointer is already there telling you antislop is installed.

#### Muse Code asks before it loads project skills

Muse Code gates project skills behind a trust decision, `.agents/skills/` included. The first time `muse` runs in a project it asks whether to trust the workspace and remembers the answer. Until then the skills stay dark, and `muse skills list` reports `project-skills-untrusted`. The `--trust-workspace` flag trusts the folder for a single run without saving the answer.

A global install and the plugin door are not gated, because neither reads the project.

#### Gemini CLI is legacy support

Consumer access ended on 18 June 2026 and Antigravity replaced it, but it was not a total shutdown: enterprise Code Assist licenses and paid API keys still work, and the repository is still maintained. The installer still writes into `.gemini/skills/` for existing Gemini CLI setups.

### What is a skill?

A skill is an optional folder (with a `SKILL.md` inside) that goes deeper into one concern. The core works alone; a skill adds depth for one topic. Skills reference the core rules by number and never duplicate them, so adding one does not change the core.

There are six skills on top of the core. Pick the one that matches your work:

- UI work (look and feel: layout, color, components, animation) → antislop-ui
- Copy work (headlines, buttons, tone, made-up statistics) → antislop-copywriting
- People work (readable colors, keyboard use, focus, button states) → antislop-human
- Responsive layout work (reflowing across every screen width, phone to desktop, tap targets, navigation) → antislop-layoutmobile
- Code comments work (remove generic AI comments, keep the valuable ones) → antislop-code
- Reference clone or measured design spec (reproduce a screenshot, live link, or recording as HTML and CSS, or extract `design.md`) → antislop-pixel
- More than one kind of work → pick several. The installer lets you choose as many as you want.
- None of these → fine. The core alone is a complete filter.

The names above are what you pick in the installer and what the wizard asks for in the single-file route. The [Skills](#skills) section shows what every one of them covers, in this same order.

### What antislop does not do

It never beautifies on its own. antislop removes slop; it does not invent direction. If you have a specific look in mind, write it down in a file called `DESIGN.md` in your project and the AI builds toward it. You do not have to make one. Without a `DESIGN.md`, the AI labels its work "draft without direction" instead of passing it off as finished. A sterile result means the direction was missing, not that the filter failed.

If your `DESIGN.md` happens to ask for something antislop counts as slop, it does not obey quietly and it does not overrule you: it names the element, names the rule, and asks whether to keep it. Direction that is simply bold or unusual is not slop, and stays.

## Something is wrong

Most first-run problems are one of three things:

- The skills are not loading. They load when a session starts, so start a new one after installing.
- Your agent needed an extra step. Hermes wants `hermes skills trust` in the project, and Pi and Muse Code ask a trust question the first time they run.
- The folder is not where your agent looks. [Where each agent reads antislop from](#where-each-agent-reads-antislop-from) has the table for that.

If none of those is it, open a [bug report](https://github.com/miqdadbadjuber/anti-slop/issues/new?template=bug_report.yml). Name your agent and its version, and say what you expected instead. The template asks for those, the route you installed by, your operating system, and the output you saw, so a report that uses it can be acted on in one round instead of two.

## Where is this going?

antislop is packaged four ways at once: standard skill folders, native plugins for Claude Code, Antigravity, Codex, Cursor, Kimi Code, Cline, Oh My Pi, DeepSeek Harness, Muse Code, and Hermes, a Pi package read from the root `package.json`, and the single-file core that works anywhere. Agent support grows over time. For the current release and what comes next, see the [roadmap](ROADMAP.md). For what each skill does, see [Skills](#skills). For the product at a glance, see the [README](README.md).

## Contributing

You do not need permission to open an issue, and a slop pattern antislop misses is one worth filing. Use the [rule gap report](https://github.com/miqdadbadjuber/anti-slop/issues/new?template=rule_gap.yml) for that. A paste of what got through is worth more than a description of it.

Before a pull request, read [CONTRIBUTING.md](CONTRIBUTING.md). It lists the checks a change has to pass, where the version is written, and what has to move with it. The [pull request template](.github/PULL_REQUEST_TEMPLATE.md) is the same list as a checklist.

Releases are planned ahead, one agent per version, so ask in the issue which slot your change takes instead of picking a number yourself.

Anything from a typo to a whole new skill is welcome. [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) covers how people treat each other here, and [SECURITY.md](SECURITY.md) covers what the third-party audits flagged and why each behavior is deliberate.
