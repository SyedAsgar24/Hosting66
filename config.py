import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "SETTINGS.txt"))
load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
USERS_DIR = os.path.join(DATA_DIR, "users")
LOGS_DIR = os.path.join(DATA_DIR, "logs")
for _d in (DATA_DIR, USERS_DIR, LOGS_DIR):
    os.makedirs(_d, exist_ok=True)

BOT_TOKEN = os.getenv("9044809350:AAELE-8Gm5H--WLgg3Dfq7nCqc0MauovUOE", "").strip()
ADMIN_IDS = {int(x) for x in os.getenv("6649307216", "").replace(" ", "").split(",") if x.isdigit()}
BOT_NAME = os.getenv("@Hosting_08700_Bot", "VIP HOSTING BOT")
OWNER_USERNAME = os.getenv("@HOSTING87076", "@HOSTING87076")
FREE_LIMIT = int(os.getenv("FREE_LIMIT", "2"))
PREMIUM_LIMIT = int(os.getenv("PREMIUM_LIMIT", "15"))
MAX_FILE_MB = int(os.getenv("MAX_FILE_MB", "5"))

UPI_ID = os.getenv("UPI_ID", "").strip()
UPI_NAME = os.getenv("UPI_NAME", "Owner").strip()
CURRENCY = os.getenv("CURRENCY", "₹")


def _plans():
    out = []
    for p in os.getenv("PLANS", "7:50,30:150,90:350").split(","):
        try:
            d, pr = p.split(":")
            out.append((int(d), int(pr)))
        except ValueError:
            pass
    return out


PLANS = _plans()
