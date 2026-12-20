# Galaxy Knowledge Intelligence Hub

Cross-platform AI Knowledge Platform

Android
Linux
Windows

Modules:
- AI Dashboard
- RSS
- GitHub
- Local AI
- Prompt Library
- Projects (see `projects/README.md`): PROTAC ML

## Upgrade notes

- Every menu entry in `start.sh` now resolves to a real script. Scripts that lived in `ai/`, `system/`, `github/`, `plugins/`, `downloads/`, `models/` and `files/` are also copied into `modules/`, and the placeholder modules (knowledge vault, RSS, settings, project manager, AI memory) are in place.
- `core/version.sh` reads the version from `config/config.conf`. The installer now writes the same version (6.0).
- Settings (menu 9) is now a working module (`modules/settings.sh`). Values are checked before they are saved (theme must be dark or light, editor must be nano, vim or micro), and they are stored as `KEY="value"` in `config/galaxyhub.conf`. 
- Knowledge Vault (menu 4): notes and links saved as Markdown in `data/vault/`. Search is offline.
- RSS Manager (menu 5): feeds in `data/rss/feeds.txt`. RSS 2.0 and Atom are supported. Works with http, https and file URLs.
- Project Manager (menu 12): lists each folder in `projects/` with its README title, test count and notebook count.
- AI Memory (menu 13): notes in `data/memory/notes.txt`. Every change rewrites `data/memory/ai_context.md`, which is a plain file the AI hub can read.

## Upgrade 6.1

- **AI Hub chats for real** (menu 1). `core/chat_client.py` (standard library only) talks to a local Ollama server or to OpenRouter. Commands inside a chat: `/quit`, `/clear`, `/memory`, `/model NAME`. Transcripts are saved to `data/chats/`.
- **AI Memory is wired in.** The notes in `data/memory/ai_context.md` are sent as the system prompt (newest 6000 characters at most). Toggle it in AI Hub (option 4). Models are stored in `config/ai.conf`.
- **OpenRouter key** is typed hidden, saved with mode 600 and shown masked. Keys with spaces, quotes, `$` or backslashes are refused. `config/openrouter.conf` is in `.gitignore`.
- **Backend** (menu 17) binds to `127.0.0.1` by default (set `GALAXYHUB_HOST=0.0.0.0` to share it). CORS is limited to the dashboard origins. New endpoints: `/version`, `/projects`, `/memory`, and `POST /chat`.
- **Dashboard** (menu 18) now has working chat, memory, projects and modules views. It shows whether the backend is online. Model output is inserted as text, never as HTML.
- **Start menu**: every module is reachable. Menu 20 opens "More tools" (chat manager, Ollama, OpenRouter, Open WebUI, analytics, backup, logs, themes, search, SQLite, config, module checker). `0` or `q` exits, and so does end of input.
- **Paths**: all scripts honour `GALAXYHUB_HOME` (default `~/storage/shared/GalaxyHub`), so the hub can live elsewhere. Backups go to `GALAXYHUB_BACKUPS`.
- **Installer** no longer overwrites an existing `start.sh` or `config/galaxyhub.conf`.
- Version is 6.1. `surface_360.gif` moved to `projects/protac-ml/notebooks/outputs/`, and the duplicate notebook at the top level was removed.

Tests: `cd GalaxyHub && python3 -m unittest discover -s tests -t .` (72 tests, no network or Ollama needed; a mock server stands in). Not tested here: real Ollama or OpenRouter calls, and Termux itself.

## Upgrade 6.2

- **Dashboard memory view can add and forget notes.** The backend has `POST /memory` (`{"text": "..."}`) and `DELETE /memory/N`. They use the same `notes.txt` and `ai_context.md` as the AI Memory menu, so both stay in sync and the AI sees changes straight away. Notes are limited to 500 characters and `|` is replaced by a space, as in the shell module.
- **Doctor** (More tools, option 13, `modules/doctor.sh`): checks folders, python, git, curl, sqlite3, Ollama, whether the backend is running, OpenRouter key file permissions, and that every script parses. It lists the fix for each problem and exits non-zero if something failed.
- The backend now rejects a request body that is not a JSON object.
- Version 6.2. 27 tests.

