import asyncio 
from aiogram import Dispatcher, Bot
import os
from dotenv import load_dotenv
from handlrs.start import start_router
from databas import init_db
from handlrs.admin import admin_router
from handlrs.catalog import catalog_router
from handlrs.shop import shop_router

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("Помилка: BOT_TOKEN не знайдено у файлі .env!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

dp.include_router(start_router)
dp.include_router(admin_router)
dp.include_router(catalog_router)
dp.include_router(shop_router)

async def main():
    print("БОТ ЗАПУСТИВСЯ")
    init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

