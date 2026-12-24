# Note

From now on this repo only serve as preservation purpose, it will not contains future improvements or bug fixes as they are now exclusive. Please understand this decision.

# SPRK

A server emulator for a real-time RPG mobile game, written in Rust with a
PostgreSQL database.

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

## Run the server

You need [Docker](https://www.docker.com/products/docker-desktop/) with the
Compose plugin, on Windows or Linux (Intel or AMD).

1. Download this repository. You only need its `docker-compose.yml` and
   `.env.example` files.
2. In that folder, create two empty folders: `data/updates` and
   `data/db-backups`. On Linux, set their owners:

    ```bash
    sudo chown 10001:10001 data/updates
    sudo chown 999:999 data/db-backups
    ```

3. Copy `.env.example` to `.env` and change these lines:

    ```ini
    SPRK_DB_SUPERUSER_PASSWORD=type_a_long_random_password_here
    SPRK_DB_OWNER_PASSWORD=type_a_different_one_here
    SPRK_DB_APP_PASSWORD=and_a_third_one_here
    SPRK_DB_BACKUP_HOST_DIR=./data/db-backups
    SPRK_UPDATES_HOST_DIR=./data/updates
    SPRK_GM_KEY=
    ```

    Use three different passwords made of letters, digits, `-` and `_`. They
    apply when the database volume is first created, so do not change them later.

4. Start and check it:

    ```bash
    docker compose up -d
    curl --fail http://localhost:8080/health
    curl --fail http://localhost:8080/health/battle
    curl --fail http://localhost:8081/health
    ```

### Everyday use

```bash
docker compose stop                            # stop the server
docker compose start                           # start it again
docker compose pull && docker compose up -d    # update to the latest version
```

Game data stays in Docker between restarts and updates, and a backup is written
to `data/db-backups` once a day. Never run `docker compose down --volumes` or
delete the `postgres-data` volume: that deletes every account.

If something does not work, `docker compose ps` shows which part is not running
and `docker compose logs game` shows the server's messages.

### Host for other players

Use the same setup on an always-on machine, or a Portainer stack using
`docker-compose.yml`, and also set in `.env`:

- `SPRK_GAME_HOST`: the address players reach, such as `192.168.1.10:8080`, or
  your domain with `SPRK_GAME_HTTPS=true` behind an HTTPS reverse proxy.
- `SPRK_GM_KEY`: a random key of at least 32 characters for GM tools, or empty.

Every setting is explained in [`.env.example`](.env.example).

| Service           | Address                 | Data                                                                                                    |
| ----------------- | ----------------------- | ------------------------------------------------------------------------------------------------------- |
| `game`            | `http://localhost:8080` | service state in the `game-data` volume                                                                 |
| `updates`         | `http://localhost:8081` | signed releases in `SPRK_UPDATES_HOST_DIR`                                                              |
| `postgres`        | internal only           | game database in the `postgres-data` volume                                                             |
| `postgres-backup` | none                    | daily `pg_dump` files in `SPRK_DB_BACKUP_HOST_DIR`, optionally copied to `SPRK_DB_BACKUP_COPY_HOST_DIR` |

Chat and battle use `/ws/chat` and `/ws/battle` on the game port. The GM
listener stays on port 8082 of `SPRK_GM_BIND_IP` (loopback by default); never
expose it publicly.

## Upgrading from the SQLite version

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

## Development

| Path                                                                      | Contents                                                             |
| ------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| [`server/`](server/README.md)                                             | Rust server, PostgreSQL migrations, tests, GM CLI and server scripts |
| `config/`                                                                 | Shared configuration                                                 |
| `docs/`                                                                   | [Combat damage calculation](docs/damage-formula.md)                  |
| `Dockerfile`, `Dockerfile.tests`, `docker-bake.hcl`, `docker-compose.yml` | Server image, test image and the Compose stack                       |
| `start_server.bat`                                                        | Local Windows development server                                     |

You need Git, [Rust 1.99+](https://rustup.rs), Docker, and Python 3.11+ for the
server tools. Run every command from the repository root:

```bash
cargo build                 # debug build
start_server.bat            # Windows: database, update service and game on localhost
cargo test --locked         # needs SPRK_TEST_POSTGRES_URL, see server/README.md
python -m unittest discover -s server/scripts -t . -p "test_*.py"
```

[`server/README.md`](server/README.md) covers the local development server,
configuration, tests, the native battle worker and GM tools.

Commit to `development`, then open a pull request into `main`. Merging it builds
the server image and redeploys the public server.

## Credits

Thanks to Shamomylle/keirakoro/zanezonair for supporting this project.
