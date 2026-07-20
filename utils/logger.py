import os
import logging
from datetime import datetime

# Создаем папку logs если её нет
os.makedirs("logs", exist_ok=True)

# Настройка логгера
logger = logging.getLogger("GameBankBot")
logger.setLevel(logging.INFO)

# Формат логов
formatter = logging.Formatter(
    "[%(asctime)s] %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# Файловый handler (все логи)
file_handler = logging.FileHandler(
    f"logs/bot_{datetime.now().strftime('%Y%m%d')}.log",
    encoding="utf-8"
)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(formatter)

# Консольный handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(formatter)

logger.addHandler(file_handler)
logger.addHandler(console_handler)

# Отдельный логгер для транзакций
tx_logger = logging.getLogger("Transactions")
tx_logger.setLevel(logging.INFO)

tx_handler = logging.FileHandler(
    f"logs/transactions_{datetime.now().strftime('%Y%m%d')}.log",
    encoding="utf-8"
)
tx_handler.setFormatter(logging.Formatter("[%(asctime)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"))
tx_logger.addHandler(tx_handler)

def log_startup():
    logger.info("=" * 50)
    logger.info("🚀 Бот запущен")
    logger.info("=" * 50)

def log_shutdown():
    logger.info("=" * 50)
    logger.info("🛑 Бот остановлен")
    logger.info("=" * 50)

def log_user_action(user_id: int, username: str, action: str):
    logger.info(f"👤 Пользователь @{username} (ID:{user_id}) | {action}")

def log_admin_action(admin_id: int, admin_name: str, action: str):
    logger.info(f"🔐 Админ @{admin_name} (ID:{admin_id}) | {action}")

def log_transaction(order_id: int, user_id: int, username: str, amount_rub: int, amount_game: int, status: str):
    tx_logger.info(
        f"Заявка №{order_id} | User:{username}(ID:{user_id}) | "
        f"{amount_rub}₽ → {amount_game}RUB | Статус: {status}"
    )

def log_promo_use(user_id: int, username: str, code: str, bonus: int):
    logger.info(f"🎁 Промокод '{code}' активирован @{username} (ID:{user_id}) | +{bonus} RUB")

def log_promo_create(admin_id: int, admin_name: str, code: str, bonus: int, uses: int):
    logger.info(f"🎁 Админ @{admin_name} создал промокод '{code}' | Бонус:{bonus} RUB | Использований:{uses}")

def log_error(error: str, context: str = ""):
    logger.error(f"❌ Ошибка | {context} | {error}")