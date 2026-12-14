from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardButton, InlineKeyboardMarkup
from databas import get_categories

def main_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:

    keyboard = [
        [
            KeyboardButton(text="🛍 Каталог"),
            KeyboardButton(text="🛒 Кошик")
        ],
        [
            KeyboardButton(text="📦 Мої замовлення"),
            KeyboardButton(text="ℹ️ Доставка та оплата")
        ],
        [
            KeyboardButton(text="👨‍💼 Підтримка")
        ]
    ]
    
    # Додаємо кнопку адмінки, якщо користувач адміністратор
    if is_admin:
        keyboard.append([KeyboardButton(text="🛠 Адмін-панель")])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Оберіть розділ меню..."
    )

def get_admin_keyboard() -> InlineKeyboardMarkup:
    """Головна клавіатура адмін-панелі"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Додати категорію", callback_data="admin_add_category")],
        [InlineKeyboardButton(text="📦 Додати товар", callback_data="admin_add_product")],
        [InlineKeyboardButton(text="🗑 Видалити категорію", callback_data="admin_del_cat_menu")],
        [InlineKeyboardButton(text="🗑 Видалити товар", callback_data="admin_del_prod_menu")],
        [InlineKeyboardButton(text="📋 Замовлення (демо)", callback_data="admin_orders")]
    ])

def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Кнопка скасування дії під час заповнення форми"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_cancel")]
    ])


def build_categories_keyboard() -> InlineKeyboardMarkup:
    """Формує інлайн-клавіатуру зі списком усіх категорій."""
    categories = get_categories()
    buttons = [
        [InlineKeyboardButton(text=cat.name, callback_data=f"cat_{cat.id}")]
        for cat in categories
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)



def number_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Поділитись номером", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Введіть або надішліть номер телефону"
    )