## Upgrade 6.3

- **Dashboard has Vault and Prompts views.** Vault lists your Knowledge Vault notes (newest first) with a search box; Prompts lists the Prompt Library, and clicking one loads it into the chat box. New backend endpoints: `GET /vault?q=`, `GET /prompts`, `GET /prompts/NAME`. The vault listing returns titles, dates and links only, not note bodies.
- **Prompt Library fixed (security and data safety).** Before, a prompt name like `../../x` could write or delete files outside `data/prompts/`, a search keyword starting with `-` was read as an option, and Export packed the prompts folder into itself, growing each time. Now names are validated (letters, digits, space, `. - _`), delete asks for confirmation, creating never overwrites, search treats the keyword as plain text, and Export writes a dated archive to `backup/`. The backend refuses traversal names too.
- Version 6.3. 39 tests.

## Upgrade 6.4 (safety audit of the shell modules)

Several modules built file paths and commands straight from what you typed. Fixed:

- **Empty or `../` names could delete too much.** In Download Manager and AI Model Manager, pressing Enter on an empty name ran `rm -rf` on the whole downloads or models folder. Names like `../x` reached outside it. Backup Manager, Plugin Manager and Plugin SDK had the same path problem for restore, delete, run and create.
- **Plugin names were pasted into generated scripts**, so a name containing `$(...)` or quotes could run commands. Names are now validated, and creating never overwrites an existing plugin.
- **Open WebUI Manager** ran `source` on its config file. It now reads only HOST, PORT and OPENWEBUI_PATH as text. New configs use port 3000, because 8080 is the dashboard's port.
- **URLs** for download and git clone must be `http(s)://` or `ftp://` (git also accepts `git://`, `ssh://`, `git@host:path`). A leading `-` can no longer be read as an option, and `file://` and `ext::` are refused.
- **Backup Manager** now honours `GALAXYHUB_HOME` for backup and restore (it was hard-coded), and asks before restoring over your folder.
- **File Manager** refuses to delete `/`, `.`, `..`, your home and storage folders, and asks before any delete.
- New shared helper `core/safe.sh` (`gh_valid_name`, `gh_valid_url`). The duplicate copies of these scripts in `github/`, `downloads/`, `files/`, `models/`, `plugins/`, `system/` and `logs/` are now thin wrappers around `modules/`, so a fix cannot be missed in one copy.
- Version 6.4. 52 tests.

Not changed: File Manager copy/move still accept any path (that is its purpose). Package Manager and Auto Update were not changed in this round.

## Upgrade 6.5 (safety audit, part 2)

- **Auto Update:** backup and restore used a hard-coded folder instead of `GALAXYHUB_HOME`; they now honour it. Restore shows which backup it will use and asks first. Update (`git pull`) now refuses when you have local changes, makes a backup first, and uses `--ff-only` so it never creates a surprise merge.
- **SQLite Manager:** "reset" deleted the database with no question. It now needs you to type `RESET` and keeps a `before_reset` copy. The backup option writes a timestamped copy instead of overwriting the last one. If `sqlite3` is missing it says `pkg install sqlite`.
- **Package Manager:** package names are validated (lowercase letters, digits, `+ . _ -`, no leading dash), so `-y` or `;` cannot be passed as options. Uninstall asks first.
- **Search Engine:** keywords are matched as plain text (before, `(` or `[` caused regex errors and `-x` was read as an option). It skips `repos/`, `.git` and `venv`, ignores binary files, and shows at most 200 lines.
- 60 tests. The SQLite tests use a small stand-in for the `sqlite3` command; the real one was not installed where I tested.

(Those five were audited in 6.6.)

## Upgrade 6.6 (audit finished, saved chats in the dashboard)

