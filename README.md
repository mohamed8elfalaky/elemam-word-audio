# elemam-word-audio

Public audio host for the **elemam** Quran mushaf reader's word-by-word audio.
Nothing here is source code of the app. This repository exists only so the app
can download the audio packs from a URL that a browser is allowed to read
(GitHub Pages sends `Access-Control-Allow-Origin: *`; GitHub release assets do
not, which is why the packs are served from here).

## What is published

| Pack | Clips | Audio bytes |
| --- | --- | --- |
| `juz-01-word-audio.zip` | 2,518 | 55,320,548 |
| `juz-02-word-audio.zip` | 2,578 | 56,567,612 |
| `juz-30-word-audio.zip` | 2,308 | 50,599,088 |

Each zip holds per-word clips named `SSS_AAA_WWW.mp3` (surah, ayah, word) at its
root, plus `manifest.json` (every clip with its size and SHA-256) and
`CREDITS.txt`.

The packs are **not** committed to this repository. The workflow
`.github/workflows/publish-word-audio.yml` is dispatched by hand, builds them on
the runner, and publishes the result as the Pages site through a workflow
artifact, so the git history stays clean.

## Source and rights

Audio: QuranHive word-by-word Quran audio
(https://huggingface.co/datasets/quranhive/quran_word_by_word_audio).
Licence: **CC BY 4.0**. Reciter not established.
Rights status of the recordings is marked unclear.

The archive is pinned by SHA-256
`507af2b6555a4d04048eaf5ca3bf41d9a273810d324a9671b4376bf229e808b3`, and every
clip's size is checked against QuranHive's own file list
(`qh_wbw_audio_file_list.csv`) before a pack counts as built.

## Canonical copy

The same three packs are also attached to the release
`word-audio-juz-1-2-30` on `mohamed8elfalaky/elemam-preview`, which stays the
canonical archive copy. The Pages site here is the download path the app uses.

These three juz are a starting set, not the whole Quran.
