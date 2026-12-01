from pyrogram import Client
from tenacity import retry, stop_after_attempt, wait_fixed

from alertbot import config, filters, transcribe

app = Client(config.SESSION_NAME, config.API_ID, config.API_HASH, workdir=config.DATA_PATH)
last_message_ids = {}

async def check_reply_chain(chat_id, message, pattern):
    reply_id = message.reply_to_message_id
    steps = 0

    while reply_id is not None and steps < config.MAX_REPLY_STEPS:
        parent_message = await app.get_messages(chat_id, reply_id)
        if parent_message is None:
            break

        parent_text = parent_message.text or parent_message.caption
        if parent_text and filters.passes_checks(parent_text, pattern):
            return True

        reply_id = parent_message.reply_to_message_id
        steps += 1

    return False

async def check_city(the_city, message, text):
    if not text:
        return
    if message.forward_from_chat is not None:
        return
    if filters.passes_checks(text, filters.KEYWORD_PATTERNS[the_city]):
        await message.forward(config.ALERT_CHANNELS[the_city])
    elif await check_reply_chain(message.chat.id, message, filters.KEYWORD_PATTERNS[the_city]):
        await message.forward(config.ALERT_CHANNELS[the_city])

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
            text = transcribe.transcribe_message(message, app)

        if text is None:
            continue

        if channel == "@ppopoltavanightfighters":
            text = filters.PPO_POLTAVA_PATTERN.sub("", text)
        if channel == "@kremen_sv":
            if filters.passes_checks(text, filters.KREMENCHUK_NIKOLAI_PATTERN):
                await message.forward("@CreverAlertKremenchuk")
            continue

        if channel == "@creverchannel":
            await check_city("Test", message, text)
        else:
            await check_city("Poltava", message, text)
            await check_city("Kremenchuk", message, text)

async def init_last_message_ids():
    for channel in config.TARGET_CHANNELS:
        async for message in app.get_chat_history(channel, limit=1):
            last_message_ids[channel] = message.id