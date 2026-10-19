# Scripts

## Development tools

| File/directory                                   | Purpose                                                           |
| ------------------------------------------------ | ----------------------------------------------------------------- |
| `DllDisasm/`                                     | Read-only DLL inspection tool documented in the repository README |
| `patch.ps1`, `patch.bat`                         | Manual DLL/assets patching and restore entry points               |
| `start_local_server.ps1`                         | Start local game/update services; called by `../start_server.bat` |
| `import_local_env.ps1`, `LocalServerLifetime.cs` | Local server environment loading and child-process cleanup        |

The standalone WebSocket probe was removed because its test driver no longer
exists. Local development tools remain available independently of CI.
