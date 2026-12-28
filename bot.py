import os
import asyncio
import json
import subprocess
import shutil
from pathlib import Path

import discord
import yt_dlp


TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
GUILD_ID = 1191024416323289119

YOUTUBE_CHANNEL = "https://www.youtube.com/channel/UCO-Eo6WoBP22dgBpSXXT9WQ/videos"
YOUTUBE_POSTS = "https://www.youtube.com/@RPGGROTA/community"

STATE_VIDEO = Path("last_video.txt")
STATE_POST = Path("last_post.txt")

VIDEOS_TO_CHECK = 10
POSTS_TO_CHECK = 10

OUTPUT_DIR = Path("community_archive")

intents = discord.Intents.default()
client = discord.Client(intents=intents)


def read_state(path):
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def save_state(path, value):
    path.write_text(value, encoding="utf-8")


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

    videos = []

    for entry in data.get("entries") or []:
        if not entry:
            continue

        video_id = entry.get("id")
        if not video_id:
            continue

        videos.append({
            "id": video_id,
            "title": entry.get("title") or "Nowy film RPG Grota",
            "url": "https://www.youtube.com/watch?v=" + video_id
        })

    if not videos:
        raise RuntimeError("Nie znaleziono filmów na kanale.")

    print("Znaleziono filmów: " + str(len(videos)))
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
        (i for i, video in enumerate(videos)
         if video["id"] == last_video_id),
        None
    )

    if previous_index == 0:
        print("Nie ma nowych filmów.")
        return

    if previous_index is None:
        new_videos = [newest_video]
    else:
        new_videos = list(reversed(videos[:previous_index]))

    for video in new_videos:
        print("Wykryto nowy film: " + video["title"])

        message = (
            "Kolejna opowieść została uwolniona.\n\n"
            "Ci, którzy mają odwagę, niech zajrzą do RPGroty.\n"
            "Nowy materiał czeka na odkrycie.\n"
            "Pamiętajcie jednak... wiedza ma swoją cenę.\n\n"
            "**" + video["title"] + "**\n"
            + video["url"]
        )

                await channel.send(message)
        save_state(STATE_VIDEO, video["id"])
        print("Wysłano powiadomienie o filmie!")
