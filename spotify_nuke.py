#!/usr/bin/env python3
"""
spotify_nuke.py — Wipes your Spotify library clean.

Removes:
  - All playlists (owned and followed)
  - All liked songs
  - All saved albums
  - All followed artists

Usage:
  python spotify_nuke.py --dry-run   # preview counts, no changes
  python spotify_nuke.py             # nuke everything (confirms first)

Setup:
  1. Create a Spotify app at https://developer.spotify.com/dashboard
  2. Add redirect URI: http://127.0.0.1:8888/callback
  3. Copy .env.example to .env and fill in your Client ID + Secret
  4. pip install -r requirements.txt
"""

import argparse
import os
import sys

import spotipy
from spotipy.oauth2 import SpotifyOAuth
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
REDIRECT_URI = "http://127.0.0.1:8888/callback"

SCOPES = " ".join([
    "playlist-read-private",
    "playlist-read-collaborative",
    "playlist-modify-public",
    "playlist-modify-private",
    "user-library-read",
    "user-library-modify",
    "user-follow-read",
    "user-follow-modify",
])


def get_client():
    auth = SpotifyOAuth(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope=SCOPES,
        cache_path=".spotify_token.json",
        open_browser=True,
    )
    return spotipy.Spotify(auth_manager=auth)


def fetch_all(sp, result):
    """Exhaust all pages of a spotipy paged result. Returns list of items."""
    items = list(result["items"])
    while result["next"]:
        result = sp.next(result)
        items.extend(result["items"])
    return items


def nuke_playlists(sp, user_id, dry_run):
    print("\n[Playlists]")
    result = sp.current_user_playlists(limit=50)
    playlists = fetch_all(sp, result)
    print(f"  Found {len(playlists)} playlist(s)")
    if dry_run or not playlists:
        return len(playlists)

    for i, pl in enumerate(playlists, 1):
        name = pl.get("name", pl["id"])
        print(f"  ({i}/{len(playlists)}) Unfollowing: {name}")
        sp.current_user_unfollow_playlist(pl["id"])

    print(f"  Done — removed {len(playlists)} playlist(s)")
    return len(playlists)


def nuke_liked_songs(sp, dry_run):
    print("\n[Liked Songs]")
    result = sp.current_user_saved_tracks(limit=50)
    items = fetch_all(sp, result)
    print(f"  Found {len(items)} liked song(s)")
    if dry_run or not items:
        return len(items)

    ids = [item["track"]["id"] for item in items if item.get("track")]
    for i in range(0, len(ids), 20):
        batch = ids[i:i + 20]
        sp.current_user_saved_tracks_delete(batch)
        print(f"  Deleted {min(i + 20, len(ids))}/{len(ids)} track(s)...")

    print(f"  Done — removed {len(ids)} track(s)")
    return len(ids)


def nuke_saved_albums(sp, dry_run):
    print("\n[Saved Albums]")
    result = sp.current_user_saved_albums(limit=50)
    items = fetch_all(sp, result)
    print(f"  Found {len(items)} saved album(s)")
    if dry_run or not items:
        return len(items)

    ids = [item["album"]["id"] for item in items if item.get("album")]
    for i in range(0, len(ids), 20):
        batch = ids[i:i + 20]
        sp.current_user_saved_albums_delete(batch)
        print(f"  Deleted {min(i + 20, len(ids))}/{len(ids)} album(s)...")

    print(f"  Done — removed {len(ids)} album(s)")
    return len(ids)


def nuke_followed_artists(sp, dry_run):
    print("\n[Followed Artists]")
    # Cursor-based pagination for followed artists
    items = []
    result = sp.current_user_followed_artists(limit=50)
    while True:
        batch = result["artists"]["items"]
        items.extend(batch)
        if not result["artists"]["next"]:
            break
        after = result["artists"]["cursors"]["after"]
        result = sp.current_user_followed_artists(limit=50, after=after)

    print(f"  Found {len(items)} followed artist(s)")
    if dry_run or not items:
        return len(items)

    ids = [artist["id"] for artist in items]
    for i in range(0, len(ids), 50):
        batch = ids[i:i + 50]
        sp.user_unfollow_artists(batch)
        print(f"  Unfollowed {min(i + 50, len(ids))}/{len(ids)} artist(s)...")

    print(f"  Done — removed {len(ids)} artist(s)")
    return len(ids)


def check_env():
    missing = [v for v in ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET")
               if not os.getenv(v)]
    if missing:
        print("ERROR: Missing environment variables:", ", ".join(missing), file=sys.stderr)
        print("Copy .env.example to .env and fill in your Spotify app credentials.", file=sys.stderr)
        print("Create an app at https://developer.spotify.com/dashboard", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Wipe your Spotify library clean.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Count everything without deleting anything")
    args = parser.parse_args()

    check_env()

    print("Authenticating with Spotify...")
    sp = get_client()
    me = sp.current_user()
    user_id = me["id"]
    print(f"Logged in as: {me.get('display_name', user_id)} ({user_id})")

    print("\n=== Scanning library... ===")
    n_playlists = nuke_playlists(sp, user_id, dry_run=True)
    n_tracks = nuke_liked_songs(sp, dry_run=True)
    n_albums = nuke_saved_albums(sp, dry_run=True)
    n_artists = nuke_followed_artists(sp, dry_run=True)
    total = n_playlists + n_tracks + n_albums + n_artists

    print(f"""
=== Library Summary ===
  Playlists:        {n_playlists}
  Liked songs:      {n_tracks}
  Saved albums:     {n_albums}
  Followed artists: {n_artists}
  Total items:      {total}
""")

    if args.dry_run:
        print("Dry run complete — nothing was deleted.\nRun without --dry-run to delete everything.")
        return

    if total == 0:
        print("Nothing to delete.")
        return

    print("This cannot be undone.")
    confirm = input("Type 'yes' to nuke your library: ").strip().lower()
    if confirm != "yes":
        print("Aborted.")
        sys.exit(0)

    print("\n=== Nuking... ===")
    nuke_playlists(sp, user_id, dry_run=False)
    nuke_saved_albums(sp, dry_run=False)
    nuke_followed_artists(sp, dry_run=False)
    nuke_liked_songs(sp, dry_run=False)

    print(f"""
=== Done ===
  Removed {n_playlists} playlist(s)
  Removed {n_tracks} liked song(s)
  Removed {n_albums} saved album(s)
  Removed {n_artists} followed artist(s)

Your Spotify library has been reset.
""")


if __name__ == "__main__":
    main()
