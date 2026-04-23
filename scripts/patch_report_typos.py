"""Fix residual formatting issues in the final report docx.

Patches all XML parts of the docx. Run after build_phase2_report.py.
Applies to every XML part in the zip.
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

DOCX = Path("/Users/Alpes/Downloads/DAA_Project_Report_Phase1_23BCE0805.docx")

# Raw-XML substring replacements. Entities (&gt; etc.) appear as-is in docx XML.
REPLACEMENTS = [
    # Footer year inconsistency
    ("VOLUME XX, 2017", "VOLUME XX, 2026"),
    # Math formulas rendered as raw ascii in Phase-1 body
    ("min(a&gt;=0) ||Fa - y||^2",
     "min\u208a\u208c\u2081\u208c\u2080\u2009\u2016F\u2009a \u2212 y\u2016\u00b2"),
    # Simpler, more legible replacements:
    # NNLS objective
    ("min(a&gt;=0) ||Fa - y||^2", "min_{a \u2265 0}\u2009\u2016Fa \u2212 y\u2016\u00b2"),
    # Basis-function equation
    ("y_i = sum_c a_c f_c(n_i), a_c &gt;= 0",
     "y\u1d62 = \u03a3_c a_c\u2009f_c(n\u1d62),\u2002a_c \u2265 0"),
]


def patch_part(xml: str) -> tuple[str, int]:
    n = 0
    for a, b in REPLACEMENTS:
        if a in xml:
            xml = xml.replace(a, b)
            n += 1
    return xml, n


def main():
    assert DOCX.exists(), DOCX
    tmp = DOCX.with_suffix(".tmp.docx")
    total_hits = 0
    with zipfile.ZipFile(DOCX, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith(".xml") or item.filename.endswith(".rels"):
                try:
                    text = data.decode("utf-8")
                    patched, hits = patch_part(text)
                    if hits:
                        total_hits += hits
                        print(f"  {item.filename}: {hits} replacements")
                    data = patched.encode("utf-8")
                except UnicodeDecodeError:
                    pass
            zout.writestr(item, data)

    tmp.replace(DOCX)
    print(f"Wrote {DOCX} ({total_hits} total substring replacements)")


if __name__ == "__main__":
    main()
