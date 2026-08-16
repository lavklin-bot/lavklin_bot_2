
import telebot
import time
import threading
import calendar
import re
import datetime
import pickle
import os
import requests
from telebot.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = [1132693041, 6370503070]

GOOGLE_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbxP9jGOhUOWNU54xD0bU2-_vPfqdI2au8X6nBFZ6I0y1mOkFyMqGJgnyMTnqE96s8znvg/exec"
BOOKINGS_FILE = "bookings_backup.pkl"
BONUS_FILE = "bonus_backup.pkl"
CLIENTS_FILE = "clients_backup.pkl"

bot = telebot.TeleBot(BOT_TOKEN)

# ==================== ЗАГРУЗКА ДАННЫХ ====================
# Записи
if os.path.exists(BOOKINGS_FILE):
    try:
        with open(BOOKINGS_FILE, "rb") as f:
            bookings = pickle.load(f)
        print("Данные записей восстановлены")
    except:
        bookings = []
        print("Нет данных записей")
else:
     bookings= []

# Бонусы
if os.path.exists(BONUS_FILE):
    try:
        with open(BONUS_FILE, "rb") as f:
            bonus_cards = pickle.load(f)
        print("Данные бонусов восстановлены")
    except:
        bonus_cards = {}
        print("Нет данных бонусов")
else:
    bonus_cards = {}

# Клиенты
if os.path.exists(CLIENTS_FILE):
    try:
        with open(CLIENTS_FILE, "rb") as f:
           clients = pickle.load(f)
        print("Данные клиентов восстановлены")
    except:
        clients = {}     
        print("Нет данных клиентов")
else:
    clients = {}

user_state = {}


def save_bookings():
    try:
        with open(BOOKINGS_FILE, "wb") as f:
            pickle.dump(bookings, f)
    except:
        print("Ошибка сохранения записей")

def save_bonuses():
    try:
        with open(BONUS_FILE, "wb") as f:
            pickle.dump(bonus_cards, f)
    except:
        print("Ошибка сохранения бонусов")

def save_clients():
    try:
        with open(CLIENTS_FILE, "wb") as f:
            pickle.dump(clients, f)
    except:
        print("Ошибка сохранения клиентов")

# ==================== GOOGLE TABLES ====================
def append_to_google(booking):
    try:
        zones = booking["zone"].split(", ")
        total_price = 0
        for z in zones:
            total_price += prices.get(z, 0)
        booking["price"] = total_price

        data = {
            "date": booking["date"].split(" ")[0],
            "time": booking["date"].split(" ")[1],
            "zone": booking["zone"],
            "name": booking["name"],
            "phone": booking["phone"],
            "status": "active",
            "booking_id": str(booking["booking_id"]),
            "price": str(total_price)
        }
        response = requests.post(GOOGLE_SCRIPT_URL, json=data, timeout=30)
        if response.status_code == 200:
            result = response.json()
            if result.get("result") == "ok":
                print("Запись добавлена")
                return True
            else:
                print("Ошибка:", result)
                return False
        else:
            print("HTTP ошибка:", response.status_code)
            return False
    except Exception as e:
        print("Ошибка отправки:", e)
        return False

# ==================== КОНСТАНТЫ ====================
ALL_ZONES = [
    "👄 Верхняя губа", "🧔 Подбородок", "👩 Лицо",
    "🙌 Подмышки", "💪 Руки до локтя", "🦾 Руки полностью", "🖐 Пальцы",
    "👗 Декольте", "🤰 Живот", "🔙 Спина", "⬇️ Поясница",
    "🦵 Ноги до колена", "🦵 Ноги полностью",
    "🌸 Ореолы", "👙 Бикини частично", "👙 Бикини полностью", "🍑 Ягодицы"
]

prices = {
    "👄 Верхняя губа": 10, "🧔 Подбородок": 10, "👩 Лицо": 25,
    "🙌 Подмышки": 20, "💪 Руки до локтя": 25, "🦾 Руки полностью": 30, "🖐 Пальцы": 10,
    "👗 Декольте": 20, "🤰 Живот": 25, "🔙 Спина": 30, "⬇️ Поясница": 15,
    "🦵 Ноги до колена": 30, "🦵 Ноги полностью": 40,
    "🌸 Ореолы": 15, "👙 Бикини частично": 30, "👙 Бикини полностью": 40, "🍑 Ягодицы": 15
}

duration = {
    "👄 Верхняя губа": 15, "🧔 Подбородок": 15, "👩 Лицо": 30,
    "🙌 Подмышки": 20, "💪 Руки до локтя": 30, "🦾 Руки полностью": 45, "🖐 Пальцы": 15,
    "👗 Декольте": 30, "🤰 Живот": 30, "🔙 Спина": 45, "⬇️ Поясница": 30,
    "🦵 Ноги до колена": 45, "🦵 Ноги полностью": 60,
    "🌸 Ореолы": 15, "👙 Бикини частично": 30, "👙 Бикини полностью": 45, "🍑 Ягодицы": 30
}  

# ==================== КЛАВИАТУРЫ ====================
def main_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(KeyboardButton("📅 Записаться онлайн"))
    kb.add(KeyboardButton("💲 Прайс-лист"))
    kb.add(KeyboardButton("📖 Полезное"))
    kb.add(KeyboardButton("👩‍💼 Связаться"))
    kb.add(KeyboardButton("📋 Мои записи"))
    kb.add(KeyboardButton("❌ Отменить запись"))
    return kb

# ==================== МЕНЮ АДМИНИСТРАТОРА ====================
def admin_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(KeyboardButton("📊 Записи"))
    kb.add(KeyboardButton("👥 Клиенты"))
    kb.add(KeyboardButton("🔙 Назад в меню"))
    return kb

def recommendations_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    kb.add(KeyboardButton("✅ Правила подготовки ДО"))
    kb.add(KeyboardButton("⚠️ Противопоказания"))
    kb.add(KeyboardButton("✨ Рекомендации после"))
    kb.add(KeyboardButton("📅 Интервал между процедурами"))
    kb.add(KeyboardButton("📊 График курса"))
    kb.add(KeyboardButton("🎯 Этапы достижения результата"))
    kb.add(KeyboardButton("❓ Больно ли делать эпиляцию?"))
    kb.add(KeyboardButton("⏱️ Сколько длится сеанс?"))
    kb.add(KeyboardButton("☀️ Можно ли прийти с загаром?"))
    kb.add(KeyboardButton("📅 Как часто нужно делать?"))
    kb.add(KeyboardButton("📊 Сколько всего процедур нужно?"))
    kb.add(KeyboardButton("❓ Почему волосы не выпали сразу?"))
    kb.add(KeyboardButton("📆 Когда виден результат?"))
    kb.add(KeyboardButton("🩸 Можно ли делать во время месячных?"))
    kb.add(KeyboardButton("⏰ Пропустил интервал — что делать?"))
    kb.add(KeyboardButton("⚠️ Есть ли противопоказания?"))
    kb.add(KeyboardButton("🌞 Можно ли делать летом?"))
    kb.add(KeyboardButton("🔙 Назад в меню"))
    return kb

def cancel_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add(KeyboardButton("❌ Отменить запись"))
    return kb

# ==================== ВЫБОР ЗОН ====================
def zone_list_keyboard(selected_zones):
    kb = InlineKeyboardMarkup(row_width=2)
    for zone in ALL_ZONES:
        emoji = "✅" if zone in selected_zones else "⬜"
        kb.add(InlineKeyboardButton(f"{emoji} {zone}", callback_data=f"toggle_{zone}"))
    kb.add(InlineKeyboardButton("✅ Готово", callback_data="done_zones"))
    kb.add(InlineKeyboardButton("❌ Отменить", callback_data="cancel_zone"))
    return kb

