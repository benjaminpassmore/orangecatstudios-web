# Brief for the X posting system: Orange Cat Studios (@playorangecat)

This tells you where to pull Orange Cat's approved X posts and how to schedule them. All times are Eastern Time (America/New_York). The data is in the public GitHub repo `benjaminpassmore/orangecatstudios-web` (branch `main`), which is also served at playorangecat.com.

## 1. Tonight (Sat Dec 12, 2026): catch-up batch

1. Pull `x/tonight.json` now:
   - https://playorangecat.com/x/tonight.json
   - https://raw.githubusercontent.com/benjaminpassmore/orangecatstudios-web/main/x/tonight.json
2. Check that `status` is `"approved"` and `checks.ok` is `true`.
3. Schedule its 8 posts (`batch: "tonight-catchup"`). They start at 10:30 PM ET and run every 12 minutes until 11:54 PM ET, alternating games:

| id | scheduled_at (ET) | game | file |
|---|---|---|---|
| 2026-12-12-tonight-01 | 2026-12-12T22:30:00-05:00 | 2048 | sat_v1_2048-unfold_modern-dark_9x16.mp4 |
| 2026-12-12-tonight-02 | 2026-12-12T22:42:00-05:00 | warmboard | warmboard_trailer_the-nine_v1.mp4 |
| 2026-12-12-tonight-03 | 2026-12-12T22:54:00-05:00 | 2048 | sat_v4_2048-which-way-512_pink_9x16.mp4 |
| 2026-12-12-tonight-04 | 2026-12-12T23:06:00-05:00 | arrows | sat_v3_arrows-clear-the-board_cat_9x16.mp4 |
| 2026-12-12-tonight-05 | 2026-12-12T23:18:00-05:00 | 2048 | orangecat2048_snake-unwinds_v1.mp4 |
| 2026-12-12-tonight-06 | 2026-12-12T23:30:00-05:00 | warmboard | sat_v2_warmboard-dare_lime_9x16.mp4 |
| 2026-12-12-tonight-07 | 2026-12-12T23:42:00-05:00 | 2048 | orangecat2048_merge-chain_loop_v1.mp4 |
| 2026-12-12-tonight-08 | 2026-12-12T23:54:00-05:00 | arrows | arrows_which-one_9x16_v1.mp4 |

4. If a tonight time has already passed when you get to it, don't post it late and don't skip it silently. Hold it and flag it for Ben.
5. The same 8 posts are also in the week manifest with `batch: "tonight-catchup"`. They have the same ids, so schedule each id only once, whether you read it from `tonight.json` or from the week manifest.

## 2. The rest of this week (Sun Dec 13 – Fri Dec 18)

Pull the week manifest:
- https://playorangecat.com/x/latest.json (always the newest week)
- https://playorangecat.com/x/weeks/2026-12-12.json
- https://raw.githubusercontent.com/benjaminpassmore/orangecatstudios-web/main/x/latest.json
- https://raw.githubusercontent.com/benjaminpassmore/orangecatstudios-web/main/x/weeks/2026-12-12.json
- Or clone the repo and read `x/latest.json`, `x/weeks/<saturday>.json` and `x/tonight.json`. Media files are under `p/6c0c7c0867b05c95/`.

This week's manifest has 38 posts:
- 8 tonight catch-up posts (see above).
- 30 week posts (`batch: "week"`): 5 a day from Sun Dec 13 to Fri Dec 18. Each day has 1 still plus 4 videos.

Saturday's original daytime slots are not in the manifest. The tonight batch replaces them.

Schedule the `week` posts at their `scheduled_at` times. The daily times are:
- 10:00 AM: the still, and v2
- 12:30 PM: v1
- 3:00 PM: v4
- 6:00 PM: v3

On Sun–Fri the still and v2 are both at 10:00 AM. That is intentional in the data, so post both at 10:00, or a minute apart if you prefer.

## 3. Future weeks

