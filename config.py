import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('7727677259:AAH81RTCIqd1HmvEYx6skY_DPnZstcJTfnw')
ADMIN_USER_ID = os.getenv('8016491077')  # Your Telegram user ID

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not found in environment variables")