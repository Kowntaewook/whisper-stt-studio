"""Download pinned releases into the project's Windows model directory."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
MODELS = [
    ("whisper", "openai/whisper-small", "973afd24965f72e36ca33b3055d56a652f456b4d", "added_tokens.json config.json generation_config.json merges.txt model.safetensors normalizer.json preprocessor_config.json special_tokens_map.json tokenizer.json tokenizer_config.json vocab.json"),
    ("qwen", "Qwen/Qwen3-4B-Instruct-2507", "cdbee75f17c01a7cc42f958dc650907174af0554", "config.json generation_config.json merges.txt model-00001-of-00003.safetensors model-00002-of-00003.safetensors model-00003-of-00003.safetensors model.safetensors.index.json tokenizer.json tokenizer_config.json vocab.json")
]

def download(job):
    target, url = job
    if target.exists():
        return
    partial = target.with_name(target.name + ".part")
    print("Downloading", target.parent.name, target.name, flush=True)
    subprocess.run(["curl.exe", "--fail", "--location", "--silent", "--show-error", "--retry", "3", "--connect-timeout", "20", "--output", str(partial), url], check=True)
    partial.replace(target)

def prepare():
    jobs = []
    for folder, repo, revision, names in MODELS:
        dest = ROOT / "models" / folder
        dest.mkdir(parents=True, exist_ok=True)
        jobs.extend((dest / name, f"https://huggingface.co/{repo}/resolve/{revision}/{name}?download=true") for name in names.split())
    if shutil.disk_usage(ROOT).free < 12 * 1024**3 and any(not p.exists() for p, _ in jobs):
        raise RuntimeError("At least 12 GiB of free disk space is needed for the model files.")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download, jobs))
    print("Models ready.", flush=True)

if __name__ == "__main__":
    prepare()
