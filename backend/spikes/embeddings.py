"""Spike A: does the embedding model fit Render's free tier (512 MB, 0.1 CPU)?"""

import sys
import time

# Imported so the memory reading includes what the real server will load.
import docx  # noqa: F401
import fastapi  # noqa: F401
import pdfplumber  # noqa: F401
from fastembed import TextEmbedding

MODEL = "BAAI/bge-small-en-v1.5"


def peak_memory_mb() -> float:
    if sys.platform == "win32":
        import psutil

        return psutil.Process().memory_info().peak_wset / 1024**2
    with open("/proc/self/status") as status:
        line = next(line for line in status if line.startswith("VmHWM:"))
    return int(line.split()[1]) / 1024


def similarity(a, b) -> float:
    return float(a @ b / ((a @ a) ** 0.5 * (b @ b) ** 0.5))


started = time.perf_counter()
model = TextEmbedding(MODEL, threads=1)
if "--download-only" in sys.argv:
    sys.exit(0)
loaded = time.perf_counter()

# About the size of one analysis: resume bullets plus job requirements.
lines = [
    f"Built and tested a REST API with Python and PostgreSQL for project number {n}, "
    "cutting response time and writing documentation for the team."
    for n in range(60)
]
list(model.embed(lines, batch_size=8))
embedded = time.perf_counter()

pairs = {
    "paraphrase": ("Experience building REST APIs", "Developed HTTP web services for clients"),
    "related": ("Experience with cloud deployment", "Wrote unit tests for a Python library"),
    "unrelated": ("Experience building REST APIs", "Organised the college cultural festival"),
}
scores = {name: similarity(*model.embed(list(pair))) for name, pair in pairs.items()}

print(f"load_seconds={loaded - started:.1f}")
print(f"embed_60_lines_seconds={embedded - loaded:.1f}")
print(f"peak_memory_mb={peak_memory_mb():.0f}")
print("similarity " + " ".join(f"{name}={value:.2f}" for name, value in scores.items()))
