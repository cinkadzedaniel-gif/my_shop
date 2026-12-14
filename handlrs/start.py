from aiogram import Router
from keyb import main_keyboard 
from aiogram.filters import CommandStart
from aiogram.types import Message
from dotenv import  load_dotenv
import os

load_dotenv()

start_router = Router()
ADMIN_ID = int(os.getenv("ADMIN_ID"))



@start_router.message(CommandStart())
async def start(message:Message):

    if message.from_user.id == ADMIN_ID:
        await message.answer(
            f"👋 Вітаємо, <b>{message.from_user.first_name}</b>!\n\n"
            "Це демо-версія Telegram-магазину. Виберіть потрібний розділ за допомогою кнопок нижче:",
            reply_markup=main_keyboard(is_admin = True),
            parse_mode="HTML"
    )
    else:
        await message.answer(
        f"👋 Вітаємо, <b>{message.from_user.first_name}</b>!\n\n"
        "Це демо-версія Telegram-магазину. Виберіть потрібний розділ за допомогою кнопок нижче:",
        reply_markup=main_keyboard(),
        parse_mode="HTML"
    )