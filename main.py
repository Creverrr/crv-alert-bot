import os
import re
import asyncio

from faster_whisper import WhisperModel
from dotenv import load_dotenv
from pyrogram import Client
from tenacity import retry, stop_after_attempt, wait_fixed



load_dotenv()

api_id = int(os.getenv("API_ID"))
api_hash = os.getenv("API_HASH")

target_channels = [
    "@kremen_sv",
    "@war_monitor",
    "@gnilayachereha",
    "@SK_DM_SK",
    "@kpszsu",
    "@kiev_nebo",
    "@vanek_nikolaev",
    "@poltava_raketa",
    "@ppopoltavanightfighters",
    "@PoltavaRadar",
    "@creverchannel"
]

KEYWORD_PATTERNS = {
    "Kremenchuk": re.compile(r"\b(кремен(?!ець)\w*|кремін(?!ець)\w*)\b", re.IGNORECASE),
    "Poltava": re.compile(r"\b(полтав(?!щ|ськ)\w*|полтавський)\b", re.IGNORECASE),
    "Test": re.compile(r"\b(полтав(?!щ|ськ)\w*|полтавський|кремен(?!ець)\w*|кремін(?!ець)\w*)\b", re.IGNORECASE)
}
ALERT_CHANNELS ={
    "Kremenchuk": "@CreverAlertKremenchuk",
    "Poltava": "@CreverAlertPoltava",
    "Test": "@CreverAlertTest"
}
BANWORD_PATTERN = re.compile(r"(\b(http\w*|адрес\w*|вул\w*|запрошуємо|вакансі\w*|резюме|співбесід\w*|знижк\w*|акці\w*|промокод\w*|грн\w*|замовля\w*|доставк\w*|instagram\w*|цін\w*|телефон\w*|вартість\w*)\b|(?<!\d)(?:\+?38)?[\s\-]*\(?0[\s\-]?\d{2}\)?[\s\-]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}(?!\d))", re.IGNORECASE)
#PREBANWORD_PATTERN = re.compile(r"\b(полтавщин\w*|полтавско\w*|полтавсько\w*|полтавску\w*|полтавську\w*|полтавська\w*|полтавска\w*)\b", re.IGNORECASE)
OBSHAGA_PATTERN = re.compile(r"\b(цигар\w*|сіг\w*|сиг\w*|дзиг\w*|солодк\w*|рошен\w*|батончик\w*)\b", re.IGNORECASE)
PPO_POLTAVA_PATTERN = re.compile(r"\W*ппо\s+полтава\W*$", re.IGNORECASE)
KREMENCHUK_NIKOLAI_PATTERN = re.compile(r"(\b(к нам\w*|на нас\w*|центр\w*|раковка\w*|мост\w*|молод\w*))")

POLL_INTERVAL = 5
MAX_REPLY_STEPS = 20

app = Client("my_account", api_id, api_hash)
model_size = "medium"
model = WhisperModel(model_size, device="cpu", compute_type="int8")

last_message_ids = {}
obshaga_last_message_ids = {}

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
    # if PREBANWORD_PATTERN.search(text):
    #     cleaned = PREBANWORD_PATTERN.sub("", text)
    #     return bool(pattern.search(cleaned))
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

@retry(stop=stop_after_attempt(5), wait=wait_fixed(10))
async def check_channel(channel):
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

        if text is None:
            continue

        if channel == "@ppopoltavanightfighters":
            text = PPO_POLTAVA_PATTERN.sub("", text)
        if channel == "@kremen_sv":
            if passes_checks(text, KREMENCHUK_NIKOLAI_PATTERN):
                await message.forward("@CreverAlertKremenchuk")
            continue

        if channel == "@creverchannel":
            await check_city("Test", message, text)
        else:
            await check_city("Poltava", message, text)
            await check_city("Kremenchuk", message, text)

async def find_obshaga_chat():
    target_id = -1002172654517
    async for dialog in app.get_dialogs():
        if dialog.chat.id == target_id:
            return dialog.chat.id

    raise ValueError(
        "Групу не знайдено. Перевір, чи твій акаунт є її учасником "
        "і чи правильний ID."
    )

async def check_obshaga(obshaga_chat):
    obshaga_messages = []
    async for message in app.get_chat_history(obshaga_chat, limit=20):
        obshaga_messages.append(message)

    if not obshaga_messages:
        return

    obshaga_last_id=obshaga_last_message_ids.get(obshaga_chat, obshaga_messages[0].id)
    obshaga_new_messages = [m for m in obshaga_messages if m.id > obshaga_last_id]
    obshaga_last_message_ids[obshaga_chat] = obshaga_messages[0].id

    for message in reversed(obshaga_new_messages):
        text = message.text or message.caption
        if not text:
            continue
        if message.forward_from_chat is not None:
            continue
        if OBSHAGA_PATTERN.search(text):
            await message.forward("Cr3ver")





async def main():
    async with app:
        for channel in target_channels:
            async for message in app.get_chat_history(channel, limit=1):
                last_message_ids[channel] = message.id

        obshaga_chat = await find_obshaga_chat()

        while True:
            # async for dialog in app.get_dialogs():
            #     print(dialog.chat.top_message or dialog.chat.title)
            for channel in target_channels:
                await check_channel(channel)
            await check_obshaga(obshaga_chat)
            await asyncio.sleep(POLL_INTERVAL)

app.run(main())