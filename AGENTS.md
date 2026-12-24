# SPRK agent instructions

Read this before changing anything.

## Orientation

Run every command from the repository root.

| Path | Contents |
| --- | --- |
| `server/` | Rust server (`src/`), PostgreSQL `migrations/`, `tests/`, game `tables/`, `gm.py`, `scripts/` |
| `docs/`, `Dockerfile*`, `docker-compose.yml` | Damage formula and containers |

Folders outside the repository:

| Path | What it is | Rule |
| --- | --- | --- |
| `../sprk-android/base-apk` | Pinned original Android inputs: the original 4.88.8 APK and `Assetbundle/` (original Android bundles; `build/` hard-links into it) | Read only; cannot be regenerated, so never delete `../sprk-android` as a whole; game content, never commit |
| `target/`, `artifacts/` | Generated builds and test runs (ignored) | Safe to regenerate |

The Unity player, assets and tables are never source.

## Ground rules

- Never test against the public server; use the local one.
- Never delete or edit the game folders next to this repository.
- Never print or commit private keys, `.env` secrets, player databases or
  game assets. Never rotate keys to bypass a problem.
- Never edit an applied file in `server/migrations/`; add a new migration.
- Pushes to `main` deploy to the public server. Never push or merge to `main`
  unless the user explicitly asks for that step.
- Keep existing releases, backups and unrelated work. Report blockers plainly
  instead of working around a deliberate restriction.

## Shell and inspection

- On Windows, prefer Git Bash for navigation, `git`, `rg` and text inspection. Start it with `--noprofile --norc`. If the command tool cannot select
  Git Bash, pipe a literal here-string to `bash.exe --noprofile --norc -s` from
  PowerShell. On Linux/macOS, use the native shell.
- Use repository-relative paths. Discover the game and other folders from the
  workspace or configuration; do not assume a drive letter. Quote paths: game
  paths contain spaces and an apostrophe (`Player's Game_Data`). Use `cygpath` when
  native Windows tools need Windows paths.
- Use PowerShell for `.ps1` workflows, Windows process/service APIs, and for
  deleting or moving files (`-LiteralPath`, after checking the resolved target).
  Never delete recursively through a junction: the sandbox links to the real
  game's assets.
- Keep output small.

## Server work

- Build and test from the root: `cargo build`, and
  `SPRK_TEST_POSTGRES_URL=<server with CREATEDB> cargo test --locked`
  (see [server/README.md](server/README.md)). Add a regression test for each fix.
- The local stack is `start_server.bat` (database in the Docker container
  `sprk-postgres-local`, game on 8080, updates on 8081, GM on 8082).
- For a game log, database dump, diagnostics report or a slow, failing or
  locking server, treat the files as player data, load dumps only into a scratch container,
  run `server/scripts/database/db_diagnostics.py`, and fix the cause in server
  code with a regression test and before/after numbers.

## Development and deployment

- Flow: commit to `development`, open a PR into `main`, merge. The merge
  builds the server image and redeploys the public server.
