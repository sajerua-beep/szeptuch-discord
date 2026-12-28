
import os
import asyncio
import json
import subprocess
import tempfile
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

YOUTUBE_POSTS = "https://www.youtube.com/@rpggrota/posts"

STATE_FILE = Path("last_video.txt")
POST_STATE_FILE = Path("last_post.txt")

VIDEOS_TO_CHECK = 10
POSTS_TO_CHECK = 10


# ==========================================
# DISCORD
# ==========================================

intents = discord.Intents.default()
client = discord.Client(intents=intents)


# ==========================================
# YOUTUBE - FILMY
# ==========================================

def get_latest_videos():
    print("Sprawdzam filmy RPG Grota...")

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

    videos = []

    for entry in data.get("entries") or []:
        if not entry:
            continue

        video_id = entry.get("id")

        if video_id:
            videos.append({
                "id": video_id,
                "title": entry.get("title") or "Nowy film RPG Grota",
                "url": f"https://www.youtube.com/watch?v={video_id}"
            })

    if not videos:
        raise RuntimeError("Nie znaleziono filmów.")

    print(f"Znaleziono filmów: {len(videos)}")

    return videos


# ==========================================
# PAMIĘĆ FILMÓW
# ==========================================

def read_last_video():
    if not STATE_FILE.exists():
        return ""

    return STATE_FILE.read_text(encoding="utf-8").strip()


def save_last_video(video_id):
    STATE_FILE.write_text(video_id, encoding="utf-8")


# ==========================================
# SPRAWDZANIE FILMÓW
# ==========================================

async def check_youtube(channel):
    videos = await asyncio.to_thread(get_latest_videos)

    last_video_id = read_last_video()
    newest_video = videos[0]

    if not last_video_id:
        save_last_video(newest_video["id"])
        print("Pierwsze uruchomienie. Zapamiętano film.")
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
        new_videos = [newest_video]
    else:
        new_videos = list(reversed(videos[:previous_index]))

    for video in new_videos:
        message = (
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

        save_last_video(video["id"])
        print(f"Wysłano film: {video['title']}")


# ==========================================
# YOUTUBE - POSTY SPOŁECZNOŚCI
# ==========================================

def get_latest_posts():
    print("Sprawdzam posty społeczności RPG Grota...")
    print(f"Adres: {YOUTUBE_POSTS}")

    with tempfile.TemporaryDirectory() as temp_dir:

        output_dir = Path(temp_dir)

        command = [
            "yt-community-post-archiver",
            YOUTUBE_POSTS,
            "-o",
            str(output_dir),
            "-m",
            str(POSTS_TO_CHECK)
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=300
        )

        print("Kod zakończenia archiwizera:", result.returncode)
        print("STDOUT:", result.stdout[-3000:])
        print("STDERR:", result.stderr[-3000:])

        if result.returncode != 0:
            raise RuntimeError(
                "Błąd archiwizera: " + result.stderr[-3000:]
            )

        print("Pliki utworzone przez archiwizer:")

        for file in output_dir.rglob("*"):
            print(file.relative_to(output_dir))

        posts = []

        for post_file in output_dir.rglob("post.json"):
            try:
                with post_file.open(
                    "r",
                    encoding="utf-8"
                ) as file:
                    post = json.load(file)

                print("Odczytany JSON:", json.dumps(
                    post,
                    ensure_ascii=False
                )[:1000])

                url = post.get("url", "")

                if "/post/" not in url:
                    continue

                post_id = url.rstrip("/").split("/")[-1]

                posts.append({
                    "id": post_id,
                    "url": url,
                    "text": post.get("text") or "",
                    "date": post.get("when_archived") or ""
                })

            except (OSError, json.JSONDecodeError) as error:
                print(f"Błąd odczytu posta: {error}")

        posts.sort(
            key=lambda post: post["date"],
            reverse=True
        )

        unique_posts = []
        seen = set()

        for post in posts:
            if post["id"] not in seen:
                seen.add(post["id"])
                unique_posts.append(post)

        if not unique_posts:
            print("BRAK POSTÓW. Sprawdzono pliki archiwizera.")

            raise RuntimeError(
                "Archiwizator nie zwrócił rozpoznanych plików postów. "
                "Szczegóły znajdują się w logach powyżej."
            )

        print(f"Znaleziono postów: {len(unique_posts)}")

        return unique_posts


# ==========================================
# PAMIĘĆ POSTÓW
# ==========================================

def read_last_post():
    if not POST_STATE_FILE.exists():
        return ""

    return POST_STATE_FILE.read_text(
        encoding="utf-8"
    ).strip()


def save_last_post(post_id):
    POST_STATE_FILE.write_text(
        post_id,
        encoding="utf-8"
    )


# ==========================================
# SPRAWDZANIE NOWYCH POSTÓW
# ==========================================

async def check_community_posts(channel):
    posts = await asyncio.to_thread(get_latest_posts)

    last_post_id = read_last_post()
    newest_post = posts[0]

    if not last_post_id:
        save_last_post(newest_post["id"])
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

    if previous_index == 0:
        print("Nie ma nowych postów.")
        return

    if previous_index is None:
        print(
            "Poprzedni post nie znajduje się w wynikach. "
            "Sprawdzam najnowszy."
        )
        new_posts = [newest_post]
    else:
        new_posts = list(reversed(posts[:previous_index]))

    for post in new_posts:
        post_text = post["text"].strip()

        if len(post_text) > 1300:
            post_text = post_text[:1300] + "..."

        if not post_text:
            post_text = "Na kanale pojawił się nowy wpis."

        message = (
            "📜 **Szeptuch przynosi wieści ze Społeczności RPG Grota**\n\n"
            "Coś nowego pojawiło się w kronikach...\n\n"
            f"{post_text}\n\n"
            "Pełny wpis odnajdziecie tutaj:\n"
            f"{post['url']}"
        )

        await channel.send(
            message,
            allowed_mentions=discord.AllowedMentions.none()
        )

        save_last_post(post["id"])

        print(f"Wysłano nowy post: {post['id']}")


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
        print("BŁĄD: Wskazany kanał nie jest tekstowy.")
        await client.close()
        return

    permissions = channel.permissions_for(guild.me)

    print(f"Kanał: #{channel.name}")
    print(f"Widzenie kanału: {permissions.view_channel}")
    print(f"Wysyłanie wiadomości: {permissions.send_messages}")

    if not permissions.view_channel or not permissions.send_messages:
        print("BŁĄD: Brak wymaganych uprawnień.")
        await client.close()
        return

    try:
        await check_youtube(channel)
    except Exception as error:
        print(f"BŁĄD FILMÓW: {type(error).__name__}: {error}")

    try:
        await check_community_posts(channel)
    except Exception as error:
        print(f"BŁĄD POSTÓW: {type(error).__name__}: {error}")

    print("Sprawdzanie zakończone.")

    await client.close()


client.run(TOKEN)
