#!/usr/bin/env python3
"""Assemble the GitHub Pages site: the three verified packs plus an index page
that states the credit line, the licence and the rights note."""
import hashlib, os, shutil

CREDIT = ("Audio: QuranHive word-by-word Quran audio "
          "(https://huggingface.co/datasets/quranhive/quran_word_by_word_audio). "
          "Licence: CC BY 4.0. Reciter not established. "
          "Rights status of the recordings is marked unclear.")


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

    html = [
        "<!doctype html>",
        '<meta charset="utf-8">',
        "<title>elemam word audio packs</title>",
        "<h1>elemam word audio packs</h1>",
        "<p>Word-by-word Quran audio for the elemam mushaf reader: juz 1, juz 2 and "
        "juz 30. Each zip holds per-word clips named SSS_AAA_WWW.mp3 (surah, ayah, "
        "word) plus a manifest.json listing every clip with its size and SHA-256, and "
        "a CREDITS.txt.</p>",
        "<p>These three juz are a starting set, not the whole Quran.</p>",
        "<ul>",
    ]
    for name, size, digest in rows:
        html.append(f'<li><a href="{name}">{name}</a> &mdash; {size:,} bytes &mdash; '
                    f"sha256 {digest}</li>")
    html += ["</ul>", f"<p>{CREDIT}</p>"]
    with open(os.path.join("dist", "index.html"), "w") as fh:
        fh.write("\n".join(html) + "\n")

    for name, size, digest in rows:
        print(f"{name}: {size} bytes sha256 {digest}")


if __name__ == "__main__":
    main()
