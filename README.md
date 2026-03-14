# memtop

A fast, colorful macOS application memory viewer for the terminal.

```
╔══════════════════════════════════════════════════════════╗
  🍎  memtop
╠══════════════════════════════════════════════════════════╣
  Total RAM :  16.0 GB
  Apps used :  9.3 GB  ████████░░░░░░░░░░  58.1%
  Swap       not in use
╠══════════════════════════════════════════════════════════╣
  Application                    Memory   Usage              % RAM
  ──────────────────────────────────────────────────────────
  Xcode                         3.2 GB   ██████████░░░░░░░░  20.1%
  Google Chrome                 1.8 GB   ███████░░░░░░░░░░░  11.1%
  Slack                       892.4 MB   ████░░░░░░░░░░░░░░   5.5%
  Safari                      441.2 MB   ██░░░░░░░░░░░░░░░░   2.7%
  ...
```

## Requirements

- macOS
- Python 3.9+
- [psutil](https://pypi.org/project/psutil/)

## Installation

**Quick install (adds `memtop` to `/usr/local/bin`):**

```bash
sudo bash install.sh
```

**Manual (run directly without installing):**

```bash
pip3 install psutil
python3 memtop.py
```

## Usage

```bash
memtop                    # one-shot snapshot
memtop -w                 # watch mode, refresh every 3s
memtop -w 5               # watch mode, refresh every 5s
memtop -f safari          # filter by app name (case-insensitive)
memtop -n 20              # show top 20 apps (default: 30)
memtop -w -f chrome       # combine flags freely
memtop --help             # all options
```

## How it works

memtop uses `psutil` to iterate over all running processes and aggregates their RSS memory usage by application. It:

- Groups processes under their `.app` bundle name (e.g. multiple Chrome processes → "Google Chrome")
- Filters out daemons, system helpers, and background agents automatically
- Color-codes memory usage by threshold (white → magenta → yellow → red)
- Shows a RAM and swap summary at the top

## License

MIT