- Weeks run Saturday to Friday. Ben approves the next week at his Friday 5–7 PM ET check-in, and the new manifest is published after that approval.
- Pull once a week, on Saturday around 8 AM ET, before the first post. Use `x/latest.json`, and confirm `week_start` is that Saturday.
- **Also re-pull every day, and again shortly before each posting slot** (10:00 AM, 12:30 PM, 3:00 PM and 6:00 PM ET). Midweek swaps, such as festive versions or schedule rebalances, are published to `x/latest.json` (and `x/weeks/<saturday>.json`) after the Saturday pull, and a once-a-week pull misses them.
- On every re-pull, update any slot you have scheduled but not yet posted so it matches the current manifest: caption, media (check `sha256`) and `scheduled_at`. Add new ids, and drop ids that are no longer in the manifest (see section 6). Never change a post that has already gone out.
- If a re-pull shows `week_start` changing to the next Saturday, schedule the new week's posts. If it still shows the previous week, keep that week's remaining unposted slots as they are and check again later.
- If `week_start` is still the previous week, the new one isn't published yet. Retry every hour, and flag it if it's still missing by Saturday noon.
- Re-pulling is safe. Ids are stable, so dedupe by `id`:
  - If an id is already scheduled or posted, skip it, unless its content changed (see section 6).
  - If an id you scheduled is no longer in the manifest, don't post it. Flag it for Ben.
- Only post when `status` is `"approved"`.

## 4. Schema (version 1)

The full schema is in `x/README.md`:
- https://playorangecat.com/x/README.md
- https://raw.githubusercontent.com/benjaminpassmore/orangecatstudios-web/main/x/README.md

Week manifest:
- `schema`: integer, currently 1. Ignore fields you don't know. Stop and flag if `schema` is higher than 1.
- `week_start`, `week_end`, `timezone` (`America/New_York`), `generated_at`, `status`.
- `post_count`, `posts_per_day`, `posts_per_batch`.
- `posts[]`, sorted by time.
- `checks`: `ok`, `problems[]`, `notes[]`. If `checks.ok` is false, don't schedule. Flag the problems.

Each post:
- `id`: stable, and the dedupe key.
- `batch`: `"week"` or `"tonight-catchup"`.
- `date`, `slot`.
- `scheduled_at`: ISO 8601 with the ET offset, e.g. `2026-12-14T12:30:00-05:00`.
- `type`: `"video"` (one mp4), `"image"` (one image) or `"images"` (2–4 images).
- `caption`: the approved text.
- `media[]`: in order. Each item has `url`, `repo_path`, `mime`, `width`, `height`, `duration_s` (video only), `bytes`, `sha256` and `alt_text` (null if none was recorded).

`x/tonight.json` has the same post objects, plus `batch`, `date` and `post_count`.

## 5. Media upload

1. Download each `media[].url` from playorangecat.com. If that fails, use the same `repo_path` from the clone or from `https://raw.githubusercontent.com/benjaminpassmore/orangecatstudios-web/main/<repo_path>`.
2. Check that the byte size equals `bytes` and the SHA-256 equals `sha256`. If either doesn't match, don't post that item (see section 6).
3. Images: upload with the media upload endpoint, category `tweet_image`. All current images are PNG and under 5 MB.
4. Videos: use chunked upload (INIT / APPEND / FINALIZE, category `tweet_video`). Then poll STATUS until `processing_info.state` is `succeeded` before you create the post. All current videos are MP4 with H.264 video and AAC audio, 1080x1920, 10–18 s long and under 27 MB.
5. Attach the media ids in `media[]` order. For `type: "images"`, attach up to 4 images.
6. If `alt_text` is not null, set it on the media.

## 6. Posting rules

- Schedule in ET using `scheduled_at` exactly as given. The offset is included, and it is -05:00 until DST ends on Mar 14, 2027.
- Skip any post whose `scheduled_at` is already in the past when you process it. The one exception is the tonight batch (section 1, step 4).
- Post `caption` verbatim. Don't change case, emoji, hashtags, punctuation or spacing, and don't add links or tags. Some older captions have more than 2 hashtags or use #2048. They are kept as approved.
- Missing or changed file:
  - If a URL returns non-200, or the size or sha256 doesn't match, don't post that item and don't substitute another file.
  - Retry the download a few times over about 15 minutes, in case the site is redeploying.
  - If it still fails, skip that post, keep the others, and report the id and file.
- If a post's caption, media sha256 or `scheduled_at` changes for an id you already scheduled but haven't posted, update your schedule to match the new manifest. If it's already posted, leave it and flag the change.
- If X rejects a post (rate limit, media processing failure), retry with backoff. If it keeps failing, report the id. Never post a duplicate: before retrying a create, check whether the post already exists.