# ==================== КАЛЕНДАРЬ И ВРЕМЯ ====================
def generate_month_calendar(year, month):
    kb = InlineKeyboardMarkup(row_width=7)
    
    kb.add(InlineKeyboardButton("◀", callback_data=f"prev_{year}_{month}"))
    kb.add(InlineKeyboardButton(f"📅 {calendar.month_name[month]} {year}", callback_data="ignore"))
    kb.add(InlineKeyboardButton("▶", callback_data=f"next_{year}_{month}"))
    
    cal = calendar.monthcalendar(year, month)
    today = datetime.datetime.now().date()
    
    for week in cal:
        for day in week:
            if day == 0:
                kb.add(InlineKeyboardButton(" ", callback_data="ignore"))
            else:
                date_obj = datetime.date(year, month, day)
                if date_obj < today:
                    kb.add(InlineKeyboardButton(f"🔴{day}", callback_data="ignore"))
                else:
                    date_str = f"{day:02d}.{month:02d}"
                    if any(b["status"] == "active" and b["date"].startswith(date_str) for b in bookings):
                        kb.add(InlineKeyboardButton(f"🟡{day}", callback_data=f"date_{date_str}"))
                    else:
                        kb.add(InlineKeyboardButton(f"🟢{day}", callback_data=f"date_{date_str}"))
    
    kb.add(InlineKeyboardButton("🔙 Назад", callback_data="back_to_zones"))
    kb.add(InlineKeyboardButton("❌ Отменить", callback_data="cancel_date"))
    return kb

def generate_time_keyboard(date_str, selected_zones):
    kb = InlineKeyboardMarkup(row_width=3)
    
    total_duration = 0
    for z in selected_zones:
        total_duration += duration.get(z, 15)
    
    try:
        day, month = map(int, date_str.split("."))
        selected_date = datetime.datetime(datetime.datetime.now().year, month, day)
        today = datetime.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        if selected_date < today:
            kb.add(InlineKeyboardButton("❌ Нельзя записаться на прошедшую дату", callback_data="ignore"))
            kb.add(InlineKeyboardButton("🔙 Назад", callback_data="back_to_date"))
            return kb
    except:
        pass

    # Определяем день недели для ВЫБРАННОЙ даты
    day, month = map(int, date_str.split("."))
    selected_date = datetime.date(datetime.datetime.now().year, month, day)
    day_of_week = selected_date.weekday()

    if day_of_week < 5:
        start = datetime.datetime.strptime("14:00", "%H:%M")
    else:
        start = datetime.datetime.strptime("09:00", "%H:%M")

    end = datetime.datetime.strptime("20:00", "%H:%M")
    step = 15
    slots = []
    t = start
    while t < end:
        slots.append(t.strftime("%H:%M"))
        t += datetime.timedelta(minutes=step)
    
    booked_intervals = []
    for b in bookings:
        if b["status"] == "active" and b["date"].startswith(date_str):
            start_dt = datetime.datetime.strptime(b["date"].split(" ")[1], "%H:%M")
            b_zones = b["zone"].split(", ")
            b_duration = 0
            for z in b_zones:
                b_duration += duration.get(z, 15)
            end_dt = start_dt + datetime.timedelta(minutes=b_duration + 30)
            booked_intervals.append((start_dt, end_dt))
    
    available = []
    now = datetime.datetime.now()
    selected_date_obj = datetime.datetime.strptime(date_str, "%d.%m").replace(year=now.year)
    
    for slot in slots:
        slot_dt = datetime.datetime.strptime(slot, "%H:%M")
        slot_end = slot_dt + datetime.timedelta(minutes=total_duration)
        
        if slot_end > end:
            break
        
        if selected_date_obj.date() == now.date():
            slot_datetime = datetime.datetime.combine(now.date(), slot_dt.time())
            if slot_datetime <= now:
                continue
        
        occupied = False
        for bs, be in booked_intervals:
            if not (slot_end <= bs or slot_dt >= be):
                occupied = True
                break
        if not occupied:
            available.append(slot)
    
    if not available:
        kb.add(InlineKeyboardButton("❌ Нет свободных слотов", callback_data="ignore"))
    else:
        for s in available:
            kb.add(InlineKeyboardButton(s, callback_data=f"time_{s}"))
    
    kb.add(InlineKeyboardButton("🔙 Назад", callback_data="back_to_date"))
    kb.add(InlineKeyboardButton("🏠 В меню", callback_data="back_to_main"))
    kb.add(InlineKeyboardButton("❌ Отменить", callback_data="cancel_time"))
    return kb

# ==================== НАПОМИНАНИЯ ====================
def reminder_loop():
    while True:
        now = datetime.datetime.now()
        tomorrow = now + datetime.timedelta(days=1)
        one_hour = now + datetime.timedelta(hours=1)
        tomorrow_str = tomorrow.strftime("%d.%m")
        one_hour_str = one_hour.strftime("%d.%m %H:%M")
        
        for b in bookings:
            if b["status"] != "active":
                continue
            if not b.get("reminded_day", False) and b["date"].startswith(tomorrow_str):
                try:
                    # Клиенту
                    bot.send_message(b["user_id"], f"🌸 Напоминаем о вашей записи на завтра ({b['date']}) на зону {b['zone']}. Ждем вас!")
                    
                    # Админам
                    admin_text = f"📅 НАПОМИНАНИЕ ЗА ДЕНЬ!\n\n👤 {b['name']}\n📅 {b['date']}\n📌 {b['zone']}\n📞 {b['phone']}\n🆔 ID: {b['booking_id']}"
                    for aid in ADMIN_IDS:
                        try:
                            bot.send_message(aid, admin_text)
                        except:
                            pass
                    
                    b["reminded_day"] = True
                    save_bookings()
                except:
                    pass
            if not b.get("reminded_hour", False) and b["date"] == one_hour_str:
                try:
                    # Клиенту
                    bot.send_message(b["user_id"], f"⏰ Через час ваша запись на {b['date']} (зона {b['zone']}). До встречи!")
                    
                    # Админам
                    admin_text = f"⏰ НАПОМИНАНИЕ ЗА ЧАС!\n\n👤 {b['name']}\n📅 {b['date']}\n📌 {b['zone']}\n📞 {b['phone']}\n🆔 ID: {b['booking_id']}"
                    for aid in ADMIN_IDS:
                        try:
                            bot.send_message(aid, admin_text)
                        except:
                            pass
                    
                    b["reminded_hour"] = True
                    save_bookings()
                except:
                    pass
        time.sleep(60)

threading.Thread(target=reminder_loop, daemon=True).start()

