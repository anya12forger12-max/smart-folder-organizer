# Deploying Smart Folder Organizer (SFO)

SFO is a **one-shot Linux CLI**, not a service. The container packages the
`smart-folder-organizer` wheel (console script `sfo`) and has no runtime or
dev dependencies. It never deletes, overwrites, or modifies file contents;
every move is planned, journaled and reversible.

## Image layout

| Stage | Base | What happens |
|---|---|---|
| `builder` | `python:3.13-slim` | `python -m pip wheel --no-deps --wheel-dir /wheels .` |
| `runtime` | `python:3.13-slim` | Wheel installed with `pip --user` as non-root user `sfo` (UID/GID `1000` by default) |

- `ENTRYPOINT ["sfo"]` — arguments passed to `docker run` are CLI arguments.
- `WORKDIR /data` — bind-mount the folder you want organized here.
- SFO's own config, history, journals and caches live in `/var/lib/sfo` by
  default (a named volume in Compose), separate from your files in `/data`.

## Build

```sh
cd /path/to/smart-folder-organizer
docker build -t smart-folder-organizer:local .
```

If your host `./data` is not owned by UID/GID `1000`, rebuild with matching
IDs so the in-container user can write to the mount:

```sh
docker build \
  --build-arg UID="$(id -u)" \
  --build-arg GID="$(id -g)" \
  -t smart-folder-organizer:local .
```

With Compose, the same values come from `SFO_UID` / `SFO_GID` (default `1000`):

```sh
SFO_UID="$(id -u)" SFO_GID="$(id -g)" docker compose build
```

## Run with Docker

Create the host folder and preview first. `-it` is needed for confirmations;
use `--yes` only when you intend to apply the plan.

```sh
mkdir -p data

docker run --rm -it \
  -v "$PWD/data:/data" \
  -v sfo-state:/var/lib/sfo \
  smart-folder-organizer:local preview /data --details

docker run --rm -it \
  -v "$PWD/data:/data" \
  -v sfo-state:/var/lib/sfo \
  smart-folder-organizer:local organize /data --yes
```

Useful variants:

```sh
docker run --rm -it ... smart-folder-organizer:local organize /data --dry-run
docker run --rm -it ... smart-folder-organizer:local undo --list
docker run --rm -it ... smart-folder-organizer:local doctor
```

`--yes` skips the interactive prompt only; all safety checks still run.
Without `-it` and without `--yes`, SFO intentionally makes no changes.

## Run with Docker Compose

`docker-compose.yml` defines a single one-shot service named `sfo`. It mounts
`./data` to `/data`, keeps SFO state in the `sfo-state` named volume, and sets
`restart: "no"`.

```sh
docker compose build
docker compose run --rm sfo --version
docker compose run --rm sfo preview /data --details
docker compose run --rm sfo organize /data --yes

docker compose up          # runs the example `preview` command once, then exits
```

`docker compose run --rm sfo <args>` replaces the example `command` and appends
`<args>` to the `sfo` entrypoint.

## Environment variables

Copy `.env.example` to `.env` if you want a local overrides file. Compose
declares `env_file` as **optional**, so the stack works without it. For a bare
`docker run`, pass the file explicitly with `--env-file .env`. There are no
required secrets and no telemetry; do not put credentials in `.env`.

| Variable | Default in the image / Compose | Purpose |
|---|---|---|
| `XDG_CONFIG_HOME` | `/var/lib/sfo/config` | `settings.json`, `rules.toml` |
| `XDG_STATE_HOME` | `/var/lib/sfo/state` | history database, journals, locks |
| `XDG_CACHE_HOME` | `/var/lib/sfo/cache` | bounded scan/hash caches |
| `NO_COLOR` | unset | disable colored output when set (e.g. `1`) |

Compose sets the XDG paths inline so they always point at the persistent
volume; edit `docker-compose.yml` (or pass `-e` to `docker run`) to relocate
them. XDG overrides control locations only — they are not security boundaries.
All SFO-owned directories are created private (`0700`) and owned by the `sfo`
user.

### Backing up state

The `sfo-state` volume is required for `history`, `undo` and `recover`. Back it
up alongside any important data in `./data`:

```sh
mkdir -p backups
docker run --rm --entrypoint sh \
  -v sfo-state:/state \
  -v "$PWD/backups:/backup" \
  smart-folder-organizer:local \
  -c 'mkdir -p /backup && tar czf /backup/sfo-state.tgz -C /state .'
```

The host `backups/` directory must be writable by the container UID (or by the
UID set with `--build-arg UID`).

## Upgrade

The GitHub Actions workflow in `.github/workflows/docker.yml` builds the image
on pull requests and pushes to `main`, and publishes to GHCR from `main` using
`GITHUB_TOKEN`. Pull requests are build-only (no login, no push).

From a local checkout:

```sh
git pull --ff-only
docker tag smart-folder-organizer:local smart-folder-organizer:previous
docker compose build
docker compose run --rm sfo --version
docker compose run --rm sfo doctor
docker compose run --rm sfo preview /data --details
```

To use a published image instead (replace `OWNER` with the repository owner):

```sh
export SFO_IMAGE=ghcr.io/OWNER/smart-folder-organizer:main
docker pull "$SFO_IMAGE"
SFO_IMAGE="$SFO_IMAGE" docker compose run --rm sfo --version
```

Keep the same `sfo-state` volume across upgrades so history and undo metadata
remain available. Always run `preview` (and `doctor`) before applying changes
with a new image.

## Rollback

A rollback has two independent parts: the image and the file moves.

1. Restore the previous image while keeping the same mounts/volume:

   ```sh
   docker tag smart-folder-organizer:previous smart-folder-organizer:local
   docker compose run --rm sfo --version
   ```

   For a GHCR deployment, point `SFO_IMAGE` back at an earlier tag and
   `docker pull` it.

2. If files need to be restored, use SFO's journaled undo from the same
   `sfo-state` volume:

   ```sh
   docker compose run --rm sfo undo --list
   docker compose run --rm sfo undo <operation-id> --yes
   ```

Rolling back the image does **not** undo file moves. If the state volume was
removed or replaced, undo metadata is gone; restore it from your backup first.
