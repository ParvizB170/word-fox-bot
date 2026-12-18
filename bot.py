import os
import asyncio
import logging
import random
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery
)
from google import genai

from database import (
    init_db,
    add_word,
    get_words,
    delete_word,
    add_starter_words,
    increment_mistake,
    get_practice_words,
    record_practice_session,
    get_profile
)

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# States
class AddWordStates(StatesGroup):
    waiting_for_spanish = State()
    waiting_for_translation = State()

class PracticeStates(StatesGroup):
    waiting_for_answer = State()

class SuggestWordsStates(StatesGroup):
    waiting_for_topic = State()

# Keyboards
def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 My Words"), KeyboardButton(text="➕ Add Word")],
            [KeyboardButton(text="⭐ Add Starter Words"), KeyboardButton(text="🗑️ Delete Word")],
            [KeyboardButton(text="🎯 Practice"), KeyboardButton(text="👤 My Profile")],
            [KeyboardButton(text="🤖 Suggest words")]
        ],
        resize_keyboard=True
    )

router = Router()

@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    init_db()
    await message.answer(
        "🦊 *Welcome to Word Fox!*\n\n"
        "I am your personal Spanish vocabulary assistant. Use the buttons below to manage your words, practice, view your profile, or get AI suggestions!",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

@router.message(F.text == "📚 My Words")
async def cmd_my_words(message: Message, state: FSMContext):
    await state.clear()
    words = get_words(message.from_user.id)
    if not words:
        await message.answer("Your vocabulary list is empty! Add some words or click '⭐ Add Starter Words'.", reply_markup=get_main_keyboard())
        return
    
    response = "📚 *Your Spanish Vocabulary:*\n\n"
    for idx, (word_id, spanish, translation, mistakes) in enumerate(words, start=1):
        mistake_info = f" (Mistakes: {mistakes})" if mistakes > 0 else ""
        response += f"{idx}. *{spanish}* — {translation}{mistake_info}\n"
    
    await message.answer(response, parse_mode="Markdown", reply_markup=get_main_keyboard())

@router.message(F.text == "⭐ Add Starter Words")
async def cmd_starter_words(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    added = add_starter_words(user_id)
    if added > 0:
        await message.answer(f"🎉 Successfully added {added} starter Spanish words to your list!", reply_markup=get_main_keyboard())
    else:
        await message.answer("You already have all the starter words in your list!", reply_markup=get_main_keyboard())

@router.message(F.text == "➕ Add Word")
async def cmd_add_word(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(AddWordStates.waiting_for_spanish)
    await message.answer("Please send me the *Spanish word* you want to add:", parse_mode="Markdown")

@router.message(AddWordStates.waiting_for_spanish)
async def process_spanish(message: Message, state: FSMContext):
    await state.update_data(spanish=message.text)
    await state.set_state(AddWordStates.waiting_for_translation)
    await message.answer(f"Great! Now send the *English translation* for *{message.text}*:", parse_mode="Markdown")

@router.message(AddWordStates.waiting_for_translation)
async def process_translation(message: Message, state: FSMContext):
    data = await state.get_data()
    spanish = data.get("spanish")
    translation = message.text
    user_id = message.from_user.id
    
    add_word(user_id, spanish, translation)
    await state.clear()
    
    await message.answer(
        f"✅ Added successfully!\n*{spanish}* — {translation}",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )

@router.message(F.text == "🗑️ Delete Word")
async def cmd_delete_word(message: Message, state: FSMContext):
    await state.clear()
    words = get_words(message.from_user.id)
    if not words:
        await message.answer("Your vocabulary list is empty, nothing to delete.", reply_markup=get_main_keyboard())
        return
    
    inline_keyboard = []
    for word_id, spanish, translation, _ in words:
        inline_keyboard.append([
            InlineKeyboardButton(text=f"❌ Delete: {spanish} ({translation})", callback_data=f"del_{word_id}")
        ])
    
    markup = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)
    await message.answer("Select a word to delete:", reply_markup=markup)

@router.callback_query(F.data.startswith("del_"))
async def process_delete_callback(callback: CallbackQuery):
    word_id = int(callback.data.split("_")[1])
    user_id = callback.from_user.id
    
    delete_word(word_id, user_id)
    await callback.message.edit_text("🗑️ Word deleted successfully!")
    await callback.answer()

@router.message(F.text == "👤 My Profile")
async def cmd_profile(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    streak, hardest_words = get_profile(user_id)
    
    response = f"👤 *Your Profile*\n\n"
    response += f"🔥 Current Streak: *{streak} day(s)*\n\n"
    
    if hardest_words:
        response += "⚠️ *Your 3 Hardest Words:*\n"
        for idx, (sp, tr, mistakes) in enumerate(hardest_words, start=1):
            response += f"{idx}. *{sp}* — {tr} (Mistakes: {mistakes})\n"
    else:
        response += "✨ No mistakes recorded yet! Practice more to see your hardest words."
        
    await message.answer(response, parse_mode="Markdown", reply_markup=get_main_keyboard())

@router.message(F.text == "🎯 Practice")
async def cmd_practice(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    words = get_practice_words(user_id)
    if not words:
        await message.answer("Your vocabulary list is empty! Add some words or click '⭐ Add Starter Words' before practicing.", reply_markup=get_main_keyboard())
        return
    
    # words: (id, spanish, translation, mistakes) ordered by mistakes DESC, RANDOM() LIMIT 5
    questions = [(w[0], w[1], w[2]) for w in words]
    
    await state.set_state(PracticeStates.waiting_for_answer)
    await state.update_data(
        questions=questions,
        current_index=0,
        score=0
    )
    
    _, first_spanish, _ = questions[0]
    await message.answer(
        f"🎯 *Practice Session Started!* (Question 1/{len(questions)})\n\n"
        f"Translate this Spanish word to English:\n*{first_spanish}*",
        parse_mode="Markdown"
    )

@router.message(PracticeStates.waiting_for_answer)
async def process_practice_answer(message: Message, state: FSMContext):
    data = await state.get_data()
    questions = data.get("questions")
    current_index = data.get("current_index")
    score = data.get("score")
    user_id = message.from_user.id
    
    word_id, spanish, correct_translation = questions[current_index]
    user_answer = message.text.strip().lower()
    correct_normalized = correct_translation.strip().lower()
    
    is_correct = user_answer == correct_normalized
    if is_correct:
        score += 1
        await message.answer("✅ Correct!")
    else:
        increment_mistake(word_id)
        await message.answer(f"❌ Incorrect. The correct translation was *{correct_translation}*.", parse_mode="Markdown")
        
    current_index += 1
    
    if current_index < len(questions):
        await state.update_data(current_index=current_index, score=score)
        _, next_spanish, _ = questions[current_index]
        await message.answer(
            f"Question {current_index + 1}/{len(questions)}\n\n"
            f"Translate this Spanish word to English:\n*{next_spanish}*",
            parse_mode="Markdown"
        )
    else:
        record_practice_session(user_id)
        await state.clear()
        await message.answer(
            f"🎉 *Practice Completed!*\n\n"
            f"Your score: *{score}/{len(questions)}* 🦊\n"
            f"🔥 Streak updated!",
            parse_mode="Markdown",
            reply_markup=get_main_keyboard()
        )

@router.message(F.text == "🤖 Suggest words")
async def cmd_suggest_words(message: Message, state: FSMContext):
    await state.clear()
    await state.set_state(SuggestWordsStates.waiting_for_topic)
    await message.answer(
        "🤖 *AI Vocabulary Suggestions*\n\n"
        "Please send me a topic you are interested in (e.g., _travel, food, sports, emotions, technology_):",
        parse_mode="Markdown"
    )

@router.message(SuggestWordsStates.waiting_for_topic)
async def process_topic(message: Message, state: FSMContext):
    topic = message.text.strip()
    if not GEMINI_API_KEY:
        await message.answer("Error: GEMINI_API_KEY is not configured in your .env file.", reply_markup=get_main_keyboard())
        await state.clear()
        return
    
    waiting_msg = await message.answer(f"🤖 Generating 5 Spanish words for topic: *{topic}*...", parse_mode="Markdown")
    
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            f"Suggest 5 common Spanish words related to the topic: '{topic}'. "
            "Format each word strictly on a new line as: Spanish word - English translation. "
            "Do not include numbering, bullet points, or any extra text."
        )
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        text = response.text.strip()
        lines = [line.strip() for line in text.split("\n") if "-" in line]
        
        words_list = []
        for line in lines[:5]:
            parts = line.split("-", 1)
            if len(parts) == 2:
                sp = parts[0].strip().lstrip("0123456789. ")
                tr = parts[1].strip()
                words_list.append((sp, tr))
                
        if not words_list:
            await waiting_msg.edit_text("Could not generate words for this topic. Please try another topic.", reply_markup=get_main_keyboard())
            await state.clear()
            return
            
        await state.update_data(suggested_words=words_list)
        
        inline_keyboard = []
        for idx, (sp, tr) in enumerate(words_list):
            inline_keyboard.append([
                InlineKeyboardButton(text=f"💾 Save: {sp} ({tr})", callback_data=f"sug_save_{idx}")
            ])
        inline_keyboard.append([
            InlineKeyboardButton(text="💾 Save All", callback_data="sug_save_all")
        ])
        
        markup = InlineKeyboardMarkup(inline_keyboard=inline_keyboard)
        await waiting_msg.edit_text(
            f"🤖 *Suggestions for '{topic}':*\nClick a word to save it to your vocabulary list:",
            parse_mode="Markdown",
            reply_markup=markup
        )
    except Exception as e:
        logging.error(f"Gemini API error: {e}")
        await waiting_msg.edit_text(f"❌ Error generating words from AI: {e}", reply_markup=get_main_keyboard())
        await state.clear()

@router.callback_query(F.data.startswith("sug_save_"))
async def process_suggest_save_callback(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    suggested_words = data.get("suggested_words", [])
    
    if callback.data == "sug_save_all":
        user_id = callback.from_user.id
        count = 0
        for sp, tr in suggested_words:
            add_word(user_id, sp, tr)
            count += 1
        await callback.message.edit_text(f"✅ Successfully saved all {count} words to your vocabulary list!", reply_markup=get_main_keyboard())
        await callback.answer("All words saved!")
        await state.clear()
        return
        
    try:
        idx = int(callback.data.split("_")[2])
        if idx < len(suggested_words):
            sp, tr = suggested_words[idx]
            user_id = callback.from_user.id
            add_word(user_id, sp, tr)
            
            reply_markup = callback.message.reply_markup
            for row in reply_markup.inline_keyboard:
                for button in row:
                    if button.callback_data == callback.data:
                        button.text = f"✅ Saved: {sp} ({tr})"
                        button.callback_data = "sug_saved_done"
            
            await callback.message.edit_reply_markup(reply_markup=reply_markup)
            await callback.answer(f"Saved: {sp} - {tr}")
    except Exception as e:
        logging.error(f"Save suggestion error: {e}")
        await callback.answer("Error saving word.", show_alert=True)

async def main():
    if not TOKEN:
        print("Error: BOT_TOKEN not found in .env file!")
        return
    
    init_db()
    bot = Bot(token=TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    
    print("Word Fox bot is starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
