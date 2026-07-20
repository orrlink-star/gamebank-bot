from aiogram import types, F, Router
from aiogram.filters import Command
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
import os
from dotenv import load_dotenv

import database as db
import keyboards as kb
from utils.logger import log_user_action, log_transaction, log_promo_use, log_error

load_dotenv()
router = Router()

CARD_VTB = os.getenv("CARD_VTB")
CARD_TINKOFF = os.getenv("CARD_TINKOFF")
PHONE_VTB = os.getenv("PHONE_VTB")
PHONE_TINKOFF = os.getenv("PHONE_TINKOFF")
EXCHANGE_RATE = int(os.getenv("EXCHANGE_RATE", 1))

class BuyState(StatesGroup):
    waiting_amount = State()

class PromoState(StatesGroup):
    waiting_code = State()

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username or "Без имени"

    # Реферальная система (если есть параметр ref)
    args = message.text.split()
    referrer_id = 0
    if len(args) > 1 and args[1].startswith("ref"):
        try:
            referrer_id = int(args[1].replace("ref", ""))
            if referrer_id == user_id:
                referrer_id = 0
        except:
            pass

    db.create_user(user_id, username, referrer_id)

    # Бонус рефереру
    if referrer_id and not db.get_user(referrer_id):
        referrer_id = 0
    if referrer_id:
        db.add_balance(referrer_id, 50)
        log_user_action(user_id, username, f"Зарегистрирован по реферальной ссылке от ID:{referrer_id}")
        try:
            await message.bot.send_message(referrer_id, "🎉 По вашей реферальной ссылке зарегистрировался новый пользователь!\n💰 Вы получили +50 RUB!")
        except:
            pass

    log_user_action(user_id, username, "Запустил бота /start")

    await message.answer(
        f"🎮 Добро пожаловать в <b>Игровой Банк</b>!\n\n"
        f"💎 Игровая валюта: <b>RUB</b>\n"
        f"💱 Курс: 1 ₽ = {EXCHANGE_RATE} RUB\n\n"
        f"Выберите действие в меню:",
        reply_markup=kb.main_menu(),
        parse_mode="HTML"
    )

@router.message(F.text == "💰 Пополнить баланс")
async def show_amounts(message: types.Message):
    log_user_action(message.from_user.id, message.from_user.username or "?", "Открыл меню пополнения")
    await message.answer("💳 Выберите сумму пополнения:", reply_markup=kb.amount_keyboard())

@router.callback_query(F.data.startswith("buy_"))
async def process_buy(callback: types.CallbackQuery, state: FSMContext):
    data = callback.data

    if data == "buy_other":
        await callback.message.edit_text("✏️ Введите сумму в рублях (целое число):")
        await state.set_state(BuyState.waiting_amount)
        return

    amount_rub = int(data.split("_")[1])
    await create_order_handler(callback.message, amount_rub, callback.from_user.id)
    await callback.answer()

async def create_order_handler(message: types.Message, amount_rub: int, user_id: int):
    amount_game = amount_rub * EXCHANGE_RATE
    order_id = db.create_order(user_id, amount_rub, amount_game)
    username = message.from_user.username or "?"

    log_transaction(order_id, user_id, username, amount_rub, amount_game, "pending")
    log_user_action(user_id, username, f"Создал заявку №{order_id} на {amount_rub}₽")

    text = (
        f"🧾 <b>Заявка №{order_id}</b>\n"
        f"💰 Сумма: <b>{amount_rub} ₽</b> → <b>{amount_game} RUB</b>\n\n"
        f"📋 <b>Реквизиты для оплаты:</b>\n\n"
        f"💳 <b>Карты:</b>\n"
        f"🏦 ВТБ: <code>{CARD_VTB}</code>\n"
        f"🏦 Тинькофф: <code>{CARD_TINKOFF}</code>\n\n"
        f"📱 <b>Телефоны:</b>\n"
        f"🏦 ВТБ: <code>{PHONE_VTB}</code>\n"
        f"🏦 Тинькофф: <code>{PHONE_TINKOFF}</code>\n\n"
        f"⚠️ <b>После оплаты ваша заявка будет обработана администратором.</b>\n"
        f"🕐 Обычно это занимает до 15 минут.\n\n"
        f"🆔 Номер заявки: <b>#{order_id}</b> — сохраните его."
    )

    await message.answer(text, parse_mode="HTML", reply_markup=kb.main_menu())