- **RSS Manager:** feed titles and links are untrusted text, so control characters (including the ESC that starts terminal escape codes) are replaced with spaces before they reach your screen. Feeds over 2 MB are refused. "Remove feed" rejects `0` and numbers past the end of the list (`0` used to produce a `sed` error). Feed URLs with spaces are refused.
- **Config Manager:** "reset to defaults" asks first and keeps a timestamped `.bak` copy. The default `USERNAME` is now your login name (`$USER`) instead of a fixed name, for new config files only. Editing uses `$EDITOR` if set, otherwise nano.
- **Log Manager:** clearing the system or error log asks first.
- **Dashboard:** new Chats view lists the transcripts saved by AI Hub chats (newest first) and shows one when clicked. Backend: `GET /chats` and `GET /chats/NAME`. Names must look like `YYYYMMDD_HHMMSS_provider.md`, so nothing outside `data/chats/` can be read.
- Theme Manager and System Monitor were reviewed and left as they were.
- Version 6.6. 72 tests.

Existing `config/galaxyhub.conf` files keep whatever `USERNAME` and `AUTHOR` they already have; `config/config.conf` still has `AUTHOR=Harpreet`, which I left alone because I cannot tell whether that is intended.

## Upgrade 6.7 (last unaudited modules)

- **Ollama Manager** (More tools, option 2): model names are validated (letters, digits, `. _ - : / @`, no leading dash) and passed after `--`, so a typed value cannot be read as an option. Remove asks first. If `ollama` is not installed it says so instead of printing "command not found". Input now uses `read -r` and the menu exits cleanly at end of input; `q` also exits.
- **Model Manager:** the search keyword is matched as plain text (before, `*` or `[` acted as wildcards), results are limited to 200 lines, and the menu exits at end of input.
- **Analytics:** counts skip `repos/`, `.git`, `venv`, `node_modules` and `__pycache__`, so third-party code no longer inflates the numbers. "Projects" counts top-level project folders only (it used to count every subfolder).
- Version 6.7. 80 tests (8 new, in `tests/test_round67.py`). The Ollama tests use a stand-in `ollama` command; real Ollama was not run here.

Not changed: `config/config.conf` still has Termux-style absolute `DATABASE` and `LOGFILE` paths and `AUTHOR=Harpreet`; the PROTAC stack upgrade in `projects/protac-ml/UPGRADE.md` is still a plan that needs a machine with the dependencies installed.

## Upgrade 6.8 (menus that could hang, installer)

- **Theme Manager** looped forever when input ended (for example a closed terminal or piped input), and ignored invalid choices. It now exits at end of input, says "Invalid Choice", shows the current theme on the menu, and also accepts `q`.
- **System Monitor** had the same end-of-input loop. It also no longer prints "command not found" off Android: Device information falls back to `uname -a` when `getprop` is missing, and Memory, Network and Termux information check that `free`, `ip` and `pkg` exist first. The package list is limited to 100 lines.
- **Installer:** the `start.sh` it writes when none exists was out of date (one pass with no loop, a fixed path, no end-of-input handling, `python` instead of `python3`). It now honours `GALAXYHUB_HOME`, loops, uses the shell backend launcher, and binds the dashboard to `127.0.0.1`. An existing `start.sh` is still never overwritten.
- Version 6.8. 84 tests (4 new in `tests/test_round68.py`; the version test now checks that the config and installer agree instead of pinning a number).

Not changed: `config/config.conf` still has absolute Termux `DATABASE` and `LOGFILE` paths (nothing in the scripts reads them) and `AUTHOR=Harpreet`; `dashboard/ai_dashboard_v3.py.bak` is still there (it is git-ignored); the PROTAC stack upgrade in `projects/protac-ml/UPGRADE.md` is still a plan.

## Upgrade 6.9 (the older copies of the notes, prompts and database menus)

- **`knowledge/knowledge_manager.sh` and `prompts/prompt_manager.sh`** were older copies that still had the problems fixed earlier in `modules/`. A name like `../../x` could write or delete files outside the folder, delete had no confirmation, creating overwrote an existing note, and search treated the keyword as a pattern. Now names are validated with `core/safe.sh`, creating never overwrites, delete asks first, and search is plain text (200 lines at most). They still use their own folders (`knowledge/notes`, `prompts/library`), so existing notes and prompts are untouched.
- **`database/database_manager.sh`:** says `pkg install sqlite` when `sqlite3` is missing instead of failing line by line, and "Backup" writes a timestamped copy (`galaxyhub.db.YYYYMMDD_HHMMSS.backup`) instead of overwriting the last one.
- **`core/module_loader.sh` and Module Checker:** the loader looped forever when input ended. It now exits, and `q` also quits. Placeholder modules written by the checker no longer spin at end of input.
- Version 6.9. 92 tests (8 new in `tests/test_round69.py`).

