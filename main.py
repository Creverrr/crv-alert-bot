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

KEYWORD_PATTERN_KREMENCHUK = re.compile(r"\b(кремен\w*)\b", re.IGNORECASE)
KEYWORD_PATTERN_POLTAVA = re.compile(r"\b(полтав\w*)\b", re.IGNORECASE)
BANWORD_PATTERN = re.compile(r"\b(http\w*|адрес\w*|38\w*|вул\w*|запрошуємо|вакансі\w*|резюме|співбесід\w*|знижк\w*|акці\w*|промокод\w*|грн\w*|замовля\w*|доставк\w*|instagram)\b", re.IGNORECASE)
PREBANWORD_PATTERN = re.compile(r"\b(полтавщин\w*|обл\w*)\b", re.IGNORECASE)

POLL_INTERVAL = 5
MAX_REPLY_STEPS = 10

app = Client("my_account", api_id, api_hash)

last_message_ids = {}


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
            if not text:
                continue

            if message.forward_from_chat is not None:
                continue

            # Полтава
            if passes_checks(text, KEYWORD_PATTERN_POLTAVA):
                await message.forward("@CreverAlertPoltava")
            elif await check_reply_chain(message.chat.id, message, KEYWORD_PATTERN_POLTAVA):
                await message.forward("@CreverAlertPoltava")

            # Кременчук
            if passes_checks(text, KEYWORD_PATTERN_KREMENCHUK):
                await message.forward("@CreverAlertKremenchuk")
            elif await check_reply_chain(message.chat.id, message, KEYWORD_PATTERN_KREMENCHUK):
                await message.forward("@CreverAlertKremenchuk")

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