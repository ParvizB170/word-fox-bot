# Word Fox 🦊

A Telegram bot built with Python and `aiogram 3` that helps you learn Spanish words!

## Features
- Add Spanish words and their translations.
- View your personal vocabulary list (with mistake counters).
- Delete words easily using interactive buttons.
- Add 15 common starter Spanish words with a single tap.
- **🎯 Smart Practice Mode:** Tests you on 5 words, prioritizing your most missed words first. Tracks mistakes per word and updates your daily streak upon completion.
- **👤 My Profile:** View your current daily practice streak and your top 3 hardest words.
- **🤖 Suggest Words:** Enter any topic and Google Gemini will suggest 5 common Spanish words with translations. Save individual words or all of them instantly!
- SQLite database storage per user.
- Secure configuration via `.env`.

---

## Steps to Run

### 1. Prerequisites
Make sure you have Python 3.10+ installed on your computer.

### 2. Clone or Open Project
Open the project folder in your terminal:
```bash
cd C:\Users\baxti\Desktop\word-fox-bot
```

### 3. Create a Virtual Environment (Recommended)
```bash
python -m venv venv
```
Activate the virtual environment:
- **Windows (Command Prompt):**
  ```cmd
  venv\Scripts\activate.bat
  ```
- **Windows (PowerShell):**
  ```powershell
  venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure Your Environment Variables
1. Create a bot via [@BotFather](https://t.me/BotFather) on Telegram and get your HTTP API Token.
2. Get your Gemini API Key from Google AI Studio.
3. Create a new file named `.env` in the project root directory and add your credentials:
   ```env
   BOT_TOKEN=your_telegram_bot_token_here
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-2.5-flash
   ```

### 6. Run the Bot
```bash
python bot.py
```

Open Telegram, search for your bot, and send `/start` to begin learning Spanish!
