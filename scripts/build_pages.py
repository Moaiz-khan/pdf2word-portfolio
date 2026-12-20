"""Build a self-contained GitHub Pages artifact; never copy user documents."""
import argparse
import concurrent.futures
import hashlib
import json
import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.28.3/full/"
PACKAGES = ["pymupdf", "pillow", "lxml", "typing-extensions"]


def fetch(url, target, sha256=None):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and (not sha256 or hashlib.sha256(target.read_bytes()).hexdigest() == sha256):
        return
    request = urllib.request.Request(url, headers={"User-Agent": "PDF2Word-static-build"})
    with urllib.request.urlopen(request, timeout=120) as response:
        data = response.read()
    if sha256 and hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError(f"Package integrity check failed: {target.name}")
    target.write_bytes(data)


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ROOT / "pages", destination, dirs_exist_ok=True)
    runtime = destination / "runtime"
    fetch(PYODIDE + "pyodide-lock.json", runtime / "pyodide-lock.json")
    lock = json.loads((runtime / "pyodide-lock.json").read_text())
    jobs = [(PYODIDE + name, runtime / name, None) for name in
            ("pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip")]
    for name in PACKAGES:
        package = lock["packages"][name]
        jobs.append((PYODIDE + package["file_name"], runtime / package["file_name"], package["sha256"]))
    # Pure Python wheels are bundled too: visitors never contact PyPI or a CDN.
    for package, version in (("python-docx", "1.2.0"),):
        with urllib.request.urlopen(f"https://pypi.org/pypi/{package}/{version}/json", timeout=30) as response:
            metadata = json.load(response)
        wheel = next(item for item in metadata["urls"] if item["filename"].endswith("py3-none-any.whl"))
        jobs.append((wheel["url"], runtime / wheel["filename"], wheel["digests"]["sha256"]))
    vendor = destination / "vendor"
    jobs += [
        ("https://cdn.jsdelivr.net/npm/tesseract.js@6.0.1/dist/tesseract.min.js", vendor / "tesseract.min.js", None),
        ("https://cdn.jsdelivr.net/npm/tesseract.js@6.0.1/dist/worker.min.js", vendor / "worker.min.js", None),
        ("https://cdn.jsdelivr.net/npm/@tesseract.js-data/eng@1.0.0/4.0.0_best_int/eng.traineddata.gz",
         vendor / "lang" / "eng.traineddata.gz", None),
    ]
    for variant in ("", "-simd", "-lstm", "-simd-lstm"):
        for suffix in (".wasm.js", ".wasm"):
            name = f"tesseract-core{variant}{suffix}"
            jobs.append((f"https://cdn.jsdelivr.net/npm/tesseract.js-core@6.0.0/{name}",
                         vendor / "core" / name, None))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(lambda job: fetch(*job), jobs):
            pass
    for name in ("__init__.py", "conversion/__init__.py", "conversion/analyzer.py",
                 "conversion/docx_writer.py", "conversion/text_extractor.py"):
        target = destination / "python" / "app" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "app" / name, target)
    (destination / ".nojekyll").touch()
    files = [path for path in destination.rglob("*") if path.is_file()]
    print(f"Built {len(files)} files, {sum(p.stat().st_size for p in files) / 1024**2:.1f} MiB at {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=str(ROOT / ".local" / "pages-site"))
    args = parser.parse_args()
    build(Path(args.output).resolve())
