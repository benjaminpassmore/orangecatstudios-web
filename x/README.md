# X post manifests

Machine-readable list of the posts Orange Cat Studios approved for X (@playorangecat).
Schema version: **1**. Weeks run Saturday to Friday.

## Files

| File | What it is |
|---|---|
| `x/latest.json` | Full copy of the newest week manifest in `x/weeks/`. |
| `x/weeks/<saturday>.json` | One week, e.g. `x/weeks/2026-12-12.json` (Sat Dec 12 – Fri Dec 18). |
| `x/tonight.json` | One-off catch-up batch for Sat Dec 12, 2026 evening. Same post objects as the week manifest. |

Public URLs:
- https://playorangecat.com/x/latest.json
- https://playorangecat.com/x/weeks/2026-12-12.json
- https://playorangecat.com/x/tonight.json
- https://raw.githubusercontent.com/benjaminpassmore/orangecatstudios-web/main/x/latest.json (same paths for the other files)

## Week manifest fields

| Field | Meaning |
|---|---|
| `schema` | Schema version (integer, currently 1). New optional fields may be added without a bump; a breaking change bumps it. |
| `platform`, `account` | `x`, `@playorangecat`. |
| `week_start`, `week_end` | Saturday and Friday dates, `YYYY-MM-DD`. |
| `timezone` | `America/New_York`. |
| `generated_at` | When the file was built, ISO 8601 with ET offset. |
| `status` | `approved` (Ben approved the batch) or `draft`. Only post when `approved`. |
| `post_count`, `posts_per_day`, `posts_per_batch` | Counts. |
| `posts` | Array, sorted by `scheduled_at`. |
| `checks` | `ok`, `problems` (must be empty before posting), `notes` (informational). |

## Post object

| Field | Meaning |
|---|---|
| `id` | Stable id, `<date>-<slot>` (e.g. `2026-12-14-v1`, `2026-12-13-still`) or `2026-12-12-tonight-NN`. Use it to dedupe. |
| `batch` | `week` or `tonight-catchup`. |
| `date` | Post date in ET. |
| `slot` | `still`, `v1`–`v4`, or the source label for tonight posts. |
| `game` | Only on tonight posts: `2048`, `warmboard`, `arrows`. |
| `scheduled_at` | ISO 8601 with the ET offset, e.g. `2026-12-14T12:30:00-05:00`. |
| `time_source` | Where the time came from (`x-log`, `x_times`, default, tonight plan). |
| `type` | `video` (one mp4), `image` (one image) or `images` (2–4 images, in order). |
| `caption` | Post text exactly as approved. Post it verbatim. |
| `media` | Ordered list of media objects. |

## Media object

| Field | Meaning |
|---|---|
| `url` | Absolute https URL on playorangecat.com. |
| `repo_path` | Path in this repo (fallback: read from a clone or raw.githubusercontent.com). |
| `mime` | `video/mp4`, `image/png` or `image/jpeg`. |
| `width`, `height` | Pixels. |
| `duration_s` | Video only, seconds. |
| `video_codec`, `video_profile`, `pixel_format`, `audio_codec` | Video only. |
| `bytes`, `sha256` | Size and SHA-256 of the file, to verify the download. |
| `alt_text` | Alt text, or `null` when none was recorded. |

## Rebuilding

    cd <repo>
    python3 tools/build_x_manifest.py 2026-12-19 --check-urls

Reads `/workspace/x-log/<date>.md` for the Saturday and the next six days. Optional
`tools/x_times/<saturday>.json` sets X times per day and slot. Optional
`tools/x_tonight/<saturday>.json` adds a catch-up batch. The script exits 1 if any check fails.
