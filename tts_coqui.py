import torch
from TTS.tts.configs.xtts_config import XttsConfig
from TTS.tts.models.xtts import XttsAudioConfig
from TTS.config.shared_configs import BaseDatasetConfig
# Добавьте этот новый импорт
from TTS.tts.models.xtts import XttsArgs # Новый импорт для класса XttsArgs
from TTS.api import TTS

# Добавьте все четыре класса в список разрешенных глобальных объектов
torch.serialization.add_safe_globals([XttsConfig, XttsAudioConfig, BaseDatasetConfig, XttsArgs])

# Определяем устройство (CPU или GPU)
device = "cuda" if torch.cuda.is_available() else "cpu"

# Загружаем модель
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)

# Run TTS
# ❗ Since this model is multi-lingual voice cloning model, we must set the target speaker_wav and language
# Text to speech list of amplitude values as output
#wav = tts.tts(text="Александр Пушкин. Зимнее утро.", speaker_wav="/home/dexterius/Документы/dmitry_voice.wav", language="ru")
# Text to speech to a file
tts.tts_to_file(text="Запад после развала СССР неоднократно пытался перекроить Россию под себя, но Москва готова защищать свои интересы, заявил Путин. Ранее он говорил, что Запад «умело подносил фитиль» к распаду России", speaker_wav="/home/dexterius/Документы/dmitry_voice.wav", language="ru", file_path="/home/dexterius/Документы/output.wav")
