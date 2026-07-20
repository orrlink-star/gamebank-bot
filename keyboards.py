from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, WebAppInfo

# URL веб-приложения (замените на свой после деплоя)
WEBAPP_URL = "https://orrlink-star.github.io/gamebank-bot/"

def main_menu():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💰 Пополнить баланс")],
            [KeyboardButton(text="💳 Мой баланс"), KeyboardButton(text="📋 История")],
            [KeyboardButton(text="🎁 Промокод"), KeyboardButton(text="🆘 Поддержка")]
        ],
        resize_keyboard=True
    )
    return kb

def amount_keyboard():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="100 RUB", callback_data="buy_100"),
         InlineKeyboardButton(text="300 RUB", callback_data="buy_300")],
        [InlineKeyboardButton(text="500 RUB", callback_data="buy_500"),
         InlineKeyboardButton(text="1000 RUB", callback_data="buy_1000")],
        [InlineKeyboardButton(text="💎 Другая сумма", callback_data="buy_other")]
    ])
    return kb

def admin_menu():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Заявки"), KeyboardButton(text="🌐 Мини-приложение")],
            [KeyboardButton(text="📊 Статистика"), KeyboardButton(text="🎁 Промокоды")],
            [KeyboardButton(text="⬅️ Выйти из админки")]
        ],
        resize_keyboard=True
    )
    return kb

def order_actions(order_id: int):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"confirm_{order_id}"),
            InlineKeyboardButton(text="❌ Отменить", callback_data=f"cancel_{order_id}")
        ]
    ])
    return kb

def webapp_keyboard():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔗 Открыть панель управления", web_app=WebAppInfo(url=WEBAPP_URL))]
    ])
    return kb