Not changed: `config/config.conf` still has absolute Termux `DATABASE`/`LOGFILE` paths and `AUTHOR=Harpreet`; `scripts/` (older dashboard and setup scripts) was reviewed but left as is because it is not in any menu; the PROTAC stack upgrade in `projects/protac-ml/UPGRADE.md` is still a plan.

## Upgrade 7.0 (terminal dashboard)

- **`dashboard/ai_dashboard_v3.py` (3.1) now runs the real modules.** Before, AI News, RSS, Local AI Models and Settings said "Coming Soon", the GitHub entry called a hard-coded `~/storage/...` script with `os.system`, and Prompt Library showed three fixed texts. Now entries 1 to 6 open `modules/rss_manager`, `github_manager`, `rss_manager`, `prompt_library`, `model_manager` and `settings`, with `GALAXYHUB_HOME` passed through. The three sample image prompts are kept word for word under option 7. A missing module is reported instead of failing silently.
- It no longer crashes with a traceback when input ends or on Ctrl+C, and it works without the `rich` package (plain text, no colours). `q` also exits.
- **Launchers:** `start_dashboard.sh` honours `GALAXYHUB_HOME` (it was fixed to `~/storage/shared/GalaxyHub`) and uses `python3`. `scripts/start.sh` and `scripts/start_dashboard.sh` are now wrappers that call the main launchers, so there is one copy to maintain. All three are executable.
- Version 7.0. 97 tests (5 new in `tests/test_round70.py`). The colour (`rich`) screens were not run here because `rich` is not installed in my test environment; the plain-text path was.

Not changed: `scripts/github_manager.py` and `github_manager_v2.py` (identical older copies, no longer called by the dashboard; use `modules/github_manager.sh`), `scripts/ai_news_dashboard.sh` (downloads feeds into `~/KnowledgeHub/News`), `config/config.conf` Termux paths and `AUTHOR=Harpreet`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.1 (the `scripts/` folder)

- **`scripts/github_manager.py` rewritten (v3).** The old version ran `git clone` on whatever you typed (a leading `-` was read as an option, and `ext::` URLs can run commands), deleted a repository with no question, used a bare `except`, and had a fixed `~/storage/...` path. Now: URLs must be `https://`, `git://`, `ssh://` or `git@host:path`; the clone runs with `--` and `protocol.ext.allow=never`; Update uses `--ff-only`; Delete needs a valid number and a `y`; it uses `GALAXYHUB_HOME`; and it exits cleanly at end of input. `github_manager_v2.py` was an identical copy; it is now a three-line wrapper.
- **`scripts/ai_news_dashboard.sh`:** each feed is downloaded to a `.part` file and only kept if the download completed, so a failed download no longer leaves an empty or half-written XML file. It reports how many feeds worked and failed, exits non-zero if any failed, installs `wget` only when it is missing, and the folder can be changed with `NEWS_DIR`.
- **`scripts/ai_dashboard_v2.sh`** was an empty file; it now starts the dashboard.
- Version 7.1. 103 tests in the main suite (6 new in `tests/test_round71.py`) and the 64 PROTAC project tests still pass. The `git` and `wget` tests use stand-in commands; no real clone or download was run here.

Not changed: `config/config.conf` Termux paths and `AUTHOR=Harpreet`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.2 (menus no longer spin when input ends)

- **Every menu module now exits when its input ends.** Sixteen modules (Auto Update, Backup, Config, Download, File, GitHub, Log, Model, Open WebUI, Package, Plugin Manager, Plugin SDK, Search, Settings, SQLite, and the module loader) used `read` without checking whether it worked. If the terminal session closed or input was piped and ran out, they looped forever at full CPU. All their `read` calls now use `read -r ... || exit 0`. A test runs every module with empty input and fails if one hangs, and another test fails if a bare `read` is added later.
- **Backup Manager:** if the backup folder is inside the GalaxyHub folder (set with `GALAXYHUB_BACKUPS`), it is left out of the archive, so backups no longer contain older backups. A failed `tar` now says "Backup failed" and removes the partial file instead of reporting success.
- **`config/config.conf`:** `DATABASE` and `LOGFILE` were absolute Termux paths on one phone; they are now relative (`database/galaxyhub.db`, `logs/galaxyhub.log`). Nothing in the scripts read them before, so behaviour does not change.
- Version 7.2. 107 tests in the main suite (4 new in `tests/test_round72.py`); the 64 PROTAC project tests still pass.

