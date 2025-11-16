import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path

# Настройка кодировки для Windows консоли
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import FSInputFile
from aiogram.utils.token import TokenValidationError
from deep_translator import GoogleTranslator
from gtts import gTTS

try:
    from config import BOT_TOKEN
except ValueError as e:
    print(f"❌ Ошибка конфигурации: {e}")
    sys.exit(1)

# Инициализация бота и диспетчера
try:
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
except TokenValidationError:
    print("❌ Ошибка: Невалидный BOT_TOKEN!")
    print("Пожалуйста, проверьте токен в файле .env")
    print("Получить токен можно у @BotFather в Telegram")
    sys.exit(1)

# Создание папок для сохранения файлов
IMG_DIR = Path("img")
TALK_DIR = Path("talk")
IMG_DIR.mkdir(exist_ok=True)
TALK_DIR.mkdir(exist_ok=True)

# Словарь для хранения последних текстовых сообщений пользователей
last_messages = {}


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """
    Обработчик команды /start
    """
    await message.answer(
        "👋 Привет! Я бот для обработки мультимедиа сообщений.\n\n"
        "Я умею:\n"
        "📷 Сохранять все фото в папку img\n"
        "🎤 Преобразовывать текстовые сообщения в голосовые\n"
        "🌐 Переводить последнее сообщение на английский (/trn)"
    )


@dp.message(Command("trn"))
async def cmd_trn(message: types.Message):
    """
    Обработчик команды /trn - переводит последнее текстовое сообщение на английский
    """
    user_id = message.from_user.id
    
    if user_id not in last_messages:
        await message.answer("❌ У вас нет сохраненных текстовых сообщений для перевода.")
        return
    
    text_to_translate = last_messages[user_id]
    
    try:
        # Переводим текст на английский
        translator = GoogleTranslator(source='auto', target='en')
        translated_text = translator.translate(text_to_translate)
        
        await message.answer(f"🇬🇧 Перевод на английский:\n\n{translated_text}")
    except Exception as e:
        await message.answer(f"❌ Ошибка при переводе: {str(e)}")


@dp.message(lambda message: message.photo is not None)
async def handle_photo(message: types.Message):
    """
    Обработчик фото - сохраняет все фото в папку img
    """
    try:
        # Получаем фото с наилучшим качеством
        photo = message.photo[-1]
        
        # Скачиваем фото
        file_info = await bot.get_file(photo.file_id)
        file_path = file_info.file_path
        
        # Формируем имя файла: file_id + расширение
        file_extension = os.path.splitext(file_path)[1] or '.jpg'
        filename = f"{photo.file_id}{file_extension}"
        save_path = IMG_DIR / filename
        
        # Скачиваем и сохраняем файл
        await bot.download_file(file_path, save_path)
        
        await message.answer(f"✅ Фото сохранено: {filename}")
    except Exception as e:
        await message.answer(f"❌ Ошибка при сохранении фото: {str(e)}")


@dp.message(lambda message: message.text is not None and not message.text.startswith('/'))
async def handle_text(message: types.Message):
    """
    Обработчик текстовых сообщений - преобразует в голосовые и сохраняет
    """
    user_id = message.from_user.id
    text = message.text
    
    # Сохраняем последнее текстовое сообщение для команды /trn
    last_messages[user_id] = text
    
    try:
        # Формируем имя файла: id_отправителя_временная_метка.mp3
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{user_id}_{timestamp}.mp3"
        save_path = TALK_DIR / filename
        
        # Преобразуем текст в речь
        tts = gTTS(text=text, lang='ru', slow=False)
        tts.save(str(save_path))
        
        await message.answer(f"✅ Текст преобразован в голосовое сообщение: {filename}")
    except Exception as e:
        await message.answer(f"❌ Ошибка при преобразовании текста в речь: {str(e)}")


async def main():
    """
    Главная функция для запуска бота
    """
    print("🤖 Бот запущен...")
    await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен")
