# SPRK development instructions

## Repository layout

The root Cargo workspace contains the Rust package in `server/`.
Run build and orchestration commands from the repository root. Shared `tables/`,
`config/`, documentation, CI and Docker orchestration files stay at root;
generated builds stay in `target/` or `artifacts/`.

## Shell and efficient DLL inspection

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
- Inspect managed DLLs with the repository's disassembly/patch tooling or an
  appropriate .NET decompiler. Target the needed types/methods; do not dump raw
  DLL bytes or entire assemblies into chat. Reuse local disassembly/decompilation
  output when helpful, checking the source DLL hash to avoid stale results and
  keeping generated output out of tracked source unless intentionally required.

## Database performance and diagnostics

When given a game log, a database dump, a diagnostics report or a slow, failing
or locking server, follow [the database guide](docs/database-diagnostics.md):
handle the files as player data, load dumps only into a scratch container, run
`server/scripts/database/db_diagnostics.py`, and fix the cause in server code with a
regression test and before/after numbers.
