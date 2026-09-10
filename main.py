import os
from dotenv import load_dotenv
from pyrogram import Client, filters
from pyrogram.types import Message

load_dotenv()

api_id = int(os.getenv("API_ID"))
api_hash = os.getenv("API_HASH")

target_channels = [
    "@kremen_sv",
    "@war_monitor",
    "@gnilayachereha",
    "@SK_DM_SK",
    -1004294017378
]

keywords = [
    "кременчук",
    "кременчука",
    "кременчуці",
    "полтаву",
    "полтава",
    "полтави"
]

app = Client("my_account", api_id, api_hash)

@app.on_message(filters.channel & filters.chat(target_channels))
async def my_handler(client: Client, message: Message):
    text = message.text or message.caption
    if not text:
        return
    text_lower = text.lower()
    if any(word in text_lower for word in keywords):
        await message.forward("@crvAlert")

app.run()