@router.message(BuyState.waiting_amount)
async def process_custom_amount(message: types.Message, state: FSMContext):
    try:
        amount_rub = int(message.text.strip())
        if amount_rub <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Введите корректное целое число больше 0.")
        return

    await state.clear()
    await create_order_handler(message, amount_rub, message.from_user.id)

@router.message(F.text == "💳 Мой баланс")
async def show_balance(message: types.Message):
    user_id = message.from_user.id
    balance = db.get_user_balance(user_id)
    log_user_action(user_id, message.from_user.username or "?", "Проверил баланс")
    await message.answer(f"💎 Ваш баланс: <b>{balance} RUB</b>", parse_mode="HTML")

@router.message(F.text == "📋 История")
async def show_history(message: types.Message):
    user_id = message.from_user.id
    orders = db.get_user_orders(user_id)
    log_user_action(user_id, message.from_user.username or "?", "Просмотрел историю")

    if not orders:
        await message.answer("📭 У вас пока нет заявок.")
        return

    text = "📋 <b>Последние заявки:</b>\n\n"
    for o in orders:
        id_, uid, rub, game, status, _, created, _ = o
        status_emoji = {"pending": "⏳ Ожидает", "confirmed": "✅ Подтверждена", "cancelled": "❌ Отменена"}.get(status, "❓")
        text += f"{status_emoji} | <b>№{id_}</b> | {rub} ₽ → {game} RUB | {created}\n"

    await message.answer(text, parse_mode="HTML")

@router.message(F.text == "🎁 Промокод")
async def promo_start(message: types.Message, state: FSMContext):
    await message.answer("🎁 Введите промокод:")
    await state.set_state(PromoState.waiting_code)

@router.message(PromoState.waiting_code)
async def promo_activate(message: types.Message, state: FSMContext):
    code = message.text.strip().upper()
    user_id = message.from_user.id
    username = message.from_user.username or "?"

    bonus, status = db.check_promocode(code, user_id)

    if status == "not_found":
        await message.answer("❌ Промокод не найден.")
    elif status == "expired":
        await message.answer("⏰ Срок действия промокода истек.")
    elif status == "limit_reached":
        await message.answer("🚫 Лимит использований промокода исчерпан.")
    elif status == "already_used":
        await message.answer("⚠️ Вы уже использовали этот промокод.")
    elif status == "ok":
        db.add_balance(user_id, bonus)
        log_promo_use(user_id, username, code, bonus)
        await message.answer(f"✅ Промокод <b>{code}</b> активирован!\n💰 На баланс зачислено: <b>{bonus} RUB</b>", parse_mode="HTML")

    await state.clear()

@router.message(F.text == "🆘 Поддержка")
async def support(message: types.Message):
    await message.answer(
        "🆘 <b>Поддержка:</b>\n\n"
        "Если у вас возникли вопросы или проблемы с пополнением, "
        "напишите администратору:\n"
        "@M1XeR_W_02 или @i_link100\n\n"
        "📞 Также можете получить вашу реферальную ссылку: /ref",
        parse_mode="HTML"
    )

@router.message(Command("ref"))
async def ref_link(message: types.Message):
    user_id = message.from_user.id
    bot_info = await message.bot.get_me()
    link = f"https://t.me/{bot_info.username}?start=ref{user_id}"
    await message.answer(
        f"👥 <b>Реферальная программа:</b>\n\n"
        f"Приглашайте друзей и получайте <b>+50 RUB</b> за каждого!\n\n"
        f"🔗 Ваша ссылка:\n<code>{link}</code>\n\n"
        f"Просто отправьте её другу!",
        parse_mode="HTML"
    )
    