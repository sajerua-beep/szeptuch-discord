
import os
import discord
import feedparser

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])

# Serwer RPGrota
GUILD_ID = 1191024416323289119

YOUTUBE_CHANNEL = (
    "https://www.youtube.com/feeds/videos.xml"
    "?channel_id=UCO-Eo6WoBP22dgBpSXXT9WQ"
)

STATE_FILE = "last_video.txt"

intents = discord.Intents.default()
client = discord.Client(intents=intents)


async def check_youtube(channel):
    print("Sprawdzam kanał YouTube RPGgrota...")

    feed = feedparser.parse(YOUTUBE_CHANNEL)

    if not feed.entries:
        print("Nie znaleziono filmów w RSS.")
        return

    video = feed.entries[0]
    video_id = video.yt_videoid

    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as file:
            last_video_id = file.read().strip()
    else:
        last_video_id = ""

    if not last_video_id:
        with open(STATE_FILE, "w") as file:
            file.write(video_id)

        print("Zapamiętano ostatni film. Brak wcześniejszej historii.")
        return

    if video_id == last_video_id:
        print("Nie ma nowego filmu.")
        return

    print(f"Wykryto nowy film: {video.title}")

    try:
        await channel.send(
            "@everyone\n\n"
            "Kolejna opowieść została uwolniona.\n"
            "Ci, którzy mają odwagę, niech zajrzą do RPGroty. "
            "Nowy materiał czeka na odkrycie.\n"
            "Pamiętajcie jednak... wiedza ma swoją cenę.\n\n"
            + video.link,
            allowed_mentions=discord.AllowedMentions(everyone=True)
        )

        with open(STATE_FILE, "w") as file:
            file.write(video_id)

        print("Wysłano nowy film na Discord!")

    except discord.Forbidden:
        print("BŁĄD: Bot nie ma uprawnień do wysłania wiadomości.")

    except discord.HTTPException as error:
        print(f"BŁĄD DISCORDA: {error}")


@client.event
async def on_ready():
    print(f"Zalogowano jako {client.user}")

    print("\n=== DIAGNOSTYKA SERWERA ===")

    print("\n=== LISTA SERWERÓW BOTA ===")

for guild in client.guilds:
    print(f"NAZWA: {guild.name}")
    print(f"ID: {guild.id}")
    print("-------------------------")

guild = client.get_guild(GUILD_ID)

if guild is None:
    print(f"Nie znaleziono serwera o ID: {GUILD_ID}")
    print("Sprawdź, czy bot jest na właściwym serwerze.")
    await client.close()
    return

    print(f"Serwer: {guild.name}")
    print(f"ID serwera: {guild.id}")

    print("\n=== DIAGNOSTYKA KANAŁU ===")

    channel = guild.get_channel(CHANNEL_ID)

    if channel is None:
        print("BŁĄD: Nie znaleziono kanału medialnego.")
        print("Kanały widoczne dla bota:")

        for item in guild.channels:
            print(f"{item.name} | ID: {item.id} | Typ: {item.type}")

        await client.close()
        return

    print(f"Nazwa: {channel.name}")
    print(f"ID: {channel.id}")
    print(f"Typ: {channel.type}")

    permissions = channel.permissions_for(guild.me)

    print(f"Widzenie kanału: {permissions.view_channel}")
    print(f"Wysyłanie wiadomości: {permissions.send_messages}")
    print(f"Osadzanie linków: {permissions.embed_links}")

    print("\n=== SPRAWDZANIE YOUTUBE ===")

    try:
        await check_youtube(channel)
    finally:
        await client.close()


client.run(TOKEN)
