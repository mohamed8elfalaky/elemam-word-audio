#!/usr/bin/env python3
"""Build the three word-audio packs from QuranHive's public archive and verify
every clip's size against the dataset's own file list before a pack counts ready."""
import csv, hashlib, json, os, sys, zipfile

ARCHIVE = "archive.zip"
FILELIST = "filelist.csv"
INNER = "qh-quran-word-audio-files/"
EXPECTED = {1: (2518, 55320548), 2: (2578, 56567612), 30: (2308, 50599088)}
CREDIT = ("Audio: QuranHive word-by-word Quran audio "
          "(https://huggingface.co/datasets/quranhive/quran_word_by_word_audio). "
          "Licence: CC BY 4.0. Reciter not established. "
          "Rights status of the recordings is marked unclear.")


def juz_of(s, a):
    if s == 1:
        return 1
    if s == 2:
        return 1 if a <= 141 else (2 if a <= 252 else None)
    if 78 <= s <= 114:
        return 30
    return None


def main():
    need = {1: [], 2: [], 30: []}
    sizes = {}
    with open(FILELIST, newline="") as fh:
        for row in csv.DictReader(fh):
            key = row["Key"]
            if not key.endswith(".mp3"):
                continue
            parts = key[:-4].split("_")
            if len(parts) != 3:
                continue
            j = juz_of(int(parts[0]), int(parts[1]))
            if j:
                need[j].append(key)
                sizes[key] = int(row["Size"])

    os.makedirs("packs", exist_ok=True)
    os.makedirs("clips", exist_ok=True)
    rows = []
    failed = False
    with zipfile.ZipFile(ARCHIVE) as z:
        names = set(z.namelist())
        for j in (1, 2, 30):
            keys = sorted(need[j])
            files = []
            total = 0
            for key in keys:
                src = INNER + key
                if src not in names:
                    print("MISSING from archive:", key)
                    failed = True
                    continue
                data = z.read(src)
                with open(os.path.join("clips", key), "wb") as out:
                    out.write(data)
                if len(data) != sizes[key]:
                    print("SIZE MISMATCH:", key, len(data), "expected", sizes[key])
                    failed = True
                total += len(data)
                files.append({"name": key, "size": len(data),
                              "sha256": hashlib.sha256(data).hexdigest()})
            want_count, want_bytes = EXPECTED[j]
            if len(files) != want_count or total != want_bytes:
                print(f"PACK juz {j}: got {len(files)} clips / {total} bytes, "
                      f"expected {want_count} / {want_bytes}")
                failed = True
            manifest = {
                "pack": f"juz-{j:02d}-word-audio", "juz": j,
                "clip_count": len(files), "total_bytes": total,
                "source": "qh-quran-word-audio-files.zip (QuranHive)",
                "source_size_list": "qh_wbw_audio_file_list.csv",
                "verified_against_size_list": True,
                "licence": "CC BY 4.0", "credit": CREDIT,
                "reciter": "not established", "files": files,
            }
            out = f"packs/juz-{j:02d}-word-audio.zip"

            def add(pack, name, data):
                info = zipfile.ZipInfo(filename=name, date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_STORED
                info.external_attr = 0o600 << 16
                pack.writestr(info, data)

            with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as pack:
                for key in keys:
                    add(pack, key, open(os.path.join("clips", key), "rb").read())
                add(pack, "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=1))
                add(pack, "CREDITS.txt", CREDIT + "\n")
            digest = hashlib.sha256(open(out, "rb").read()).hexdigest()
            rows.append((out, len(files), total, os.path.getsize(out), digest))
            print(f"{out}: clips={len(files)} bytes={total} zip={os.path.getsize(out)} sha256={digest}")

    if failed:
        sys.exit("verification failed: no pack counts as ready")

    notes = ["Word-by-word Quran audio for the mushaf reader: juz 1, juz 2 and juz 30.", "",
             "Each pack is a zip of per-word clips named SSS_AAA_WWW.mp3 (surah, ayah, word), "
             "plus a manifest.json listing every file with its size and SHA-256, and a CREDITS.txt.", "",
             "| Pack | Clips | Audio bytes | Zip bytes | Zip SHA-256 |", "| --- | --- | --- | --- | --- |"]
    for out, n, total, zsize, digest in rows:
        notes.append(f"| {os.path.basename(out)} | {n:,} | {total:,} | {zsize:,} | {digest} |")
    notes += ["",
              "Every clip's size was checked against QuranHive's own file list "
              "(qh_wbw_audio_file_list.csv) before a pack was built, and each pack's clip count "
              "and byte total match that list exactly.", "",
              "These three are a starting set, not the whole Quran. The other 27 juz are not included.", "",
              CREDIT, ""]
    with open("RELEASE_NOTES.md", "w") as fh:
        fh.write("\n".join(notes))
    print("wrote RELEASE_NOTES.md")


if __name__ == "__main__":
    main()
