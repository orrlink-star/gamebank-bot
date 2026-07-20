from aiogram import types, F, Router
from aiogram.filters import Command
import os
from dotenv import load_dotenv

import database as db
import keyboards as kb
from utils.logger import log_admin_action, log_transaction, log_promo_create, log_error

load_dotenv()
router = Router()

ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS").split(",")))

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

@router.message(Command("admin"))
async def admin_panel(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    log_admin_action(message.from_user.id, message.from_user.username or "?", "Открыл админ-панель")
    await message.answer(
        "🔐 <b>Админ-панель</b>\nВыберите действие:",
        reply_markup=kb.admin_menu(),
        parse_mode="HTML"
    )

@router.message(F.text == "📋 Заявки")
async def show_orders(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    orders = db.get_pending_orders()
    if not orders:
        await message.answer("✅ Нет активных заявок.")
        return

    log_admin_action(message.from_user.id, message.from_user.username or "?", f"Просмотр заявок ({len(orders)} шт.)")

    for o in orders:
        id_, uid, rub, game, status, _, created, _ = o
        user = db.get_user(uid)
        username = user[1] if user else "Неизвестный"

        text = (
            f"🧾 <b>Заявка №{id_}</b>\n"
            f"👤 Пользователь: @{username} (ID: <code>{uid}</code>)\n"
            f"💰 Сумма: {rub} ₽ → {game} RUB\n"
            f"📅 Создана: {created}\n"
            f"Статус: ⏳ Ожидает"
        )
        await message.answer(text, reply_markup=kb.order_actions(id_), parse_mode="HTML")

@router.message(F.text == "🌐 Мини-приложение")
async def webapp_link(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer(
        "🌐 <b>Мини-приложение для управления заявками:</b>\n\n"
        "Нажмите кнопку ниже, чтобы открыть:",
        reply_markup=kb.webapp_keyboard(),
        parse_mode="HTML"
    )

@router.callback_query(F.data.startswith("confirm_"))
async def confirm_order(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    order_id = int(callback.data.split("_")[1])
    order = db.get_order_by_id(order_id)
    admin_name = callback.from_user.username or "?"

    if not order or order[4] != "pending":
        await callback.answer("Заявка уже обработана", show_alert=True)
        return

    db.update_order_status(order_id, "confirmed", callback.from_user.id)
    db.add_balance(order[1], order[3])

    log_transaction(order_id, order[1], "?", order[2], order[3], "confirmed")
    log_admin_action(callback.from_user.id, admin_name, f"Подтвердил заявку №{order_id}")

    await callback.message.edit_text(
        f"✅ <b>Заявка №{order_id} подтверждена!</b>\n"
        f"👤 Админ: @{admin_name}\n"
        f"Начислено: {order[3]} RUB пользователю ID: <code>{order[1]}</code>",
        parse_mode="HTML"
    )

    try:
        await callback.bot.send_message(
            order[1],
            f"✅ <b>Ваша заявка №{order_id} подтверждена!</b>\n"
            f"💰 На баланс зачислено: <b>{order[3]} RUB</b>\n\n"
            f"Проверить баланс: /start",
            parse_mode="HTML"
        )
    except Exception as e:
        log_error(str(e), f"Уведомление пользователю ID:{order[1]}")

    await callback.answer("✅ Подтверждено!")

@router.callback_query(F.data.startswith("cancel_"))
async def cancel_order(callback: types.CallbackQuery):
    if not is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    order_id = int(callback.data.split("_")[1])
    order = db.get_order_by_id(order_id)
    admin_name = callback.from_user.username or "?"

    if not order or order[4] != "pending":
        await callback.answer("Заявка уже обработана", show_alert=True)
        return

    db.update_order_status(order_id, "cancelled", callback.from_user.id)

    log_transaction(order_id, order[1], "?", order[2], order[3], "cancelled")
    log_admin_action(callback.from_user.id, admin_name, f"Отменил заявку №{order_id}")

    await callback.message.edit_text(
        f"❌ <b>Заявка №{order_id} отменена.</b>\n"
        f"👤 Админ: @{admin_name}",
        parse_mode="HTML"
    )

    try:
        await callback.bot.send_message(
            order[1],
            f"❌ <b>Ваша заявка №{order_id} отменена.</b>\n"
            f"Свяжитесь с поддержкой для уточнения.",
            parse_mode="HTML"
        )
    except Exception as e:
        log_error(str(e), f"Уведомление пользователю ID:{order[1]}")

    await callback.answer("❌ Отменено!")

@router.message(F.text == "📊 Статистика")
async def show_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    total_users, total_confirmed, total_rub, pending = db.get_total_stats()
    log_admin_action(message.from_user.id, message.from_user.username or "?", "Просмотр статистики")

    text = (
        f"📊 <b>Статистика:</b>\n\n"
        f"👥 Всего пользователей: <b>{total_users}</b>\n"
        f"⏳ Ожидают подтверждения: <b>{pending}</b>\n"
        f"✅ Подтвержденных заявок: <b>{total_confirmed}</b>\n"
        f"💰 Общая сумма пополнений: <b>{total_rub} ₽</b>"
    )
    await message.answer(text, parse_mode="HTML")

@router.message(F.text == "🎁 Промокоды")
async def promo_menu_info(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    promos = db.get_all_promocodes()
    text = "🎁 <b>Управление промокодами:</b>\n\n"
    text += "<b>Команды:</b>\n"
    text += "<code>/promo_create КОД БОНУС ИСПОЛЬЗОВАНИЙ [ЧАСЫ]</code> — создать\n"
    text += "<code>/promo_delete КОД</code> — деактивировать\n"
    text += "<code>/promo_list</code> — список\n\n"

    if promos:
        text += "<b>Активные промокоды:</b>\n"
        for p in promos:
            text += f"🎫 <code>{p[1]}</code> | +{p[2]} RUB | {p[4]}/{p[3]} исп. | {'✅' if p[7] else '❌'}\n"
    else:
        text += "Нет созданных промокодов."

    await message.answer(text, parse_mode="HTML")

@router.message(Command("promo_create"))
async def promo_create(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    args = message.text.split()
    if len(args) < 4:
        await message.answer("❌ Использование: /promo_create КОД БОНУС ИСПОЛЬЗОВАНИЙ [ЧАСЫ_ДЕЙСТВИЯ]")
        return

    code = args[1]
    try:
        bonus = int(args[2])
        uses = int(args[3])
    except ValueError:
        await message.answer("❌ Бонус и использования должны быть числами.")
        return

    hours = int(args[4]) if len(args) > 4 else 72

    success = db.create_promocode(code, bonus, uses, message.from_user.id, hours)
    if success:
        log_promo_create(message.from_user.id, message.from_user.username or "?", code, bonus, uses)
        await message.answer(f"✅ Промокод <b>{code}</b> создан!\nБонус: {bonus} RUB | Использований: {uses} | Действует: {hours}ч.", parse_mode="HTML")
    else:
        await message.answer(f"❌ Промокод <b>{code}</b> уже существует.", parse_mode="HTML")

@router.message(Command("promo_delete"))
async def promo_delete(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    args = message.text.split()
    if len(args) < 2:
        await message.answer("❌ Использование: /promo_delete КОД")
        return

    code = args[1].upper()
    db.deactivate_promocode(code)
    log_admin_action(message.from_user.id, message.from_user.username or "?", f"Деактивировал промокод {code}")
    await message.answer(f"🚫 Промокод <b>{code}</b> деактивирован.", parse_mode="HTML")

@router.message(Command("promo_list"))
async def promo_list(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    promos = db.get_all_promocodes()
    if not promos:
        await message.answer("Нет созданных промокодов.")
        return

    text = "🎁 <b>Промокоды:</b>\n\n"
    for p in promos:
        text += f"🎫 <code>{p[1]}</code> | +{p[2]} RUB | {p[4]}/{p[3]} | {'✅' if p[7] else '❌'} | Истекает: {p[6]}\n"

    await message.answer(text, parse_mode="HTML")

@router.message(F.text == "⬅️ Выйти из админки")
async def exit_admin(message: types.Message):
    if not is_admin(message.from_user.id):
        return
    log_admin_action(message.from_user.id, message.from_user.username or "?", "Вышел из админ-панели")
    await message.answer("👋 Вы вышли из админ-панели.", reply_markup=kb.main_menu())

@router.message(Command("addbal"))
async def add_balance_cmd(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    args = message.text.split()
    if len(args) != 3:
        await message.answer("❌ Использование: /addbal <user_id> <сумма>")
        return

    try:
        user_id = int(args[1])
        amount = int(args[2])
    except ValueError:
        await message.answer("❌ user_id и сумма должны быть числами.")
        return

    db.add_balance(user_id, amount)
    new_balance = db.get_user_balance(user_id)
    log_admin_action(message.from_user.id, message.from_user.username or "?", f"Начислил {amount} RUB пользователю ID:{user_id}")

    await message.answer(f"✅ Баланс пользователя <code>{user_id}</code> пополнен на {amount} RUB.\nНовый баланс: <b>{new_balance} RUB</b>", parse_mode="HTML")

    try:
        await message.bot.send_message(user_id, f"💰 Ваш баланс пополнен на <b>{amount} RUB</b> администратором!", parse_mode="HTML")
    except:
        pass

@router.message(Command("setbal"))
async def set_balance_cmd(message: types.Message):
    if not is_admin(message.from_user.id):
        return

    args = message.text.split()
    if len(args) != 3:
        await message.answer("❌ Использование: /setbal <user_id> <сумма>")
        return

    try:
        user_id = int(args[1])
        amount = int(args[2])
    except ValueError:
        await message.answer("❌ user_id и сумма должны быть числами.")
        return

    db.set_balance(user_id, amount)
    log_admin_action(message.from_user.id, message.from_user.username or "?", f"Установил баланс {amount} RUB пользователю ID:{user_id}")
    await message.answer(f"✅ Баланс пользователя <code>{user_id}</code> установлен на {amount} RUB.", parse_mode="HTML")