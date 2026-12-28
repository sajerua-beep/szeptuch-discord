
import os
import asyncio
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

STATE_FILE = Path("last_video.txt")

VIDEOS_TO_CHECK = 10


# ==========================================
# DISCORD
# ==========================================

intents = discord.Intents.default()
client = discord.Client(intents=intents)


# ==========================================
# YOUTUBE - YT-DLP
# ==========================================

def get_latest_videos():
    print("Sprawdzam kanał YouTube RPG Grota...")

    options = {
        "extract_flat": "in_playlist",
        "playlistend": VIDEOS_TO_CHECK,
        "skip_download": True,
        "quiet": True,
        "no_warnings": False,
        "ignoreerrors": False,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        data = ydl.extract_info(
            YOUTUBE_CHANNEL,
            download=False
        )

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


# ==========================================
# ZAPIS OSTATNIEGO FILMU
# ==========================================

def read_last_video():
    if not STATE_FILE.exists():
        return ""

    return STATE_FILE.read_text(encoding="utf-8").strip()


def save_last_video(video_id):
    STATE_FILE.write_text(video_id, encoding="utf-8")


# ==========================================
# SPRAWDZANIE NOWYCH FILMÓW
# ==========================================

async def check_youtube(channel):
    videos = await asyncio.to_thread(get_latest_videos)

    last_video_id = read_last_video()

    newest_video = videos[0]

    # Pierwsze uruchomienie:
    # zapamiętujemy aktualny film bez wysyłania powiadomienia.
    if not last_video_id:
        save_last_video(newest_video["id"])
        print("Pierwsze uruchomienie. Zapamiętano ostatni film.")
        return

    # Szukamy ostatnio zapamiętanego filmu.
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
        print(
            "UWAGA: Poprzedni film nie znajduje się "
            "w ostatnich wynikach. Sprawdzam najnowszy."
        )
        new_videos = [newest_video]
    else:
        # Filmy są pobierane od najnowszego.
        # Odwracamy kolejność, aby publikować od najstarszego.
        new_videos = list(reversed(videos[:previous_index]))

    for video in new_videos:
        print(f"Wykryto nowy film: {video['title']}")

        message = (
            "@everyone \n"
            "Kolejna opowieść została uwolniona.\n\n"
            "Ci, którzy mają odwagę, niech zajrzą do RPGroty.\n"
            "Nowy materiał czeka na odkrycie.\n"
            "Pamiętajcie jednak... wiedza ma swoją cenę.\n\n"
            f"**{video['title']}**\n"
            f"{video['url']}"
        )

        await channel.send(
            message,
            allowed_mentions=discord.AllowedMentions.none()
        )

        # Zapisujemy film dopiero po udanym wysłaniu wiadomości.
        save_last_video(video["id"])

        print("Wysłano powiadomienie na Discord!")


# ==========================================
# START BOTA
# ==========================================

@client.event
async def on_ready():
    print("\n================================")
    print(f"Zalogowano jako: {client.user}")
    print(f"ID bota: {client.user.id}")
    print("================================")

    guild = client.get_guild(GUILD_ID)

    if guild is None:
        print("BŁĄD: Nie znaleziono serwera RPGrota.")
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

    try:
        await check_youtube(channel)

    except Exception as error:
        print(
            f"BŁĄD YouTube: {type(error).__name__}: {error}"
        )

    finally:
        await client.close()


client.run(TOKEN)