# ==================== СТАРТ ====================
@bot.message_handler(commands=['start'])
def start(m):
    u = m.chat.id

    if u not in clients:
        clients[u] = {
            "name": "",
            "phone": "",
            "history": [],
            "master_notes": "",
            "updated_at": str(datetime.datetime.now())
        }
        save_clients()

    bonus_msg = ""
    if u in bonus_cards and bonus_cards[u] > 0:
        bonus_msg = f"\n\n🎁 У вас {bonus_cards[u]} бонусов! За 3 записи — скидка 5%!"

    bot.send_message(
        m.chat.id,
        f"🌸 Привет, {m.from_user.first_name}! ✨\n\n"
        f"Добро пожаловать в студию лазерной эпиляции «ЛавКлин»!\n\n"
        f"Я — твой персональный помощник 💖\n"
        f"Помогу быстро и удобно записаться на процедуру.\n\n"
        f"👇 Что я умею:\n"
        f"• 📅 Записывать онлайн\n"
        f"• 💲 Показывать цены\n"
        f"• 📖 Давать полезные советы\n"
        f"• 📋 Показывать твои записи\n"
        f"{bonus_msg}\n\n"
        f"✨ Выберите, что хотите сделать! 😊",
        reply_markup=main_menu()
    )
   
 
    if u in ADMIN_IDS:
        bot.send_message(u, "🔐 Для входа в админ-панель нажмите /admin")

@bot.message_handler(commands=['admin'])
def admin_panel(m):
    if m.chat.id not in ADMIN_IDS:
        return
    bot.send_message(m.chat.id, "👋 Добро пожаловать в админ-панель!\n\nВыберите действие:", reply_markup=admin_menu())

@bot.message_handler(func=lambda m: m.text == "👥 Клиенты" and m.chat.id in ADMIN_IDS)
def admin_clients_list(m):
    if not clients:
        bot.send_message(m.chat.id, "📭 Нет клиентов.", reply_markup=admin_menu())
        return
    text = "👥 **СПИСОК КЛИЕНТОВ:**\n\n"
    for i, (user_id, data) in enumerate(clients.items(), 1):
        name = data.get("name") or "Без имени"
        phone = data.get("phone") or "нет"
        bookings_count = len(data.get("history", []))
        text += f"{i}. 👤 {name} | 📞 {phone} | 📅 {bookings_count} записей (ID: {user_id})\n"
    text += "\n📝 Чтобы посмотреть карточку клиента, отправьте команду:\n`/client ID`\n\nНапример: `/client 123456789`"
    bot.send_message(m.chat.id, text, parse_mode="Markdown", reply_markup=admin_menu())

@bot.message_handler(func=lambda m: m.text == "📊 Записи" and m.chat.id in ADMIN_IDS)
def admin_bookings_list(m):
    if not bookings:
        bot.send_message(m.chat.id, "📭 Нет записей.", reply_markup=admin_menu())
        return
    active = [b for b in bookings if b["status"] == "active"]
    canceled = [b for b in bookings if b["status"] == "canceled"]
    text = "📊 **ЗАПИСИ:**\n\n"
    text += f"✅ Активных: {len(active)}\n"
    text += f"❌ Отменённых: {len(canceled)}\n"
    text += f"📅 Всего: {len(bookings)}\n\n"
    text += "📋 **Последние 10 записей:**\n"
    for b in bookings[-10:]:
        status_emoji = "✅" if b["status"] == "active" else "❌"
        text += f"{status_emoji} {b['date']} — {b['zone']} ({b['name']})\n"
    bot.send_message(m.chat.id, text, parse_mode="Markdown", reply_markup=admin_menu())

@bot.message_handler(func=lambda m: m.text == "🔙 Назад в меню" and m.chat.id in ADMIN_IDS)
def admin_back(m):
    bot.send_message(m.chat.id, "🔙 Возвращаемся в главное меню:", reply_markup=main_menu())

# ==================== ЗАПИСЬ ====================
@bot.message_handler(func=lambda m: m.text == "📅 Записаться онлайн")
def start_booking(m):
    u = m.chat.id
    user_state[u] = {"state": "waiting_zone", "selected_zones": []}
    bot.send_message(u, "📋 Выберите зоны для эпиляции (нажимайте на кнопки, чтобы отметить ✅):", reply_markup=zone_list_keyboard([]))

@bot.callback_query_handler(func=lambda c: c.data.startswith("toggle_"))
def toggle_zone(c):
    u = c.message.chat.id
    zone = c.data.split("_", 1)[1]
    if "selected_zones" not in user_state[u]:
        user_state[u]["selected_zones"] = []
    if zone in user_state[u]["selected_zones"]:
        user_state[u]["selected_zones"].remove(zone)
    else:
        user_state[u]["selected_zones"].append(zone)
    bot.edit_message_text("📋 Выберите зоны для эпиляции:", chat_id=u, message_id=c.message.message_id, reply_markup=zone_list_keyboard(user_state[u]["selected_zones"]))

@bot.callback_query_handler(func=lambda c: c.data == "done_zones")
def done_zones(c):
    u = c.message.chat.id
    
    # ПРОВЕРКА: если пользователя нет в user_state — создаём
    if u not in user_state:
        user_state[u] = {"state": "waiting_zone", "selected_zones": []}
    
    selected = user_state[u].get("selected_zones", [])
    if not selected:
        bot.answer_callback_query(c.id, "⚠️ Выберите хотя бы одну зону!")
        return
    
    user_state[u]["zone"] = ", ".join(selected)
    user_state[u]["state"] = "waiting_date"
    now = datetime.datetime.now()
    
    bot.edit_message_text(
        f"✅ Вы выбрали: {', '.join(selected)}\n\n📅 Выберите дату:",
        chat_id=u,
        message_id=c.message.message_id,
        reply_markup=generate_month_calendar(now.year, now.month)
    )

@bot.callback_query_handler(func=lambda c: c.data == "back_to_zones")
def back_to_zones(c):
    u = c.message.chat.id
    if "selected_zones" not in user_state[u]:
        user_state[u]["selected_zones"] = []
    bot.edit_message_text("📋 Выберите зоны для эпиляции (нажимайте на кнопки, чтобы отметить ✅):", chat_id=u, message_id=c.message.message_id, reply_markup=zone_list_keyboard(user_state[u]["selected_zones"]))

@bot.callback_query_handler(func=lambda c: c.data == "back_to_main")
def back_to_main(c):
    u = c.message.chat.id
    user_state[u] = {"state": "idle"}
    bot.edit_message_text("🏠 Возвращаемся в главное меню:", chat_id=u, message_id=c.message.message_id)
    bot.send_message(u, "Выберите действие:", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: c.data == "cancel_zone")
def cancel_zone(c):
    u = c.message.chat.id
    user_state[u] = {"state": "idle"}
    bot.edit_message_text("❌ Выбор зоны отменен.", chat_id=u, message_id=c.message.message_id)
    bot.send_message(u, "🔙 Возвращаемся в главное меню:", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: c.data.startswith("prev_") or c.data.startswith("next_"))
def change_month(c):
    _, y, m = c.data.split("_")
    y, m = int(y), int(m)
    if c.data.startswith("prev_"):
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    else:
        m += 1
        if m == 13:
            m = 1
            y += 1
    u = c.message.chat.id
    if user_state[u]["state"] == "waiting_date":
        bot.edit_message_text("📅 Выберите дату:", chat_id=u, message_id=c.message.message_id, reply_markup=generate_month_calendar(y, m))

@bot.callback_query_handler(func=lambda c: c.data.startswith("date_"))
def handle_date(c):
    u = c.message.chat.id
    ds = c.data.split("_")[1]
    user_state[u]["date"] = ds
    user_state[u]["state"] = "waiting_time"
    selected_zones = user_state[u].get("selected_zones", [])
    try:
        bot.edit_message_text(
            f"🕒 Доступное время для ваших зон на {ds}:",
            chat_id=u,
            message_id=c.message.message_id,
            reply_markup=generate_time_keyboard(ds, selected_zones)
        )
    except Exception as e:
        if "message is not modified" in str(e):
            pass
        else:
            print(f"Ошибка: {e}")

