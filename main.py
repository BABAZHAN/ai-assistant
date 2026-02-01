import os
import subprocess
import webbrowser
import requests
import sounddevice as sd
import vosk
import json
import time
import keyboard
import threading
import asyncio
import edge_tts
import pygame
import tempfile
from difflib import SequenceMatcher

# ====== Настройки ======
FS = 16000
MODEL_PATH = "vosk-model-small-ru-0.22"
VOICE = "ru-RU-SvetlanaNeural"

# ====== Инициализация ======
print("🧠 Загружаю модель Vosk...")
model = vosk.Model(MODEL_PATH)
print("✅ Модель загружена")
pygame.mixer.init()

# ====== Глобальные флаги ======
recording = []
is_recording = False
is_processing = False


# ====== Callback для микрофона ======
def audio_callback(indata, frames, time_info, status):
    global recording
    if is_recording:
        recording.append(bytes(indata))


stream = sd.InputStream(
    samplerate=FS,
    channels=1,
    dtype="int16",
    callback=audio_callback
)
stream.start()


# ====== Загрузка программ из JSON ======
def load_apps():
    try:
        with open("apps.json", "r", encoding="utf-8") as f:
            return json.load(f).get("programs", {})
    except FileNotFoundError:
        print("⚠️ apps.json не найден — создаю шаблон")
        template = {
            "programs": {
                "дискорд": {
                    "path": "C:/Users/Acer/AppData/Local/Discord/Update.exe",
                    "args": ["--processStart", "Discord.exe"],
                    "aliases": ["диск", "дис", "дескорд", "деск"]
                },
                "браузер": {
                    "path": "C:/Users/Acer/AppData/Local/Yandex/YandexBrowser/Application/browser.exe",
                    "aliases": ["яндекс", "интернет", "сайт"]
                }
            }
        }
        with open("apps.json", "w", encoding="utf-8") as f:
            json.dump(template, f, indent=2, ensure_ascii=False)
        return template["programs"]
    except Exception as e:
        print(f"⚠️ Ошибка загрузки apps.json: {e}")
        return {}


APPS = load_apps()


# ====== Нечёткий поиск программы ======
def find_program(cmd):
    """Ищет программу по ключевым словам и алиасам"""
    # Извлекаем название после триггера
    for trigger in ["открой", "запусти", "включи", "запуск"]:
        if trigger in cmd:
            prog_name = cmd.replace(trigger, "").strip()
            break
    else:
        prog_name = cmd

    # Проверяем точное совпадение
    if prog_name in APPS:
        return prog_name, APPS[prog_name]

    # Проверяем алиасы
    for name, config in APPS.items():
        for alias in config.get("aliases", []):
            if alias in prog_name or prog_name in alias:
                return name, config

    # Нечёткое сравнение
    for name, config in APPS.items():
        if SequenceMatcher(None, prog_name, name).ratio() > 0.6:
            return name, config
        for alias in config.get("aliases", []):
            if SequenceMatcher(None, prog_name, alias).ratio() > 0.6:
                return name, config

    return None, None


# ====== Голосовой ответ (ФИКС ПЕРМИШЕНА + АСИНХРОННОСТИ) ======
async def speak_async(text):
    global is_processing
    is_processing = True

    try:
        # Временный файл чтобы избежать блокировки
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            audio_fname = tmp.name

        # Освобождаем предыдущий файл
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
            await asyncio.sleep(0.1)

        # Генерируем речь
        communicate = edge_tts.Communicate(text, VOICE)
        await communicate.save(audio_fname)

        # Воспроизводим
        pygame.mixer.music.load(audio_fname)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            await asyncio.sleep(0.1)

        # Очищаем
        pygame.mixer.music.unload()
        await asyncio.sleep(0.1)
        try:
            os.unlink(audio_fname)
        except:
            pass

    except Exception as e:
        print(f"⚠️ Ошибка воспроизведения: {e}")
    finally:
        is_processing = False
        status("ready")


def speak(text):
    print(f"🧠 Ассистент: {text}")
    log(f"🤖 {text}")  # ← ОТВЕТ В ЛОГ!

    # Запускаем в отдельном потоке с собственным event loop
    def run_speak():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(speak_async(text))
        finally:
            loop.close()

    threading.Thread(target=run_speak, daemon=True).start()


