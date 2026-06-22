"""Watcher agent — detects a new file the moment it appears.

Uses the `watchdog` library for true filesystem events when installed, and falls
back to a stdlib polling loop otherwise, so Scanclaw runs with zero third-party
dependencies. Either way, each new (and settled) file is handed to the pipeline.

A file is only processed once it has stopped growing for ``settle_seconds`` —
this avoids reading a half-written drop.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, Optional, Set

from scanclaw.config import Config
from scanclaw.pipeline import process
from scanclaw.report import ScanRecord

# Called with each ScanRecord as files are processed (CLI prints, etc.).
Sink = Callable[[ScanRecord], None]


def _is_ignored(path: Path, config: Config) -> bool:
    name = path.name
    if name.startswith("."):
        return True
    if name.endswith(".verdict.json"):
        return True
    # Never re-scan our own quarantine output.
    try:
        if config.quarantine_dir in path.parents:
            return True
    except (OSError, ValueError):
        pass
    return False


def _settled(path: Path, settle_seconds: float, poll: float = 0.2) -> bool:
    """Return True once the file size is stable for ``settle_seconds``."""
    try:
        last = path.stat().st_size
    except OSError:
        return False
    stable_for = 0.0
    while stable_for < settle_seconds:
        time.sleep(poll)
        try:
            size = path.stat().st_size
        except OSError:
            return False
        if size == last:
            stable_for += poll
        else:
            last = size
            stable_for = 0.0
    return True


def _handle(path: Path, config: Config, sink: Optional[Sink]) -> None:
    if not path.is_file() or _is_ignored(path, config):
        return
    if not _settled(path, config.settle_seconds):
        return
    record = process(path, config, enforce=True)
    if sink:
        sink(record)


def watch(config: Config, sink: Optional[Sink] = None, once: bool = False) -> None:
    """Block, watching ``config.watch_dir`` until interrupted.

    ``once=True`` drains any files already present and returns (used by tests and
    the `scan --dir` command).
    """
    config.ensure_dirs()

    if once:
        for path in sorted(config.watch_dir.iterdir()):
            if path.is_file():
                _handle(path, config, sink)
        return

    try:
        _watch_events(config, sink)
    except _WatchdogUnavailable:
        _watch_poll(config, sink)


class _WatchdogUnavailable(RuntimeError):
    pass


def _watch_events(config: Config, sink: Optional[Sink]) -> None:
    try:
        from watchdog.events import FileSystemEventHandler  # type: ignore
        from watchdog.observers import Observer  # type: ignore
    except ImportError as exc:
        raise _WatchdogUnavailable from exc

    seen: Set[str] = set()

    class _Handler(FileSystemEventHandler):
        def on_created(self, event):
            if not event.is_directory:
                self._dispatch(Path(event.src_path))

        def on_moved(self, event):
            if not event.is_directory:
                self._dispatch(Path(event.dest_path))

        def _dispatch(self, path: Path):
            key = str(path)
            if key in seen:
                return
            seen.add(key)
            try:
                _handle(path, config, sink)
            finally:
                seen.discard(key)

    observer = Observer()
    observer.schedule(_Handler(), str(config.watch_dir), recursive=False)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()


def _watch_poll(config: Config, sink: Optional[Sink]) -> None:
    known: Set[str] = {str(p) for p in config.watch_dir.iterdir() if p.is_file()}
    # Process anything already sitting there at startup.
    for path in sorted(config.watch_dir.iterdir()):
        if path.is_file():
            _handle(path, config, sink)
    try:
        while True:
            time.sleep(config.poll_interval)
            current = {str(p) for p in config.watch_dir.iterdir() if p.is_file()}
            for key in sorted(current - known):
                _handle(Path(key), config, sink)
            known = {str(p) for p in config.watch_dir.iterdir() if p.is_file()}
    except KeyboardInterrupt:
        pass