@bot.callback_query_handler(func=lambda c: c.data == "back_to_date")
def back_to_date(c):
    u = c.message.chat.id
    
    # ПРОВЕРКА: если пользователя нет в user_state — создаём
    if u not in user_state:
        user_state[u] = {"state": "idle"}
        bot.answer_callback_query(c.id, "⏳ Сессия истекла. Начните запись заново.")
        bot.send_message(u, "Нажмите «📅 Записаться онлайн», чтобы начать.", reply_markup=main_menu())
        return
    
    # ПРОВЕРКА: если дата не выбрана
    if "date" not in user_state[u]:
        bot.answer_callback_query(c.id, "Ошибка: дата не выбрана")
        return
    
    # ВОЗВРАЩАЕМСЯ К КАЛЕНДАРЮ
    now = datetime.datetime.now()
    selected_zones = user_state[u].get("selected_zones", [])
    
    try:
        bot.edit_message_text(
            f"📅 Выберите дату:",
            chat_id=u,
            message_id=c.message.message_id,
            reply_markup=generate_month_calendar(now.year, now.month)
        )
    except Exception as e:
        if "message is not modified" not in str(e):
            print(f"Ошибка: {e}")

@bot.callback_query_handler(func=lambda c: c.data.startswith("time_"))
def handle_time(c):
    u = c.message.chat.id
    ts = c.data.split("_")[1]
    full = user_state[u]["date"] + " " + ts
    user_state[u]["full_date"] = full
    user_state[u]["state"] = "waiting_name"
    
    zones = user_state[u].get("selected_zones", [])
    total_price = 0
    for z in zones:
        total_price += prices.get(z, 0)
    user_state[u]["price"] = total_price
    
    bot.edit_message_text(f"📅 Вы выбрали: {full}\n\n💰 Сумма: {total_price} €\n\n✏️ Теперь напишите имя и телефон в одном сообщении, например: Елена +380677523001", chat_id=u, message_id=c.message.message_id)
    bot.send_message(u, "❌ Если передумали, нажмите «Отменить запись».", reply_markup=cancel_keyboard())
@bot.callback_query_handler(func=lambda c: c.data in ["cancel_date", "cancel_time"])
def cancel_dt(c):
    u = c.message.chat.id
    user_state[u] = {"state": "idle"}
    bot.edit_message_text("❌ Запись отменена.", chat_id=u, message_id=c.message.message_id)
    bot.send_message(u, "🔙 Возвращаемся в главное меню:", reply_markup=main_menu())

@bot.message_handler(func=lambda m: user_state.get(m.chat.id, {}).get("state") == "waiting_name")
def handle_name_phone(m):
    u = m.chat.id
    if m.text == "❌ Отменить запись":
        user_state[u] = {"state": "idle"}
        bot.send_message(u, "❌ Запись отменена.", reply_markup=main_menu())
        return
    text = m.text.strip()
    phone_match = re.search(r'(\+380\d{9}|0\d{9})', text)
    name_match = re.search(r'[А-Яа-яA-Za-z]{2,}', text)
    if not phone_match or not name_match:
        bot.reply_to(m, "⚠️ Пожалуйста, укажите имя и номер телефона в одном сообщении, например: Елена +380677523001")
        return
    name = name_match.group().strip()
    phone = phone_match.group().strip()
    user_state[u]["name"] = name
    user_state[u]["phone"] = phone
    if u in clients:
        clients[u]["name"] = name
        clients[u]["phone"] = phone
        save_clients()
    booking = {
        "user_id": u,
        "zone": user_state[u]["zone"],
        "date": user_state[u]["full_date"],
        "name": name,
        "phone": phone,
        "status": "active",
        "reminded_day": False,
        "reminded_hour": False,
        "booking_id": len(bookings) + 1
    }
    bookings.append(booking)
    save_bookings()
    append_to_google(booking)
    if u in clients:
        clients[u]["history"].append({
            "date": booking["date"],
            "zone": booking["zone"],
            "price": user_state[u].get("price", 0),
            "status": "active"
        })
        save_clients()
    bonus_cards[u] = bonus_cards.get(u, 0) + 1
    save_bonuses()
    bonus_msg = ""
    if bonus_cards[u] >= 3:
        bonus_msg = f"\n\n🎁 У вас {bonus_cards[u]} бонусов! При следующей записи — скидка 5%!"
    admin_text = f"📢 НОВАЯ ЗАПИСЬ!\n\n👤 Имя: {name}\n📞 Телефон: {phone}\n📌 Зона: {user_state[u]['zone']}\n📅 Дата: {user_state[u]['full_date']}\n💰 Сумма: {user_state[u]['price']} €\n🆔 ID: {booking['booking_id']}\n\n✅ Статус: Активна"
    for aid in ADMIN_IDS:
        try:
            bot.send_message(aid, admin_text)
        except:
            pass
    user_state[u] = {"state": "idle"}
    bot.send_message(u, f"🌸 Отлично! Вы записаны! 💖\n\n📌 Зона: {booking['zone']}\n📅 Дата: {booking['date']}\n👤 Имя: {booking['name']}\n📞 Телефон: {booking['phone']}\n💰 Сумма: {booking['price']} €{bonus_msg}\n\n🌿 Если у Вас есть вопросы — я рядом! Просто напишите мне. 💬", reply_markup=main_menu())

@bot.callback_query_handler(func=lambda c: c.data.startswith("cancel_booking_"))
def cancel_booking(c):
    u = c.message.chat.id
    booking_id = int(c.data.split("_")[2])
    
    for b in bookings:
        if b["booking_id"] == booking_id and b["user_id"] == u and b["status"] == "active":
            b["status"] = "canceled"
            bot.edit_message_text(
                f"❌ Запись отменена!\n\n📅 {b['date']}\n📌 {b['zone']}",
                chat_id=u,
                message_id=c.message.message_id
            )
            admin_text = f"❌ ОТМЕНА ЗАПИСИ!\n\n👤 {b['name']}\n📅 {b['date']}\n📌 {b['zone']}\n🆔 ID: {b['booking_id']}"
            for aid in ADMIN_IDS:
                try:
                    bot.send_message(aid, admin_text)
                except:
                    pass
            try:
                data = {"booking_id": str(b["booking_id"]), "status": "canceled"}
                requests.post(GOOGLE_SCRIPT_URL, json=data, timeout=5)
            except:
                pass
            save_bookings()
            return
    
    bot.edit_message_text("❌ Запись уже отменена или не найдена.", chat_id=u, message_id=c.message.message_id)

@bot.callback_query_handler(func=lambda c: c.data == "cancel_back")
def cancel_back(c):
    u = c.message.chat.id
    bot.edit_message_text("🔙 Возврат в меню", chat_id=u, message_id=c.message.message_id)
    bot.send_message(u, "Выберите действие:", reply_markup=main_menu())   
    
# ==================== ПРАЙС-ЛИСТ ====================
@bot.message_handler(func=lambda m: m.text == "💲 Прайс-лист")
def show_prices(m):
    bot.send_message(m.chat.id, "💲 Наши цены:\n\n" + "\n".join(f"{z} — {p} €" for z, p in prices.items()))

