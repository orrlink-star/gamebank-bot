from aiogram import types, Router
from aiogram.filters import Command
import os
from dotenv import load_dotenv

import database as db
from utils.logger import log_admin_action

load_dotenv()
router = Router()

ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS").split(",")))

@router.message(Command("webapp"))
async def webapp_cmd(message: types.Message):
    """Отправляет данные для мини-приложения"""
    if message.from_user.id not in ADMIN_IDS:
        return

    orders = db.get_all_orders(30)
    data = []
    for o in orders:
        id_, uid, rub, game, status, admin_id, created, updated = o
        user = db.get_user(uid)
        data.append({
            "id": id_,
            "user_id": uid,
            "username": user[1] if user else "?",
            "amount_rub": rub,
            "amount_game": game,
            "status": status,
            "created_at": created
        })

    import json
    await message.answer(f"📊 Данные для мини-приложения:\n<pre>{json.dumps(data, ensure_ascii=False, indent=2)[:3500]}</pre>", parse_mode="HTML")
    