Not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.3 (chat client: key safety and privacy)

These changes are in `core/chat_client.py`, which the AI Hub menu and the dashboard chat (through the backend) both use.

- **The OpenRouter key is only sent over `https://`**, or to this machine (`127.0.0.1`, `localhost`) for local testing. If `OPENROUTER_URL` points anywhere else over plain `http://`, the chat refuses with a message instead of sending the key in clear text.
- **Saved chats are private.** Transcripts in `data/chats/` are now created readable by their owner only (mode 600). Existing transcripts keep the mode they already have; run `chmod 600 data/chats/*` if you want them private too.
- **Ctrl+C while waiting for an answer** now cancels that question and keeps the chat open (it used to end the program and lose the transcript).
- **An empty answer** from a model is reported as an error and is not added to the history, instead of printing a blank reply.
- Version 7.3. 112 tests in the main suite (5 new in `tests/test_round73.py`, with a stand-in OpenRouter server); the 64 PROTAC project tests are unchanged. Real Ollama and OpenRouter calls were not made here.

Not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.4 (backend: protection from web pages in your browser)

The backend (menu 17, port 8000) only listens on your device, but a web page you open in the same browser can still send requests to `127.0.0.1:8000`. Three checks now close that gap:

- **Cross-site writes are refused.** `POST` and `DELETE` requests that the browser marks as coming from an origin other than the dashboard (`http://localhost:8080`, `http://127.0.0.1:8080`, or what you set in `GALAXYHUB_ORIGINS`) get `403`. Before, a hostile page could add notes to your AI Memory (which the AI reads as its system prompt) by posting plain text, which browsers send without asking first. Tools such as `curl` send no origin and still work.
- **`POST` needs `Content-Type: application/json`** (`415` otherwise). The dashboard already sends it.
- **Host header check (DNS rebinding).** While the backend listens only on this device (the default), the `Host` header must be `localhost`, `127.0.0.1` or `::1`; any other name gets `403`. If you set `GALAXYHUB_HOST=0.0.0.0` to share the API on your network, this check is skipped (you chose to share it), but the origin and content-type checks still apply.
- A client that sends nothing for 30 seconds is disconnected, so a stalled connection cannot hold a thread forever. The server banner now says `GalaxyHub/7`.
- Version 7.4. 120 tests in the main suite (8 new in `tests/test_round74.py`, which start a real backend); the 64 PROTAC project tests are unchanged.

If you call the API from a script on another machine, either leave `GALAXYHUB_HOST` at its default and use an SSH tunnel, or set `GALAXYHUB_HOST=0.0.0.0` and send `Content-Type: application/json`.

Not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.5 (AI Memory)

- **Notes keep backslashes.** The Add, Search and Forget prompts in `modules/ai_memory.sh` read input without `-r`, so a note like `folder C:\temp\new` lost its backslashes. They now keep them.
- **Control characters are removed.** A pasted note could contain terminal escape codes (such as `ESC[31m`), which would change colours or move the cursor every time the notes were listed. Control characters and `|` now become spaces in both the shell menu and the backend (`POST /memory`), and runs of spaces are squeezed, so both paths store the same text. This also affects `ai_context.md`, which the AI reads.
- **500-character limit in the shell menu.** The README already said notes were limited to 500 characters "as in the shell module", but only the backend enforced it. The menu now refuses longer notes with a message.
- **Search says "No matches."** It never did: the message was attached to the wrong command in a pipe, so a search with no hits printed nothing. Fixed.
- **Forget** removes its temporary file if the update fails, and reports the failure instead of saying "Forgotten."
- Spacing changed slightly: a note typed as `likes tea | strong` is now stored as `likes tea strong` (before, the shell kept three spaces; the backend already collapsed them). The existing test was updated to match.
- Version 7.5. 126 tests in the main suite (6 new in `tests/test_round75.py`); the 64 PROTAC project tests are unchanged.

