#!/usr/bin/env python3

from vosk import Model, KaldiRecognizer
import pyaudio
import json
import os
import time # Import time module for pause detection

# Отключаем логи Vosk, чтобы не засорять вывод (если нужно)
# from vosk import set_log_level
# set_log_level(-1)

# Укажите путь к вашей модели Vosk
# Предполагается, что папка 'model' находится в той же директории, что и скрипт
MODEL_PATH = "model/ru"

# Настройки для обнаружения пауз
PAUSE_THRESHOLD = 1.5  # Секунды - сколько тишины считать паузой для завершения фразы
LAST_AUDIO_TIME = time.time() # Время последнего получения аудиоданных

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

try:
    while True:
        data = stream.read(4000, exception_on_overflow=False) # Читаем данные из потока.
        
        # Обновляем время последнего получения аудиоданных, если данные не пустые (т.е. что-то говорим)
        if len(data) > 0:
            LAST_AUDIO_TIME = time.time()
            
        if len(data) == 0:
            # Если данных нет, проверяем на паузу
            if time.time() - LAST_AUDIO_TIME > PAUSE_THRESHOLD:
                if current_partial_text:
                    print(f"Обнаружена долгая пауза. Завершение фразы: {current_partial_text}")
                    accumulated_phrases.append(current_partial_text)
                    current_partial_text = ""
                    print("\n--- Все накопленные фразы ---")
                    for i, phrase in enumerate(accumulated_phrases):
                        print(f"{i+1}. {phrase}")
                    print("-----------------------------\n")
                    accumulated_phrases = [] # Очищаем список после вывода
            continue # Продолжаем цикл, ожидая новых данных

        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            if result['text']:
                print("Вы сказали (окончательно):", result['text'])
                accumulated_phrases.append(result['text'])
                current_partial_text = "" # Сбрасываем частичную фразу после получения окончательной

                # Когда Vosk дает окончательный результат, это считается завершением предложения/высказывания
                print("\n--- Все накопленные фразы ---")
                for i, phrase in enumerate(accumulated_phrases):
                    print(f"{i+1}. {phrase}")
                print("-----------------------------\n")
                accumulated_phrases = [] # Очищаем список после вывода

        else:
            partial_result = json.loads(recognizer.PartialResult())
            if partial_result['partial']:
                current_partial_text = partial_result['partial']
                # print("Частично:", current_partial_text) # Раскомментируйте, если хотите видеть частичные результаты в реальном времени

except KeyboardInterrupt:
    print("\nПрослушивание остановлено.")
finally:
    stream.stop_stream()
    stream.close()
    p.terminate()
    print("Ресурсы освобождены.")