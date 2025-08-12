"""Minimal Telegram bot that posts a message to a channel every 5 minutes.

Usage:
  Export required environment variables then run the module.

  export BOT_TOKEN="123456:ABC..."   # Bot token from BotFather
  export CHANNEL_ID="@your_channel"  # Or numeric chat id (e.g. -1001234567890)
  uv run python -m main

Notes:
  - Only this file is used (per user request).
  - A simple /ping command is provided for quick liveness checks.
  - The periodic task can be customized inside `periodic_task`.
"""


import os
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)
from loguru import logger
from image_fetcher import ImageFetcher, ImageUnchangedError
from processing import process_image
from plotting import make_plot_to_bytes
from alarm import ThresholdAlarm
import pandas as pd
from inspect import cleandoc as cleantext

retries = 0
state2text = {
    "WARN": "Attinzioni! ⚠️",
    "CRIT": "Periculu! ⛔️",
    "NORMAL": "Tuttu a postu! ✅"
}

async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reply to /ping with a short pong message."""
    await update.message.reply_text("pong")  # type: ignore[union-attr]


async def fetch_new_image(context: ContextTypes.DEFAULT_TYPE) -> None:
    channel_id = context.job.data['channel_id']
    try:
        image_data = await context.job.data['image_fetcher'].fetch()  # type: ignore
    except ImageUnchangedError:
        return
    except Exception as e:
        global retries
        if retries <= 20:
            logger.error(f"Error fetching image: {e} - Retrying in 5 seconds")
            context.job_queue.run_once(fetch_new_image, 5, data=context.job.data)
            retries += 1
            return
        else:
            logger.error(f"Max retries reached for fetching image: {e}")
            return

    alarm: ThresholdAlarm = context.job.data['alarm'] 
    df = process_image(image_data)

    # Get last valid point
    df_valid = df.dropna()
    last_valid_point = df_valid.iloc[-1]
    x = last_valid_point['x_calibrated']
    y = last_valid_point['y_calibrated']
    state, event = alarm.update(x, y)
    
    if event:
        logger.info(f"Posting new image to channel {channel_id} with state: {state}")
        plot_bytes = make_plot_to_bytes(df[df['x_calibrated'].between(datetime.now(timezone.utc) - pd.Timedelta(minutes=120), datetime.now(timezone.utc))])
        await context.bot.send_photo(
            chat_id=channel_id,
            photo=plot_bytes,
            caption=
            cleantext(f"""
            {"❗️" * 10} Canciu di statu {"❗️" * 10}
            A la ura ⏰: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            Novu statu: {state2text[state]}"""))
def _get_env(name: str) -> str:
    v = os.getenv(name)
    if not v:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return v


def main() -> None:
    token = _get_env("BOT_TOKEN")
    channel_str = _get_env("CHANNEL_ID")
    fetcher = ImageFetcher()
    alarm = ThresholdAlarm()
    if channel_str.startswith("@"):
        channel_id: str | int = channel_str
    else:
        try:
            channel_id = int(channel_str)
        except ValueError:
            channel_id = channel_str

    # Define a post_init hook so the job is scheduled only after the bot is fully initialized.
    async def _post_init(app: Application) -> None:  # runs after initialize() inside run_polling
        jq = app.job_queue
        assert jq is not None, "JobQueue unexpectedly None after initialization"
        jq.run_repeating(
            fetch_new_image,
            interval=150,
            first=5,
            name="periodic_task",
            data=
           {
            "channel_id": channel_id,
            "image_fetcher": fetcher,
            "alarm": alarm,
         },
        )
        logger.info("Scheduled periodic task")

    app = Application.builder().token(token).post_init(_post_init).build()
    app.add_handler(CommandHandler("ping", ping))
    logger.info("Starting bot polling loop")
    app.run_polling()


if __name__ == "__main__":  # Entry point
    main()