# ==================== ИСТОРИЯ КЛИЕНТА ====================
@bot.message_handler(func=lambda m: m.text == "📋 Мои записи")
def my_bookings(m):
    u = m.chat.id
    active_bookings = [b for b in bookings if b["user_id"] == u and b["status"] == "active"]
    if not active_bookings:
        bot.send_message(u, "📭 У вас нет активных записей.", reply_markup=main_menu())
        return   

    text = "📋 Ваши активные записи:\n\n"
    for b in active_bookings:
        text += f"📅 {b['date']}\n📌 {b['zone']}\n👤 {b['name']}\n📞 {b['phone']}\n🆔 ID: {b['booking_id']}\n\n"
    bot.send_message(u, text, reply_markup=main_menu())

# ==================== ПЕРЕНОС ЗАПИСИ ====================
@bot.message_handler(func=lambda m: m.text == "🔄 Перенести запись")
def start_reschedule(m):
    u = m.chat.id
    active = [b for b in bookings if b["user_id"] == u and b["status"] == "active"]
    if not active:
        bot.send_message(u, "📭 У вас нет активных записей для переноса.", reply_markup=main_menu())
        return
    user_state[u] = {"state": "reschedule_select", "bookings": active}
    text = "🔄 Выберите запись, которую хотите перенести:\n\n"
    for i, b in enumerate(active, 1):
        text += f"{i}. {b['date']} — {b['zone']} (ID: {b['booking_id']})\n"
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)
    for i in range(1, len(active) + 1):
        kb.add(KeyboardButton(str(i)))
    kb.add(KeyboardButton("❌ Отменить"))
    bot.send_message(u, text, reply_markup=kb)

@bot.message_handler(func=lambda m: user_state.get(m.chat.id, {}).get("state") == "reschedule_select")
def reschedule_select(m):
    u = m.chat.id
    if m.text == "❌ Отменить":
        user_state[u] = {"state": "idle"}
        bot.send_message(u, "❌ Перенос отменён.", reply_markup=main_menu())
        return
    try:
        idx = int(m.text) - 1
        selected = user_state[u]["bookings"][idx]
    except:
        bot.reply_to(m, "⚠️ Введите номер записи из списка.")
        return
    user_state[u]["reschedule_booking"] = selected
    user_state[u]["state"] = "reschedule_date"
    for b in bookings:
        if b["booking_id"] == selected["booking_id"]:
            b["status"] = "canceled"
            break
    save_bookings()
    admin_text = f"🔄 ПЕРЕНОС ЗАПИСИ!\n\nСтарая запись отменена:\n👤 {selected['name']}\n📅 {selected['date']}\n📌 {selected['zone']}"
    for aid in ADMIN_IDS:
        try:
            bot.send_message(aid, admin_text)
        except:
            pass
    user_state[u]["selected_zones"] = selected["zone"].split(", ")
    user_state[u]["zone"] = selected["zone"]
    user_state[u]["name"] = selected["name"]
    user_state[u]["phone"] = selected["phone"]
    now = datetime.datetime.now()
    bot.send_message(u, f"✅ Старая запись отменена.\n\n📅 Выберите новую дату для {selected['zone']}:", reply_markup=generate_month_calendar(now.year, now.month))

# ==================== СВЯЗАТЬСЯ ====================
@bot.message_handler(func=lambda m: m.text == "👩‍💼 Связаться")
def contact(m):
    u = m.chat.id
    # Уведомление админам
    for aid in ADMIN_IDS:
        try:
            bot.send_message(aid, f"📞 КЛИЕНТ ХОЧЕТ СВЯЗАТЬСЯ!\n\n👤 ID: {u}\n👤 Имя: {m.from_user.first_name} (@{m.from_user.username or 'нет'})\n\n📅 {datetime.datetime.now().strftime('%d.%m %H:%M')}")
        except:
            pass
    
    bot.send_message(u, "📞 Свяжитесь с нами:\n\n• Telegram: @+30677523001\n• Мобильный: 015202388306\n\nНаш администратор свяжется с вами в ближайшее время! 💬")

# ==================== ПОЛЕЗНОЕ (ВСЕ ВОПРОСЫ) ====================
@bot.message_handler(func=lambda m: m.text == "📖 Полезное")
def recom(m):
    bot.send_message(m.chat.id, "📖 Выберите раздел:", reply_markup=recommendations_menu())

@bot.message_handler(func=lambda m: m.text == "✅ Правила подготовки ДО")
def before(m):
    bot.send_message(m.chat.id, "✅ ПОДГОТОВКА К ПРОЦЕДУРЕ ✅\n\n📌 За 1 день до процедуры: удалите волосы станком или депиляционным кремом.\n📌 За 2 недели до процедуры: не выдёргивайте волосы.\n📌 За 3 дня до и 3 дня после: исключите пилинги, скрабы и солярий.\n📌 За 7–14 дней до процедуры: избегайте активного загара.\n📌 В день процедуры: кожа должна быть чистой, без косметики.\n\n🌸 Будем рады видеть вас!")

@bot.message_handler(func=lambda m: m.text == "⚠️ Противопоказания")
def contra(m):
    bot.send_message(m.chat.id, "⚠️ ПРОТИВОПОКАЗАНИЯ ⚠️\n\n🚫 Абсолютные:\n1. Эпилепсия, психические заболевания\n2. Онкология (в т.ч. в ремиссии)\n3. Иммуносупрессия (ВИЧ, иммуноподавляющие)\n4. Кардиостимулятор, кохлеарный имплант\n5. Сахарный диабет в стадии декомпенсации\n6. Беременность\n\n⚠️ Относительные (нужна консультация):\n1. Лактация\n2. Приём антибиотиков (перерыв 7–14 дней)\n3. Свежий загар (менее 10–14 дней)\n4. Кожные заболевания в зоне обработки\n\n🩺 Проконсультируйтесь с мастером перед процедурой.")

@bot.message_handler(func=lambda m: m.text == "✨ Рекомендации после")
def after(m):
    bot.send_message(m.chat.id, "✨ УХОД ПОСЛЕ ПРОЦЕДУРЫ ✨\n\n📌 В течение 3 дней: исключите солярий, сауну, баню, бассейн, скрабы и пилинги.\n📌 На солнце: используйте SPF 50+.\n📌 В течение 3 дней: избегайте массажа и спиртосодержащей косметики.\n📌 Запрещено: не выдёргивайте волосы (шугаринг, воск, эпилятор, пинцет).\n\n💖 Берегите себя!")

@bot.message_handler(func=lambda m: m.text == "📅 Интервал между процедурами")
def interval(m):
    bot.send_message(m.chat.id, "📅 ИНТЕРВАЛ МЕЖДУ ПРОЦЕДУРАМИ 📅\n\n🔹 Минимальный: 4 недели\n🔹 Рекомендуемый: 6–8 недель\n🔹 Индивидуально: мастер может скорректировать интервал.\n\n📌 Почему это важно? Волосы растут циклами. За 4–6 недель новые волосы переходят в активную фазу роста, и процедура становится эффективной.\n\n🩺 Рекомендуем придерживаться графика, составленного мастером.")

@bot.message_handler(func=lambda m: m.text == "📊 График курса")
def course_schedule(m):
    text = (
         "📊 ГРАФИК КУРСА ЛАЗЕРНОЙ ЭПИЛЯЦИИ 📊\n\n"
        "🔹 Полный курс состоит из 4–6 процедур.\n"
        "🔹 Интервал между процедурами: 4–8 недель.\n"
        "🔹 Поддерживающие процедуры: 1 раз в 3–6 месяцев.\n\n"
        "📅 ПРИМЕРНЫЙ ГРАФИК:\n"
        "• Процедура №1 → через 6 недель → №2\n"
        "• Процедура №2 → через 6 недель → №3\n"
        "• Процедура №3 → через 8 недель → №4\n"
        "• Процедура №4 → через 8 недель → №5 (при необходимости)\n\n"
        "💡 ВАЖНО:\n"
        "• Волосы растут циклами. Не все волосы видны в день процедуры.\n"
        "• Пропуск интервала > 2 недель снижает эффективность.\n"
        "• Если пропустили — не откладывайте, запишитесь как можно скорее.\n"
        "• Результат виден после 2–3 процедуры (волосы становятся тоньше и светлее).\n\n"
        "🌸 Мастер составит индивидуальный график на первой процедуре."
    )
    bot.send_message(m.chat.id, text)

