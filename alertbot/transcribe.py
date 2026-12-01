from alertbot import config
import asyncio
from faster_whisper import WhisperModel

_model = None


def get_model():
    global _model
    if _model is None:
        _model = WhisperModel(config.MODEL_SIZE, device="cpu", compute_type="int8")  # ті самі аргументи, що були
    return _model


async def transcribe_message(message, client):
    voice_file_name = f"voice_{message.id}.ogg"
    await client.download_media(message, file_name=voice_file_name)
    model = await asyncio.to_thread(get_model)
    segments, info = await asyncio.to_thread(model.transcribe, voice_file_name, beam_size=5)
    text = "".join([segment.text for segment in segments])
    return text
