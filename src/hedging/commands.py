"""Commands for working on the repository, run as ``uv run <command>`` (see ``[project.scripts]``)."""

import argparse
import subprocess
import sys
import time
from datetime import datetime

import nbformat
from nbclient import NotebookClient

from hedging import paths

NOTEBOOK = paths.NOTEBOOKS / "hedging.ipynb"


def run_notebook() -> None:
    """Execute the notebook in a fresh kernel and save it, as "restart kernel and run all" followed by
    saving does in an editor, and report errors, output on stderr (warnings) and the slowest cells.
    With ``--strict``, output on stderr fails the run too: the check before a change is accepted."""
    parser = argparse.ArgumentParser(prog="run-notebook", description=run_notebook.__doc__)
    parser.add_argument("--strict", action="store_true", help="fail on output to stderr, such as warnings")
    strict = parser.parse_args().strict

    notebook = nbformat.read(NOTEBOOK, as_version=4)
    client = NotebookClient(
        notebook, kernel_name="python3", timeout=1800, allow_errors=True, record_timing=True,
        resources={"metadata": {"path": str(paths.NOTEBOOKS)}},
    )
    start = time.time()
    client.execute()
    nbformat.write(notebook, NOTEBOOK)

    errors, warnings, durations = [], [], []
    for number, cell in enumerate(notebook.cells):
        for output in cell.get("outputs", []):
            if output["output_type"] == "error":
                errors.append(f"cell {number}: {output['ename']}: {output['evalue']}")
            elif output.get("name") == "stderr":
                warnings.append(f"cell {number}: {output['text'].strip().splitlines()[0]}")
        timing = cell.metadata.get("execution", {})
        if "iopub.execute_input" in timing and "shell.execute_reply" in timing:
            began, ended = (
                datetime.fromisoformat(timing[key]) for key in ("iopub.execute_input", "shell.execute_reply")
            )
            durations.append(((ended - began).total_seconds(), number, cell.source.splitlines()[0]))

    print(f"Ran {NOTEBOOK.name} in {time.time() - start:.0f} s.")
    for title, lines in (("Errors", errors), ("Output on stderr", warnings)):
        print(f"{title}: {len(lines)}", *(f"  {line}" for line in lines), sep="\n")
    print("Slowest cells:", *(f"  {seconds:6.1f} s  cell {number}: {first[:70]}"
                              for seconds, number, first in sorted(durations, reverse=True)[:5]), sep="\n")
    if errors or (strict and warnings):
        sys.exit(1)


def check_types() -> None:
    """Type-check the package and the notebook's cells with the pyright version and settings that
    reproduce the editor's diagnostics (``[tool.pyright]`` in pyproject.toml)."""
    package = subprocess.run(["pyright"], cwd=paths.ROOT_DIR, check=False).returncode
    notebook = subprocess.run(["nbqa", "pyright", str(NOTEBOOK)], cwd=paths.ROOT_DIR, check=False).returncode
    sys.exit(package or notebook)
