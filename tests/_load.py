"""Load the skill scripts as modules. They live in folders with dashes in the
name, so they cannot be imported the normal way."""
import importlib.util
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_cache = {}


def path(rel):
    return os.path.join(ROOT, *rel.split("/"))


def load(rel):
    if rel in _cache:
        return _cache[rel]
    name = "xs_" + rel.replace("/", "_").replace("-", "_").replace(".py", "")
    spec = importlib.util.spec_from_file_location(name, path(rel))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    _cache[rel] = mod
    return mod


def run(rel, *args, stdin=None, env=None):
    """Run a script as the user would. Returns (exit code, stdout, stderr)."""
    full_env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if env:
        full_env.update(env)
    p = subprocess.run([sys.executable, path(rel)] + list(args), input=stdin,
                       capture_output=True, text=True, encoding="utf-8", env=full_env)
    return p.returncode, p.stdout, p.stderr
