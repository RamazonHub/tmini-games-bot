import asyncio
import random
import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from collections import Counter

TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=TOKEN)
dp = Dispatcher()
router = Router()

# === ИСПРАВЛЕННЫЕ ТЕМЫ ===
THEMES = {
    "🌍 Страны": ["Россия", "США", "Китай", "Япония", "Франция", "Германия", "Италия", "Бразилия", "Индия", "Австралия"],
    "🏙️ Города": ["Москва", "Нью-Йорк", "Париж", "Токио", "Лондон", "Берлин", "Пекин", "Рим", "Стамбул", "Сидней"],
    "⚽ Спорт": ["Футбол", "Баскетбол", "Теннис", "Хоккей", "Волейбол", "Бокс", "Плавание", "Гольф", "Формула-1", "Шахматы"],
    "🃏 Clash Royale": ["Гигант", "Принцесса", "Миньоны", "Рыцарь", "Лучницы", "Варвары", "Гоблины", "Мушкетёр", "Голем", "Дракон"],
    "🔫 Brawl Stars": ["Шелли", "Спайк", "Брок", "Нита", "Динамайк", "Булл", "Джесси", "Эль Примо", "Барли", "Поко"]
}

ROLE_LABELS = {
    "🌍 Страны": "Ваша локация: ",
    "🏙️ Города": "Ваша локация: ",
    "⚽ Спорт": "Ваш вид спорта: ",
    "🃏 Clash Royale": "Твоя карта: ",
    "🔫 Brawl Stars": "Твой боец: "
}

games = {}

def get_theme_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=name, callback_data=f"theme_{name}")] for name in THEMES.keys()
    ])

def get_group_keyboard(players_count: int):
    buttons = [[InlineKeyboardButton(text="👥 Присоединиться", callback_data="join")]]
    if players_count >= 4:
        buttons.append([InlineKeyboardButton(text="▶️ Начать раздачу ролей", callback_data="distribute")])
    buttons.append([InlineKeyboardButton(text="❌ Отменить игру", callback_data="cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

@router.message(Command("start"))
async def cmd_start(message: Message):
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Добавить в группу", url="https://t.me/tmini_games_bot?startgroup=true")]
    ])
    await message.answer("🎮 Шпион с выбором тем!\n/start_game — начать", reply_markup=keyboard)

@router.message(Command("start_game"))
async def start_game(message: Message):
    if message.chat.type == "private":
        await message.answer("🎮 Выбери тему:", reply_markup=get_theme_keyboard())
    else:
        await message.answer("🎮 Выбери тему для группы:", reply_markup=get_theme_keyboard())

# Выбор темы
@router.callback_query(F.data.startswith("theme_"))
async def choose_theme(callback: CallbackQuery):
    theme_name = callback.data.split("_", 1)[1]
    chat_id = callback.message.chat.id
    is_private = callback.message.chat.type == "private"
    
    games[chat_id] = {"theme": theme_name, "players": [], "location": None, "spy": None, "votes": {}}
    
    if is_private:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{n} игроков", callback_data=f"ls_{n}_{theme_name}") for n in [3,4,5]],
            [InlineKeyboardButton(text=f"{n} игроков", callback_data=f"ls_{n}_{theme_name}") for n in [6,7,8]],
            [InlineKeyboardButton(text=f"{n} игроков", callback_data=f"ls_{n}_{theme_name}") for n in [9,10]]
        ])
        await callback.message.edit_text(f"✅ Тема: {theme_name}\nСколько игроков?", reply_markup=keyboard)
    else:
        await callback.message.edit_text(
            f"🎮 Шпион — тема: {theme_name}\nИгроки: 0\nЖмите «Присоединиться»",
            reply_markup=get_group_keyboard(0)
        )
        asyncio.create_task(auto_cancel(chat_id))

async def auto_cancel(chat_id):
    await asyncio.sleep(180)
    if chat_id in games and len(games[chat_id]["players"]) < 4:
        await bot.send_message(chat_id, "⏰ Игра отменена автоматически")
        del games[chat_id]

# ЛС режим
@router.callback_query(F.data.startswith("ls_"))
async def ls_start(callback: CallbackQuery):
    parts = callback.data.split("_")
    count = int(parts[1])
    theme_name = "_".join(parts[2:])
    user_id = callback.from_user.id
    locations = THEMES[theme_name]
    location = random.choice(locations)
    roles = [location] * (count - 1) + ["ШПИОН"]
    random.shuffle(roles)
    games[user_id] = {"players_count": count, "roles": roles, "current": 0, "theme": theme_name}
    await callback.message.edit_text(
        f"✅ Тема: {theme_name}\n{count} игроков готово!\n\nПередавай телефон ↓",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="▶️ Показать роль Игрока 1", callback_data="show_ls_0")]])
    )