Not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.6 (Download Manager, RSS Manager, prompts)

- **Download Manager**
  - Delete Download now asks `y/N` first (it used to run `rm -rf` straight away).
  - The curl option no longer overwrites an existing file, and saves to a `.part` file that is renamed only when the download succeeded (`curl -f` also treats HTTP errors such as 404 as failures). A failed download leaves nothing behind and says "Download failed."
  - Clone runs with `protocol.ext.allow=never`, like the GitHub manager.
  - A missing `wget`, `curl` or `git` gives "X is not installed. Run: pkg install X" instead of "command not found".
  - `q` also exits.
- **RSS Manager:** when a feed could not be read, the message came out as `could not read: ERROR<TAB>reason` because the prefix was never removed (a quoting slip). It now prints `could not read: reason`.
- **All prompts keep backslashes.** The Knowledge Vault, Project Manager, RSS Manager and Settings prompts used `read -p` without `-r`, which silently removes backslashes from what you type. A test now fails if any module uses plain `read -p` again.
- Version 7.6. 133 tests in the main suite (7 new in `tests/test_round76.py`; one older test was updated because Delete now asks for confirmation); the 64 PROTAC project tests are unchanged. The curl, wget and git tests use stand-in commands; no real downloads were made.

Not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.7 (File Manager, Package Manager)

- **File Manager** (it works in whatever folder you are in, so it is the module with the most freedom):
  - Copy and Move ask before replacing an existing file, and they check the real target (copying `a` into folder `d` checks `d/a`). Before, they silently overwrote.
  - "Copied.", "Moved." and "Created." were printed even when the command failed (missing source, no permission). They now say what actually happened, including "Source not found."
  - Names that start with `-` (for example `-m`) are treated as names, not command options, in Create Folder, Create File, Edit, Change Directory, and the `cd`.
  - Create File says "already exists" instead of "Created." for a file that was already there, and does not touch it.
  - View File shows regular files only, at most 1 MB, with control characters (such as ESC) removed, so a downloaded file cannot recolour or reposition your terminal. Accented and other non-English text is shown normally. Folders give "Not a file."
  - `~` and `~/folder` work in Change Directory. Search matches the keyword as plain text (before, `*` and `[` acted as wildcards), lists at most 200 results, and shows paths relative to the current folder.
  - `q` also exits.
- **Package Manager:** Update and Upgrade now wait for Enter so the output is not wiped by the menu redraw straight away. Outside Termux it says "The Package Manager works inside Termux only" instead of failing with "command not found" on every choice.
- Version 7.7. 142 tests in the main suite (9 new in `tests/test_round77.py`); the 64 PROTAC project tests are unchanged. Tests use a stand-in `pkg`; no real packages were installed.

Not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.8 (Auto Update, Logs, Search, Open WebUI)

- **Auto Update**
  - Backup printed "Backup failed." and then "Backup Created:" straight after it. It now reports one result.
  - A failed backup leaves no half-written `.tar.gz` behind.
  - A backup folder inside the GalaxyHub folder is left out of the archive.
  - **Git Pull Update now only pulls if the safety backup succeeded** (before, it pulled regardless). It says so if `git` is not installed, and no longer quits the whole module if the folder cannot be opened.
  - Backup Manager and Auto Update now share one helper, `gh_backup` in `core/safe.sh`.
- **Log Manager:** Clear System Log and Clear Error Log printed "Cleared." even when you answered `n`. They now say "Kept." and leave the log alone.
- **Search Engine:** file-name and script search treated `*` and `[` as wildcards; they now match plain text on the path (like the other modules) and show at most 200 results. Markdown search no longer starts one `grep` per file, skips `repos/`, `.git`, `venv` and `node_modules`, and is also capped at 200 lines. Every search now says "No matches." when empty, and matched lines have control characters (such as ESC) removed before they reach your screen.
- **Open WebUI Manager:** "Show Start Command" printed the literal text `cd $OPENWEBUI_PATH` and ignored the `HOST` and `PORT` in `config/openwebui.conf`. It now shows your actual folder, `open-webui serve --host HOST --port PORT`, and the address to open. A host or port with odd characters falls back to `127.0.0.1` / `3000`. (Open WebUI itself was not run here; check that your installed version accepts `--host` and `--port`.)
- `q` also exits these menus.
- Version 7.8. 152 tests in the main suite (10 new in `tests/test_round78.py`); the 64 PROTAC project tests are unchanged. Tests use stand-in `git` and `tar` commands.

