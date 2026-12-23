from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, ReplyKeyboardRemove
from keyb import main_keyboard, number_keyboard
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from databas import (
    add_to_cart,
    change_cart_quantity,
    clear_cart,
    create_order_from_cart,
    get_cart,
    get_user_orders,
    cancel_user_order
)


shop_router = Router()


class Checkout(StatesGroup):
    name = State()
    phone = State()
    address = State()


def cart_markup(rows):
    buttons = []
    for _, product_id, name, price, quantity in rows:
        buttons.append([
            InlineKeyboardButton(text=f"➖ {name}", callback_data=f"cart_dec_{product_id}"),
            InlineKeyboardButton(text=f"{quantity} шт.", callback_data="cart_refresh"),
            InlineKeyboardButton(text="➕", callback_data=f"cart_inc_{product_id}")
        ])
    if rows:
        buttons.append([InlineKeyboardButton(text="✅ Оформити замовлення", callback_data="checkout")])
        buttons.append([InlineKeyboardButton(text="🧹 Очистити кошик", callback_data="cart_clear")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def cart_text(rows):
    if not rows:
        return "🛒 <b>Кошик порожній.</b> Додайте товари з каталогу."
    total = sum(price * qty for _, _, _, price, qty in rows)
    lines = ["🛒 <b>Ваш кошик</b>"]
    lines.extend(f"• {name} × {qty} — {price * qty:g} грн" for _, _, name, price, qty in rows)
    lines.append(f"\nРазом: <b>{total:g} грн</b>")
    return "\n".join(lines)


async def refresh_cart(target, user_id: int):
    rows = get_cart(user_id)
    text, keyboard = cart_text(rows), cart_markup(rows)
    if isinstance(target, CallbackQuery):
        await target.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
        await target.answer()
    else:
        await target.answer(text, reply_markup=keyboard, parse_mode="HTML")


@shop_router.callback_query(F.data.startswith("add_to_cart_"))
async def add_product_to_cart(callback: CallbackQuery):
    product_id = int(callback.data.rsplit("_", 1)[1])
    if add_to_cart(callback.from_user.id, product_id):
        await callback.answer("✅ Додано до кошика")
    else:
        await callback.answer("Товар уже недоступний", show_alert=True)


@shop_router.message(F.text == "🛒 Кошик")
async def show_cart(message: Message):
    await refresh_cart(message, message.from_user.id)


@shop_router.callback_query(F.data == "cart_refresh")
async def cart_refresh(callback: CallbackQuery):
    await refresh_cart(callback, callback.from_user.id)


@shop_router.callback_query(F.data.startswith("cart_inc_"))
async def cart_increment(callback: CallbackQuery):
    change_cart_quantity(callback.from_user.id, int(callback.data.rsplit("_", 1)[1]), 1)
    await refresh_cart(callback, callback.from_user.id)


@shop_router.callback_query(F.data.startswith("cart_dec_"))
async def cart_decrement(callback: CallbackQuery):
    change_cart_quantity(callback.from_user.id, int(callback.data.rsplit("_", 1)[1]), -1)
    await refresh_cart(callback, callback.from_user.id)


@shop_router.callback_query(F.data == "cart_clear")
async def cart_clear(callback: CallbackQuery):
    clear_cart(callback.from_user.id)
    await refresh_cart(callback, callback.from_user.id)

@shop_router.callback_query(F.data == "checkout")
async def checkout_start(callback: CallbackQuery, state: FSMContext):
    current_state = await state.get_state()

    if current_state is not None:
        await callback.answer(
            "⚠️ У вас уже є активна дія. Завершіть або скасуйте її.",
            show_alert=True
        )
        return

    if not get_cart(callback.from_user.id):
        await callback.answer("Кошик порожній", show_alert=True)
        return

    await state.set_state(Checkout.name)

    await callback.message.answer(
        "📝 Демо-оформлення без оплати. Як до вас звертатися?"
    )
    await callback.answer()

@shop_router.message(Command("cancel"))
async def cancel_checkout(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Оформлення скасовано.", reply_markup=main_keyboard())


@shop_router.message(Checkout.name)
async def checkout_name(message: Message, state: FSMContext):
    value = (message.text or "").strip()
    if len(value) < 2:
        await message.answer("Вкажіть ім’я (щонайменше 2 символи).")
        return
    await state.update_data(customer_name=value)
    await state.set_state(Checkout.phone)
    await message.answer("📱 Введіть номер телефону, або поділіться за кнопкою нижче:", reply_markup=number_keyboard())


@shop_router.message(Checkout.phone)
async def checkout_phone(message: Message, state: FSMContext):
    if message.contact:
        if message.contact.user_id != message.from_user.id:
            await message.answer("Надішліть свій контакт або введіть номер вручну.")
            return
        value = message.contact.phone_number.strip()
    else:
        value = (message.text or "").strip()
    digits = sum(ch.isdigit() for ch in value)
    import re

    if not re.fullmatch(r"\+?[0-9\s()\-]+", value):
        await message.answer("❌ Номер телефону містить недопустимі символи.")
        return

    digits = sum(ch.isdigit() for ch in value)

    if not 7 <= digits <= 15:
        await message.answer("❌ Введіть номер телефону від 7 до 15 цифр.")
        return

    await state.update_data(phone=value)
    await state.set_state(Checkout.address)

    await message.answer(
        "📍 Введіть адресу доставки або пункт самовивозу:",
        reply_markup=ReplyKeyboardRemove()
    )

@shop_router.message(Checkout.address)
async def checkout_address(message: Message, state: FSMContext):
    address = (message.text or "").strip()
    if len(address) < 3:
        await message.answer("Вкажіть адресу або пункт самовивозу.")
        return
    data = await state.get_data()
    result = create_order_from_cart(message.from_user.id, data["customer_name"], data["phone"], address)
    await state.clear()
    if not result:
        await message.answer("Кошик порожній. Додайте товари та спробуйте ще раз.", reply_markup=main_keyboard())
        return
    order_id, total = result
    await message.answer(
        f"🎉 <b>Демо-замовлення #{order_id} прийняте!</b>\nСума: {total:g} грн\n"
        "Оплата в демо-режимі не проводиться. Менеджер зв’яжеться з вами для підтвердження.",
        reply_markup=main_keyboard(), parse_mode="HTML")


def build_orders_view(user_id: int):
    orders = get_user_orders(user_id)

    if not orders:
        return "📦 У вас ще немає замовлень.", None

    lines = ["📦 <b>Ваші замовлення</b>"]
    keyboard = []

    status_names = {
        "demo_received": "Прийняте (демо)",
        "processing": "В обробці",
        "shipped": "Відправлене",
        "completed": "Завершене",
        "cancelled": "Скасоване"
    }

    for order in orders:
        items = ", ".join(
            f"{name} × {qty}"
            for name, _, qty in order["items"]
        )

        lines.append(
            f"\n<b>#{order['id']}</b> · "
            f"{status_names.get(order['status'], order['status'])}\n"
            f"{items}\n"
            f"{order['total']:g} грн"
        )

        if order["status"] == "demo_received":
            keyboard.append([
                InlineKeyboardButton(
                    text=f"❌ Скасувати #{order['id']}",
                    callback_data=f"order_cancel_ask_{order['id']}"
                )
            ])

    markup = (
        InlineKeyboardMarkup(inline_keyboard=keyboard)
        if keyboard else None
    )

    return "\n".join(lines), markup


@shop_router.message(F.text == "📦 Мої замовлення")
async def my_orders(message: Message):
    text, markup = build_orders_view(message.from_user.id)

    await message.answer(
        text,
        parse_mode="HTML",
        reply_markup=markup
    )

@shop_router.callback_query(F.data.startswith("order_cancel_ask_"))
async def ask_cancel_order(callback: CallbackQuery):
    order_id = int(callback.data.split("_")[-1])

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Так, скасувати",
                callback_data=f"order_cancel_yes_{order_id}"
            ),
            InlineKeyboardButton(
                text="↩️ Ні, залишити",
                callback_data=f"order_cancel_no_{order_id}"
            )
        ]
    ])

    await callback.message.edit_text(
        f"⚠️ Ви впевнені, що хочете скасувати замовлення #{order_id}?",
        reply_markup=keyboard
    )

    await callback.answer()
