import os
import re
import asyncio
from dotenv import load_dotenv
from pyrogram import Client

load_dotenv()

api_id = int(os.getenv("API_ID"))
api_hash = os.getenv("API_HASH")

target_channels = [
    "@kremen_sv",
    "@war_monitor",
    "@gnilayachereha",
    "@SK_DM_SK",
    "@testcrever",
    "@kpszsu",
    "@kiev_nebo",
    "@vanek_nikolaev"
]

KEYWORD_PATTERN = re.compile(r"\b(кремен\w*|полтав\w*)\b", re.IGNORECASE)
BANWORD_PATTERN = re.compile(r"\b(http\w*|адрес\w*|38\w*)\b", re.IGNORECASE)

POLL_INTERVAL = 5

app = Client("my_account", api_id, api_hash)

last_message_ids = {}

async def check_channel(channel):
    try:
        messages = []
        async for message in app.get_chat_history(channel, limit=10):
            messages.append(message)

        if not messages:
            return

        last_id = last_message_ids.get(channel, messages[0].id)
        new_messages = [m for m in messages if m.id > last_id]
        last_message_ids[channel] = messages[0].id

        for message in reversed(new_messages):
            text = message.text or message.caption
            if not text or BANWORD_PATTERN.search(text) or message.forward_from_chat is not None:
                continue
            if KEYWORD_PATTERN.search(text):
                await message.forward("@crvAlert")
                print(f"ПЕРЕСЛАНО з {channel}: {text[:60]}")
    except Exception as e:
        print(f"Помилка при перевірці {channel}: {e}")

async def main():
    async with app:
        for channel in target_channels:
            async for message in app.get_chat_history(channel, limit=1):
                last_message_ids[channel] = message.id
        print("Базову лінію встановлено, починаю моніторинг...")

        while True:
            for channel in target_channels:
                await check_channel(channel)
            await asyncio.sleep(POLL_INTERVAL)

app.run(main())