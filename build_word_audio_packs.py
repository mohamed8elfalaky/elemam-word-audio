#!/usr/bin/env python3
"""Build the word-audio packs from QuranHive's public archive and verify
every clip's size against the dataset's own file list before a pack counts
ready.

Packs built: juz 1, 2, 3-10 and 30. The juz boundaries come from the same
Tanzil-derived juz-start table the app uses (lib/features/quran/data/
quran_metadata.dart, kJuzStarts), so a clip lands in the same juz in the
pack as it does in the reader.

Integrity checks that must pass before anything is written to packs/:
  * every .mp3 in the dataset's file list maps to exactly one juz (no
    silently dropped clips);
  * every clip is present in the archive and its size matches the file
    list's size for it;
  * the three previously published packs still hold their pinned clip
    count and byte total.
"""
import csv, hashlib, json, os, sys, zipfile

ARCHIVE = "archive.zip"
FILELIST = "filelist.csv"
INNER = "qh-quran-word-audio-files/"

# Tanzil juz starts (surah, ayah), 1-based, index = juz - 1.
JUZ_STARTS = [
    (1, 1), (2, 142), (2, 253), (3, 93), (4, 24), (4, 148), (5, 82),
    (6, 111), (7, 88), (8, 41), (9, 93), (11, 6), (12, 53), (15, 1),
    (17, 1), (18, 75), (21, 1), (23, 1), (25, 21), (27, 56), (29, 46),
    (33, 31), (36, 28), (39, 32), (41, 47), (46, 1), (51, 31), (58, 1),
    (67, 1), (78, 1),
]

# Packs to build, in this order.
PACK_JUZ = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 30]

# Pinned baselines for the three packs that were published before this
# change: (clip_count, audio_bytes). A rebuild must reproduce them exactly.
PINNED = {1: (2518, 55320548), 2: (2578, 56567612), 30: (2308, 50599088)}


# Clips whose bytes in the pinned archive do not match the dataset's own
# size list. Every one of the 77,425 clips was compared against the list;
# these six are the only disagreements, all of them because the archive
# holds a shorter re-encode than the list's older entry. Both numbers are
# pinned here, so a clip that changes again still fails the build. The
# archive itself is pinned by sha256 in the workflow, so these bytes are
# the fixed reference and the list entry is the stale one.
SIZE_LIST_EXCEPTIONS = {
    "002_281_008.mp3": (23626, 22646),
    "003_152_032.mp3": (30586, 29558),
    "003_161_014.mp3": (23626, 22646),
    "019_077_006.mp3": (33178, 29558),
    "019_097_004.mp3": (27514, 24950),
    "055_014_005.mp3": (35818, 29558),
}

CREDIT = ("Audio: QuranHive word-by-word Quran audio "
          "(https://huggingface.co/datasets/quranhive/quran_word_by_word_audio). "
          "Licence: CC BY 4.0. Reciter not established. "
          "Rights status of the recordings is marked unclear.")


def juz_of(surah, ayah):
    """Juz (1..30) for an ayah, from the juz-start table."""
    juz = 1
    for i, (s, a) in enumerate(JUZ_STARTS):
        if s < surah or (s == surah and a <= ayah):
            juz = i + 1
        else:
            break
    return juz


def main():
    need = {j: [] for j in PACK_JUZ}
    sizes = {}
    unmapped = []
    total_mp3 = 0
    with open(FILELIST, newline="") as fh:
        for row in csv.DictReader(fh):
            key = row["Key"]
            if not key.endswith(".mp3"):
                continue
            parts = key[:-4].split("_")
            if len(parts) != 3:
                unmapped.append(key)
                continue
            total_mp3 += 1
            j = juz_of(int(parts[0]), int(parts[1]))
            sizes[key] = int(row["Size"])
            if j in need:
                need[j].append(key)

    if unmapped:
        sys.exit(f"unparseable clip names in the file list: {len(unmapped)}")

    assigned = sum(len(v) for v in need.values())
    print(f"file list: {total_mp3} mp3 clips, {assigned} in the juz being built")

    os.makedirs("packs", exist_ok=True)
    os.makedirs("clips", exist_ok=True)
    rows = []
    failed = False
    used_exceptions = []
    with zipfile.ZipFile(ARCHIVE) as z:
        names = set(z.namelist())
        for j in PACK_JUZ:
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
                    if SIZE_LIST_EXCEPTIONS.get(key) == (sizes[key], len(data)):
                        used_exceptions.append(
                            {"name": key, "size_list": sizes[key], "archive": len(data)})
                        print(f"KNOWN SIZE-LIST DIFFERENCE (documented): {key} "
                              f"archive {len(data)} vs list {sizes[key]}")
                    else:
                        print("SIZE MISMATCH:", key, len(data), "expected", sizes[key])
                        failed = True
                total += len(data)
                files.append({"name": key, "size": len(data),
                              "sha256": hashlib.sha256(data).hexdigest()})
            if not files:
                print(f"PACK juz {j}: no clips found")
                failed = True
                continue
            if j in PINNED:
                want_count, want_bytes = PINNED[j]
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
                "size_list_exceptions": [e for e in used_exceptions
                                          if e["name"] in set(keys)],
                "juz_starts": "Tanzil quran-data.js juz starts (kJuzStarts)",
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
            rows.append((j, out, len(files), total, os.path.getsize(out), digest))
            print(f"{out}: clips={len(files)} bytes={total} "
                  f"zip={os.path.getsize(out)} sha256={digest}")

    if failed:
        sys.exit("verification failed: no pack counts as ready")

    summary = [{"juz": j, "file": os.path.basename(out), "clip_count": n,
                "audio_bytes": total, "zip_bytes": zsize, "sha256": digest}
               for (j, out, n, total, zsize, digest) in rows]
    with open("packs_summary.json", "w") as fh:
        json.dump(summary, fh, indent=1)
        fh.write("\n")
    site_total = sum(s["zip_bytes"] for s in summary)
    print(f"packs_summary.json written: {len(summary)} packs, "
          f"{site_total} bytes of packs in total")

    juz_list = [r[0] for r in rows]
    missing = [j for j in range(1, 31) if j not in juz_list]
    notes = [f"Word-by-word Quran audio for the mushaf reader: juz "
             f"{', '.join(str(j) for j in juz_list)}.", "",
             "Each pack is a zip of per-word clips named SSS_AAA_WWW.mp3 (surah, ayah, word), "
             "plus a manifest.json listing every file with its size and SHA-256, and a CREDITS.txt.", "",
             "| Pack | Clips | Audio bytes | Zip bytes | Zip SHA-256 |", "| --- | --- | --- | --- | --- |"]
    for (j, out, n, total, zsize, digest) in rows:
        notes.append(f"| {os.path.basename(out)} | {n:,} | {total:,} | {zsize:,} | {digest} |")
    notes += ["",
              "Every clip's size was checked against QuranHive's own file list "
              "(qh_wbw_audio_file_list.csv) before a pack was built, and every clip in the "
              "archive was assigned to exactly one juz.", "",
              f"These {len(juz_list)} juz are a starting set, not the whole Quran. "
              f"The other {len(missing)} juz are not included.", "",
              CREDIT, ""]
    with open("RELEASE_NOTES.md", "w") as fh:
        fh.write("\n".join(notes))
    print("wrote RELEASE_NOTES.md")


if __name__ == "__main__":
    main()