@shop_router.callback_query(F.data.startswith("order_cancel_yes_"))
async def confirm_cancel_order(callback: CallbackQuery):
    order_id = int(callback.data.split("_")[-1])

    success = cancel_user_order(
        order_id=order_id,
        user_id=callback.from_user.id
    )

    if not success:
        await callback.answer(
            "Замовлення вже не можна скасувати.",
            show_alert=True
        )
    else:
        await callback.answer("Замовлення скасовано!")

    text, markup = build_orders_view(callback.from_user.id)

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=markup
    )


@shop_router.callback_query(F.data.startswith("order_cancel_no_"))
async def decline_cancel_order(callback: CallbackQuery):
    text, markup = build_orders_view(callback.from_user.id)

    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=markup
    )

    await callback.answer("Скасування відмінено.")
@shop_router.message(F.text == "ℹ️ Доставка та оплата")
async def delivery_info(message: Message):
    await message.answer(
        "ℹ️ <b>Доставка та оплата · демо-параметри</b>\n\n"
        "🚚 Нова пошта: орієнтовно 1–3 дні, від 80 грн.\n"
        "🏙 Кур’єр по Києву: орієнтовно від 120 грн.\n"
        "📍 Самовивіз: Київ, вул. Хрещатик, 1 (демо-адреса).\n\n"
        "Оплата не підключена й у демо не проводиться. Вартість та адресу потрібно замінити на реальні перед запуском.",
        parse_mode="HTML")


@shop_router.message(F.text == "👨‍💼 Підтримка")
async def support_info(message: Message):
    await message.answer(
        "👨‍💼 <b>Підтримка · демо</b>\n\n"
        "Менеджер: @your_manager (замініть на контакт магазину).\n"
        "Графік: щодня, 09:00–18:00.\n\n"
        "Контакт і графік наведені як приклад. Автоматична передача повідомлень оператору не підключена.",
        parse_mode="HTML")
