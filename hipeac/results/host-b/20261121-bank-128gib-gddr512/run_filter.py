"""Run the later filter-by-key trace with the same 512-bit GDDR5 profile."""
from pathlib import Path
from runpy import run_path

replay = run_path(str(Path(__file__).with_name("run.py")))
replay["run_case"](
    "filter-by-key", "paper-size-filter-pim-modeled/ranks-16",
    "PIM Command Stats", "model_completion",
)
