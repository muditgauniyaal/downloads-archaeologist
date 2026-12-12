#!/usr/bin/env python3
"""downloads-archaeologist: dig up your Downloads folder.

Reports the oldest untouched files, the biggest, duplicate copies,
forgotten installers, screenshot sediment and every file with
"final" in the name. Estimates how much space you could reclaim.

It deletes NOTHING. There is no delete flag, on purpose. It digs,
it reports, you decide.

100% local. No server, no account, no network code. Nothing is
uploaded or stored anywhere. Zero dependencies.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import html
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

__version__ = "0.1.0"

INSTALLERS = {".dmg", ".exe", ".msi", ".pkg", ".deb", ".rpm", ".apk", ".appimage"}
ARCHIVES = {".zip", ".rar", ".7z", ".tar", ".gz", ".tgz", ".bz2", ".xz"}
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".bmp", ".tiff"}
DOCS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".md", ".csv"}


def human(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024
    return f"{size:.1f} TB"


def category(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in INSTALLERS:
        return "installers"
    if ext in ARCHIVES:
        return "archives"
    if "screenshot" in path.name.lower() or "screen shot" in path.name.lower():
        return "screenshots"
    if ext in IMAGES:
        return "images"
    if ext in DOCS:
        return "documents"
    return "other"


def normalized_stem(name: str) -> str:
    stem = Path(name).stem.lower()
    stem = re.sub(r"\s*\(\d+\)\s*$", "", stem)          # file (1), file (2)
    stem = re.sub(r"[-_ ]?(copy|final|real|v\d+|new|latest)\b", "", stem)
    return re.sub(r"[-_ ]+", " ", stem).strip()


def scan(root: Path, recursive: bool = False, hash_dupes: bool = False) -> list[dict]:
    paths = root.rglob("*") if recursive else root.iterdir()
    entries = []
    for path in paths:
        try:
            if not path.is_file() or path.is_symlink():
                continue
            st = path.stat()
        except OSError:
            continue
        entries.append({
            "name": path.name, "path": str(path),
            "size": st.st_size,
            "modified": datetime.fromtimestamp(st.st_mtime).date(),
            "category": category(path),
            "ext": path.suffix.lower() or "(none)",
        })
    if hash_dupes:
        by_size = collections.defaultdict(list)
        for e in entries:
            if e["size"] > 0:
                by_size[e["size"]].append(e)
        for group in by_size.values():
            if len(group) < 2:
                continue
            for e in group:
                h = hashlib.sha256()
                with open(e["path"], "rb") as f:
                    for chunk in iter(lambda: f.read(1 << 20), b""):
                        h.update(chunk)
                e["sha256"] = h.hexdigest()
    return entries


def analyze(entries: list[dict], today: date | None = None) -> dict:
    today = today or date.today()
    for e in entries:
        e["age_days"] = max((today - e["modified"]).days, 0)
    total_size = sum(e["size"] for e in entries)
    by_cat = collections.Counter()
    count_cat = collections.Counter()
    by_ext = collections.Counter()
    for e in entries:
        by_cat[e["category"]] += e["size"]
        count_cat[e["category"]] += 1
        by_ext[e["ext"]] += 1

    # duplicate groups: same normalized name + extension, or same hash
    groups: dict[str, list[dict]] = collections.defaultdict(list)
    for e in entries:
        key = e.get("sha256") or f"{normalized_stem(e['name'])}{e['ext']}"
        groups[key].append(e)
    dupes = [sorted(g, key=lambda e: e["modified"])
             for g in groups.values() if len(g) > 1]
    dupes.sort(key=lambda g: -sum(e["size"] for e in g[1:]))
    dupe_waste = sum(e["size"] for g in dupes for e in g[1:])

    old_installers = [e for e in entries if e["category"] == "installers"
                      and e["age_days"] > 90]
    reclaimable = dupe_waste + sum(e["size"] for e in old_installers)

    finals = [e for e in entries if "final" in e["name"].lower()]
    unnamed = [e for e in entries
               if re.match(r"(untitled|unnamed|document\d*|download|file\d*)",
                           e["name"], re.I)]
    empty = [e for e in entries if e["size"] == 0]
    ancient = [e for e in entries if e["age_days"] > 730]

    shame = min(100, round(
        min(len(entries), 500) / 500 * 25
        + min(total_size / 10_737_418_240, 1) * 25          # 10 GB
        + min(dupe_waste / max(total_size, 1), 1) * 25
        + (len(ancient) / max(len(entries), 1)) * 25))
    if not entries:
        verdict = "Empty. Either very disciplined or a fresh install."
    elif shame >= 70:
        verdict = "This is not a folder, it is an archaeological site."
    elif shame >= 40:
        verdict = "Sediment layers detected. Excavation recommended."
    elif shame >= 15:
        verdict = "Mild clutter. A weekend cleanup would fix it."
    else:
        verdict = "Suspiciously tidy. Who hurt you?"

    def brief(e):
        return {"name": e["name"], "size": e["size"],
                "size_human": human(e["size"]),
                "modified": str(e["modified"]), "age_days": e["age_days"],
                "category": e["category"]}

    return {
        "files": len(entries), "total_size": total_size,
        "total_human": human(total_size), "verdict": verdict,
        "shame_score": shame,
        "reclaimable": reclaimable, "reclaimable_human": human(reclaimable),
        "duplicate_groups": len(dupes), "duplicate_waste": dupe_waste,
        "duplicate_waste_human": human(dupe_waste),
        "oldest": [brief(e) for e in
                   sorted(entries, key=lambda e: e["modified"])[:5]],
        "biggest": [brief(e) for e in
                    sorted(entries, key=lambda e: -e["size"])[:5]],
        "categories": [{"category": c, "files": count_cat[c],
                        "size_human": human(by_cat[c])}
                       for c, _ in by_cat.most_common()],
        "top_extensions": by_ext.most_common(5),
        "finals": len(finals), "unnamed": len(unnamed),
        "empty": len(empty), "ancient": len(ancient),
        "old_installers": len(old_installers),
        "duplicates": [{"files": [e["name"] for e in g],
                        "waste_human": human(sum(e["size"] for e in g[1:]))}
                       for g in dupes[:5]],
    }


def render_text(r: dict) -> str:
    lines = [f"\n  ⛏️ DOWNLOADS-ARCHAEOLOGIST  -  {r['files']} files, "
             f"{r['total_human']}\n",
             f"  Verdict: {r['verdict']}",
             f"  Shame score: {r['shame_score']}/100   "
             f"Estimated reclaimable: {r['reclaimable_human']} "
             f"(report only, nothing deleted)\n"]
    if r["files"]:
        lines.append("  Oldest artefacts:")
        for e in r["oldest"]:
            lines.append(f"    {e['modified']}  {e['name']}  ({e['size_human']})")
        lines.append("\n  Biggest:")
        for e in r["biggest"]:
            lines.append(f"    {e['size_human']:>10}  {e['name']}")
        lines.append("\n  Sediment layers:")
        for c in r["categories"]:
            lines.append(f"    {c['category']:<14} {c['files']:>4} files  "
                         f"{c['size_human']}")
        if r["duplicates"]:
            lines.append(f"\n  Duplicate groups: {r['duplicate_groups']} "
                         f"({r['duplicate_waste_human']} of copies)")
            for d in r["duplicates"]:
                lines.append(f"    {d['waste_human']:>10} wasted: "
                             + ", ".join(d["files"][:4]))
        lines.append(f"\n  Files with 'final' in the name: {r['finals']}")
        lines.append(f"  Unnamed/untitled: {r['unnamed']}   Empty: {r['empty']}   "
                     f"Over 2 years old: {r['ancient']}   "
                     f"Old installers: {r['old_installers']}")
    lines.append("\n  Nothing was deleted, uploaded or stored. "
                 "You hold the shovel.\n")
    return "\n".join(lines)


def render_markdown(r: dict) -> str:
    out = [f"# ⛏️ Downloads Archaeologist\n\n**{r['files']} files, "
           f"{r['total_human']}.** {r['verdict']}\n",
           f"Shame score **{r['shame_score']}/100**, estimated reclaimable "
           f"**{r['reclaimable_human']}** (report only).\n",
           "## Oldest artefacts\n"]
    out += [f"- {e['modified']} - `{e['name']}` ({e['size_human']})"
            for e in r["oldest"]]
    out.append("\nGenerated locally by [downloads-archaeologist]"
               "(https://github.com/muditgauniyaal/downloads-archaeologist). "
               "Deletes nothing, uploads nothing.")
    return "\n".join(out)


def render_card(r: dict) -> str:
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="640" height="330" viewBox="0 0 640 330">
<style>.title{{font:700 28px system-ui,sans-serif;fill:#fff}}
.label{{font:15px system-ui,sans-serif;fill:#aaa}}
.score{{font:700 64px system-ui,sans-serif;fill:#fff}}
.foot{{font:13px system-ui,sans-serif;fill:#888}}</style>
<rect width="640" height="330" rx="16" fill="#141414"/>
<text x="32" y="56" class="title">⛏️ Downloads Archaeologist</text>
<text x="32" y="92" class="label">{r["files"]} files · {r["total_human"]} · {r["duplicate_groups"]} duplicate groups</text>
<text x="32" y="196" class="score">{r["shame_score"]}/100</text>
<text x="32" y="232" class="label">shame score · {html.escape(r["reclaimable_human"])} reclaimable</text>
<rect x="32" y="252" width="520" height="14" rx="7" fill="#2a2a2a"/>
<rect x="32" y="252" width="{5.2 * r["shame_score"]:.0f}" height="14" rx="7" fill="#2fd4a7"/>
<text x="32" y="306" class="foot">{html.escape(r["verdict"])}</text>
</svg>
'''


def _demo() -> list[dict]:
    def e(name, mb, modified):
        p = Path(name)
        return {"name": name, "path": name, "size": int(mb * 1_048_576),
                "modified": modified, "category": category(p),
                "ext": p.suffix.lower()}
    return [
        e("final_v2_REAL.pdf", 4.2, date(2024, 2, 11)),
        e("final_v2_REAL (1).pdf", 4.2, date(2024, 2, 12)),
        e("final_v2_REAL (2).pdf", 4.2, date(2024, 3, 1)),
        e("ChromeSetup.exe", 1.4, date(2023, 5, 20)),
        e("zoom.pkg", 92, date(2023, 9, 3)),
        e("Screenshot 2024-06-01 at 2.14.03 AM.png", 2.8, date(2024, 6, 1)),
        e("Screenshot 2024-06-01 at 2.15.44 AM.png", 3.1, date(2024, 6, 1)),
        e("untitled.zip", 480, date(2022, 11, 19)),
        e("resume-final-final.docx", 0.3, date(2025, 1, 15)),
        e("boarding-pass.pdf", 0.6, date(2026, 12, 1)),
    ]


def main(argv=None) -> None:
    p = argparse.ArgumentParser(
        prog="downloads-archaeologist",
        description="Dig up your Downloads folder. Deletes nothing.")
    p.add_argument("folder", nargs="?", default=str(Path.home() / "Downloads"),
                   help="folder to excavate (default: ~/Downloads)")
    p.add_argument("--recursive", action="store_true", help="dig subfolders too")
    p.add_argument("--hash", action="store_true",
                   help="exact duplicate detection by content hash (slower)")
    p.add_argument("--demo", action="store_true", help="fictional demo data")
    p.add_argument("--markdown", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--card", metavar="PATH", help="write a shareable SVG card")
    p.add_argument("--version", action="version",
                   version=f"downloads-archaeologist {__version__}")
    a = p.parse_args(argv)
    if a.demo:
        entries = _demo()
    else:
        root = Path(a.folder).expanduser()
        if not root.is_dir():
            sys.exit(f"not a folder: {a.folder}")
        entries = scan(root, recursive=a.recursive, hash_dupes=a.hash)
    result = analyze(entries)
    if a.card:
        Path(a.card).write_text(render_card(result), encoding="utf-8")
        print(f"card written: {a.card}", file=sys.stderr)
    if a.json:
        print(json.dumps(result, indent=2))
    elif a.markdown:
        print(render_markdown(result))
    else:
        print(render_text(result))


if __name__ == "__main__":
    main()
