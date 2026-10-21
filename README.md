# sprk

## Disclaimer

This project is for educational and preservation purposes only.

- All trademarks, copyrights, and other intellectual property related to the original game and its associated franchise belong to their respective owners.
- This repository does not include any copyrighted game assets, binaries, or master data.
- Use this software at your own risk. The authors assume no responsibility for any damages or legal consequences resulting from its use.

## Features

- Accounts, quests, and rewards
- Heroes, equipment, and customization
- Inventory, crafting, and shops
- Events, summons, and pets
- Dungeons, raids, and multiplayer
- Arena, guilds, and community
- Replays, rankings, and supporting services
- Configuration and development tools

See [feature status](docs/feature-status.md) for implemented capabilities, testing status, limitations, and remaining work.

## Source layout

- `src/api/`: account, gameplay, GM, and protocol handlers
- `tests/`: Python tool and Windows process-lifetime checks

See [the scripts inventory](scripts/README.md) for active CI and development tools.

See [development checks](docs/development.md) before changing server behavior.

## Building the Server

### Prerequisites

- Rust 1.93+ ([Install from https://rustup.rs](https://rust-lang.org/tools/install/))
- SQLite ([bundled with the project](https://www.sqlite.org/download.html))

### VS Code Rust analysis

Install the analyzer and standard-library sources for your active Rust toolchain:

```bash
rustup component add rust-analyzer rust-src
```

The workspace settings use this toolchain's `rust-analyzer` from `PATH` instead
of the extension's bundled version, keeping analysis compatible with the compiler.
The parent SPRK workspace explicitly links `sprk-server/Cargo.toml`. After changing
these settings, run **rust-analyzer: Restart server** in VS Code.

### Build Steps

```bash
# Build in release mode
cargo build --release

# The binary will be at target/release/sprk-server.exe (Windows)
# Or target/release/sprk-server (Linux/Mac)
```

### Running the Server

`SPRK_SERVICE_MODE=game` (the default) runs the game services.

```bash
# Run the server (default port 8080)
cargo run --release

# Or run the binary directly
./target/release/sprk-server
```

The server will:

1. Create a SQLite database file (`sprk.db`) on first run
2. Initialize all required tables
3. Start listening on `http://0.0.0.0:8080`

## Credits

Thanks to Shamomylle/keirakoro/zanezonair for supporting this project.
