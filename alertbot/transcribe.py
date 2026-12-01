import asyncio

from faster_whisper import WhisperModel

from alertbot import config

_model = None


def get_model():
    global _model
    if _model is None:
        _model = WhisperModel(config.MODEL_SIZE, device="cpu", compute_type="int8")
    return _model


async def transcribe_message(message, client):
    path = config.DATA_PATH / f"voice_{message.chat.id}_{message.id}.ogg"
    try:
        downloaded = await client.download_media(message, file_name=str(path))
        if downloaded is None:
            return None
        model = await asyncio.to_thread(get_model)
        segments, info = await asyncio.to_thread(model.transcribe, downloaded, beam_size=5)
        text = "".join([segment.text for segment in segments])
        return text
    finally:
        path.unlink(missing_ok=True)