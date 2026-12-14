from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
import os
from dotenv import load_dotenv
from databas import (
    add_category,
    add_product,
    get_categories,
    get_procut_by_categories,
    delete_category,
    delete_product, get_recent_orders, update_order_status
)
from keyb import get_cancel_keyboard, get_admin_keyboard
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

load_dotenv()

ADMIN_ID = int(os.getenv("ADMIN_ID", 0))

admin_router = Router()

class AddCategory(StatesGroup):
    waiting_name = State()

class AddProduct(StatesGroup):
    waiting_category = State()
    waiting_name = State()
    waiting_description = State()
    waiting_price = State()
    waiting_photo = State()


@admin_router.message(F.text == "🛠 Адмін-панель")
async def start_admin(message:Message, state:FSMContext):
    if message.from_user.id != ADMIN_ID:
        return 

    await state.clear()
    await message.answer(
        "🛠 <b>Адмін-панель магазину</b>\nОберіть дію:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )

@admin_router.callback_query(F.data == "admin_cancel")
async def admin_cancel(callback:CallbackQuery, state:FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Доступ заборонено", show_alert=True)
        return
    await state.clear()
    await callback.message.edit_text(
        "❌ Дію скасовано.\n\n🛠 <b>Адмін-панель магазину</b>",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@admin_router.callback_query(F.data == "admin_add_category")
async def admin_add_categort(callback:CallbackQuery, state:FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Доступ заборонено", show_alert=True)
        return
    await state.set_state(AddCategory.waiting_name)
    await callback.message.edit_text(
        "📝 Введіть назву нової категорії (наприклад: <i>☕️ Кава</i>):",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@admin_router.message(AddCategory.waiting_name)
async def waiting_category_name(message:Message, state:FSMContext):
    if message.from_user.id != ADMIN_ID:
        await state.clear()
        return
    category_name = (message.text or "").strip()
    if not category_name:
        await message.answer("Введіть текстову назву категорії.")
        return
    sucses = add_category(category_name)

    await state.clear()
    if sucses:
        await message.answer(
            f"✅ Категорію <b>«{category_name}»</b> успішно створено!",
            reply_markup=get_admin_keyboard(),
            parse_mode="HTML"
        )

    else:
        await message.answer(
            f"⚠️ Категорія <b>«{category_name}»</b> вже існує.",
            reply_markup=get_admin_keyboard(),
            parse_mode="HTML"
        )




@admin_router.callback_query(F.data == "admin_add_product")
async def start_add_product(callback:CallbackQuery, state:FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Доступ заборонено", show_alert=True)
        return

    categories = get_categories()
    if not categories:
        await callback.answer("Спочатку створіть хоча б одну категорію!", show_alert=True)
        return

    buttons = [
        [InlineKeyboardButton(text=cat.name, callback_data=f"admin_cat_{cat.id}")]
        for cat in categories
    ]
    buttons.append([InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_cancel")])

    await state.set_state(AddProduct.waiting_category)
    await callback.message.edit_text("📂 Оберіть категорію для нового товару:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()


@admin_router.callback_query(AddProduct.waiting_category, F.data.startswith("admin_cat_"))
async def process_product_category(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Доступ заборонено", show_alert=True)
        return
    category_id = int(callback.data.split("_")[-1])
    await state.update_data(category_id=category_id)
    await state.set_state(AddProduct.waiting_name)

    await callback.message.edit_text(
        "1️⃣ Введіть <b>назву</b> товару:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()



@admin_router.message(AddProduct.waiting_name)
async def process_product_name(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await state.clear()
        return
    name = (message.text or "").strip()
    if not name:
        await message.answer("Введіть текстову назву товару.")
        return
    await state.update_data(name=name)
    await state.set_state(AddProduct.waiting_description)

    await message.answer(
        "2️⃣ Введіть <b>опис</b> товару (або надішліть <code>-</code>, щоб залишити без опису):",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )



@admin_router.message(AddProduct.waiting_description)
async def process_product_description(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await state.clear()
        return
    value = (message.text or "").strip()
    desc = None if value == "-" else value
    await state.update_data(description=desc)
    await state.set_state(AddProduct.waiting_price)

    await message.answer(
        "3️⃣ Введіть <b>ціну</b> товару в гривнях (лише число, наприклад: <code>250</code> або <code>199.50</code>):",
        reply_markup=get_cancel_keyboard(),
        parse_mode="HTML"
    )



@admin_router.message(AddProduct.waiting_price)
async def process_product_price(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await state.clear()
        return
    if not message.text:
        await message.answer("Надішліть ціну текстом.")
        return
    try:
        price = float(message.text.replace(",", ".").strip())
        if price <= 0:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Будь ласка, введіть коректне число більше нуля (наприклад: <code>150</code>):", parse_mode="HTML")
        return

    await state.update_data(price=price)
    await state.set_state(AddProduct.waiting_photo)

    skip_photo_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏭ Зберегти без фото", callback_data="admin_skip_photo")],
        [InlineKeyboardButton(text="❌ Скасувати", callback_data="admin_cancel")]
    ])

    await message.answer(
        "4️⃣ Надішліть <b>фотографію</b> товару (або натисніть кнопку нижче, щоб зберегти без фото):",
        reply_markup=skip_photo_kb,
        parse_mode="HTML"
    )



@admin_router.message(AddProduct.waiting_photo, F.photo)
async def process_product_photo(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await state.clear()
        return

    # Беремо останній елемент списку message.photo — це найвища якість фото
    photo_id = message.photo[-1].file_id
    data = await state.get_data()

    add_product(
        name=data["name"],
        description=data["description"],
        price=data["price"],
        photo_id=photo_id,
        category_id=data["category_id"]
    )

    await state.clear()
    await message.answer(
        f"✅ Товар <b>«{data['name']}»</b> успішно додано в каталог!",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )


@admin_router.callback_query(AddProduct.waiting_photo, F.data == "admin_skip_photo")
async def process_product_without_photo(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        return

    data = await state.get_data()

    add_product(
        name=data["name"],
        description=data["description"],
        price=data["price"],
        photo_id=None,
        category_id=data["category_id"]
    )

    await state.clear()
    await callback.message.edit_text(
        f"✅ Товар <b>«{data['name']}»</b> успішно додано в каталог!",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()



# --- Видалення категорії ---

@admin_router.callback_query(F.data == "admin_del_cat_menu")
async def show_delete_categories(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    categories = get_categories()
    if not categories:
        await callback.answer("Немає категорій для видалення!", show_alert=True)
        return

    buttons = [
        [InlineKeyboardButton(text=f"❌ {cat.name}", callback_data=f"del_cat_{cat.id}")]
        for cat in categories
    ]
    buttons.append([InlineKeyboardButton(text="⬅️ Назад в адмінку", callback_data="admin_cancel")])

    await callback.message.edit_text(
        "🗑 <b>Видалення категорії</b>\n⚠️ Увага: разом із категорією видаляться всі її товари!\n\nОберіть категорію:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("del_cat_"))
async def process_delete_category(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    category_id = int(callback.data.split("_")[-1])
    success = delete_category(category_id)

    if success:
        await callback.answer("✅ Категорію видалено!", show_alert=True)
    else:
        await callback.answer("⚠️ Категорію вже було видалено.", show_alert=True)

    await callback.message.edit_text(
        "🛠 <b>Адмін-панель магазину</b>\nОберіть дію:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )


# --- Видалення товару ---

@admin_router.callback_query(F.data == "admin_del_prod_menu")
async def choose_cat_for_delete_product(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    categories = get_categories()
    if not categories:
        await callback.answer("Немає жодної категорії!", show_alert=True)
        return

    buttons = [
        [InlineKeyboardButton(text=cat.name, callback_data=f"del_prod_cat_{cat.id}")]
        for cat in categories
    ]
    buttons.append([InlineKeyboardButton(text="⬅️ Назад в адмінку", callback_data="admin_cancel")])

    await callback.message.edit_text(
        "📂 Оберіть категорію, з якої потрібно видалити товар:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("del_prod_cat_"))
async def show_products_to_delete(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    category_id = int(callback.data.split("_")[-1])
    products = get_procut_by_categories(category_id)

    if not products:
        await callback.answer("У цій категорії немає товарів!", show_alert=True)
        return

    buttons = [
        [InlineKeyboardButton(
            text=f"❌ {prod.name} ({prod.price:g} грн)",
            callback_data=f"del_prod_{prod.product_id}"
        )]
        for prod in products
    ]
    buttons.append([InlineKeyboardButton(text="⬅️ До вибору категорії", callback_data="admin_del_prod_menu")])

    await callback.message.edit_text(
        "🗑 Натисніть на товар, щоб видалити його:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("del_prod_"))
async def process_delete_product(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    product_id = int(callback.data.split("_")[-1])
    success = delete_product(product_id)

    if success:
        await callback.answer("✅ Товар видалено!", show_alert=True)
    else:
        await callback.answer("⚠️ Товар уже було видалено.", show_alert=True)

    await callback.message.edit_text(
        "🛠 <b>Адмін-панель магазину</b>\nОберіть дію:",
        reply_markup=get_admin_keyboard(),
        parse_mode="HTML"
    )


@admin_router.callback_query(F.data == "admin_orders")
async def show_demo_orders(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Доступ заборонено", show_alert=True)
        return
    orders = get_recent_orders()
    if not orders:
        await callback.answer("Замовлень поки немає", show_alert=True)
        return
    labels = {"demo_received": "Прийняте", "processing": "В обробці", "shipped": "Відправлене", "completed": "Завершене", "cancelled": "Скасоване"}
    lines = ["📋 <b>Демо-замовлення</b>"]
    buttons = []
    for order in orders:
        items = ", ".join(f"{name} × {qty}" for name, _, qty in order["items"])
        lines.append(f"\n<b>#{order['id']}</b> · {order['name']} · {order['total']:g} грн\n{items}\n☎️ {order['phone']} · 📍 {order['address']}\nСтатус: {labels.get(order['status'], order['status'])}")
        next_status = {"demo_received": "processing", "processing": "shipped", "shipped": "completed"}.get(order["status"], "processing")
        buttons.append([InlineKeyboardButton(text=f"#{order['id']} → {labels[next_status]}", callback_data=f"admin_order_status_{order['id']}_{next_status}")])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад в адмінку", callback_data="admin_cancel")])
    await callback.message.edit_text("\n".join(lines), reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons), parse_mode="HTML")
    await callback.answer()


@admin_router.callback_query(F.data.startswith("admin_order_status_"))
async def set_demo_order_status(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("Доступ заборонено", show_alert=True)
        return
    _, _, _, order_id, status = callback.data.split("_", 4)
    if not update_order_status(int(order_id), status):
        await callback.answer("Замовлення не знайдено", show_alert=True)
        return
    await show_demo_orders(callback)
