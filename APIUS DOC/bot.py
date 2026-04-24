import os
import requests
import json
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from datetime import datetime

# ========== НАСТРОЙКИ ИЗ ПЕРЕМЕННЫХ ОКРУЖЕНИЯ ==========
BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
USERBOX_TOKEN = os.environ.get('USERBOX_TOKEN')

# Проверка наличия токенов
if not BOT_TOKEN or not USERBOX_TOKEN:
    raise ValueError("Токены не найдены в переменных окружения!")

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Остальной код бота из предыдущего ответа...
# (функции search_userbox, format_search_results, handle_search и т.д.)

# ========== ФУНКЦИИ РАБОТЫ С USERBOX API ==========

def search_userbox(query: str) -> dict:
    """
    Выполняет поиск по всем базам через метод /search
    Возвращает словарь с результатами или ошибкой
    """
    headers = {
        "Authorization": USERBOX_TOKEN,
        "Content-Type": "application/json"
    }
    
    params = {
        "q": query.strip()
    }
    
    try:
        response = requests.get(
            USERBOX_API_URL,
            headers=headers,
            params=params,
            timeout=30
        )
        
        # Проверяем статус ответа
        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "data": data,
                "status_code": response.status_code
            }
        else:
            return {
                "success": False,
                "error": f"HTTP {response.status_code}: {response.text}",
                "status_code": response.status_code
            }
            
    except requests.exceptions.Timeout:
        return {"success": False, "error": "Таймаут подключения к API"}
    except requests.exceptions.ConnectionError:
        return {"success": False, "error": "Ошибка подключения к API Userbox"}
    except json.JSONDecodeError:
        return {"success": False, "error": "Ошибка парсинга ответа API"}
    except Exception as e:
        return {"success": False, "error": f"Неизвестная ошибка: {str(e)}"}


def format_search_results(result: dict, query: str) -> str:
    """
    Форматирует результаты поиска в читаемый текст
    """
    if not result.get("success"):
        return f"❌ *Ошибка API*\n```\n{result.get('error', 'Неизвестная ошибка')}\n```"
    
    data = result.get("data", {})
    
    # Проверяем статус ответа
    if data.get("status") != "success":
        return f"⚠️ *API вернул ошибку*\n```\n{json.dumps(data, ensure_ascii=False, indent=2)}\n```"
    
    total_count = data.get("count", 0)
    items = data.get("items", [])
    
    if total_count == 0 or not items:
        return f"🔍 *Результат поиска:* `{query}`\n\n❌ *Ничего не найдено*"
    
    # Формируем вывод
    result_text = f"🔍 *Результат поиска:* `{query}`\n"
    result_text += f"📊 *Всего найдено:* {total_count} записей\n"
    result_text += f"📁 *Источников с данными:* {len(items)}\n\n"
    result_text += "─" * 30 + "\n\n"
    
    for idx, source_data in enumerate(items, 1):
        source = source_data.get("source", {})
        database = source.get("database", "Неизвестно")
        collection = source.get("collection", "Неизвестно")
        hits = source_data.get("hits", {})
        hits_count = hits.get("hitsCount", 0)
        hit_items = hits.get("items", [])
        
        result_text += f"*📌 Источник #{idx}*\n"
        result_text += f"└ 🗄️ База: `{database}`\n"
        result_text += f"└ 📂 Коллекция: `{collection}`\n"
        result_text += f"└ 📝 Найдено записей: {hits_count}\n"
        
        if hit_items and len(hit_items) > 0:
            result_text += f"\n*Данные:*\n"
            for hit in hit_items[:5]:  # Показываем не более 5 записей из источника
                # Красиво выводим поля
                for key, value in hit.items():
                    if key not in ['_id', '_score']:  # Пропускаем служебные поля
                        result_text += f"└ `{key}`: {value}\n"
                result_text += "\n"
        
        result_text += "\n" + "─" * 30 + "\n\n"
    
    return result_text


# ========== КОМАНДЫ БОТА ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    welcome_text = """
🚀 *Userbox Search Bot*

Я помогу тебе найти информацию в слитых базах данных через API Userbox.

*Как пользоваться:*
• Отправь мне *номер телефона* (в любом формате)
• Отправь *email адрес*
• Отправь *логин* или *имя пользователя*

