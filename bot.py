```python
import os
import asyncio
import json
import subprocess
import shutil
from pathlib import Path
from datetime import datetime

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

# Link do postów społeczności YouTube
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


def read_state(path):
    if not path.exists():
        return ""

    return path.read_text(encoding="utf-8").strip()


def save_state(path, value):
    path.write_text(value, encoding="utf-8")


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
        print(f"Wykryto nowy film: {video['title']}")

        message = (
            "Kolejna opowieść została uwolniona.\n\n"
            "Ci, którzy mają odwagę, niech zajrzą do RPGroty.\n"
            "Nowy materiał czeka na odkrycie.\n"
            "Pamiętajcie jednak... wiedza ma swoją cenę.\n\n"
            f"**{video['title']}**\n"
            f"{video['url']}"
        )

        await channel.send(message)
        save_state(STATE_VIDEO, video["id"])

        print("Wysłano powiadomienie o filmie!")


# ==========================================
# POSTY SPOŁECZNOŚCI YOUTUBE
# ==========================================

def get_latest_posts():
    print("Sprawdzam posty społeczności RPG Grota...")
    print(f"Adres: {YOUTUBE_POSTS}")

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    command = [
        "yt-community-post-archiver",
        YOUTUBE_POSTS,
        "-o",
        str(OUTPUT_DIR),
        "-m",
        str(POSTS_TO_CHECK)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=300
    )

    print(f"Kod zakończenia archiwizera: {result.returncode}")
    print(f"STDOUT: {result.stdout}")
    print(f"STDERR: {result.stderr}")

    if result.returncode != 0:
        raise RuntimeError("Archiwizator zakończył działanie błędem.")

    post_files = list(OUTPUT_DIR.rglob("post.json"))

    print("Pliki utworzone przez archiwizer:")

    for file in OUTPUT_DIR.rglob("*"):
        if file.is_file():
            print(f" - {file}")

    if not post_files:
        raise RuntimeError(
            "Archiwizator nie utworzył plików post.json. "
            "Nie udało się pobrać postów."
        )

    posts = []

    for file in post_files:
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)

            url = data.get("url", "")
            text = data.get("text", "")

            if not url:
                print(f"Pominięto post bez adresu: {file}")
                continue

            posts.append({
                "id": url,
                "url": url,
                "text": text or "Nowy post społeczności RPG Grota.",
                "date": data.get("when_archived", "")
            })

        except Exception as error:
            print(f"Błąd odczytu {file}: {error}")

    if not posts:
        raise RuntimeError("Nie znaleziono rozpoznanych postów.")

    # Sortowanie według czasu archiwizacji, jeśli jest dostępny.
    posts.sort(key=lambda post: post["date"] or "")

    print(f"Rozpoznano postów: {len(posts)}")

    return posts


async def check_posts(channel):
    try:
        posts = await asyncio.to_thread(get_latest_posts)

        last_post_id = read_state(STATE_POST)

        newest_post = posts[-1]

        if not last_post_id:
            save_state(STATE_POST, newest_post["id"])
            print("Pierwsze uruchomienie. Zapamiętano ostatni post.")
            return

        previous_index = next(
            (
                index
                for index, post in enumerate(posts)
                if post["id"] == last_post_id
            ),
            None
        )

        if previous_index == len(posts) - 1:
            print("Nie ma nowych postów.")
            return

        if previous_index is None:
            print(
                "Poprzedni post nie znajduje się w wynikach. "
                "Zapamiętuję najnowszy."
            )
            new_posts = [newest_post]
        else:
            new_posts = posts[previous_index + 1:]

        for post in new_posts:
            print(f"Wykryto nowy post: {post['url']}")

            message = (
                "Szeptuch usłyszał nowy szept...\n\n"
                "Na tablicach RPG Groty pojawiła się nowa wiadomość.\n"
                "Nie ignorujcie znaków. Niektóre rzeczy lepiej poznać "
                "zanim same was odnajdą.\n\n"
                f"**{post['text'][:1500]}**\n\n"
                f"{post['url']}"
            )

            await channel.send(message)
            save_state(STATE_POST, post["id"])

            print("Wysłano powiadomienie o poście!")

    except Exception as error:
        print(
            f"BŁĄD POSTÓW: {type(error).__name__}: {error}"
        )


# ==========================================
# URUCHOMIENIE BOTA
# ==========================================

@client.event
async def on_ready():
    print("\n================================")
    print(f"Zalogowano jako: {client.user}")
    print(f"ID bota: {client.user.id}")
    print("================================")

    guild = client.get_guild(GUILD_ID)

    if guild is None:
        print("BŁĄD: Nie znaleziono serwera RPGroty.")
        await client.close()
        return

    print(f"Serwer: {guild.name}")

    channel = guild.get_channel(CHANNEL_ID)

    if channel is None:
        try:
            channel = await client.fetch_channel(CHANNEL_ID)
        except Exception as error:
            print(f"BŁĄD pobierania kanału: {error}")
            await client.close()
            return

    if not isinstance(channel, discord.TextChannel):
        print("BŁĄD: Wskazany kanał nie jest kanałem tekstowym.")
        await client.close()
        return

    permissions = channel.permissions_for(guild.me)

    print(f"Kanał: #{channel.name}")
    print(f"Widzenie kanału: {permissions.view_channel}")
    print(f"Wysyłanie wiadomości: {permissions.send_messages}")

    if not permissions.view_channel or not permissions.send_messages:
        print("BŁĄD: Bot nie ma wymaganych uprawnień.")
        await client.close()
        return

    # Sprawdzanie filmów
    try:
        await check_videos(channel)
    except Exception as error:
        print(
            f"BŁĄD FILMÓW: {type(error).__name__}: {error}"
        )

    # Sprawdzanie postów społeczności
    await check_posts(channel)

    print("Sprawdzanie zakończone.")

    await client.close()


client.run(TOKEN)
```
