#!/usr/bin/env python3
"""Assemble the GitHub Pages site: every verified pack in packs/ plus an
index page that states the credit line, the licence and the rights note.

The page text is generated from the packs that were actually built, so it
cannot claim a juz that is not there.
"""
import hashlib, json, os, re, shutil

CREDIT = ("Audio: QuranHive word-by-word Quran audio "
          "(https://huggingface.co/datasets/quranhive/quran_word_by_word_audio). "
          "Licence: CC BY 4.0. Reciter not established. "
          "Rights status of the recordings is marked unclear.")


def juz_of_name(name):
    m = re.match(r"juz-(\d{2})-word-audio\.zip$", name)
    return int(m.group(1)) if m else None


def main():
    os.makedirs("dist", exist_ok=True)
    rows = []
    for name in sorted(os.listdir("packs")):
        if not name.endswith(".zip"):
            continue
        dst = os.path.join("dist", name)
        shutil.copyfile(os.path.join("packs", name), dst)
        data = open(dst, "rb").read()
        rows.append((name, len(data), hashlib.sha256(data).hexdigest()))

    juz = sorted(j for j in (juz_of_name(n) for n, _, _ in rows) if j)
    missing = [j for j in range(1, 31) if j not in juz]
    if len(juz) == 1:
        have_text = f"juz {juz[0]}"
    else:
        have_text = ("juz " + ", ".join(str(j) for j in juz[:-1])
                     + f" and juz {juz[-1]}")

    html = [
        "<!doctype html>",
        '<meta charset="utf-8">',
        "<title>elemam word audio packs</title>",
        "<h1>elemam word audio packs</h1>",
        f"<p>Word-by-word Quran audio for the elemam mushaf reader: {have_text}. "
        "Each zip holds per-word clips named SSS_AAA_WWW.mp3 (surah, ayah, word) "
        "plus a manifest.json listing every clip with its size and SHA-256, and "
        "a CREDITS.txt.</p>",
        f"<p>These {len(juz)} juz are a starting set, not the whole Quran. "
        f"The other {len(missing)} juz are not included.</p>",
        "<ul>",
    ]
    for name, size, digest in rows:
        html.append(f'<li><a href="{name}">{name}</a> &mdash; {size:,} bytes &mdash; '
                    f"sha256 {digest}</li>")
    html += ["</ul>", f"<p>{CREDIT}</p>"]
    with open(os.path.join("dist", "index.html"), "w") as fh:
        fh.write("\n".join(html) + "\n")

    total = sum(size for _, size, _ in rows)
    print(f"{len(rows)} packs, {total} bytes of packs")
    if os.path.exists("packs_summary.json"):
        with open("packs_summary.json") as fh:
            summary = json.load(fh)
        if sorted(s["file"] for s in summary) != sorted(n for n, _, _ in rows):
            raise SystemExit("packs_summary.json does not match the packs on disk")
    for name, size, digest in rows:
        print(f"{name}: {size} bytes sha256 {digest}")


if __name__ == "__main__":
    main()