*Примеры:*
• `+79001234567`
• `user@example.com`
• `username123`

*Команды:*
/help - Показать справку
/balance - Проверить баланс (если поддерживается)
/stats - Статистика поисков в этой сессии

⚠️ *Внимание:* Используйте бота только в законных целях!
"""
    await update.message.reply_text(welcome_text, parse_mode='Markdown')


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """
📖 *Справка по использованию*

*Поиск информации:*
Просто отправь любые данные для поиска:
• Номер телефона: `+7xxx`, `89xxx`, `7xxx`
• Email: `name@domain.com`
• Логин/IP: любой текст

*Формат ответа:*
Бот покажет:
- Количество найденных записей
- Источники (базы данных)
- Краткое содержание найденных полей

*Ограничения:*
- Максимум 25 записей на один источник
- Поиск по 20+ млрд документов

*Команды:*
/start - Начало работы
/help - Эта справка
/clear - Очистить историю поиска
"""
    await update.message.reply_text(help_text, parse_mode='Markdown')


async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Проверка баланса (если поддерживается API)"""
    # Метод /getMe может быть доступен для проверки баланса
    # Реализуйте при необходимости
    await update.message.reply_text(
        "💰 *Баланс*\n\nИнформация о балансе временно недоступна.\n"
        "Вы можете проверить его в официальном боте Userbox командой `/api`",
        parse_mode='Markdown'
    )


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статистика поисков в текущей сессии"""
    if 'search_history' not in context.user_data:
        context.user_data['search_history'] = []
    
    history = context.user_data['search_history']
    
    if not history:
        await update.message.reply_text("📊 *Статистика*\n\nПока не было выполнено ни одного поиска.", parse_mode='Markdown')
        return
    
    stats_text = f"📊 *Статистика поисков*\n\n"
    stats_text += f"🔍 Всего запросов: {len(history)}\n\n"
    stats_text += "*Последние 5 запросов:*\n"
    
    for i, item in enumerate(history[-5:], 1):
        stats_text += f"{i}. `{item['query']}` — {item['timestamp']}\n"
        if item.get('found'):
            stats_text += f"   └ Найдено: {item['found']} записей\n"
    
    await update.message.reply_text(stats_text, parse_mode='Markdown')


async def clear_history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Очистка истории поиска"""
    if 'search_history' in context.user_data:
        context.user_data['search_history'] = []
    await update.message.reply_text("🗑️ *История поиска очищена*", parse_mode='Markdown')


async def handle_search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Основной обработчик поисковых запросов"""
    query = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Игнорируем команды
    if query.startswith('/'):
        return
    
    # Отправляем сообщение о начале поиска
    status_msg = await update.message.reply_text(
        f"🔍 *Ищу:* `{query}`\n⏳ Пожалуйста, подождите...",
        parse_mode='Markdown'
    )
    
    # Выполняем поиск
    result = search_userbox(query)
    
    # Сохраняем в историю
    if 'search_history' not in context.user_data:
        context.user_data['search_history'] = []
    
    found_count = result.get("data", {}).get("count", 0) if result.get("success") else 0
    
    context.user_data['search_history'].append({
        'query': query,
        'timestamp': datetime.now().strftime("%H:%M:%S"),
        'found': found_count
    })
    
    # Форматируем и отправляем результат
    formatted_result = format_search_results(result, query)
    
    # Если результат слишком длинный, разбиваем на части
    if len(formatted_result) > 4000:
        parts = [formatted_result[i:i+4000] for i in range(0, len(formatted_result), 4000)]
        await status_msg.delete()
        for part in parts:
            await update.message.reply_text(part, parse_mode='Markdown')
    else:
        await status_msg.edit_text(formatted_result, parse_mode='Markdown')
    
    # Логируем запрос
    logger.info(f"User {user_id} searched: {query} | Found: {found_count}")


# ========== ЗАПУСК БОТА ==========

def main():
    """Запуск бота"""
    # Создаем приложение
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Регистрируем команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("clear", clear_history))
    
    # Регистрируем обработчик текстовых сообщений (поиск)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_search))
    
    # Запускаем бота
    print("🚀 Бот запущен и готов к работе!")
    print(f"🤖 @{app.bot.username if hasattr(app.bot, 'username') else 'Username неизвестен'}")
    print("=" * 40)
    
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()