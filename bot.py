
import os
import discord
import feedparser
import urllib.request
import urllib.error

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
GUILD_ID = 1191024416323289119

YOUTUBE_CHANNEL = (
    "https://www.youtube.com/xml/feeds/videos.xml"
    "?channel_id=UCO-Eo6WoBP22dgBpSXXT9WQ"
)

STATE_FILE = "last_video.txt"

intents = discord.Intents.default()
client = discord.Client(intents=intents)


def get_youtube_feed():
    print("\n=== DIAGNOSTYKA YOUTUBE RSS ===")
    print(f"Adres RSS: {YOUTUBE_CHANNEL}")

    request = urllib.request.Request(
        YOUTUBE_CHANNEL,
        headers={
            "User-Agent": "Mozilla/5.0 SzeptuchDiscordBot/1.0"
        }
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            status = response.status
            content_type = response.headers.get("Content-Type")
            data = response.read()

        print(f"HTTP status: {status}")
        print(f"Content-Type: {content_type}")
        print(f"Pobrano danych: {len(data)} bajtów")

        if not data:
            print("BŁĄD: YouTube zwrócił pustą odpowiedź.")
            return None

        feed = feedparser.parse(data)

        print(f"Liczba wpisów RSS: {len(feed.entries)}")

        if feed.bozo:
            print("UWAGA: Wykryto problem z formatem RSS.")
            print(f"Szczegóły: {feed.bozo_exception}")

        if not feed.entries:
            print("RSS nie zawiera żadnych filmów.")
            print("Fragment odpowiedzi:")
            print(data[:500].decode("utf-8", errors="replace"))
            return None

        for index, entry in enumerate(feed.entries[:5]):
            print(
                f"{index + 1}. "
                f"{entry.get('title', 'Brak tytułu')} | "
                f"{entry.get('link', 'Brak linku')}"
            )

        return feed

    except urllib.error.HTTPError as error:
        print(f"BŁĄD HTTP: {error.code} - {error.reason}")
        print(error.read(500).decode("utf-8", errors="replace"))
        return None

    except Exception as error:
        print(f"BŁĄD POBIERANIA RSS: {type(error).__name__}: {error}")
        return None


async def check_youtube(channel):
    print("\nSprawdzam kanał YouTube RPGgrota...")

    feed = get_youtube_feed()

    if feed is None:
        print("Nie udało się pobrać poprawnego RSS.")
        return

    video = feed.entries[0]

    video_id = video.get("yt_videoid")

    if not video_id:
        print("BŁĄD: Nie znaleziono ID filmu w RSS.")
        return

    title = video.get("title", "Nowy film RPG Grota")
    link = video.get("link", "")

    if not link:
        link = f"https://www.youtube.com/watch?v={video_id}"

    print(f"\nNajnowszy film: {title}")
    print(f"ID filmu: {video_id}")

    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            last_video_id = file.read().strip()
    else:
        last_video_id = ""

    # Pierwsze uruchomienie – zapamiętanie aktualnego filmu.
    if not last_video_id:
        with open(STATE_FILE, "w", encoding="utf-8") as file:
            file.write(video_id)

        print("Zapamiętano ostatni film jako punkt startowy.")
        print("Powiadomienie nie zostało wysłane.")
        return

    if video_id == last_video_id:
        print("Nie ma nowego filmu.")
        return

    print(f"WYKRYTO NOWY FILM: {title}")

    message = (
        "@everyone\n"
        "Kolejna opowieść została uwolniona.\n"
        "Ci, którzy mają odwagę, niech zajrzą do RPGroty.\n"
        "Nowy materiał czeka na odkrycie.\n"
        "Pamiętajcie jednak... wiedza ma swoją cenę.\n\n"
        f"**{title}**\n"
        f"{link}"
    )

    await channel.send(message)

    with open(STATE_FILE, "w", encoding="utf-8") as file:
        file.write(video_id)

    print("Wysłano nowy film na Discord!")


@client.event
async def on_ready():
    print(f"\nZalogowano jako: {client.user}")
    print(f"ID bota: {client.user.id}")

    print("\n=== SERWERY DOSTĘPNE DLA BOTA ===")
    print(f"Liczba serwerów: {len(client.guilds)}")

    for guild in client.guilds:
        print(f"NAZWA: {guild.name} | ID: {guild.id}")

    guild = client.get_guild(GUILD_ID)

    if guild is None:
        print("\nNIE ZNALEZIONO SERWERA!")
        print(f"Szukane ID: {GUILD_ID}")
        await client.close()
        return

    print(f"\nZnaleziono serwer: {guild.name}")

    channel = guild.get_channel(CHANNEL_ID)

    if channel is None:
        print("Nie znaleziono kanału.")
        for item in guild.channels:
            print(f"{item.name} | {item.id} | {item.type}")
        await client.close()
        return

    permissions = channel.permissions_for(guild.me)

    print(f"Kanał: {channel.name}")
    print(f"Widzenie kanału: {permissions.view_channel}")
    print(f"Wysyłanie wiadomości: {permissions.send_messages}")
    print(f"Wzmianki @everyone: {permissions.mention_everyone}")

    if not permissions.view_channel or not permissions.send_messages:
        print("BOT NIE MA WYMAGANYCH UPRAWNIEŃ!")
        await client.close()
        return

    try:
        await check_youtube(channel)

    except Exception as error:
        print(f"BŁĄD: {type(error).__name__}: {error}")

    finally:
        await client.close()


client.run(TOKEN)
