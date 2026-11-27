# Note

From now on this repo only serve as preservation purpose, it will not contains future improvements or bug fixes as they are now exclusive. Please understand this decision.

# SPRK

This repository holds both halves:

- **`server/`**: the game server, written in Rust, with a PostgreSQL database.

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

## Which section do you need?

| You want to…                           | Read                                                                | You need to install        |
| -------------------------------------- | ------------------------------------------------------------------- | -------------------------- |
| Play on your own PC                    | [Play on your own computer](#play-on-your-own-computer)             | Docker Desktop             |
| Run a server for friends or the public | [Host a server for other players](#host-a-server-for-other-players) | Docker on a Linux machine  |
| Change the server or the game          | [Contributing](#contributing)                                       | Rust, .NET, Python, Docker |

## Play on your own computer

### What you need

- A 64-bit Windows PC (Intel or AMD) with a few GB of free memory. The server
  also runs on Linux; the game itself needs Windows.
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), installed
  and running.
- It is shared as a ZIP; extract it anywhere.

### First-time setup

1. Download this repository: on GitHub, click **Code**, then **Download ZIP**,
   and extract it, for example to `C:\sprk`. You only need it for its
   `docker-compose.yml` and `.env.example` files.
3. Copy `.env.example` to a new file named `.env`, open it in a text editor
   (Notepad is fine) and change these lines:

    ```ini
    SPRK_DB_SUPERUSER_PASSWORD=type_a_long_random_password_here
    SPRK_DB_OWNER_PASSWORD=type_a_different_one_here
    SPRK_DB_APP_PASSWORD=and_a_third_one_here
    SPRK_DB_BACKUP_HOST_DIR=./data/db-backups
    SPRK_GM_KEY=
    ```

    Use three different passwords made of letters, digits, `-` and `_`. You never
    need to type them again; just do not change them later.

4. Open a terminal in the folder (in Windows Explorer, right-click the folder
   and choose **Open in Terminal**) and run:

    ```bash
    docker compose up -d
    ```

    The first start downloads the server and the current game update, which can
    take several minutes. It is ready when <http://localhost:8080/health> and
    <http://localhost:8081/health> both open in a browser.

### Everyday use

Run these in the same folder:

```bash
docker compose stop                            # stop the server
docker compose start                           # start it again
docker compose pull && docker compose up -d    # update to the latest version
```

Docker Desktop restarts the server when your computer starts, as long as Docker
Desktop itself starts.

Your game data stays in Docker between restarts and updates. A backup is written
to `data\db-backups` once a day; keep that folder. Never run
`docker compose down --volumes` or delete the `postgres-data` volume in Docker
Desktop: that deletes your accounts.

If something does not work, `docker compose ps` shows which part is not
running and `docker compose logs game` shows the server's messages.

### Upgrading from the SQLite version

Older versions kept the game data in a `sprk.db` file, which the current server
no longer reads. To bring it over once:

1. Start the current server once so it creates the new database, then stop the
   game with `docker compose stop game`.
2. Copy the data. The old file is still in the `game-data` volume and the
   database has no published port, so run the copy in a container on the
   stack's network. Volume and network names start with your folder's name
   (see `docker volume ls`); this example assumes the folder is `sprk`:

    ```bash
    docker run --rm --network sprk_default -v sprk_game-data:/data -v "$PWD/server/scripts/database":/w:ro \
      python:3.12-slim sh -c 'pip install -q "psycopg[binary]" && python -I /w/copy_sqlite_to_postgres.py /data/sprk.db --database-url "postgres://sprk_owner:<SPRK_DB_OWNER_PASSWORD>@postgres:5432/sprk"'
    ```

3. Start the game again with `docker compose start game`.

The copy only goes into a database without accounts, is all or nothing, checks
every table afterwards and leaves `sprk.db` unchanged. Running the server with
`start_server.bat` instead of Docker? See
[Bring over an old `sprk.db`](server/README.md#bring-over-an-old-sprkdb).

## Host a server for other players

This is the same Compose setup on an always-on Linux machine with Docker Engine
and the Compose plugin, or a Portainer stack using `docker-compose.yml`.

```bash
cp .env.example .env

sudo chown 999:999 /srv/sprk/db-backups
```

In `.env` (or the Portainer stack variables), set at least:

- `SPRK_GAME_HOST`: the address players reach, such as `192.168.1.10:8080`, or
  your domain with `SPRK_GAME_HTTPS=true` behind an HTTPS reverse proxy.
- The three `SPRK_DB_*_PASSWORD` values, as above. They apply when the database
  volume is first created.
- `SPRK_GM_KEY`: a random key of at least 32 characters for GM tools, or empty.

Every setting is explained in [`.env.example`](.env.example). Then start and check:

```bash
docker compose up -d
curl --fail http://localhost:8080/health
curl --fail http://localhost:8080/health/battle
curl --fail http://localhost:8081/health
```

| Service           | Address                 | Data                                                                                                    |
| ----------------- | ----------------------- | ------------------------------------------------------------------------------------------------------- |
| `game`            | `http://localhost:8080` | service state in the `game-data` volume                                                                 |
| `postgres`        | internal only           | game database in the `postgres-data` volume                                                             |
| `postgres-backup` | none                    | daily `pg_dump` files in `SPRK_DB_BACKUP_HOST_DIR`, optionally copied to `SPRK_DB_BACKUP_COPY_HOST_DIR` |

Chat and battle use `/ws/chat` and `/ws/battle` on the game port. The GM
listener stays on port 8082 of `SPRK_GM_BIND_IP` (loopback by default); never
expose it publicly.

Each server image is pinned to the game update it was built with and installs
it on startup, so updating the image updates the game for everyone.

More detail:

- [The database guide](docs/database-diagnostics.md): backups, restores,
  settings and diagnostics.

## Contributing

### How the pieces fit

```text
                                                                                   ▼
```

The Unity player and the 19 GB of game assets are never source and never live in
this repository. Only the game's own C# code (`Assembly-CSharp.dll`) and the
SPRK feature assemblies (`Sprk*.dll`) are built here; everything else comes
from an existing game folder or the pinned release.

### Repository layout

| Path                                                                      | Contents                                                             |
| ------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| [`server/`](server/README.md)                                             | Rust server, PostgreSQL migrations, tests, GM CLI and server scripts |
| `docs/`                                                                   | Guides: updates, CI, database, automation and more                   |
| `Dockerfile`, `Dockerfile.tests`, `docker-bake.hcl`, `docker-compose.yml` | Server image, test image and the Compose stack                       |
| `start_server.bat`                                                        | Local Windows development server                                     |

### Requirements

| Tool                                                                                        | Needed for                                                     |
| ------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| Git                                                                                         | Everything                                                     |
| [Rust 1.99+](https://rustup.rs)                                                             | The server                                                     |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/)                           | The local database, and building images                        |

### Set up a workspace

Clone this repository next to a game folder.

```text
<workspace>/
  sprk/          this repository
```

Run every command from the repository root.

### Work on the server

```bash
cargo build                 # debug build
start_server.bat            # Windows: database, update service and game on localhost
```

[`server/README.md`](server/README.md) covers the local development server,
configuration, tests, the native battle worker and GM tools.

### Tests and checks

```bash
cargo test --locked                                                  # needs SPRK_TEST_POSTGRES_URL, see server/README.md
python -m unittest discover -s server/scripts -t . -p "test_*.py"
```

See [the scripts inventory](docs/scripts.md) for every tool.

### Branches and releases

Commit to `development` (directly or by merging a feature branch), then open a
pull request from `development` into `main`. Nothing is
uploaded by hand.

### Documentation

| Guide                                                          | Topic                                            |
| -------------------------------------------------------------- | ------------------------------------------------ |
| [docs/android.md](docs/android.md)                             | Android build: open work                         |
| [docs/database-diagnostics.md](docs/database-diagnostics.md)   | PostgreSQL operations and performance            |
| [docs/scripts.md](docs/scripts.md)                             | Every script and its purpose                     |
| [docs/damage-formula.md](docs/damage-formula.md)               | Combat damage calculation                        |

## Credits

Thanks to Shamomylle/keirakoro/zanezonair for supporting this project.
