#!/usr/bin/env python3
"""
memtop — macOS Application Memory Viewer

Usage:
    python3 memtop.py                  # one-shot snapshot
    python3 memtop.py -w               # watch mode, refresh every 3s
    python3 memtop.py -w 5             # watch mode, refresh every 5s
    python3 memtop.py -f safari        # filter by app name
    python3 memtop.py -n 20            # show top N apps (default: 30)
    python3 memtop.py -w -f chrome     # combine flags freely

Requirements:
    pip3 install psutil
"""

import argparse
import re
import sys
import time

try:
    import psutil
except ImportError:
    print("psutil is required.  Run:  pip3 install psutil")
    sys.exit(1)

# ── ANSI ────────────────────────────────────────────────────────────────────
RESET   = "\033[0m"
BOLD    = "\033[1m"
DIM     = "\033[2m"
CYAN    = "\033[96m"
WHITE   = "\033[97m"
YELLOW  = "\033[93m"
GREEN   = "\033[92m"
BLUE    = "\033[94m"
MAGENTA = "\033[95m"
RED     = "\033[91m"
CLEAR   = "\033[2J\033[H"


# ── helpers ──────────────────────────────────────────────────────────────────

def fmt_bytes(n: int) -> str:
    if n >= 1_073_741_824:
        return f"{n / 1_073_741_824:.1f} GB"
    return f"{n / 1_048_576:.1f} MB"


def mem_colour(mem: int) -> str:
    if mem >= 4 * 1_073_741_824:
        return RED + BOLD
    if mem >= 1_073_741_824:
        return RED
    if mem >= 512 * 1_048_576:
        return YELLOW
    if mem >= 128 * 1_048_576:
        return MAGENTA
    return WHITE


def bar_colour(ratio: float) -> str:
    if ratio < 0.40:
        return GREEN
    if ratio < 0.70:
        return YELLOW
    return RED


def make_bar(used: int, total: int, width: int = 18) -> str:
    ratio  = min(used / total, 1.0) if total else 0
    filled = round(ratio * width)
    col    = bar_colour(ratio)
    return col + "█" * filled + DIM + "░" * (width - filled) + RESET


def extract_app_name(proc) -> str | None:
    """Return a clean app name, or None to skip this process."""
    try:
        exe  = proc.exe()
        name = proc.name()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None

    # Prefer bundle name from .app path  e.g. /Applications/Safari.app/...
    m = re.search(r"/([^/]+)\.app/", exe or "")
    if m:
        return m.group(1)

    if not name or name.startswith("(") or name == "kernel_task":
        return None

    # Skip classic daemon naming pattern (short, lowercase, ends in 'd')
    if re.fullmatch(r"[a-z_\-]{2,24}d", name):
        return None

    # Skip helpers / extensions / updaters
    noisy = ("Helper", "Renderer", "GPU Process", "plugin", "extension",
             "crashpad", "keystone", "updater", "agent", "xpc", "com.")
    if any(t.lower() in name.lower() for t in noisy):
        return None

    return name


def collect(filter_term: str | None) -> tuple:
    """
    Returns (rows, total_ram, used_by_apps, swap_used, swap_total)
    rows = list of (app_name, bytes) sorted by memory desc
    """
    vm   = psutil.virtual_memory()
    swap = psutil.swap_memory()

    app_mem: dict[str, int] = {}

    for proc in psutil.process_iter(["name", "exe", "memory_info"]):
        try:
            mi = proc.info["memory_info"]
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

        if mi is None or mi.rss < 1_048_576:
            continue

        name = extract_app_name(proc)
        if name is None:
            continue

        if filter_term and filter_term.lower() not in name.lower():
            continue

        app_mem[name] = app_mem.get(name, 0) + mi.rss

    rows = sorted(app_mem.items(), key=lambda x: x[1], reverse=True)
    used = sum(v for _, v in rows)

    return rows, vm.total, used, swap.used, swap.total


# ── rendering ────────────────────────────────────────────────────────────────

