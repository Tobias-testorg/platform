"""Duenner Wrapper um `gh api`. Kein eigenes Token-Handling: gh nutzt GH_TOKEN
(in Actions) oder den lokalen Login."""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")


def api(path, method="GET", body=None):
    """Gibt (status, daten) zurueck. status ist 200 bei Erfolg, sonst der HTTP-Code."""
    cmd = ["gh", "api", "-X", method, path, "-H", "X-GitHub-Api-Version: 2022-11-28"]
    stdin = None
    if body is not None:
        cmd += ["--input", "-"]
        stdin = json.dumps(body)
    proc = subprocess.run(cmd, input=stdin, capture_output=True, text=True)
    raw = proc.stdout.strip()
    try:
        data = json.loads(raw) if raw else None
    except ValueError:
        data = raw
    if proc.returncode == 0:
        return 200, data
    status = 0
    if isinstance(data, dict) and str(data.get("status", "")).isdigit():
        status = int(data["status"])
    return status or 500, data


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def save(name, data):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as fh:
        if isinstance(data, str):
            fh.write(data)
        else:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return path


def load_out(name):
    with open(os.path.join(OUT, name), encoding="utf-8") as fh:
        return json.load(fh)
