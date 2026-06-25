import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev_secret_key")

    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "slot_machine")

    NORMAL_START_BALANCE = 10000
    TEST_START_BALANCE = 10000

    NORMAL_PLAYER_PAYOUT_RATE = 0.90

    JACKPOT_START_AMOUNT = 50000
    JACKPOT_CONTRIBUTION_RATE = 0.02