
import os
import discord
import feedparser

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])

YOUTUBE_CHANNEL = (
    "https://www.youtube.com/feeds/videos.xml"
    "?channel_id=UCO-Eo6WoBP22dgBpSXXT9WQ"
)

STATE_FILE = "last_video.txt"

intents = discord.Intents.default()
client = discord.Client(intents=intents)


async def check_youtube():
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

    if video_id != last_video_id:
        channel = await client.fetch_channel(CHANNEL_ID)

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


@client.event
async def on_ready():
    print(f"Zalogowano jako {client.user}")
    print("=== DIAGNOSTYKA SERWERÓW ===")

for guild in client.guilds:
    print(f"Serwer: {guild.name} | ID: {guild.id}")

    channel = guild.get_channel(CHANNEL_ID)

    print(f"Czy widzę kanał medialny: {channel is not None}")

    if channel:
        print(f"Nazwa kanału: {channel.name}")
        print(f"Typ kanału: {channel.type}")

print("=== KONIEC DIAGNOSTYKI ===")

    try:
        await check_youtube()
    finally:
        await client.close()


client.run(TOKEN)
