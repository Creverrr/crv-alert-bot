import os
import re
import asyncio
from faster_whisper import WhisperModel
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

KEYWORD_PATTERNS = {
    "Kremenchuk": (re.compile(r"\b(кремен(?!ець\w*)\w*)\b", re.IGNORECASE)),
    "Poltava": re.compile(r"\b(полтав\w*)\b", re.IGNORECASE)
}
ALERT_CHANNELS ={
    "Kremenchuk": "@CreverAlertKremenchuk",
    "Poltava": "@CreverAlertPoltava"
}
BANWORD_PATTERN = re.compile(r"(\b(http\w*|адрес\w*|вул\w*|запрошуємо|вакансі\w*|резюме|співбесід\w*|знижк\w*|акці\w*|промокод\w*|грн\w*|замовля\w*|доставк\w*|instagram)\b|\+?380\s?\d{2}\s?\d{3}\s?\d{2}\s?\d{2})", re.IGNORECASE)
PREBANWORD_PATTERN = re.compile(r"\b(полтавщин\w*|обл\w*)\b", re.IGNORECASE)
POLL_INTERVAL = 5
MAX_REPLY_STEPS = 20

app = Client("my_account", api_id, api_hash)
model_size = "large-v2"
model = WhisperModel(model_size, device="cpu", compute_type="int8")

last_message_ids = {}

async def check_city(the_city, message, text):
    if not text:
        return
    if message.forward_from_chat is not None:
        return
    if passes_checks(text, KEYWORD_PATTERNS[the_city]):
        await message.forward(ALERT_CHANNELS[the_city])
    elif await check_reply_chain(message.chat.id, message, KEYWORD_PATTERNS[the_city]):
        await message.forward(ALERT_CHANNELS[the_city])

def passes_checks(text, pattern):
    if not pattern.search(text):
        return False
    if BANWORD_PATTERN.search(text):
        return False
    if PREBANWORD_PATTERN.search(text):
        cleaned = PREBANWORD_PATTERN.sub("", text)
        return bool(pattern.search(cleaned))
    return True


async def check_reply_chain(chat_id, message, pattern):
    reply_id = message.reply_to_message_id
    steps = 0

    while reply_id is not None and steps < MAX_REPLY_STEPS:
        parent_message = await app.get_messages(chat_id, reply_id)
        if parent_message is None:
            break

        parent_text = parent_message.text or parent_message.caption
        if parent_text and passes_checks(parent_text, pattern):
            return True

        reply_id = parent_message.reply_to_message_id
        steps += 1

    return False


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
            if message.voice is not None:
                voice_file_name = f"voice_{message.id}.ogg"
                await app.download_media(message, file_name=voice_file_name)
                segments, info = await asyncio.to_thread(model.transcribe, voice_file_name, beam_size=5)
                text = "".join([segment.text for segment in segments])
                await check_city("Poltava", message, text)
                await check_city("Kremenchuk", message, text)
                os.remove(voice_file_name)
                continue

            await check_city("Poltava", message, text)
            await check_city("Kremenchuk", message, text)

    except Exception as e:
        print(f"Помилка при перевірці {channel}: {e}")


async def main():
    async with app:
        for channel in target_channels:
            async for message in app.get_chat_history(channel, limit=1):
                last_message_ids[channel] = message.id

        while True:
            for channel in target_channels:
                await check_channel(channel)
            await asyncio.sleep(POLL_INTERVAL)

app.run(main())