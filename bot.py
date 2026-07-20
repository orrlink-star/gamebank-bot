import asyncio
import os
from aiogram import Bot, Dispatcher
from dotenv import load_dotenv

import database as db
from handlers.user import router as user_router
from handlers.admin import router as admin_router
from handlers.webapp import router as webapp_router
from utils.logger import log_startup, log_shutdown, log_error

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Подключаем роутеры
dp.include_router(user_router)
dp.include_router(admin_router)
dp.include_router(webapp_router)

async def main():
    db.init_db()
    log_startup()
    print("✅ Бот запущен!")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        log_error(str(e), "Критическая ошибка")
    finally:
        log_shutdown()

if __name__ == "__main__":
    asyncio.run(main())