@router.callback_query(F.data.startswith("show_ls_"))
async def show_ls(callback: CallbackQuery):
    idx = int(callback.data.split("_")[-1])
    game = games.get(callback.from_user.id)
    if not game or idx >= game["players_count"]: return
    role = game["roles"][idx]
    label = ROLE_LABELS[game["theme"]]
    text = f"🕵️‍♂️ ИГРОК {idx+1}\n\nТЫ ШПИОН!" if role == "ШПИОН" else f"📍 ИГРОК {idx+1}\n\n{label}{role}"
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Скрыть и следующий", callback_data=f"hide_ls_{idx}")]]))

@router.callback_query(F.data.startswith("hide_ls_"))
async def hide_ls(callback: CallbackQuery):
    idx = int(callback.data.split("_")[-1])
    user_id = callback.from_user.id
    game = games[user_id]
    next_idx = idx + 1
    if next_idx >= game["players_count"]:
        await callback.message.edit_text("🎉 Игра окончена! /start_game")
        del games[user_id]
        return
    await callback.message.edit_text(f"Роль скрыта ✅\nГотовы к Игроку {next_idx+1}?", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=f"▶️ Показать роль Игрока {next_idx+1}", callback_data=f"show_ls_{next_idx}")]]))

# Группа (остальное без изменений)
@router.callback_query(F.data == "join")
async def join(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    user = callback.from_user
    game = games.get(chat_id)
    if not game or user.id in [p[0] for p in game["players"]]: return
    game["players"].append((user.id, user.first_name))
    try:
        await bot.send_message(user.id, f"👋 {user.first_name}, ты в теме «{game['theme']}»!\nНапиши /start в личке.")
    except:
        await bot.send_message(chat_id, f"❗ {user.first_name}, напиши мне /start в личку!")
    await callback.message.edit_text(
        f"🎮 Шпион — тема: {game['theme']}\nИгроки: {len(game['players'])}\n{', '.join([p[1] for p in game['players']])}",
        reply_markup=get_group_keyboard(len(game["players"]))
    )

@router.callback_query(F.data == "cancel")
async def cancel_game(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    if chat_id in games:
        await callback.message.edit_text("❌ Игра отменена")
        del games[chat_id]

@router.callback_query(F.data == "distribute")
async def distribute(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    game = games.get(chat_id)
    if len(game["players"]) < 4:
        await callback.answer("Нужно минимум 4 игрока!")
        return
    players = game["players"]
    spy_idx = random.randint(0, len(players)-1)
    game["spy"] = players[spy_idx][0]
    game["location"] = random.choice(THEMES[game["theme"]])
    label = ROLE_LABELS[game["theme"]]
    for uid, name in players:
        try:
            if uid == game["spy"]:
                await bot.send_message(uid, "🕵️‍♂️ Ты ШПИОН!")
            else:
                await bot.send_message(uid, f"📍 Тема: {game['theme']}\n{label}{game['location']}")
        except:
            await callback.message.answer(f"❗ {name} — напиши /start в ЛС!")
    await callback.message.edit_text(f"✅ Роли разосланы! Тема: {game['theme']}\nОбсуждайте и голосуйте.", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="▶️ Начать голосование", callback_data="start_vote")]]))

@router.callback_query(F.data == "start_vote")
async def start_vote(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    game = games.get(chat_id)
    if not game: return
    for uid, name in game["players"]:
        buttons = [InlineKeyboardButton(text=n, callback_data=f"vote_{chat_id}_{uid2}") for uid2, n in game["players"] if uid2 != uid]
        kb = InlineKeyboardMarkup(inline_keyboard=[buttons[i:i+2] for i in range(0, len(buttons), 2)])
        try:
            await bot.send_message(uid, "🗳️ Голосуй за шпиона:", reply_markup=kb)
        except:
            pass
    await callback.message.edit_text("Голосование запущено в ЛС!")

@router.callback_query(F.data.startswith("vote_"))
async def process_vote(callback: CallbackQuery):
    _, chat_id_str, voted_id = callback.data.split("_")
    chat_id = int(chat_id_str)
    voter = callback.from_user.id
    game = games.get(chat_id)
    if not game or voter in game.get("votes", {}): return
    game.setdefault("votes", {})[voter] = int(voted_id)
    name_voter = next((n for u, n in game["players"] if u == voter), "Игрок")
    name_voted = next((n for u, n in game["players"] if u == int(voted_id)), "Неизвестный")
    await bot.send_message(chat_id, f"🗳️ {name_voter} проголосовал за {name_voted}")
    if len(game["votes"]) == len(game["players"]):
        votes_count = Counter(game["votes"].values())
        suspected = votes_count.most_common(1)[0][0]
        suspected_name = next((n for u, n in game["players"] if u == suspected), "Неизвестный")
        real_spy_name = next((n for u, n in game["players"] if u == game["spy"]), "Неизвестный")
        result = "🎉 Шпион пойман! Обычные игроки победили!" if suspected == game["spy"] else "😢 Шпион выиграл!"
        await bot.send_message(chat_id, f"🏆 ИТОГ\nБольшинство за: {suspected_name}\nНастоящий шпион: {real_spy_name}\n{result}\n\n/start_game")
        del games[chat_id]
    else:
        await callback.answer("Голос принят!")

dp.include_router(router)

async def main():
    print("Бот запущен! Названия в темах исправлены ✅")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
