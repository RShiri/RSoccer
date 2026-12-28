"""The updater runs on Windows and uses two things Linux (GitHub Actions) does not have. Where they are missing, a
stand-in takes their place, so the same tests check the same behaviour on both; on Windows the real ones are used.

  msvcrt     locks the updater's files. The stand-in really locks (fcntl.flock: a second open of a locked file is
             refused with OSError, as on Windows).
  taskkill   ends a competition's run that takes too long. The stand-in really ends the process it is given."""
import os
import shutil
import sys
import types

import pytest

try:
    import msvcrt  # noqa: F401
except ImportError:
    import fcntl

    fake = types.ModuleType("msvcrt")
    fake.LK_UNLCK, fake.LK_NBLCK = 0, 2                  # the values of the real module

    def locking(fd, mode, nbytes):
        if mode == fake.LK_NBLCK:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        elif mode == fake.LK_UNLCK:
            fcntl.flock(fd, fcntl.LOCK_UN)
        else:
            raise ValueError(f"msvcrt.locking mode {mode} is not in this stand-in")

    fake.locking = locking
    sys.modules["msvcrt"] = fake


@pytest.fixture(autouse=True)
def taskkill(tmp_path_factory, monkeypatch):
    if shutil.which("taskkill"):
        return
    folder = tmp_path_factory.mktemp("bin")
    tool = folder / "taskkill"
    tool.write_text(f"#!{sys.executable}\nimport os, signal, sys\n"
                    "os.kill(int(sys.argv[sys.argv.index('/PID') + 1]), signal.SIGKILL)\n")
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder) + os.pathsep + os.environ["PATH"])
