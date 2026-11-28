# Install and try Work Copilot locally

This is an early laptop prototype. **Python 3.11+ is required. Linux/Python 3.12 has been exercised; macOS, Windows, and your particular Claude/Antigravity client still need verification.** The first install downloads ordinary Python dependencies. Normal unchanged launches and the synthetic smoke test need no cloud account, paid model, or work credentials.

## 1. Install, then run the isolated check

**One command, no clone.** With [uv](https://docs.astral.sh/uv/) (or pipx) and Git installed, on macOS, Windows or Linux:

```sh
uv tool install git+https://github.com/Sean-Koval/work-copilot
work-copilot smoke
```

`pipx install git+https://github.com/Sean-Koval/work-copilot` works the same way. Without Git, use the archive: `uv tool install https://github.com/Sean-Koval/work-copilot/archive/refs/heads/main.zip`. If the shell then says `work-copilot` is not recognized, run `uv tool update-shell` (or `pipx ensurepath`) and open a new terminal. Upgrade with `uv tool upgrade work-copilot`. Then use `work-copilot` wherever this guide says `./run.sh`.

This install takes the newest compatible dependencies, as CI's install check does; the clone's `run.sh` pins them with `constraints.txt`.

**From a clone** (to read or change the code), from a terminal with Git and Python installed:

```sh
git clone https://github.com/Sean-Koval/work-copilot.git
cd work-copilot
python3 --version
./run.sh smoke
```

The launcher creates a project-local `.venv` and installs the pinned dependency set on first use. It does not install a login service or request OS permissions. Read `bootstrap.py` and `constraints.txt` if you want to inspect installation first.

`smoke` creates only fictional projects, notes and a database in a temporary directory, checks capture/search/follow-ups/drafts/wiki/restart, and initializes the official MCP SDK over **local stdio**. The directory is cleaned up afterward. It does not read your vault, connect to a work system, or call a model. Expect `"success": true`; failures identify a phase and the command exits nonzero. `--data-dir`, if supplied, is ignored for this isolated check. This is not a test of your actual agent client or company OAuth server.

**Windows PowerShell (provided, not runtime-verified):** use `./run.ps1 smoke`. Alternatively avoid a shell launcher:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe bootstrap.py
.\.venv\Scripts\python.exe -m work_copilot smoke
```

Check `py -3 --version` is 3.11 or newer first. macOS uses the shell commands above with an installed Python 3.11+, but is also unverified. No instructions here require changing execution policy or global Python packages.

## 2. Explore fictional work

```sh
./run.sh demo
```

Open **http://127.0.0.1:8765**. Review Today, This Week, project rooms/workstreams, waiting items, source passages and an offline reply draft. Copying or marking a local question sent does not send a message. Stop the service with Ctrl+C; restarting retains demo state.

Demo state defaults to a `work-copilot-demo` folder; real state uses a separate `work-copilot` folder beside it:

| OS | Folder |
| --- | --- |
| Windows | `%LOCALAPPDATA%` (usually `C:\Users\you\AppData\Local`) |
| macOS | `~/Library/Application Support` |
| Linux | `~/.local/share` |

`$XDG_DATA_HOME` wins on any OS when set. On macOS and Windows, a folder that an earlier version left in `~/.local/share` keeps being used, and `doctor` reports it as `data_dir_note`; nothing is moved. Neither folder belongs in the public checkout. To choose another private location, put `--data-dir` **before** the command:

```sh
./run.sh --data-dir /absolute/private/copilot-demo demo
```

## 3. Start an empty real workspace

Choose an existing, approved **work-only Markdown folder**. Capture is recursive; do not select your whole personal vault. Choose your own IANA timezone; UTC is the default.

The first capture writes one small file, `.work-copilot-vault.json`, in the folder's root. It names the folder, so a moved or re-synced folder keeps every note and its evidence links. Keep the file when you move the folder.

To capture a copy as a second vault, delete that file in the copy first; two folders with the same id are refused. Notes captured before the file existed are renamed to it once, with the ids in Inbox note headers. If you moved the folder before upgrading, run `capture <vault> --moved-from <old folder>` once.

```sh
./run.sh --timezone America/New_York --data-dir /absolute/private/copilot serve --vault /absolute/work-vault
```

Or let the wizard set it up: it creates the vault's `Notes`, `Meeting notes`, `Research` and `Decision write-ups` folders, the first project and the private data directory, then prints the `claude mcp add` line (on Windows, run it in PowerShell, not cmd.exe). It checks everything before creating anything, only creates what is missing and overwrites nothing. A new data directory gets owner-only permissions; an existing one is left as it is, with a warning if others can read it. On a terminal it asks for missing values; otherwise pass them all:

```sh
./run.sh --timezone America/New_York --data-dir /absolute/private/copilot init --wizard --vault /absolute/work-vault --project-id atlas --project-name Atlas
```

`WORK_COPILOT_DATA_DIR`, when set and not empty, is the default `--data-dir` (except for `demo`). Keep it per machine, never in shared configuration.

1. Create a project in the dashboard with a stable ID, display name, known aliases and room IDs. A project can have several rooms; a room can belong to several projects. This creates local metadata, not remote rooms.
2. Paste a short permitted note/transcript with **Capture note**, selecting its project/workstream, or drop a UTF-8 `.md` file into the selected folder.
3. Review unassigned mapping/ownership candidates. Inspect the original source and the separate `Work Copilot Generated/` project wiki. Handwritten originals are preserved; generated projections are not a second editable task list.
4. Track one waiting item and its follow-up date. Follow-up reminders are distinct from promised deadlines. Use a draft's evidence packet before copying a reply.

Raw notes and remote messages become **context**, not an automatically extracted, complete task list. Obligations require explicit structured intake, manual review, or your approved agent reading evidence and calling the local tools. No background LLM extracts every request or sends replies.

See [Daily workflow](DAILY_WORKFLOW.md) for the regular loop and [connector/metadata contract](CONNECTORS.md) for optional structured intake.

## 4. Use the same state from an approved agent

For standalone Claude Code setup, run the `claude mcp add --scope user …` line from `init --wizard`. Doctor prints it again if it finds no registration.

If your team uses Team Harness, use its printed `--scope local` registration from the work repository in place of the wizard's user-scoped command. Set `WORK_COPILOT_DATA_DIR` to the same approved private directory passed to the dashboard's `--data-dir` before registering. To change it later, remove the registration in that repo with `claude mcp remove --scope local work-copilot` and run the installer’s printed registration line again with the new value. [Three-tool pilot walkthrough](https://github.com/Sean-Koval/team-harness/blob/b70bcf4ebf9a453b481cc3de6ec5f2c1a0793e25/evals/three-tool-pilot/README.md)

For other clients, use the client's supported stdio MCP configuration. The example uses absolute paths, the dashboard's data directory, and an explicit timezone. It still needs verification on your client version:

```json
{
  "mcpServers": {
    "work-copilot": {
      "command": "/absolute/work-copilot/.venv/bin/python",
      "args": ["-m", "work_copilot", "--timezone", "America/New_York", "--data-dir", "/absolute/private/copilot", "mcp"],
      "env": {
        "WORK_COPILOT_VAULT": "/absolute/work-vault",
        "WORK_COPILOT_TIMEZONE": "America/New_York"
      }
    }
  }
}
```

On Windows the Python executable is `.venv/Scripts/python.exe` (escape backslashes if using them in JSON). With the one-command install, set `command` to the absolute path of `work-copilot` (`which work-copilot` on macOS or Linux, `(Get-Command work-copilot).Source` in PowerShell) and drop `"-m", "work_copilot"` from `args`. Omit `WORK_COPILOT_VAULT` if you do not want the agent to have the local `capture_note` tool. Explicit local tools can create projects, capture selected notes, track obligations and review local records. They cannot authorize or send external messages.

Ask the client to list projects, retrieve one source passage, then track a fictional waiting item before using sensitive work context. Inspect the receipt and dashboard. The client—not this service—interprets natural language and chooses its model. Running this store locally does **not** guarantee your client's model processes data locally; obtain the required company approval first.

## 5. Diagnose before connecting work systems

```sh
./run.sh --data-dir /absolute/private/copilot doctor --vault /absolute/work-vault
```

To inspect the Claude Code registration for a work repository, run the installed CLI from that repository. The clone launchers switch to the Work Copilot checkout before running a command.

```sh
work-copilot --data-dir /absolute/private/copilot doctor --vault /absolute/work-vault
```

Doctor inspects local readiness; it does not authorize or contact a server. It also reports whether Claude Code has a `work-copilot` server registered (user scope, or local scope and `.mcp.json` for the project's git root, else the current directory; and whether it uses the same data directory), whether the vault sits in OneDrive, iCloud, Dropbox or Google Drive (company notes copied into personal sync) or under a symlink, whether a company overlay is applied, and whether a team `rules.json` beside the database is valid (the dashboard and MCP server refuse to start on a bad one). Each reports `ok`, `warning` or `error`, with a `fix` when not ok; it only reads files. The company overlay names the work site, knowledge space, Jira project and review room this install serves. team-harness renders it from the company's org overlay (`python3 scripts/work_copilot_overlay.py --harness <name> --out /absolute/work-copilot-overlay.json`, `py -3` on Windows; its `install_local.py` prints the same commands). Apply it with this launcher, which changes to its own directory, so give the file's absolute path: `./run.sh --data-dir /absolute/private/copilot overlay apply /absolute/work-copilot-overlay.json` (on Windows, `.\run.ps1` with the same arguments). That checks it and records it as `overlay.json` in the data directory, and `overlay show` prints it. It holds places, never credentials, and applying it contacts nothing. A placeholder overlay (the public example) is reported as a warning. For an approved Symphony OAuth MCP endpoint, follow [Symphony MCP setup](SYMPHONY_MCP.md). Endpoint tools, scopes and response schema must be verified against your actual server. No vendor-specific Jira/GitHub/Confluence integration or live company-server test is implied by the fictional demo or smoke result.

### Upgrades, backups and moving your data

The database records its schema version. When a new Work Copilot changes the schema, the first start migrates it in ordered steps, after copying the old database to `backups/` in your data folder. A database from a newer Work Copilot is refused, not opened. `doctor` shows the schema version and the backups.

A backup holds captured text, so the five newest are kept and any older than 30 days is deleted on the next start. Text that expires or that you `forget` is cleared inside each backup too.

Search and project links are kept current as records arrive, so a normal start does not rebuild them. If search ever looks wrong, `doctor --repair` rebuilds them from the recorded state; it changes nothing else.

To back up or move everything, `work-copilot --data-dir <dir> export --jsonl state.jsonl` writes all local state to one JSONL file. `work-copilot --data-dir <new empty dir> import --jsonl state.jsonl` restores it; import never merges into or overwrites an existing database. The file holds your captured work text, so keep it in the same approved storage as the data folder.

### Common first-run issues

- **Python/venv missing:** install Python 3.11+ through your normal approved process. Some Linux distributions package venv separately. No global installation is performed by Work Copilot.
- **Dependency download fails:** first installation needs access to your approved Python package index. Fix that access rather than disabling TLS or copying credentials into the repository.
- **Port already used:** choose `./run.sh demo --port 8766`, then open `http://127.0.0.1:8766`.
- **Wrong/empty state in the agent:** compare absolute `--data-dir` values; demo and real state are intentionally separate.
- **No capture tool in the agent:** set `WORK_COPILOT_VAULT` explicitly to an existing permitted folder, then restart that MCP process using the client's controls.
- **Vault rejected:** symlinked roots/paths are not supported. Select an actual work-only folder; do not broaden filesystem permissions blindly.
- **Smoke fails:** keep its failing phase and error when reporting the problem. The synthetic check contains no work payload; review any additional logs before sharing. A successful smoke is not proof of live connector or actual-client compatibility.

The app does not encrypt your SQLite/Markdown files or its backups, schedule backups, enforce live enterprise ACLs, or stay awake when the laptop sleeps. Use approved local storage and keep private state out of Git. Nothing in these steps deploys a cloud service or installs a startup agent.
