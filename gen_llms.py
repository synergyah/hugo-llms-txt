#!/usr/bin/env python3
"""gen_llms.py — generate `llms.txt` (llmstxt.org format) from a Hugo content directory.

    python3 gen_llms.py --content content --base-url https://example.com \
        --title "Example" --out static/llms.txt

    python3 gen_llms.py --content content --base-url https://example.com --check   # print only

Why a script instead of a static file: a hand-written `llms.txt` drifts from the site. A file generated
from `content/` cannot list a page that does not exist, and cannot forget a page that was added.

Rules it follows:
  - published content only (`draft: true` is skipped) and no `noindex: true` pages;
  - the URL comes from the front-matter `url` (canonical), else `/<slug>/`, else `/<file>/`;
  - sections whose `build.render` is `never` are skipped — they have no page to link to;
  - nothing is invented: no descriptions that are not in the content, no licence claims, no counts in prose.

Front matter is parsed with a small line reader, not a YAML library: it only needs top-level scalars and
the one nested key that matters (`build.render`). That keeps the tool dependency-free.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FM_RE = re.compile(r"^---\s*$")


def front_matter(text: str) -> dict[str, str]:
    """Top-level `key: value` pairs, plus dotted keys for one level of nesting (`build.render`)."""
    lines = text.splitlines()
    if not lines or not FM_RE.match(lines[0]):
        return {}
    fm: dict[str, str] = {}
    top = ""
    for line in lines[1:]:
        if FM_RE.match(line):
            break
        if ":" not in line or line.lstrip().startswith("#"):
            continue
        if line.startswith((" ", "\t")):
            if top:
                k, v = line.strip().split(":", 1)
                fm[f"{top}.{k.strip()}"] = v.strip().strip('"').strip("'")
            continue
        k, v = line.split(":", 1)
        top = k.strip()
        fm[top] = v.strip().strip('"').strip("'")
    return fm


def url_of(fm: dict, path: Path) -> str:
    """Canonical path: front matter `url`, else `slug`, else the file name."""
    u = fm.get("url") or ""
    if u:
        return u if u.startswith("/") else "/" + u
    slug = fm.get("slug") or path.stem
    return f"/{slug}/"


def _truthy(value: str) -> bool:
    return str(value).strip().lower() in ("true", "yes", "1")


def collect(content: Path) -> dict[str, list[tuple[str, str]]]:
    """{group: [(title, path)]} — `pages` (root files), `sections` (`_index.md`), one group per top-level dir.

    Groups with dates are ordered newest first; the rest alphabetically by path.
    """
    groups: dict[str, list[tuple[str, str]]] = {"pages": [], "sections": []}
    dated: dict[str, list[tuple[str, str, str]]] = {}

    for path in sorted(content.rglob("*.md")):
        fm = front_matter(path.read_text(encoding="utf-8", errors="replace"))
        if _truthy(fm.get("draft", "false")) or _truthy(fm.get("noindex", "false")):
            continue
        if str(fm.get("build.render", "")).lower() == "never":
            continue
        title = fm.get("title", "").strip() or path.stem
        rel = path.relative_to(content)

        if path.name == "_index.md":
            url = "/" + "/".join(rel.parts[:-1]) + "/" if len(rel.parts) > 1 else "/"
            groups["sections"].append((title, url))
            continue
        if len(rel.parts) == 1:
            groups["pages"].append((title, url_of(fm, path)))
            continue
        dated.setdefault(rel.parts[0], []).append((fm.get("date", ""), title, url_of(fm, path)))

    for group, items in dated.items():
        items.sort(key=lambda r: (r[0], r[2]), reverse=True)
        groups[group] = [(title, url) for _date, title, url in items]
    groups["pages"].sort(key=lambda p: p[1])
    groups["sections"].sort(key=lambda p: p[1])
    return groups


def build(content: Path, base_url: str, title: str, description: str = "",
          notes: list[str] | None = None) -> str:
    groups = collect(content)
    base = base_url.rstrip("/")
    out = [f"# {title}", ""]
    if description:
        out += [f"> {description}", ""]
    labels = {"pages": "Pages", "sections": "Sections"}
    for key in ("pages", "sections"):
        if groups.get(key):
            out += [f"## {labels[key]}", ""]
            out += [f"- [{t}]({base}{u})" for t, u in groups[key]]
            out.append("")
    for key, items in groups.items():
        if key in labels or not items:
            continue
        out += [f"## {key.replace('-', ' ').replace('_', ' ').title()}", ""]
        out += [f"- [{t}]({base}{u})" for t, u in items]
        out.append("")
    if notes:
        out += ["## Notes", ""] + [f"- {n}" for n in notes] + [""]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Generate llms.txt from a Hugo content directory")
    ap.add_argument("--content", default="content", help="Hugo content directory (default: content)")
    ap.add_argument("--base-url", required=True, help="site base URL, e.g. https://example.com")
    ap.add_argument("--title", default=None, help="site title (default: name of the content directory's parent)")
    ap.add_argument("--description", default="", help="one sentence about the site (optional)")
    ap.add_argument("--note", action="append", default=[], help="footer note, repeatable")
    ap.add_argument("--out", default="static/llms.txt", help="output file (default: static/llms.txt)")
    ap.add_argument("--check", action="store_true", help="print only, write nothing")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    content = Path(args.content)
    if not content.is_dir():
        print(f"error: content directory not found: {content}", file=sys.stderr)
        return 2
    title = args.title or content.resolve().parent.name
    text = build(content, args.base_url, title, args.description, args.note)

    if args.check:
        print(text)
        return 0
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    old = out.read_text(encoding="utf-8") if out.exists() else ""
    out.write_text(text, encoding="utf-8")
    if not args.quiet:
        n = text.count("\n- [")
        print(f"llms.txt: {n} links → {out}" + ("" if old != text else " (unchanged)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
