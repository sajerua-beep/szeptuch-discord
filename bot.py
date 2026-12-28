
import os
import discord
import feedparser

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])

YOUTUBE_CHANNEL = (
    "https://www.youtube.com/feeds/videos.xml"
    "?channel_id=UCO-Eo6WoBP22dgBpSXXT9WQ"
)

intents = discord.Intents.default()
client = discord.Client(intents=intents)

last_video_id = None


async def check_youtube():
    global last_video_id

    feed = feedparser.parse(YOUTUBE_CHANNEL)

    if not feed.entries:
        print("Nie znaleziono filmów w RSS.")
        return

    video = feed.entries[0]
    video_id = video.yt_videoid

    if last_video_id is None:
        last_video_id = video_id
        print("Zapamiętano ostatni film.")
        return

    if video_id != last_video_id:
        last_video_id = video_id
        channel = await client.fetch_channel(CHANNEL_ID)
        await channel.send(video.link)
        print("Wysłano nowy film na Discord!")


@client.event
async def on_ready():
    print(f"Zalogowano jako {client.user}")
    await check_youtube()
    await client.close()


client.run(TOKEN)
