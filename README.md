# Smart Folder Organizer (SFO)

A privacy-first Linux CLI that turns folder cleanup into a **previewable, reversible plan**. SFO organizes files locally using project relationships, topics, metadata, and your own declarative TOML rules — it never deletes, overwrites, or modifies file contents.

## Why SFO

- **Local-only:** no network calls, no telemetry, no accounts, no cloud sync.
- **Pure Python:** standard library only, Python 3.11+ on Linux; no runtime dependencies.
- **Safety by construction:** plans are validated before execution, changes are journaled, the organization root is locked, and every completed operation can be undone.
- **Rules are data, not code:** `rules.toml` is parsed with `tomllib` and shape-checked; there is no `eval`, shell execution, or expression language.
- **Explainable:** analysis modules separate projects, topics, duplicates, naming, and confidence so you can see why a move was suggested.

## Install

```sh
python3 -m pip install .
```

This installs the `sfo` console script. For an isolated environment, run `./install.sh` instead and activate `.venv`. Development extras (`pytest`, `ruff`) are available via `python3 -m pip install '.[dev]'`. A one-shot Docker/Compose setup is also provided; see [DEPLOYMENT.md](DEPLOYMENT.md).

## Quick start

```sh
sfo preview ~/Downloads --details   # show the proposed moves; changes nothing
sfo organize ~/Downloads --yes      # apply the plan and record a journal
sfo undo                            # reverse the most recent operation
sfo history                         # audit previous operations
sfo doctor                          # check configuration, permissions, storage
```

`organize` asks for an exact confirmation unless `--yes` is given; safety validation still runs in both cases. Other commands: `status`, `rules`, `duplicates`, `inspect`, `protect`, `unprotect`, `ignore`, `unignore`, `protected`, `ignored`, `recover`, `config`, and `diagnostics`. Run `sfo --help` for details.

## How it works

Scanning and hashing feed analysis ([src/sfo/analysis/](src/sfo/analysis/)), which proposes groups and destinations. [src/sfo/planning/](src/sfo/planning/) validates the resulting plan, [src/sfo/execution/](src/sfo/execution/) applies it with a journal and preflight checks, and [src/sfo/undo/](src/sfo/undo/) plus [src/sfo/persistence/](src/sfo/persistence/) support history and recovery. Policy and containment checks live in [src/sfo/security/](src/sfo/security/); user rules are handled by [src/sfo/rules/](src/sfo/rules/).

## Where SFO keeps its data

| Path (XDG overridable) | Contents |
|---|---|
| `~/.config/sfo/` | `settings.json`, `rules.toml` |
| `~/.local/share/sfo/` | history database, transaction journals, locks |
| `~/.cache/sfo/` | bounded scan/hash caches |

SFO writes only to its own private state directories and the single folder you select. Uninstalling removes the application; your files, configuration, and history remain yours.

## Development

```sh
python3 -m pytest
python3 -m ruff check src
python3 scripts/release-gate.py
```

Further reading: [ONBOARDING.md](ONBOARDING.md), [TROUBLESHOOTING.md](TROUBLESHOOTING.md), [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md), and [docs/threat-model.md](docs/threat-model.md).

## License and repository

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 SFO contributors.

- **Home:** https://github.com/anya12forger12-max/smart-folder-organizer
- **Issues:** https://github.com/anya12forger12-max/smart-folder-organizer/issues
- **Code of conduct:** [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)

## Quick start — 1 or 2 commands

```bash
./setup.sh          # install dependencies
./setup.sh run      # start the project (when a run target exists)
```

`setup.sh` detects this repository's build system and installs the right toolchain
dependencies. Use `./setup.sh test` to run the available checks. If a project has no
standard run target, the script prints the correct command from the sections above.
