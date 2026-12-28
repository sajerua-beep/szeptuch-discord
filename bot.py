
import os
import discord
import feedparser

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])
GUILD_ID = 1387189599108993034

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
        print("Zapamiętano ostatni film.")
        return

    if video_id == last_video_id:
        print("Nie ma nowego filmu.")
        return

    print(f"Wykryto nowy film: {video.title}")

    await channel.send(
        "@everyone \n"
        "Kolejna opowieść została uwolniona.\n"
        "Ci, którzy mają odwagę, niech zajrzą do RPGroty.\n"
        "Nowy materiał czeka na odkrycie.\n"
        "Pamiętajcie jednak... wiedza ma swoją cenę.\n\n"
        + video.link
    )

    with open(STATE_FILE, "w") as file:
        file.write(video_id)

    print("Wysłano nowy film na Discord!")


@client.event
async def on_ready():
    
@client.event
async def on_ready():
    print(f"Zalogowano jako: {client.user}")
    print(f"ID bota: {client.user.id}")

    print("\n=== SERWERY DOSTĘPNE DLA BOTA ===")
    print(f"Liczba serwerów: {len(client.guilds)}")

    for guild in client.guilds:
        print(f"NAZWA: {guild.name} | ID: {guild.id}")

    guild = client.get_guild(GUILD_ID)

    if guild is None:
        print("\n!!! NIE ZNALEZIONO SERWERA !!!")
        print(f"Szukane ID: {GUILD_ID}")
        print("Sprawdź zaproszenie bota i token DISCORD_TOKEN.")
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


    guild = client.get_guild(GUILD_ID)

    if guild is None:
        print(f"Nie znaleziono serwera o ID: {GUILD_ID}")
        await client.close()
        return

    channel = guild.get_channel(CHANNEL_ID)

    if channel is None:
        print("Nie znaleziono kanału medialnego.")
        for item in guild.channels:
            print(f"{item.name} | {item.id} | {item.type}")
        await client.close()
        return

    permissions = channel.permissions_for(guild.me)

    print(f"Serwer: {guild.name}")
    print(f"Kanał: {channel.name}")
    print(f"Widzenie kanału: {permissions.view_channel}")
    print(f"Wysyłanie wiadomości: {permissions.send_messages}")

    try:
        await check_youtube(channel)
    except discord.Forbidden:
        print("Bot nie ma uprawnień do wysyłania wiadomości.")
    except Exception as error:
        print(f"Wystąpił błąd: {error}")
    finally:
        await client.close()


client.run(TOKEN)