# ====== Запрос к Ollama (ФИКС ПРОБЕЛОВ В КЛЮЧАХ!) ======
def ask_llama(prompt):
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3:8b-instruct-q6_K",
                "prompt": f"Ответь кратко и по делу на русском языке: {prompt}",
                "stream": False,
                "options": {"temperature": 0.7}
            },
            timeout=15
        )
        if response.status_code == 200:
            return response.json().get("response", "Не могу ответить.")
        else:
            return "Ошибка AI."
    except requests.exceptions.ConnectionError:
        return "Ollama не запущен."
    except Exception as e:
        return f"Ошибка: {str(e)[:50]}"


# ====== CALLBACK ДЛЯ GUI ======
on_log = None
on_status = None


def set_callbacks(log_cb, status_cb):
    global on_log, on_status
    on_log = log_cb
    on_status = status_cb


def log(text):
    if on_log:
        on_log(text)


def status(mode):
    if on_status:
        on_status(mode)


# ====== ЗАПИСЬ ПО УДЕРЖАНИЮ ПРАВОГО ШИФТА ======
def handle_shift_press(e):
    global is_recording, recording, is_processing
    if not is_recording and not is_processing:
        recording = []
        is_recording = True
        status("listening")


def handle_shift_release(e):
    global is_recording
    if is_recording:
        is_recording = False
        process_recording()


# Регистрируем обработчики шифта
keyboard.on_press_key("right shift", handle_shift_press)
keyboard.on_release_key("right shift", handle_shift_release)


def process_recording():
    global is_processing
    if is_processing:
        return

    is_processing = True
    status("thinking")

    try:
        if not recording:
            speak("Ничего не сказано")
            return

        audio = b"".join(recording)
        rec = vosk.KaldiRecognizer(model, FS)
        rec.AcceptWaveform(audio)
        result = json.loads(rec.Result())
        text = result.get("text", "").strip()

        if text:
            log(f"👤 {text}")
            handle_command(text.lower())
        else:
            speak("Не расслышал")
    except Exception as e:
        print(f"⚠️ Ошибка распознавания: {e}")
        speak("Ошибка распознавания")
    finally:
        is_processing = False
        status("ready")


# ====== Команды ======
def handle_command(cmd):
    try:
        # === Открытие программ ===
        if any(trigger in cmd for trigger in ["открой", "запусти", "включи", "запуск"]):
            name, config = find_program(cmd)
            if config:
                speak(f"Запускаю {name}")
                try:
                    if config.get("type") == "uri":
                        webbrowser.open(config["uri"])
                    else:
                        args = config.get("args", [])
                        if args:
                            subprocess.Popen([config["path"]] + args)
                        else:
                            subprocess.Popen([config["path"]])
                except Exception as e:
                    speak(f"Не удалось запустить {name}")
                    print(f"Ошибка запуска: {e}")
            else:
                speak("Программа не найдена. Скажите «открой дискорд» или «открой браузер»")

        # === Приветствие ===
        elif "привет" in cmd or "здравствуй" in cmd:
            speak("Привет! Чем могу помочь?")

        # === Поиск ===
        elif "найди" in cmd:
            query = cmd.replace("найди", "").strip()
            if query:
                speak(f"Ищу: {query}")
                from urllib.parse import quote
                webbrowser.open(f"https://yandex.ru/search/?text={quote(query)}")
            else:
                speak("Что искать?")

        # === Время ===
        elif "время" in cmd:
            from datetime import datetime
            speak(f"Сейчас {datetime.now().strftime('%H:%M')}")

        # === AI-запросы ===
        elif any(kw in cmd for kw in ["объясни", "что такое", "как сделать", "как работает", "почему"]):
            speak("Думаю...")
            answer = ask_llama(cmd)
            if len(answer) > 300:
                answer = answer[:300] + "..."
            speak(answer)

        # === Выход ===
        elif "пока" in cmd or "выход" in cmd:
            speak("До встречи!")
            exit(0)

        # === Неизвестная команда ===
        else:
            speak("Команда не распознана. Скажите «открой [программа]» или «найди [запрос]»")

    except Exception as e:
        print(f"⚠️ Ошибка команды: {e}")
        speak("Ошибка выполнения команды")
    finally:
        global is_processing
        is_processing = False
        status("ready")


# ====== СТАРТ ======
print("✅ Ассистент готов. Удерживайте ПРАВЫЙ ШИФТ для записи.")
status("ready")