def render(rows, total_ram, used_ram, swap_used, swap_total,
           top_n: int, filter_term: str | None, watch: bool, interval: int) -> str:

    NAME_W = 30
    MEM_W  = 10
    BAR_W  = 18
    PCT_W  =  6
    T = 2 + NAME_W + 3 + MEM_W + 3 + BAR_W + 3 + PCT_W + 2

    DIV   = CYAN + "─" * T + RESET
    THICK = CYAN + "═" * T + RESET

    lines = []
    a = lines.append

    a(THICK)

    # Title
    mode_tag   = f"  {DIM}[watch {interval}s  •  ctrl-c to quit]{RESET}" if watch else ""
    filter_tag = f"  {YELLOW}filter: {filter_term}{RESET}" if filter_term else ""
    a(f"  {BOLD}{CYAN}🍎  memtop{RESET}{filter_tag}{mode_tag}")
    a(THICK)

    # RAM
    ram_bar = make_bar(used_ram, total_ram, BAR_W)
    ram_pct = used_ram / total_ram * 100 if total_ram else 0
    a(f"  {BOLD}{WHITE}Total RAM :{RESET}  {CYAN}{fmt_bytes(total_ram)}{RESET}")
    a(f"  {BOLD}{WHITE}Apps used :{RESET}  {YELLOW}{fmt_bytes(used_ram)}{RESET}  "
      f"{ram_bar}  {YELLOW}{ram_pct:.1f}%{RESET}")

    # Swap
    if swap_total > 0:
        sw_bar = make_bar(swap_used, swap_total, BAR_W)
        sw_pct = swap_used / swap_total * 100
        a(f"  {BOLD}Swap  {RESET}  {CYAN}{fmt_bytes(swap_total):>8}{RESET}  total    "
          f"{YELLOW}{fmt_bytes(swap_used):>8}{RESET}  used     "
          f"{sw_bar}  {YELLOW}{sw_pct:.1f}%{RESET}")
    else:
        a(f"  {BOLD}Swap  {RESET}  {DIM}not in use{RESET}")

    a(THICK)

    # Column headers
    a(f"  {BOLD}{BLUE}{'Application':<{NAME_W}}{RESET}   "
      f"{BOLD}{BLUE}{'Memory':>{MEM_W}}{RESET}   "
      f"{BOLD}{BLUE}{'Usage':<{BAR_W}}{RESET}   "
      f"{BOLD}{BLUE}{'% RAM':>{PCT_W}}{RESET}")
    a(DIV)

    display_rows = rows[:top_n]

    for i, (name, mem) in enumerate(display_rows):
        bar  = make_bar(mem, total_ram, BAR_W)
        pct  = mem / total_ram * 100 if total_ram else 0
        col  = mem_colour(mem)
        dim  = DIM if i % 2 == 0 else ""
        disp = name[:NAME_W]

        a(f"  {dim}{WHITE}{disp:<{NAME_W}}{RESET}   "
          f"{col}{fmt_bytes(mem):>{MEM_W}}{RESET}   "
          f"{bar}   "
          f"{DIM}{pct:>{PCT_W}.1f}%{RESET}")

    a(DIV)
    shown = len(display_rows)
    total = len(rows)
    hint  = f"showing top {shown} of {total}" if total > top_n else f"{total} applications"
    ts    = time.strftime("%H:%M:%S")
    a(f"  {DIM}{hint}   updated {ts}{RESET}")
    a("")

    return "\n".join(lines)


# ── main ─────────────────────────────────────────────────────────────────────

def parse_args():
    p = argparse.ArgumentParser(
        prog="memtop",
        description="memtop — macOS application memory viewer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument(
        "-w", "--watch", nargs="?", const=3, type=int, metavar="SECS",
        help="watch mode: refresh every N seconds (default 3)",
    )
    p.add_argument(
        "-f", "--filter", metavar="NAME",
        help="only show apps whose name contains NAME (case-insensitive)",
    )
    p.add_argument(
        "-n", "--top", type=int, default=30, metavar="N",
        help="show top N applications (default 30)",
    )
    return p.parse_args()


def run_once(args, clear: bool = False):
    rows, total, used, sw_used, sw_total = collect(args.filter)
    watch    = args.watch is not None
    interval = args.watch if watch else 3
    out = render(rows, total, used, sw_used, sw_total,
                 args.top, args.filter, watch, interval)
    if clear:
        sys.stdout.write(CLEAR)
    print(out)


def main():
    args = parse_args()

    if args.watch is None:
        run_once(args)
        return

    # Watch mode
    run_once(args, clear=False)
    try:
        while True:
            time.sleep(args.watch)
            run_once(args, clear=True)
    except KeyboardInterrupt:
        print(f"\n{DIM}memtop exited.{RESET}\n")


if __name__ == "__main__":
    main()
