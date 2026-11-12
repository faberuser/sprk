# SPRK development instructions

## Repository layout

Run every command from the
repository root.

| Path | Contents |
| --- | --- |
| `server/` | Rust server (`src/`), PostgreSQL `migrations/`, `tests/`, `gm.py`, `scripts/` |
| `tables/`, `config/` | Server game tables and shared configuration |
| `docs/`, `Dockerfile*`, `docker-compose.yml` | Documentation, CI and container orchestration |

It holds the Unity player and assets, which are
never source: only `Assembly-CSharp.dll` and `Sprk*.dll` are built here.

## Shell and efficient inspection

- On Windows, prefer Git Bash when available for routine repository navigation,
  `git`, `rg`, and text inspection. On Linux/macOS, use the available native shell.
  Start Bash without profiles where possible
  (`--noprofile --norc`) to avoid prompt noise. If the command tool cannot select
  Git Bash directly, invoke that executable from PowerShell; for complex commands,
  pipe a literal here-string to `bash.exe --noprofile --norc -s` to avoid nested
  quoting and unintended PowerShell expansion.
- Use repository-relative paths where possible. Use `cygpath` when path
  conversion is needed and quote paths containing spaces or apostrophes.
  When invoking native Windows tools, use the path format they expect; Git Bash
  is not a Linux environment. Fall back to PowerShell when path conversion or
  native-tool compatibility makes it simpler.
- Use PowerShell for existing `.ps1` workflows, Windows services/process APIs,
  and Windows-specific administration. For deletion or moving files on Windows,
  use native PowerShell cmdlets with `-LiteralPath`; verify resolved targets
  before recursive operations. Keep each file operation within one shell.
- Reduce tool output: search scoped paths with `rg`, list candidate files before
  reading them, and return relevant line ranges or matches.

## Database performance and diagnostics

When given a game log, a database dump, a diagnostics report or a slow, failing
or locking server, follow [the database guide](docs/database-diagnostics.md):
handle the files as player data, load dumps only into a scratch container, run
`server/scripts/database/db_diagnostics.py`, and fix the cause in server code with a
regression test and before/after numbers.

## Development and deployment

- The normal deployment path is commit to `development`, PR, then merge to
  `main`.
  No routine SFTP upload or SSH deployment step is needed. A local signed release
  alone does not publish a GitHub release or deploy the host.
