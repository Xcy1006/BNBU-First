"""Reuse a compatible Python environment or prepare a local one."""
from contextlib import contextmanager
from datetime import datetime
import os
from pathlib import Path
import platform
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
ENVIRONMENT = ROOT / ".venv-bnbu"
MODEL_PACKAGES = ("torch==2.11.0", "torchvision==0.26.0")
CPU_INDEX = "https://download.pytorch.org/whl/cpu"
PYPI_INDEX = "https://pypi.org/simple"
VENV_PYTHON = Path("Scripts/python.exe" if os.name == "nt" else "bin/python")
SYSTEM_PYTHON = Path("python.exe" if os.name == "nt" else "bin/python")
PYTHON_CHECK = "import sys; sys.exit(not ((3,11) <= sys.version_info[:2] <= (3,14) and sys.maxsize > 2**32))"
BASE_CHECK = "import sys; sys.exit(sys.prefix != sys.base_prefix)"
DEPENDENCY_CHECK = """
from importlib.metadata import PackageNotFoundError, version
import platform
import sys

if not ((3, 11) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32):
    sys.exit(1)
if sys.platform == "darwin" and platform.machine() != "arm64":
    sys.exit(1)
try:
    for name, expected in {
        "torch": "2.11.0", "torchvision": "0.26.0",
        "transformers": "4.57.6", "ultralytics": "8.4.215",
    }.items():
        if version(name).split("+")[0] != expected:
            sys.exit(1)
except PackageNotFoundError:
    sys.exit(1)

import cv2
import numpy
from PIL import Image
import torch
import torchvision
from transformers import ChineseCLIPModel, ChineseCLIPProcessor
from ultralytics import YOLO
try:
    import fastapi
    import multipart
    import uvicorn
except ImportError:
    sys.exit(2)
"""


@contextmanager
def setup_lock():
    with (ROOT / ".bnbu-setup.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError("Another setup is running. Let it finish and launch again.") from error
        yield


def run(python, *args, env, check=False, quiet=False):
    return subprocess.run(
        [str(python), "-B", *args], cwd=ROOT, env=env, check=check,
        stdout=subprocess.DEVNULL if quiet else None,
        stderr=subprocess.DEVNULL if quiet else None,
    ).returncode


def check(python, script, env):
    if not python.is_file():
        return 1
    try:
        return run(python, "-c", script, env=env, quiet=True)
    except OSError:
        return 1


def installed_pythons(env):
    yield Path(sys.executable)
    for variable, executable in (("VIRTUAL_ENV", VENV_PYTHON), ("CONDA_PREFIX", SYSTEM_PYTHON)):
        if env.get(variable):
            yield Path(env[variable]) / executable
    registry = Path.home() / ".conda" / "environments.txt"
    try:
        prefixes = registry.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError):
        return
    for prefix in prefixes:
        if prefix.strip():
            yield Path(prefix.strip()) / SYSTEM_PYTHON


def prepare_environment(env, base=None):
    python = ENVIRONMENT / VENV_PYTHON
    status = check(python, DEPENDENCY_CHECK, env)
    if status == 0:
        return python
    if check(python, PYTHON_CHECK, env) or (base is not None and status != 2):
        if ENVIRONMENT.exists():
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            backup = ROOT / f".venv-bnbu-backup-{stamp}"
            ENVIRONMENT.rename(backup)
            print(f"Moved the previous environment to {backup.name}.", flush=True)
        initializer = base or Path(sys.executable)
        inherit = ("--system-site-packages",) if base is not None else ()
        print(f"Creating a project environment with {initializer} ...", flush=True)
        run(initializer, "-m", "venv", *inherit, str(ENVIRONMENT), env=env, check=True)
        status = check(python, DEPENDENCY_CHECK, env)

    if status:
        print("Installing missing project dependencies. Internet access is required for setup.", flush=True)
        if run(python, "-m", "pip", "--version", env=env, quiet=True):
            run(python, "-m", "ensurepip", "--upgrade", env=env, check=True)
        pip = ("-m", "pip", "--isolated", "install", "--disable-pip-version-check",
               "--only-binary=:all:", "--timeout", "25", "--retries", "2")
        if status != 2 and sys.platform != "darwin":
            run(python, *pip, "--index-url", CPU_INDEX, *MODEL_PACKAGES, env=env, check=True)
        index = env.get("BNBU_PYPI_INDEX_URL") or PYPI_INDEX
        run(python, *pip, "--index-url", index, "-r", "requirements.txt", env=env, check=True)
        run(python, "-c", DEPENDENCY_CHECK, env=env, check=True)
    return python


def choose_environment(env):
    configured = env.get("BNBU_PYTHON")
    if configured:
        python = Path(configured)
        if check(python, DEPENDENCY_CHECK, env) == 0:
            return python

    env.pop("PYTHONPATH", None)
    local = ENVIRONMENT / VENV_PYTHON
    if check(local, DEPENDENCY_CHECK, env) == 0:
        return local
    base = None
    seen = {os.path.normcase(os.path.abspath(local))}
    for python in installed_pythons(env):
        key = os.path.normcase(os.path.abspath(python))
        if key in seen:
            continue
        seen.add(key)
        status = check(python, DEPENDENCY_CHECK, env)
        if status == 0:
            return python
        if status == 2 and base is None and check(python, BASE_CHECK, env) == 0:
            base = python
    with setup_lock():
        return prepare_environment(env, base)


def main():
    if not ((3, 11) <= sys.version_info[:2] <= (3, 14) and sys.maxsize > 2**32):
        print("BNBU-First requires 64-bit Python 3.11–3.14. Python 3.11 is recommended.", file=sys.stderr)
        return 1
    if sys.platform == "darwin" and platform.machine() != "arm64":
        print("This demo requires native Apple Silicon Python on macOS. See the README.", file=sys.stderr)
        return 1

    env = os.environ.copy()
    env.update(PYTHONUTF8="1", YOLO_AUTOINSTALL="false")
    try:
        python = choose_environment(env)
        print(f"Starting with Python environment: {python}", flush=True)
        return run(python, "-u", "-m", "startup_scripts.open_local", env=env)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"BNBU-First setup failed: {error}", file=sys.stderr)
        print("See README.md for the system requirements and setup steps.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
