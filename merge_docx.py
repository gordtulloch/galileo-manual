#!/usr/bin/env python3
"""Merge every chapter in manual.toml into one Word document (build/Galileo-Manual.docx).

Reuses the PDF build's chapter loading (appendix articles folded in, 'Contents' lists dropped), turns the
wiki-style cross-links into in-document links, and lets pandoc write the .docx with a contents field.
Usage: python merge_docx.py [--version X] [--output path.docx]
"""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

import build_manual as bm
import docx_tools as dt


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version")
    ap.add_argument("--output")
    args = ap.parse_args()

    cfg = bm.load_config()
    m = cfg["manual"]
    version = args.version or m.get("version", "auto")
    if version == "auto":
        version = bm.auto_version(bm.resolve_dir(cfg["paths"]["galileo"]))

    chapters, n, a = [], 0, 0
    for e in cfg["chapter"]:
        app = bool(e.get("appendix"))
        chapters.append(bm.Chapter(e, n + 1, a, cfg["paths"]))
        a, n = (a + 1, n) if app else (a, n + 1)
    for ch in chapters:
        bm.load_chapter(ch, cfg["paths"])
    page_map: dict[str, bm.Chapter] = {}
    for c in chapters:
        for name in [c.page_name, *c.appended_pages]:
            page_map.setdefault(name, c)

    link = re.compile(r"\]\((?!https?:|mailto:)([^)#\s]*)(?:#([^)\s]*))?\)")

    def convert(ch: bm.Chapter) -> str:
        def fix(mo: re.Match) -> str:
            page, frag = mo.group(1), mo.group(2)
            if not page and not frag:
                return mo.group(0)
            target = ch if not page else page_map.get(Path(page).stem)
            if target is None:
                return mo.group(0)
            if frag and gh(frag) in target.anchors:
                return f"](#{target.slug}-{gh(frag)})"
            return f"](#{target.slug})"

        out, fenced = [], False
        for line in ch.raw.split("\n"):
            if re.match(r"^\s*(```|~~~)", line):
                fenced = not fenced
            elif not fenced:
                h = re.match(r"^(#{2,6})\s+(.+?)\s*$", line)
                if h:
                    line = f"{h.group(1)} {h.group(2)} {{#{ch.slug}-{gh(h.group(2))}}}"
                else:
                    line = link.sub(fix, line)
            out.append(line)
        return "\n".join(out)

    gh = bm.gh_slug
    parts = [
        "---\n"
        f'title: "{m["title"]}"\nsubtitle: "{m.get("subtitle", "")} — version {version}"\n'
        f'author: "{m.get("author", "")}"\n---\n'
    ]
    for ch in chapters:
        parts.append(f"# {ch.label}. {ch.title} {{#{ch.slug}}}\n\n{convert(ch)}\n")
    text = "\n".join(parts)

    out = bm.resolve_dir(args.output) if args.output else bm.ROOT / "build" / "Galileo-Manual.docx"
    out.parent.mkdir(parents=True, exist_ok=True)
    src = bm.ROOT / "build" / "merged.md"
    src.write_text(text, encoding="utf-8")
    ref = bm.ROOT / "templates" / "reference.docx"
    cmd = [dt.pandoc_exe(), str(src), "-f", "gfm+implicit_figures+attributes+yaml_metadata_block", "-t", "docx",
           "--toc", f"--toc-depth={int(m.get('toc_depth', 2))}", "--lua-filter",
           str(bm.ROOT / "templates" / "pagebreak.lua"), "-o", str(out)]
    if ref.is_file():
        cmd += ["--reference-doc", str(ref)]
    subprocess.run(cmd, check=True)
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
