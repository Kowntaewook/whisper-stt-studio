"""Download the pinned model files without mixing weights from older deployments."""
import json
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODELS = json.loads((ROOT / "model-files.json").read_text(encoding="utf-8"))


def model_dir(role):
    model = MODELS[role]
    return ROOT / "models" / model["repo"].split("/")[-1] / model["revision"]


def download(job):
    target, url, size = job
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    print("Downloading", target.parents[1].name, target.name, flush=True)
    subprocess.run([
        "curl.exe", "--fail", "--location", "--silent", "--show-error", "--retry", "3",
        "--connect-timeout", "20", "--output", str(partial), url,
    ], check=True)
    if partial.stat().st_size != size:
        raise RuntimeError(f"Incomplete download: {target.name}")
    partial.replace(target)


def prepare():
    jobs = []
    for role, model in MODELS.items():
        dest = model_dir(role)
        dest.mkdir(parents=True, exist_ok=True)
        for name, size in model["files"].items():
            target = dest / name
            if not target.is_file() or target.stat().st_size != size:
                url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/{name}?download=true"
                jobs.append((target, url, size))
    required = sum(size for _, _, size in jobs)
    if required > shutil.disk_usage(ROOT).free:
        raise RuntimeError(f"Model download needs {required / 1024**3:.1f} GiB of free space.")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, jobs))
    print("Models ready.", flush=True)


if __name__ == "__main__":
    prepare()
