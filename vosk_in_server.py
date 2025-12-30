# данные сервер транслирует в VOSK стрим аудиопотока передаваемого клиентом
# создать профиль шума: sox -t coreaudio "Microsoft® LifeCam HD-3000" -r 48000 -c 1 -b 16 -e signed-integer -t raw - trim 0 5 > noise.raw
# sox -t raw -r 48000 -c 1 -b 16 -e signed-integer noise.raw -n noiseprof noise.prof
# запустить прослушивание
# sox -t coreaudio "Microsoft® LifeCam HD-3000" -r 48000 -c 1 -b 16 -e signed-integer -t raw - | sox -t raw -r 48000 -c 1 -b 16 -e signed-integer - -t raw - rate 16000 | nc 192.168.1.103 12345
import socket
from vosk import Model, KaldiRecognizer
import json
import time
import audioop

# Настройки сервера
HOST = '0.0.0.0'
PORT = 12345

# Настройки Vosk
# Укажите путь к папке с вашей моделью
MODEL_PATH = "model/ru"
model = Model(MODEL_PATH)
# rate 16000 - частота дискретизации, которую мы установили в sox.
# ВАЖНО: убедитесь, что эта частота соответствует той, что вы отправляете
recognizer = KaldiRecognizer(model, 16000)

print("Загрузка модели Vosk завершена.")

# Создаем сокет
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind((HOST, PORT))
    s.listen()
    print(f"Сервер слушает на порту {PORT}...")

    conn, addr = s.accept()
    
    # Порог громкости для определения речи
    #Если распознавание пропускает тихие слова, попробуйте уменьшить SPEECH_THRESHOLD до 700 или 500.
    SPEECH_THRESHOLD = 700

    last_speech_time = time.time()
    PAUSE_THRESHOLD = 1.0
    
    with conn:
        print(f"Подключился клиент с адресом: {addr}")

        while True:
            # Принимаем данные
            data = conn.recv(1024)
            if not data:
                break
            
            # Проверка уровня громкости (амплитуды)
            amplitude = audioop.rms(data, 2)  # 2 - это размер сэмпла в байтах (16 бит)

            if amplitude > SPEECH_THRESHOLD:
                last_speech_time = time.time()
        
            # Обрабатываем данные с помощью Vosk
            if recognizer.AcceptWaveform(data):
                result = json.loads(recognizer.Result())
                if result['text']:
                    print(f"Распознанный текст: {result['text']}")
            else:
                # Если тишина, проверяем таймаут
                if time.time() - last_speech_time > PAUSE_THRESHOLD:
                    # Получаем окончательный результат, если была пауза
                    final_result = json.loads(recognizer.FinalResult())
                    if final_result['text']:
                        print(f"Конечный результат (по таймауту): {final_result['text']}")
                        # Сброс распознавателя для новой фразы
                        recognizer.Reset()
                        last_speech_time = time.time()
                else:
                    #partial = json.loads(recognizer.PartialResult())
                    #print(f"Промежуточный результат: {partial['partial']}")
                    pass

        # Получаем оставшийся текст после окончания потока
        result = json.loads(recognizer.FinalResult())
        if result['text']:
            print(f"Конечный результат: {result['text']}")

print("Соединение закрыто.")