@bot.message_handler(func=lambda m: m.text == "🎯 Этапы достижения результата")
def success_steps(m):
    text = (
        "🎯 КАК ДОСТИЧЬ ИДЕАЛЬНОГО РЕЗУЛЬТАТА 🎯\n\n"
        "Лазерная эпиляция — это не волшебство, а система.\n"
        "Вот 5 этапов, которые приведут тебя к гладкой коже:\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🔹 ЭТАП 1. ПОДГОТОВКА (За 2 недели до первой процедуры)\n"
        "   • Не загорать\n"
        "   • Не выдёргивать волосы\n"
        "   • Не принимать антибиотики\n"
        "   • За 1 день — побрить зону станком\n\n"
        "🔹 ЭТАП 2. ПЕРВАЯ ПРОЦЕДУРА (Старт курса)\n"
        "   • Длится 20–60 минут (в зависимости от зоны)\n"
        "   • Ощущения: лёгкое покалывание с охлаждением\n"
        "   • После: кожа может быть слегка красной (1–2 часа)\n"
        "   • Через 7–14 дней: волосы начнут выпадать\n\n"
        "🔹 ЭТАП 3. КУРС ПРОЦЕДУР (4–6 процедур, интервал 4–8 недель)\n"
        "   • После 2-й процедуры: волосы становятся тоньше\n"
        "   • После 3-й процедуры: заметное уменьшение количества\n"
        "   • После 4-й процедуры: кожа становится гладкой\n\n"
        "🔹 ЭТАП 4. ЗАКРЕПЛЕНИЕ РЕЗУЛЬТАТА (Поддерживающие процедуры)\n"
        "   • 1 раз в 3–6 месяцев\n"
        "   • Только для новых волос, которые «проснулись»\n\n"
        "🔹 ЭТАП 5. РЕЗУЛЬТАТ (Гладкая кожа без забот)\n"
        "   • Волосы исчезают на 90–95%\n"
        "   • Оставшиеся волосы — тонкие, светлые, почти незаметные\n"
        "   • Забудь о бритве на годы\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "💡 ГЛАВНЫЕ ПРАВИЛА УСПЕХА:\n"
        "1. Не пропускай интервалы — это сбивает цикл роста волос.\n"
        "2. Не выдёргивай волосы между процедурами — только бритва.\n"
        "3. Соблюдай уход после: SPF 50+, без скрабов 3 дня.\n"
        "4. Доверяй процессу — результат придёт со временем.\n\n"
        "🌸 Ты на пути к идеальной коже. Мы поможем на каждом этапе!"
    )
    bot.send_message(m.chat.id, text)

# ==================== FAQ (ВОПРОСЫ В ПОЛЕЗНОМ) ====================
@bot.message_handler(func=lambda m: m.text == "❓ Больно ли делать эпиляцию?")
def faq_pain(m):
    bot.send_message(m.chat.id, "💆‍♀️ БОЛЬНО ЛИ ДЕЛАТЬ ЭПИЛЯЦИЮ?\n\nСовременные аппараты оснащены системой охлаждения, которая делает процедуру максимально комфортной. Ощущения сравнимы с лёгким покалыванием или щипками. Чувствительность зависит от зоны: на лице и в зоне бикини может быть чуть ощутимее, чем на ногах или руках.\n\n🟢 Первые 2–3 минуты кожа адаптируется, и дискомфорт снижается. Если вы боитесь боли — мастер может использовать охлаждающий гель.")

@bot.message_handler(func=lambda m: m.text == "⏱️ Сколько длится сеанс?")
def faq_duration(m):
    bot.send_message(m.chat.id, "⏱️ СКОЛЬКО ДЛИТСЯ СЕАНС?\n\nВсё зависит от зоны обработки:\n• 🫦 Верхняя губа, подбородок, пальцы — 15–20 мин\n• 🙌 Подмышки, руки до локтя — 20–30 мин\n• 🦵 Ноги до колена, бикини частично — 30–45 мин\n• 🦵 Ноги полностью, бикини полностью, спина — 45–60 мин\n\nЕсли вы выбрали несколько зон — время суммируется.")

@bot.message_handler(func=lambda m: m.text == "☀️ Можно ли прийти с загаром?")
def faq_tan(m):
    bot.send_message(m.chat.id, "☀️ МОЖНО ЛИ ПРИЙТИ С ЗАГАРОМ?\n\n❌ Нет, загар (естественный или солярий) — это противопоказание! Лазер воздействует на пигмент волоса, и загар может вызвать ожог кожи.\n\n🟢 Рекомендуем:\n• Не загорать за 10–14 дней до процедуры\n• Не пользоваться автозагаром за 7 дней\n• В день процедуры кожа должна быть без загара\n\nПосле процедуры также избегайте солнца 3 дня и используйте SPF 50+.")

@bot.message_handler(func=lambda m: m.text == "📅 Как часто нужно делать?")
def faq_how_often(m):
    bot.send_message(m.chat.id, "📅 КАК ЧАСТО НУЖНО ДЕЛАТЬ?\n\n🔹 Минимальный интервал: 4 недели\n🔹 Рекомендуемый: 6–8 недель\n🔹 Индивидуально: мастер корректирует график под ваш тип волос\n\n💡 Почему так? Волосы растут циклами. За 4–6 недель новые волосы переходят в активную фазу роста — именно в этот момент процедура наиболее эффективна.\n\nОбычно курс состоит из 4–6 процедур, затем переходят на поддерживающие раз в 3–6 месяцев.")

@bot.message_handler(func=lambda m: m.text == "📊 Сколько всего процедур нужно?")
def faq_total_sessions(m):
    bot.send_message(m.chat.id, "📊 СКОЛЬКО ВСЕГО ПРОЦЕДУР НУЖНО?\n\n🔹 Минимальный курс: 4 процедуры\n🔹 Рекомендуемый курс: 6 процедур\n🔹 Для некоторых зон (бикини, подмышки): 4–6 процедур\n🔹 Для больших зон (ноги, спина): 6–8 процедур\n\n💡 ПОЧЕМУ НЕЛЬЗЯ СРАЗУ?\nЛазер действует только на волосы в активной фазе роста.\nВсего в активной фазе — 20–30% волос.\nОстальные «спят» и проснутся через 4–8 недель.\nИм нужна следующая процедура.\n\n🌸 Индивидуальный план составит мастер на первой процедуре.")

@bot.message_handler(func=lambda m: m.text == "❓ Почему волосы не выпали сразу?")
def faq_why_not_immediate(m):
    bot.send_message(m.chat.id, "❓ ПОЧЕМУ ВОЛОСЫ НЕ ВЫПАЛИ СРАЗУ?\n\nЭто нормально! Волосы не выпадают мгновенно.\n\n📅 График выпадения:\n• День 1–3: волосы выглядят как обычно\n• День 4–7: волосы начинают «выталкиваться»\n• День 7–14: волосы выпадают при мытье или расчёсывании\n• День 14–21: кожа становится гладкой\n\n💡 Что делать?\n• Не выдёргивай волосы — они выпадут сами\n• Можно аккуратно брить, если раздражают\n• Используй мягкий скраб через 3–4 дня\n\n🌸 Терпение — и результат будет!")

