import os
import asyncio
import logging
import time
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

users = set()

tg_users_env = os.getenv('TG_USERS_ID')
if tg_users_env:
    for user_id in tg_users_env.split(','):
        if user_id.strip():
            try:
                users.add(int(user_id.strip()))
                logger.info(f"Added user {user_id} to users list")
            except ValueError:
                logger.error(f"Invalid user ID in TG_USERS_ID: {user_id}")

last_alert_time = {}
ALERT_COOLDOWN = 5 

QUOTE_ASSETS = ["USDT", "BUSD", "USDC", "BTC", "ETH", "BNB", "DAI"]

def parse_ticker(ticker_raw):
    for quote in QUOTE_ASSETS:
        if ticker_raw.endswith(quote):
            base = ticker_raw[:-len(quote)]
            return base, quote
    return ticker_raw, ""

async def start_command(message: types.Message):
    user_id = message.from_user.id
    logger.info(f"New user subscribed: {user_id}")
    users.add(user_id)
    await message.answer("Вы подписались на уведомления.")

async def process_alerts(bot: Bot, alert_queue: asyncio.Queue):
    logger.info("Alert processor started")
    while True:
        try:
            alert = await alert_queue.get()
            # (stream_name, imbalance, best_bid, best_ask)
            stream_name = alert[0]
            imbalance = alert[1]
            best_bid = alert[2]
            best_ask = alert[3]
            
            ticker_raw = stream_name.split('@')[0].upper()
            
            # Anti-spam check
            current_time = time.time()
            if ticker_raw in last_alert_time:
                if current_time - last_alert_time[ticker_raw] < ALERT_COOLDOWN:
                    continue
            
            last_alert_time[ticker_raw] = current_time

            base, quote = parse_ticker(ticker_raw)
            
            if quote:
                link = f"https://www.binance.com/en/trade/{base}_{quote}?type=spot"
                display_name = f"{base}/{quote}"
            else:
                link = f"https://www.binance.com/en/trade/{ticker_raw}?type=spot"
                display_name = ticker_raw

            msg = (
                f"Alert for {display_name}\n"
                f"Imbalance: {imbalance:.2f}\n"
                f"Best Bid: {best_bid}\n"
                f"Best Ask: {best_ask}"
            )
            
            builder = InlineKeyboardBuilder()
            builder.row(types.InlineKeyboardButton(
                text="Open in Binance",
                url=link
            ))

            for user_id in users:
                try:
                    await bot.send_message(
                        chat_id=user_id, 
                        text=msg,
                        reply_markup=builder.as_markup()
                    )
                    logger.info(f"Sent alert to user {user_id} for {display_name}")
                except Exception as e:
                    logger.error(f"Failed to send to {user_id}: {e}")
        except Exception as e:
            logger.error(f"Error in process_alerts: {e}", exc_info=True)

async def telegram_bot(alert_queue):
    token = os.getenv('BOT_TOKEN')
    if not token:
        logger.critical("No BOT_TOKEN found!")
        return

    bot = Bot(token=token)
    dp = Dispatcher()
    
    dp.message.register(start_command, Command("start"))
    
    asyncio.create_task(process_alerts(bot, alert_queue))
    
    logger.info("Starting Telegram polling...")
    await dp.start_polling(bot)
