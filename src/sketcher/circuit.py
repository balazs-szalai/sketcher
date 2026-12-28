"""Circuit diagrams written in circuitikz, drawn as part of a sketch."""

import copy
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ElementTree

from pyx import style, svgfile, trafo, unit

from .latex_setup import find_latex
from .sketcher import BaseShape

__all__ = ["Circuit"]

_SIZES = {
    -4: "tiny", -3: "scriptsize", -2: "footnotesize", -1: "small", 0: "normalsize",
    1: "large", 2: "Large", 3: "LARGE", 4: "huge", 5: "Huge",
}

_MARGIN = 5.0  # mm around the picture, for lines that stick out of its box

_DOCUMENT = r"""\documentclass{article}
%% no EPS images are used, and their package is not part of small LaTeX installs
\expandafter\def\csname ver@epstopdf-base.sty\endcsname{}
\usepackage{amsmath}
\usepackage[%(options)s]{circuitikz}
%(preamble)s
\begin{document}
\setbox0=\hbox{\%(size)s
\begin{circuitikz}[x=1mm, y=1mm]
%(code)s
\pgfpointanchor{current bounding box}{south west}\pgfgetlastxy{\skx}{\sky}
\typeout{SKETCHER-ORIGIN \skx\space\sky}
\end{circuitikz}}
\pdfhorigin=%(margin)smm \pdfvorigin=%(margin)smm
\pdfpagewidth=\dimexpr\wd0+2\pdfhorigin\relax
\pdfpageheight=\dimexpr\ht0+\dp0+2\pdfvorigin\relax
\shipout\box0
\end{document}
"""


def _tlmgr():
    path = shutil.which("tlmgr")
    return f'"{path}"' if path else "tlmgr"


def _compile(document):
    """Runs pdflatex. Returns the PDF and the lower left corner of the picture in mm."""
    find_latex()  # adds LaTeX to the PATH if it is not there yet
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        with open(os.path.join(folder, "circuit.tex"), "w", encoding="utf-8") as file:
            file.write(document)
        output = subprocess.run(
            ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "circuit.tex"],
            cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        ).stdout.decode("utf-8", errors="replace")

        origin = re.search(r"SKETCHER-ORIGIN (-?[\d.]+)pt (-?[\d.]+)pt", output)
        pdf_path = os.path.join(folder, "circuit.pdf")
        if origin is None or not os.path.exists(pdf_path):
            missing = re.search(r"File `([^']+)' not found", output)
            if missing:
                raise RuntimeError(
                    f"LaTeX does not have {missing.group(1)}. Install the circuit packages once,\n"
                    f"with TinyTeX or TeX Live:  {_tlmgr()} install circuitikz pgf xstring\n"
                    "with MiKTeX:  search for circuitikz under Packages in the MiKTeX Console"
                )
            error = output.find("\n!")
            message = output[error:].strip() if error >= 0 else output[-1500:]
            raise RuntimeError(f"LaTeX could not draw the circuit:\n{message[:1500]}")
        with open(pdf_path, "rb") as file:
            return file.read(), [float(v) * 25.4 / 72.27 for v in origin.groups()]


def _pdf_to_svg(pdf):
    """Converts the page to an SVG made of plain paths, which PyX can read."""
    try:
        import pymupdf
    except ImportError:
        import fitz as pymupdf
    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        root = ElementTree.fromstring(doc[0].get_svg_image(text_as_path=True))

    # Letters are defined once and then referred to, which PyX does not support
    svg = "{http://www.w3.org/2000/svg}"
    outlines = {path.get("id"): path.get("d") for path in root.iter(f"{svg}path") if path.get("id")}
    for definitions in root.findall(f"{svg}defs"):
        root.remove(definitions)
    for letter in root.iter(f"{svg}use"):
        letter.tag = f"{svg}path"
        letter.set("d", outlines[letter.get("{http://www.w3.org/1999/xlink}href")[1:]] or "M0 0")
    return ElementTree.tostring(root)


def _keep_dashes(item):
    """PyX loses the dashes of an imported picture after drawing it once, because
    it stores each pattern as a generator. Turn them into lists."""
    for child in getattr(item, "items", []):
        _keep_dashes(child)
    for value in vars(item).values():
        if isinstance(value, list):
            for attribute in value:
                if isinstance(attribute, style.dash):
                    attribute.pattern = list(attribute.pattern)


class Circuit(BaseShape):
    r"""Circuitikz (or any TikZ) drawing that can be placed on the canvas.

    code: what goes between \begin{circuitikz} and \end{circuitikz}. One unit is
        1 mm, so with the default position the coordinates are those of the sketch.
    position: where the point (0, 0) of the code is placed.
    size: text size from -4 to 5, as for Label.
    options: package options of circuitikz, e.g. "european" or "american".
    preamble: extra LaTeX for the preamble, e.g. \ctikzset or color definitions.

    Everything becomes vector paths. Unlike other shapes, lines and text are
    scaled together with the circuit.
    Clipping (\clip, path pictures) and shadings are not supported.
    """

    def __init__(self, code, position=(0, 0), size=0, options="european", preamble=""):
        x, y = position
        # The origin and two unit vectors, which record all transformations
        super().__init__(points=[(x, y), (x + 1, y), (x, y + 1)])
        print(_DOCUMENT % {
            "options": options,
            "preamble": preamble,
            "size": _SIZES[max(-4, min(5, int(size)))],
            "code": code,
            "margin": _MARGIN,
        })
        pdf, (left, bottom) = _compile(_DOCUMENT % {
            "options": options,
            "preamble": preamble,
            "size": _SIZES[max(-4, min(5, int(size)))],
            "code": code,
            "margin": _MARGIN,
        })
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            filename = os.path.join(folder, "circuit.svg")
            with open(filename, "wb") as file:
                file.write(_pdf_to_svg(pdf))
            self._svg = svgfile.svgfile(0, 0, filename, parsed=True, resolution=72)
        _keep_dashes(self._svg.svg.canvas)

        # The canvas knows the box of the lines, the SVG only that of the page
        self._picture = self._svg.canvas
        self._corner = (left - _MARGIN, bottom - _MARGIN)
        box = self._picture.bbox()
        self._box = (
            self._corner[0] + unit.tomm(box.left()),
            self._corner[1] + unit.tomm(box.bottom()),
            self._corner[0] + unit.tomm(box.right()),
            self._corner[1] + unit.tomm(box.top()),
        )

    def __deepcopy__(self, memo):
        # The picture never changes (and PyX cannot copy it), so copies share it
        new = copy.copy(self)
        new.points = list(self.points)
        memo[id(self)] = new
        return new

    def _render(self, c):
        (x0, y0), (x1, y1), (x2, y2) = self.points
        matrix = ((x1 - x0, x2 - x0), (y1 - y0, y2 - y0))
        to_canvas = trafo.trafo(matrix, (x0, y0))
        c.insert(self._picture, [trafo.translate(*self._corner), to_canvas])

    def get_bounding_box(self):
        (x0, y0), (x1, y1), (x2, y2) = self.points
        left, bottom, right, top = self._box
        corners = [
            (x0 + u * (x1 - x0) + v * (x2 - x0), y0 + u * (y1 - y0) + v * (y2 - y0))
            for u in (left, right) for v in (bottom, top)
        ]
        xs, ys = zip(*corners)
        return (min(xs), min(ys), max(xs), max(ys))