@bot.message_handler(func=lambda m: m.text == "📆 Когда виден результат?")
def faq_results(m):
    bot.send_message(m.chat.id, "📆 КОГДА ВИДЕН РЕЗУЛЬТАТ?\n\n🔹 После 1-й процедуры: волосы выпадают через 7–14 дней.\n🔹 После 2-й процедуры: волосы становятся тоньше и светлее.\n🔹 После 3–4 процедуры: заметное уменьшение количества волос.\n🔹 Полный результат: после 4–6 процедур.\n\n💡 Почему не сразу?\nЛазер воздействует только на волосы в активной фазе роста (20–30% от всех волос).\nОстальные волосы «проснутся» позже — для них нужна следующая процедура.\n\n🌸 Наберитесь терпения — результат стоит того!")

@bot.message_handler(func=lambda m: m.text == "🩸 Можно ли делать во время месячных?")
def faq_period(m):
    bot.send_message(m.chat.id, "🩸 МОЖНО ЛИ ДЕЛАТЬ ЛАЗЕР ВО ВРЕМЯ МЕСЯЧНЫХ?\n\n✅ Да, можно! Но есть нюансы:\n\n🔹 Чувствительность кожи может быть выше — это нормально.\n🔹 В зоне бикини может быть чуть дискомфортнее — мастер использует больше охлаждения.\n🔹 Используйте гигиенические средства и возьмите с собой сменное бельё.\n\n⚠️ Если у вас очень болезненные месячные — лучше перенести на несколько дней.\n\n🌸 Предупредите мастера перед процедурой — он подстроит интенсивность.")

@bot.message_handler(func=lambda m: m.text == "⏰ Пропустил интервал — что делать?")
def faq_missed_interval(m):
    bot.send_message(m.chat.id, "⏰ ЧТО ДЕЛАТЬ, ЕСЛИ ПРОПУСТИЛ ИНТЕРВАЛ?\n\n🔹 Пропуск 1–2 недель: просто запишитесь как можно скорее.\n🔹 Пропуск 3–4 недель: эффективность процедуры может снизиться, но курс не сбивается.\n🔹 Пропуск > 6 недель: часть волос может вернуться в активную фазу — потребуется корректировка графика.\n\n💡 Главное правило:\nНе ждите «идеального момента» — лучше прийти позже, чем совсем не прийти.\n\n🌸 Мастер подскажет новый график на приёме.")

@bot.message_handler(func=lambda m: m.text == "⚠️ Есть ли противопоказания?")
def faq_contra_short(m):
    bot.send_message(m.chat.id, "⚠️ КОМУ НЕЛЬЗЯ ДЕЛАТЬ ЛАЗЕРНУЮ ЭПИЛЯЦИЮ?\n\n🚫 Абсолютные противопоказания:\n• Беременность и кормление грудью\n• Онкология (в т.ч. в ремиссии)\n• Эпилепсия, психические заболевания\n• Сахарный диабет в стадии декомпенсации\n• Кардиостимулятор или импланты\n• Кожные заболевания в зоне обработки\n\n⚠️ Относительные (нужна консультация):\n• Лактация\n• Приём антибиотиков (перерыв 7–14 дней)\n• Свежий загар (менее 10–14 дней)\n• Недавние косметологические процедуры\n\n🩺 Подробнее можно посмотреть в разделе «📖 Полезное → Противопоказания».")

@bot.message_handler(func=lambda m: m.text == "🌞 Можно ли делать летом?")
def faq_summer(m):
    bot.send_message(m.chat.id, "🌞 МОЖНО ЛИ ДЕЛАТЬ ЛЕТОМ?\n\n✅ Можно! Но с соблюдением правил:\n\n1. 🚫 Не загорать за 10–14 дней до процедуры\n2. 🧴 Использовать SPF 50+ на обработанную зону после процедуры (минимум 3 дня)\n3. ☀️ Избегать солнца в день процедуры и 2–3 дня после\n4. 👙 Закрывать обработанные участки одеждой\n\nЕсли соблюдать эти простые правила — лето не помеха!")
       
# ==================== КОМАНДЫ ДЛЯ АДМИНОВ ====================
@bot.message_handler(commands=['client'])
def show_client_card(m):
    if m.chat.id not in ADMIN_IDS:
        return
    try:
        parts = m.text.split()
        user_id = int(parts[1])
    except:
        bot.reply_to(m, "Используйте: /client 123456789")
        return
    if user_id not in clients:
        bot.reply_to(m, "❌ Клиент не найден")
        return
    data = clients[user_id]
    text = f"📋 КАРТОЧКА КЛИЕНТА (ID: {user_id})\n\n"
    text += f"👤 Имя: {data['name']}\n"
    text += f"📞 Телефон: {data['phone']}\n"
    text += f"📝 Заметки мастера: {data.get('master_notes', 'нет')}\n"
    if data.get("history"):
        text += "\n📅 ПОСЛЕДНИЕ ВИЗИТЫ:\n"
        for record in data["history"][-5:]:
            text += f"  • {record['date']} — {record['zone']} ({record['price']} €)\n"
    bot.send_message(m.chat.id, text)

@bot.message_handler(commands=['note'])
def add_master_note(m):
    if m.chat.id not in ADMIN_IDS:
        return
    try:
        parts = m.text.split(maxsplit=2)
        user_id = int(parts[1])
        note = parts[2]
    except:
        bot.reply_to(m, "Используйте: /note 123456789 Текст заметки")
        return
    if user_id not in clients:
        bot.reply_to(m, "❌ Клиент не найден")
        return
    clients[user_id]["master_notes"] = note
    clients[user_id]["updated_at"] = str(datetime.datetime.now())
    save_clients()
    bot.reply_to(m, f"✅ Заметка для клиента ID {user_id} сохранена.")

# ==================== НАЗАД И FALLBACK ====================
@bot.message_handler(func=lambda m: m.text == "🔙 Назад в меню")
def back(m):
    bot.send_message(m.chat.id, "🔙 Возвращаемся в главное меню:", reply_markup=main_menu())

