import os
import asyncio
import json
import subprocess
import shutil
from pathlib import Path

import discord
import yt_dlp


# ==========================================
# KONFIGURACJA
# ==========================================

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
GUILD_ID = 1191024416323289119

YOUTUBE_CHANNEL = (
    "https://www.youtube.com/channel/"
    "UCO-Eo6WoBP22dgBpSXXT9WQ/videos"
)

YOUTUBE_POSTS = "https://www.youtube.com/@RPGGROTA/community"

STATE_VIDEO = Path("last_video.txt")
STATE_POST = Path("last_post.txt")

VIDEOS_TO_CHECK = 10
POSTS_TO_CHECK = 10

OUTPUT_DIR = Path("community_archive")


# ==========================================
# DISCORD
# ==========================================

intents = discord.Intents.default()
client = discord.Client(intents=intents)


# ==========================================
# ZAPIS I ODCZYT STANU
# ==========================================

def read_state(path):
    if not path.exists():
        return ""

    return path.read_text(encoding="utf-8").strip()


def save_state(path, value):
    path.write_text(value, encoding="utf-8")


# ==========================================
# FILMY YOUTUBE
# ==========================================

def get_latest_videos():
    print("Sprawdzam filmy na kanale RPG Grota...")

    options = {
        "extract_flat": "in_playlist",
        "playlistend": VIDEOS_TO_CHECK,
        "skip_download": True,
        "quiet": True,
        "no_warnings": False,
        "ignoreerrors": False,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        data = ydl.extract_info(YOUTUBE_CHANNEL, download=False)

    if not data:
        raise RuntimeError("YouTube nie zwrócił danych kanału.")

    entries = data.get("entries") or []
    videos = []

    for entry in entries:
        if not entry:
            continue

        video_id = entry.get("id")

        if not video_id:
            continue

        videos.append({
            "id": video_id,
            "title": entry.get("title") or "Nowy film RPG Grota",
            "url": f"https://www.youtube.com/watch?v={video_id}"
        })

    if not videos:
        raise RuntimeError("Nie znaleziono filmów na kanale.")

    print(f"Znaleziono filmów: {len(videos)}")

    return videos


async def check_videos(channel):
    videos = await asyncio.to_thread(get_latest_videos)

    last_video_id = read_state(STATE_VIDEO)
    newest_video = videos[0]

    if not last_video_id:
        save_state(STATE_VIDEO, newest_video["id"])
        print("Pierwsze uruchomienie. Zapamiętano ostatni film.")
        return

    previous_index = next(
        (
            index
            for index, video in enumerate(videos)
            if video["id"] == last_video_id
        ),
        None
    )

    if previous_index == 0:
        print("Nie ma nowych filmów.")
        return

    if previous_index is None:
        print("Poprzedni film nie znajduje się w ostatnich wynikach.")
        new_videos = [newest_video]
    else:
        new_videos = list(reversed(videos[:previous_index]))

    for video in new_videos:
        print(f"Wykryto nowy
