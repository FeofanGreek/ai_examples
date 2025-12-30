#!/usr/bin/env python3

from vosk import Model, KaldiRecognizer
import pyaudio
import json
import os

# Отключаем логи Vosk, чтобы не засорять вывод
#set_log_level(-1)

# Укажите путь к вашей модели Vosk
# Предполагается, что папка 'model' находится в той же директории, что и скрипт
MODEL_PATH = "model/ru"

# Проверка наличия модели
if not os.path.exists(MODEL_PATH):
    print(f"Ошибка: Модель не найдена по пути '{MODEL_PATH}'")
    print("Пожалуйста, скачайте модель с https://alphacephei.com/vosk/models и распакуйте ее в папку 'model' рядом со скриптом.")
    exit(1)

# Инициализация модели Vosk
model = Model(MODEL_PATH)
recognizer = KaldiRecognizer(model, 16000) # 16000 - это частота дискретизации аудио (Гц)

# Настройка PyAudio для захвата звука с микрофона
# Убедитесь, что ваш микрофон работает и выбран правильный аудио-вход
p = pyaudio.PyAudio()
stream = p.open(format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=8000) # Размер буфера, можно настроить

print("Начинаю прослушивание. Говорите в микрофон. Нажмите Ctrl+C для выхода.")

try:
    while True:
        data = stream.read(4000) # Читаем данные из потока. 4000 - количество фреймов.
        if len(data) == 0:
            break # Если данных нет, прерываем
        if recognizer.AcceptWaveform(data):
            result = json.loads(recognizer.Result())
            if result['text']:
                print("Вы сказали:", result['text'])
        else:
            partial_result = json.loads(recognizer.PartialResult())
            if partial_result['partial']:
                print("Частично:", partial_result['partial'])
except KeyboardInterrupt:
    print("\nПрослушивание остановлено.")
finally:
    stream.stop_stream()
    stream.close()
    p.terminate()
    print("Ресурсы освобождены.")
