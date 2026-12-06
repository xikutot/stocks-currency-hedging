from __future__ import annotations

import hashlib
import io
from collections.abc import Callable
from pathlib import Path
from urllib.parse import quote

import pandas as pd
from IPython.display import Markdown, display
from matplotlib.figure import Figure
from pandas.io.formats.style import Styler
from PIL import Image

from hedging import paths

_GROUP_RULE = [{
    "selector": "tbody tr:has(th[rowspan]):not(:first-child) > *",
    "props": "border-top: 4px solid #888;",
}]


def _artifact_path(name: str, directory: Path) -> Path:
    """Resolve a bare filename inside an artifact directory."""
    candidate = Path(name)
    if str(candidate) != candidate.name:
        raise ValueError("Pass a filename, not a path.")
    return directory / candidate


def _same_bytes(path: Path, payload: bytes) -> bool:
    """Return True if ``path`` already holds ``payload`` byte for byte."""
    return path.exists() and path.read_bytes() == payload


def _same_pixels(path: Path, png: bytes) -> bool:
    """Return True if the existing PNG has the same pixels as ``png``.

    PNG bytes are a poor proxy: another matplotlib or Pillow version re-encodes
    the same picture differently, so comparing pixels keeps an unchanged figure
    out of the diff.
    """
    try:
        with Image.open(path) as existing, Image.open(io.BytesIO(png)) as rendered:
            if existing.size != rendered.size:
                return False
            return (
                existing.convert("RGBA").tobytes()
                == rendered.convert("RGBA").tobytes()
            )
    except OSError:
        return False


def _write_if_changed(
    path: Path,
    payload: bytes,
    same: Callable[[Path, bytes], bool],
) -> None:
    """Atomically replace ``path`` unless ``same`` says it already matches."""
    if same(path, payload):
        return

    temporary = path.with_name(f"{path.name}.tmp")
    try:
        temporary.write_bytes(payload)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _uses_index(data: pd.DataFrame | pd.Series) -> bool:
    """Keep an index that carries labels, but not a default row number."""
    return not isinstance(data.index, pd.RangeIndex)


def _without_negative_zero(data: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    """``data`` with -0.0, which rounding leaves from tiny negative numbers, turned into 0.0."""
    if isinstance(data, pd.Series):
        return data + 0.0 if pd.api.types.is_numeric_dtype(data) else data
    numeric = data.select_dtypes("number").columns
    cleaned = data.copy()
    cleaned[numeric] = cleaned[numeric] + 0.0
    return cleaned


def table(
    data: pd.DataFrame | pd.Series,
    *,
    save: str | None = None,
    index: bool | None = None,
    style: Callable[[pd.DataFrame], Styler] | None = None,
) -> None:
    """Display ``data``, or save it as ``save`` and display the reloaded CSV,
    through ``style`` if one is given, with a rule between groups of a multi-level index."""
    data = _without_negative_zero(data)
    if save is None:
        shown = data
    else:
        keep_index = _uses_index(data) if index is None else index
        path = _artifact_path(save, paths.TABLES_DIR)
        buffer = io.StringIO()
        data.to_csv(buffer, index=keep_index)
        _write_if_changed(path, buffer.getvalue().encode("utf-8"), _same_bytes)
        shown = pd.read_csv(path, index_col=list(range(data.index.nlevels)) if keep_index else None)

    with pd.option_context("display.max_colwidth", None):
        if style is None:
            display(shown)
        else:
            styled = style(shown).set_table_styles(_GROUP_RULE, overwrite=False)
            # The Styler's default id is random and its plain-text form names a memory address, both of
            # which would change the kept output on every run; an id from the table's content and the
            # table as plain text stay the same as long as the table does.
            styled = styled.set_uuid(hashlib.sha256(shown.to_csv().encode()).hexdigest()[:8])
            display({"text/html": styled.to_html(), "text/plain": shown.to_string(na_rep="N/A")}, raw=True)


def diverging(columns: list[str]) -> Callable[[pd.DataFrame], Styler]:
    """Style that colours ``columns`` from red (negative) through white (zero) to blue (positive),
    on one scale symmetric around zero, shows every number with two decimals and empty cells as N/A."""

    def style(data: pd.DataFrame) -> Styler:
        limit = data[columns].abs().max().max()
        gradient = data.style.background_gradient(cmap="RdBu", vmin=-limit, vmax=limit, subset=columns)
        return gradient.format(precision=2, na_rep="N/A")

    return style


def text(name: str) -> None:
    """Display the Markdown file ``name`` from the texts folder."""
    display(Markdown(_artifact_path(name, paths.TEXTS_DIR).read_text(encoding="utf-8")))


def decimals(places: int) -> Callable[[pd.DataFrame], Styler]:
    """Style that shows every number with ``places`` decimals and empty cells as N/A."""

    def style(data: pd.DataFrame) -> Styler:
        return data.style.format(precision=places, na_rep="N/A")

    return style


def linked(url: Callable[[str], str], columns: list[str] | None = None) -> Callable[[pd.DataFrame], Styler]:
    """Style that shows each cell of ``columns`` (all if None) as a link to ``url(cell)``; empty cells
    stay empty."""

    def style(data: pd.DataFrame) -> Styler:
        return data.style.format(lambda value: f'<a href="{url(value)}">{value}</a>', na_rep="", subset=columns)

    return style


def _markdown_link(path: Path) -> str:
    """Return the Markdown reference for a persisted artifact."""
    description = path.stem.replace("_", " ").replace("-", " ")
    description = (
        description.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
    )
    link = path.relative_to(paths.NOTEBOOKS).as_posix()
    return f"![{description}]({quote(link, safe='._-/')})"


def figure(fig: Figure, *, save: str | None = None) -> None:
    """Display ``fig``, or write it as a PNG and print its Markdown reference."""
    if save is None:
        display(fig)
        return

    path = _artifact_path(save, paths.FIGURES_DIR)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=160)
    _write_if_changed(path, buffer.getvalue(), _same_pixels)
    print(_markdown_link(path))
