# spotify-nuke

Wipes your Spotify library clean. Removes all liked songs, saved albums, followed artists, and playlists.

## Setup

1. Create a Spotify app at https://developer.spotify.com/dashboard
2. Add `http://127.0.0.1:8888/callback` as a Redirect URI in your app settings
3. Clone this repo and install dependencies:

```bash
pip install -r requirements.txt
```

4. Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

```
SPOTIFY_CLIENT_ID=your_client_id_here
SPOTIFY_CLIENT_SECRET=your_client_secret_here
```

## Usage

```bash
# Preview what will be deleted (no changes made)
python spotify_nuke.py --dry-run

# Nuke everything (prompts for confirmation)
python spotify_nuke.py
```

On first run, a browser window will open for Spotify login. After authorizing, the token is cached in `.spotify_token.json` for future runs.

## What gets deleted

| Category | Method |
|---|---|
| Liked songs | Removed from your library |
| Saved albums | Removed from your library |
| Followed artists | Unfollowed |
| Playlists | Unfollowed (owned playlists are deleted) |

> **Warning:** This cannot be undone. Use `--dry-run` first to see exactly what will be removed.
