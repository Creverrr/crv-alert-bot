import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()


def require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Не задано змінну {name} у .env")
    return value


API_ID = int(require("API_ID"))
API_HASH = require("API_HASH")
BOT_MODE = require("BOT_MODE").strip().upper()
if BOT_MODE == "LOCAL":
    SESSION_NAME = "my_account_local"
    TARGET_CHANNELS = [
        "@creverchannel"
    ]
    ALERT_CHANNELS = {
        "Test": "@CreverAlertTest"
    }
elif BOT_MODE == "PROD":
    SESSION_NAME = "my_account"
    TARGET_CHANNELS = [
        "@kremen_sv",
        "@war_monitor",
        "@gnilayachereha",
        "@SK_DM_SK",
        "@kpszsu",
        "@kiev_nebo",
        "@vanek_nikolaev",
        "@poltava_raketa",
        "@ppopoltavanightfighters",
        "@PoltavaRadar"
    ]
    ALERT_CHANNELS = {
        "Kremenchuk": "@CreverAlertKremenchuk",
        "Poltava": "@CreverAlertPoltava",
    }
else:
    raise RuntimeError(f"BOT_MODE: {BOT_MODE!r}, очікується LOCAL або PROD")

DATA_PATH = Path(__file__).parents[1] / "data"
DATA_PATH.mkdir(exist_ok=True)
POLL_INTERVAL = 5
MAX_REPLY_STEPS = 20
MODEL_SIZE = "medium"