Not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 7.9 (Settings, Project Manager, SQLite Manager)

- **`config/settings_manager.sh` was a dangerous old copy of the Settings menu, now replaced by a wrapper to `modules/settings.sh`.** The old file put whatever you typed into a `sed -i "s/^EDITOR=.*/EDITOR=$e/"` command (so a `/` or `;` in the answer could add sed commands) and then ran the config file with `source`, so text saved in it would be executed on the next menu redraw. It also looped forever when input ended. Nothing called it, but anyone running it by hand was exposed.
- **Project Manager:** the project number you typed was put into `sed -n "${n}p"` before it was checked. In GNU `sed`, `1w file` writes a file and `1e command` runs a command (I checked both). The number is now checked first (digits only, up to 6) and a bad entry just says "No such project."
- **Settings**
  - Reset Settings now asks `y/N` and keeps a timestamped `.bak` copy (it used to wipe Git user and email without asking).
  - Values with control characters (such as ESC) or longer than 100 characters are refused.
  - **The Editor you choose now takes effect.** It was saved but nothing read it, so every module still used `nano`. `start.sh` now reads it from `config/galaxyhub.conf` and exports it as `EDITOR` for all modules (only if it is a plain command name that is installed; an `EDITOR` already set in your shell wins). It applies the next time you start GalaxyHub.
  - `q` also exits.
- **SQLite Manager:** "Backup Database" printed `…galaxyhub.db.backup`, a name that does not exist (the real file has a timestamp), and printed it even when the copy failed. It now prints the real path. **Reset Database used to delete the database even if its safety copy failed**; now nothing is deleted unless the copy succeeded, and the message shows where the old data is. The table definitions that existed twice are now in one `init_db` function.
- New helper `gh_conf_value FILE KEY` in `core/safe.sh` reads a setting without running the file.
- Version 7.9. 163 tests in the main suite (11 new in `tests/test_round79.py`; the SQLite tests use a stand-in `sqlite3` command built on Python, because the real command is not installed in my test environment); the 64 PROTAC project tests are unchanged.

Not changed: the Python command and Git username/email in Settings are still only stored, not applied (applying them would change your global git setup, so I left that for you to decide). The Theme setting in Settings (`galaxyhub.conf`) and the Theme Manager (`theme.conf`) are still two separate settings. Also not changed: `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).

## Upgrade 8.0 (one theme, Git identity)

These two items were left open in 7.9.

- **One theme setting.** Settings (`config/galaxyhub.conf`) and the Theme Manager (`config/theme.conf`) each kept their own theme, so changing one did not change the other. Both now call one function, `gh_set_theme` in `core/safe.sh`, which writes both files. Settings now offers all four themes (dark, light, quiet-luxury, old-money) instead of only dark and light, and rejects anything else. If `galaxyhub.conf` does not exist yet, the Theme Manager only writes `theme.conf` and does not create it.
- **New: Settings > 8) Apply Git username and email to git.** The username and email you save in Settings were never used by anything. Option 8 shows the two `git config --global` commands it will run and does nothing unless you answer `y`. It needs both values, refuses an email that does not look like one, reports if `git` is missing or fails, and never runs by itself.
- Version 8.0. 172 tests in the main suite (9 new in `tests/test_round80.py`, using a stand-in `git`; your real git settings were not touched); the 64 PROTAC project tests are unchanged.

Not changed: the Python command in Settings is still only stored (the launchers choose `python3`, then `python`; set `PYTHON` in your shell to override them), `AUTHOR=Harpreet` in `config/config.conf`, the `dashboard/ai_dashboard_v3.py.bak` backup, and the PROTAC stack upgrade (still a plan in `projects/protac-ml/UPGRADE.md`; it needs a machine with the dependencies and network access).
