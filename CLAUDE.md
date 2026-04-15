# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup & Running

```bash
pip install -r requirements.txt
cp .env.example .env  # then fill in SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET
python spotify_nuke.py --dry-run   # preview deletions without executing
python spotify_nuke.py             # execute (prompts for confirmation)
```

Credentials are loaded from `.env` via `python-dotenv`. Tokens are cached in `.spotify_token.json`.

## Architecture

All logic lives in `spotify_nuke.py` as a single-file script. The layers are:

**Auth** — OAuth 2.0 PKCE flow. Spins up a local HTTP server on port 8888 to receive the callback, then exchanges the code for tokens. Tokens are persisted to `.spotify_token.json` and auto-refreshed on 401.

**HTTP wrappers** (`api_get`, `api_delete`) — Handle retries, 401 token refresh, and 429 rate-limit back-off transparently.

**Pagination** — `fetch_all_offset` (playlists, tracks, albums) and `fetch_all_cursor` (followed artists) batch-load items in chunks of 50.

**Nuke functions** (`nuke_playlists`, `nuke_liked_songs`, `nuke_saved_albums`, `nuke_followed_artists`) — Each fetches all items, counts them, and (unless `--dry-run`) deletes via `_delete_library_uris`, which batches 20 URIs per DELETE request to the `/me/library` endpoint.

**Main flow** — Validates env vars → authenticates → fetches user info → scans library → confirms with user → deletes → reports counts.
