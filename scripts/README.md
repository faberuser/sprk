# Scripts

Run commands from the `sprk-server` repository root unless noted otherwise.

| Directory                  | Purpose                                                                                  | Main entry points                                                                                                             |
| -------------------------- | ---------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| [android/](android/)       | Android APK builds, content conversion, installation and bundled adapters                | `build_android_accounts.py`, `build_android_endpoint_test.py`, `convert_android_bundle_pack.py`, `install_android_content.py` |
| [server/](server/)         | Local service startup, process cleanup and Windows/Linux battle worker preparation       | `start_local_server.ps1`, `prepare_local_worker.py`, `linux_worker.py`, `smoke_linux_worker.py`                               |
| [docker/](docker/)         | Container startup, battle worker execution and health checks                             | `docker-entrypoint.sh`, `docker-battle-worker.sh`, `docker-healthcheck.sh`                                                    |
| [DllDisasm/](DllDisasm/)   | Read-only managed DLL inspection                                                         | `dotnet run --project scripts/DllDisasm -- ...`                                                                               |

The former root scripts now live in these directories; use their new paths.
Python tools support direct execution, for example:

```powershell
python scripts/server/linux_worker.py --help
```

Shared imports use the
`scripts` package. Discover release and worker regression tests recursively with:

`start_server.bat` at the repository root calls `server/start_local_server.ps1`.
Docker and GitHub Actions use the organized paths directly.
