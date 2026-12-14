from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from databas import (
    add_category,
    add_product,
    get_product,
    get_categories,
    get_procut_by_categories,
    delete_category,
    delete_product
)
from keyb import build_categories_keyboard, main_keyboard

catalog_router = Router()


@catalog_router.message(F.text == "🛍 Каталог")
async def show_message(message:Message):
    categories = get_categories()
    if not categories:
        await message.answer("😔 Наразі каталог порожній. Завітайте пізніше!")
        return


    await message.answer(
        "📂 <b>Каталог товарів</b>\nОберіть категорію:",
        reply_markup=build_categories_keyboard(),
        parse_mode="HTML"
    )


@catalog_router.callback_query(F.data == "back_to_categories")
async def back_to_categories(callback: CallbackQuery):
    await callback.message.edit_text(
        "📂 <b>Каталог товарів</b>\nОберіть категорію:",
        reply_markup=build_categories_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()



async def render_products_list(callback: CallbackQuery, category_id: int, delete_previous: bool = False):
    """Допоміжна функція для відображення списку товарів категорії."""
    products = get_procut_by_categories(category_id)
    
    buttons = [
        [InlineKeyboardButton(
            text=f"{prod.name} — {prod.price:g} грн",
            callback_data=f"prod_{prod.product_id}"
        )]
        for prod in products
    ]
    buttons.append([InlineKeyboardButton(text="⬅️ До категорій", callback_data="back_to_categories")])
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    text = "🛍 <b>Оберіть товар:</b>" if products else "😔 У цій категорії поки що немає товарів."

    if delete_previous:
        # Якщо повертаємося з картки товару (де було фото), видаляємо старе повідомлення і шлемо нове
        await callback.message.delete()
        await callback.message.answer(text, reply_markup=keyboard, parse_mode="HTML")
    else:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")


@catalog_router.callback_query(F.data.startswith("cat_"))
async def show_category_products(callback: CallbackQuery):
    category_id = int(callback.data.split("_")[1])
    await render_products_list(callback, category_id, delete_previous=False)
    await callback.answer()

@catalog_router.callback_query(F.data.startswith("back_to_cat_"))
async def back_to_category_products(callback: CallbackQuery):
    category_id = int(callback.data.split("_")[-1])
    await render_products_list(callback, category_id, delete_previous=True)
    await callback.answer()



@catalog_router.callback_query(F.data.startswith("prod_"))
async def show_product_card(callback: CallbackQuery):
    product_id = int(callback.data.split("_")[1])
    product = get_product(product_id)

    if not product:
        await callback.answer("⚠️ Товар не знайдено!", show_alert=True)
        return

    description_text = f"\n\n{product.description}" if product.description else ""
    caption = (
        f"<b>{product.name}</b>{description_text}\n\n"
        f"💰 Ціна: <b>{product.price:g} грн</b>"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Додати в кошик", callback_data=f"add_to_cart_{product.product_id}")],
        [InlineKeyboardButton(text="⬅️ Назад до товарів", callback_data=f"back_to_cat_{product.category_id}")]
    ])

    await callback.message.delete()

    if product.photo_id:
        await callback.message.answer_photo(
            photo=product.photo_id,
            caption=caption,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    else:
        await callback.message.answer(
            text=caption,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    await callback.answer()
