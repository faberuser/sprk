# Scripts

## Development tools

| File/directory                                   | Purpose                                                                          |
| ------------------------------------------------ | -------------------------------------------------------------------------------- |
| `DllDisasm/`                                     | Read-only DLL inspection tool documented in the repository README                |
| `patch.ps1`, `patch.bat`                         | Manual DLL/assets patching and restore entry points                              |
| `build_android_endpoint_test.py`                 | Build and verify a signed Android bootstrap-endpoint test APK                    |
| `build_android_accounts.py`, `android/`          | Build and verify the Android SPRK password-account test APK                      |
| `convert_android_bundle_pack.py`                 | Convert archived Android metadata to native JsonBin v2, verifying the value tree |
| `install_android_content.py`                     | Install a separately signed Android snapshot and verify every device file        |
| `start_local_server.ps1`                         | Start local game/update services; called by `../start_server.bat`                |
| `import_local_env.ps1`, `LocalServerLifetime.cs` | Local server environment loading and child-process cleanup                       |

The standalone WebSocket probe was removed because its test driver no longer
exists. Local development tools remain available independently of CI.
