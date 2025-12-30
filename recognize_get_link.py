#!/usr/bin/env python3

from vosk import Model, KaldiRecognizer
import pyaudio
import json
import os
import time
import requests # Импортируем библиотеку requests

# Отключаем логи Vosk, чтобы не засорять вывод (если нужно)
# from vosk import set_log_level
# set_log_level(-1)

# Укажите путь к вашей модели Vosk
# Предполагается, что папка 'model' находится в той же директории, что и скрипт
MODEL_PATH = "model/ru"

# Настройки для обнаружения пауз
PAUSE_THRESHOLD = 1.5  # Секунды - сколько тишины считать паузой для завершения фразы
LAST_AUDIO_TIME = time.time() # Время последнего получения аудиоданных

# Настройки для HTTP-запроса
HTTP_ENDPOINT = "http://localhost:8080/orchestrate" # !!! ЗАМЕНИТЕ НА ВАШ АДРЕС API !!!
AUDIO_LINKS = [] # Список для хранения ссылок на аудиофайлы

# Проверка наличия модели
if not os.path.exists(MODEL_PATH):
    print(f"Ошибка: Модель не найдена по пути '{MODEL_PATH}'")
    print("Пожалуйста, скачайте модель с https://alphacephei.com/vosk/models и распакуйте ее в папку 'model' рядом со скриптом.")
    exit(1)

# Инициализация модели Vosk
model = Model(MODEL_PATH)
recognizer = KaldiRecognizer(model, 16000) # 16000 - это частота дискретизации аудио (Гц)

# Настройка PyAudio для захвата звука с микрофона
p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8000) # Размер буфера, можно настроить

print("Начинаю прослушивание. Говорите в микрофон. Нажмите Ctrl+C для выхода.")

accumulated_phrases = [] # Список для накопленных фраз
current_partial_text = "" # Для хранения текущей частичной фразы

def send_text_and_get_audio_link(text_to_send):
    """
    Отправляет текст на HTTP-эндпоинт и возвращает ссылку на аудиофайл.
    """
    if not text_to_send:
        return None

    print(f"Отправка запроса с текстом: '{text_to_send}'")
    try:
        response = requests.post(HTTP_ENDPOINT, json={'text': text_to_send})
        response.raise_for_status() # Вызывает исключение для ошибок HTTP (4xx или 5xx)
        
        data = response.json()
        audio_link = data.get('output_audio') # Предполагаем, что API возвращает ключ 'audio_url'
        if audio_link:
            print(f"Получена ссылка на аудио: {audio_link}")
            return audio_link
        else:
            print("Ошибка: В ответе API не найдена ссылка на аудио ('audio_url').")
            return None
    except requests.exceptions.RequestException as e:
        print(f"Ошибка при выполнении HTTP-запроса: {e}")
        return None

try:
    while True:
        data = stream.read(4000, exception_on_overflow=False)
        
        if len(data) > 0:
            LAST_AUDIO_TIME = time.time()
            
        if len(data) == 0:
            if time.time() - LAST_AUDIO_TIME > PAUSE_THRESHOLD:
                if current_partial_text:
                    print(f"Обнаружена долгая пауза. Завершение фразы: {current_partial_text}")
                    accumulated_phrases.append(current_partial_text)
                    
                    # Отправляем последнюю фразу и сохраняем ссылку
                    if accumulated_phrases:
                        last_phrase = accumulated_phrases[-1]
                        link = send_text_and_get_audio_link(last_phrase)
                        if link:
                            AUDIO_LINKS.append(link)
                    
                    current_partial_text = "" # Сбрасываем частичную фразу
                    
                    print("\n--- Все накопленные фразы ---")
                    for i, phrase in enumerate(accumulated_phrases):
                        print(f"{i+1}. {phrase}")
                    print("-----------------------------\n")
                    
                    print("\n--- Ссылки на аудио ---")
                    for i, link in enumerate(AUDIO_LINKS):
                        print(f"{i+1}. {link}")
                    print("---------------------------\n")
                    
                    # Очищаем только накопленные фразы для новой "порции"
                    accumulated_phrases = [] 
            continue

        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            if result['text']:
                print("Вы сказали (окончательно):", result['text'])
                accumulated_phrases.append(result['text'])
                
                # Отправляем последнюю фразу и сохраняем ссылку
                if accumulated_phrases:
                    last_phrase = accumulated_phrases[-1]
                    link = send_text_and_get_audio_link(last_phrase)
                    if link:
                        AUDIO_LINKS.append(link)

                current_partial_text = "" # Сбрасываем частичную фразу после получения окончательной

                print("\n--- Все накопленные фразы ---")
                for i, phrase in enumerate(accumulated_phrases):
                    print(f"{i+1}. {phrase}")
                print("-----------------------------\n")
                
                print("\n--- Ссылки на аудио ---")
                for i, link in enumerate(AUDIO_LINKS):
                    print(f"{i+1}. {link}")
                print("---------------------------\n")

                # Очищаем только накопленные фразы для новой "порции"
                accumulated_phrases = []

        else:
            partial_result = json.loads(recognizer.PartialResult())
            if partial_result['partial']:
                current_partial_text = partial_result['partial']
                # print("Частично:", current_partial_text)

except KeyboardInterrupt:
    print("\nПрослушивание остановлено.")
finally:
    stream.stop_stream()
    stream.close()
    p.terminate()
    print("Ресурсы освобождены.")
