"""Run a Fenced command with a Windows idle-sleep request for its lifetime."""
import ctypes
import runpy
import sys
from contextlib import contextmanager

CONTINUOUS = 0x80000000
SYSTEM_REQUIRED = 0x00000001


@contextmanager
def awake():
    set_state = ctypes.WinDLL("kernel32", use_last_error=True).SetThreadExecutionState
    set_state.argtypes = [ctypes.c_uint32]
    set_state.restype = ctypes.c_uint32
    previous = set_state(CONTINUOUS | SYSTEM_REQUIRED)
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        print("Idle sleep blocked for this run. The display can turn off.", flush=True)
        yield
    finally:
        if not set_state(previous | CONTINUOUS):
            raise ctypes.WinError(ctypes.get_last_error())
        print("Previous sleep settings restored.", flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("pilot", "sweep", "v2.runner", "defenses.runner", "phase4.runner", "phase4b.runner", "phase5.runner"):
        raise SystemExit("Usage: python no_sleep.py {pilot|sweep|v2.runner|defenses.runner|phase4.runner|phase4b.runner|phase5.runner} [arguments...]")
    module = "fenced." + sys.argv.pop(1)
    with awake():
        runpy.run_module(module, run_name="__main__", alter_sys=True)
