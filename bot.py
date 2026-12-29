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

        await channel.send(
            message,
            allowed_mentions=discord.AllowedMentions.none()
        )
        save_state(STATE_VIDEO, video["id"])
        print("Wysłano powiadomienie o filmie!")


def get_latest_posts():
    print("Sprawdzam posty społeczności RPG Grota...")
    print("Adres: " + YOUTUBE_POSTS)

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

    print("Kod zakończenia archiwizera: " + str(result.returncode))
    print("STDOUT: " + result.stdout)
    print("STDERR: " + result.stderr)

    if result.returncode != 0:
        raise RuntimeError("Archiwizator zakończył działanie błędem.")

    post_files = list(OUTPUT_DIR.rglob("post.json"))

    print("Pliki utworzone przez archiwizator:")

    for file in OUTPUT_DIR.rglob("*"):
        if file.is_file():
            print(" - " + str(file))

    if not post_files:
        raise RuntimeError(
            "Archiwizator nie utworzył plików post.json. "
            "Nie udało się pobrać postów."
        )

    posts = []
    seen_ids = set()

    for file in post_files:
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)

            url = data.get("url", "")
            post_text = data.get("text", "")

            if not url or url in seen_ids:
                continue

            seen_ids.add(url)

            posts.append({
                "id": url,
                "url": url,
                "text": post_text or "Nowy post społeczności RPG Grota.",
                "date": data.get("date", ""),
                "relative_date": data.get("relative_date", ""),
                "when_archived": data.get("when_archived", "")
            })

        except Exception as error:
            print("Błąd odczytu pliku " + str(file) + ": " + str(error))

    if not posts:
        raise RuntimeError("Nie znaleziono rozpoznanych postów.")

    # Archiwizator zapisuje when_archived przy pobieraniu kolejnych postów.
    # Sortowanie rosnąco odtwarza kolejność ich pobrania z kanału:
    # najpierw najnowszy post, potem starsze.
    posts.sort(key=lambda post: post["when_archived"] or "")

    print("Rozpoznano postów: " + str(len(posts)))

    for index, post in enumerate(posts):
        print(
            "Post " + str(index + 1)
            + ": " + post["id"]
            + " | relative_date=" + str(post["relative_date"])
            + " | when_archived=" + str(post["when_archived"])
        )

    return posts


async def check_posts(channel):
    try:
        posts = await asyncio.to_thread(get_latest_posts)

        last_post_id = read_state(STATE_POST)

        if not last_post_id:
            # Pierwsze uruchomienie: zapamiętujemy najnowszy post.
            save_state(STATE_POST, posts[0]["id"])
            print("Pierwsze uruchomienie. Zapamiętano punkt odniesienia.")
            return

        ids = [post["id"] for post in posts]

        if last_post_id in ids:
            previous_index = ids.index(last_post_id)
            new_posts = posts[:previous_index]
        else:
            # Jeżeli poprzedni post wypadł już z limitu, wysyłamy
            # najnowszy znaleziony post, aby uniknąć powielania historii.
            print(
                "Poprzedni post nie znajduje się w ostatnich wynikach. "
                "Sprawdzam aktualne posty."
            )
            new_posts = posts[:1]

        if not new_posts:
            print("Nie ma nowych postów.")
            return

        # Wysyłamy od najstarszego do najnowszego, żeby zachować kolejność.
        for post in reversed(new_posts):
            print("Wykryto nowy post: " + post["url"])

            message = (
                "Szeptuch usłyszał nowy szept...\n\n"
                "Na tablicach RPG Groty pojawiła się nowa wiadomość.\n"
                "Nie ignorujcie znaków. Niektóre rzeczy lepiej poznać "
                "zanim same was odnajdą.\n\n"
                + post["text"][:1500]
                + "\n\n"
                + post["url"]
            )

            await channel.send(
                message,
                allowed_mentions=discord.AllowedMentions.none()
            )
            print("Wysłano powiadomienie o poście!")

        # Zapamiętujemy najnowszy post dopiero po udanym wysłaniu.
        save_state(STATE_POST, new_posts[0]["id"])

    except Exception as error:
        print("BŁĄD POSTÓW: " + type(error).__name__ + ": " + str(error))


@client.event
async def on_ready():
    print("================================")
    print("Zalogowano jako: " + str(client.user))
    print("ID bota: " + str(client.user.id))
    print("================================")

    guild = client.get_guild(GUILD_ID)

    if guild is None:
        print("BŁĄD: Nie znaleziono serwera RPGroty.")
        await client.close()
        return

    print("Serwer: " + guild.name)

    channel = guild.get_channel(CHANNEL_ID)

    if channel is None:
        try:
            channel = await client.fetch_channel(CHANNEL_ID)
        except Exception as error:
            print("BŁĄD pobierania kanału: " + str(error))
            await client.close()
            return

    if not isinstance(channel, discord.TextChannel):
        print("BŁĄD: Wskazany kanał nie jest kanałem tekstowym.")
        await client.close()
        return

    permissions = channel.permissions_for(guild.me)

    print("Kanał: #" + channel.name)
    print("Widzenie kanału: " + str(permissions.view_channel))
    print("Wysyłanie wiadomości: " + str(permissions.send_messages))

    if not permissions.view_channel or not permissions.send_messages:
        print("BŁĄD: Bot nie ma wymaganych uprawnień.")
        await client.close()
        return

    try:
        await check_videos(channel)
    except Exception as error:
        print("BŁĄD FILMÓW: " + type(error).__name__ + ": " + str(error))

    await check_posts(channel)

    print("Sprawdzanie zakończone.")
    await client.close()


client.run(TOKEN)
