"""Flush stage progress and durations for long management jobs."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from time import perf_counter


@contextmanager
def timed_stage(write: Callable[[str], object], name: str) -> Iterator[None]:
    """Keep elapsed time visible on success as well as on failure."""
    started = perf_counter()
    write(f"{name}: iniciando…")
    try:
        yield
    except Exception:
        write(f"{name}: terminó con error en {perf_counter() - started:.1f} s")
        raise
    else:
        write(f"{name}: terminado en {perf_counter() - started:.1f} s")