@bot.message_handler(func=lambda m: True)
def fallback(m):
    text = m.text.lower()
    u = m.chat.id
    
     # ВОПРОСЫ ПРО ЗАПИСЬ
    if any(word in text for word in ["запись", "записаться", "хочу записаться", "как записаться"]):
        bot.send_message(u, "📅 Чтобы записаться, нажми кнопку «📅 Записаться онлайн» в меню. Я помогу тебе выбрать время и зону! 😊", reply_markup=main_menu())
        return
    
    # ВОПРОСЫ ПРО ЦЕНЫ
    if any(word in text for word in ["цена", "стоимость", "сколько стоит", "прайс"]):
        bot.send_message(u, "💲 Чтобы посмотреть цены, нажми кнопку «💲 Прайс-лист» в меню. 😊", reply_markup=main_menu())
        return
    
    # ВОПРОСЫ ПРО ВРЕМЯ РАБОТЫ
    if any(word in text for word in ["время работы", "работаете", "когда работаете"]):
        bot.send_message(u, "🕒 Мы работаем:\n• Будние дни: с 14:00 до 20:00\n• Выходные: с 9:00 до 20:00\n\n📅 Записаться можно через кнопку «📅 Записаться онлайн»!", reply_markup=main_menu())
        return
    
    # ВОПРОСЫ ПРО КОНТАКТЫ
    if any(word in text for word in ["телефон", "позвонить", "контакт", "связаться"]):
        bot.send_message(u, "📞 Наши контакты:\n• Telegram: @+30677523001\n• Мобильный: 015202388306\n\nИли нажми кнопку «👩‍💼 Связаться» в меню.", reply_markup=main_menu())
        return
    
    # ВОПРОСЫ ПРО БОНУСЫ
    if any(word in text for word in ["бонус", "балл", "скидка"]):
        bot.send_message(u, "🎁 Бонусы начисляются за каждую запись! За 3 записи — скидка 5%!\n\nТы можешь посмотреть свои бонусы в приветствии после команды /start.", reply_markup=main_menu())
        return
    
    # ЕСЛИ ПРОСТО ЗДОРОВАЕТСЯ
    if any(word in text for word in ["привет", "Hallo", "добрый день", "hello", "hi", "здравствуйте", "hey", "доброе утро", "добрый вечер"]):
        bot.send_message(u, f"🌸 Привет, {m.from_user.first_name}! Рада Вас видеть! 😊\n\nЧем могу помочь? Нажми /start, чтобы посмотреть все возможности.", reply_markup=main_menu())
        return
    
    # === НОВЫЕ УМНЫЕ ОТВЕТЫ ===
    if any(word in text for word in ["противопоказания", "кому нельзя", "нельзя делать", "противопоказано"]):
        bot.send_message(u, "⚠️ Подробный список противопоказаний есть в разделе «📖 Полезное» → «Противопоказания».\n\nКратко: беременность, онкология, эпилепсия, сахарный диабет, кардиостимулятор, кожные заболевания в зоне обработки.", reply_markup=main_menu())
        return

    if any(word in text for word in ["больно", "болит", "боль", "больно ли"]):
        bot.send_message(u, "💆‍♀️ Современные аппараты с охлаждением делают процедуру максимально комфортной. Ощущения — как лёгкое покалывание. В разделе «📖 Полезное» есть подробный ответ на этот вопрос!", reply_markup=main_menu())
        return

    if any(word in text for word in ["сколько процедур", "курс", "сколько раз", "сколько нужно"]):
        bot.send_message(u, "📊 Обычно курс состоит из 4–6 процедур с интервалом 4–8 недель. Всё зависит от зоны и типа волос. Подробнее — в разделе «📖 Полезное» → «График курса».", reply_markup=main_menu())
        return

    if any(word in text for word in ["результат", "когда увижу", "эффект", "когда будет"]):
        bot.send_message(u, "📆 Первые волосы начинают выпадать через 7–14 дней после процедуры. Полный результат виден после 4–6 процедур. В разделе «📖 Полезное» есть полный график!", reply_markup=main_menu())
        return

    if any(word in text for word in ["подготовка", "как подготовиться", "что делать перед"]):
        bot.send_message(u, "✅ За 1 день до процедуры: удалите волосы станком.\n✅ За 2 недели: не выдёргивайте волосы.\n✅ За 3 дня: исключите пилинги, скрабы и солярий.\n\nПодробнее — в разделе «📖 Полезное» → «Правила подготовки ДО».", reply_markup=main_menu())
        return

    if any(word in text for word in ["после процедуры", "уход", "что делать после"]):
        bot.send_message(u, "✨ В течение 3 дней после процедуры:\n• исключите солярий, сауну, баню, бассейн\n• используйте SPF 50+\n• избегайте массажа и спиртосодержащей косметики\n\nПодробнее — в разделе «📖 Полезное» → «Рекомендации после».", reply_markup=main_menu())
        return

    if any(word in text for word in ["интервал", "через сколько", "когда приходить"]):
        bot.send_message(u, "📅 Минимальный интервал между процедурами — 4 недели. Рекомендуемый — 6–8 недель. Подробнее — в разделе «📖 Полезное» → «Интервал между процедурами».", reply_markup=main_menu())
        return
 
 # ЕСЛИ ПИШЕТ "КУ-КУ" или "КУ"
    if any(word in text for word in ["ку-ку", "ку ку", "ку"]):
        bot.send_message(u, f"🌸 Ку-ку, {m.from_user.first_name}! Я здесь! 😊\n\nЧем могу помочь? Нажми /start, чтобы посмотреть все возможности.", reply_markup=main_menu())
        return

    # ЕСЛИ ПИШЕТ "ПОКА" или "ДО СВИДАНИЯ"
    if any(word in text for word in ["пока", "до свидания", "goodbye", "bye"]):
        bot.send_message(u, f"👋 Пока, {m.from_user.first_name}! Была рада помочь! 😊\n\nЕсли что-то понадобится — я здесь!", reply_markup=main_menu())
        return

    # ЕСЛИ ПИШЕТ "СПАСИБО"
    if any(word in text for word in ["спасибо", "благодарю", "thanks"]):
        bot.send_message(u, f"🌸 Пожалуйста, {m.from_user.first_name}! Всегда рада помочь! 😊\n\nЕсли есть вопросы — обращайся!", reply_markup=main_menu())
        return

    # ЕСЛИ ПРОСТО ЗДОРОВАЕТСЯ
    if any(word in text for word in ["привет", "здравствуй", "добрый день", "hello", "hi", "здравствуйте"]):
        bot.send_message(u, f"🌸 Привет, {m.from_user.first_name}! Рада Вас видеть! 😊\n\nЧем могу помочь? Нажми /start, чтобы посмотреть все возможности.", reply_markup=main_menu())
        return

     # ЕСЛИ КЛИЕНТ ПИШЕТ "ПОМОЩЬ" ИЛИ "HELP" — ОТПРАВЛЯЕМ АДМИНУ
    if any(word in text for word in ["помощь", "help", "хочу поговорить", "свяжитесь со мной"]):
        bot.send_message(u, "📞 Я передала ваш запрос администратору! Он свяжется с вами в ближайшее время. 💬", reply_markup=main_menu())
        
        admin_text = f"🆘 КЛИЕНТ ПРОСИТ ПОМОЩИ!\n\n👤 Клиент: {m.from_user.first_name} (@{m.from_user.username or 'нет'})\n🆔 ID: {u}\n📝 Сообщение: {m.text}\n📅 {datetime.datetime.now().strftime('%d.%m %H:%M')}"
        for aid in ADMIN_IDS:
            try:
                bot.send_message(aid, admin_text)
            except:
                pass
        return

     # ЕСЛИ НИЧЕГО НЕ ПОДОШЛО
    bot.send_message(u, "🧹 Я не совсем поняла, что Вы имеешь в виду. 😊\n\nПопробуй использовать кнопки в меню — они помогут тебе быстро найти нужное!", reply_markup=main_menu())

     # Отправляем сообщение админам
    admin_text = f"❓ НЕРАСПОЗНАННЫЙ ЗАПРОС!\n\n👤 Клиент: {m.from_user.first_name} (@{m.from_user.username or 'нет'})\n🆔 ID: {u}\n📝 Сообщение: {m.text}\n📅 {datetime.datetime.now().strftime('%d.%m %H:%M')}"
    for aid in ADMIN_IDS:
        try:
            bot.send_message(aid, admin_text)
        except:
            pass

# ==================== ЗАПУСК ====================
print("🚀 Бот запущен и работает 24/7...")
bot.polling(non_stop=True, interval=0)















