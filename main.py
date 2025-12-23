import asyncio
import logging
import os
import sys
from services.binance_ws import binance_ws
from tg.bot import telegram_bot

os.makedirs("logs", exist_ok=True)

#

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/app.log", encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting bot application...")
    alert_queue = asyncio.Queue()

    try:
        await asyncio.gather(
            binance_ws(alert_queue),
            telegram_bot(alert_queue)
        )
    except Exception as e:
        logger.exception("Critical error in main loop:")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
