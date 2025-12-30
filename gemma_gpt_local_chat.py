import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from PIL import Image # Только если планируете работать с изображениями
import os

torch.set_float32_matmul_precision('high')

# --- 0. Настройка токена Hugging Face (если не сделали это через login() или HF_TOKEN) ---
# Если вы уже запустили huggingface_hub.login() или установили HF_TOKEN, этот шаг можно пропустить.
# from huggingface_hub import login
# login() # Вас попросят ввести токен в консоли

# --- 1. Выбор модели Gemma 3 ---
# Доступные варианты (проверьте Hugging Face для самых актуальных):
# - google/gemma-3-27b (только текст)
# - google/gemma-3-27b-it (только текст, instruction-tuned)
# - google/gemma-3-27b-pt (только текст, pre-trained)
# - google/gemma-3-2b-it (меньшая модель, instruction-tuned)
# - google/gemma-3-12b-it (средняя модель, instruction-tuned)
# - google/gemma-3-12b (базовая, только текст)
#
# Для мультимодальных моделей (с поддержкой изображений), вам понадобится специфичный класс.
# На момент написания, Google не выпускал Gemma 3 с явной мультимодальной поддержкой в названии,
# но будущие версии могут иметь что-то вроде 'gemma-3-vision' или аналогичное.
# Для демонстрации мы будем использовать текстовую модель.
# model_id = "google/gemma-3-27b-it" # Выберите желаемую модель
model_id = "google/gemma-3n-e2b-it"

# --- 2. Настройка квантования (для экономии GPU памяти) ---
# ЭТО ОЧЕНЬ ВАЖНО, ЕСЛИ У ВАС ОГРАНИЧЕННАЯ GPU ПАМЯТЬ!
# Если у вас нет GPU, или вы не можете установить bitsandbytes,
# просто закомментируйте или удалите блок quant_config.
quant_config = BitsAndBytesConfig(
    load_in_4bit=True,                 # Загрузить модель в 4-битном режиме
    bnb_4bit_quant_type="nf4",         # Тип квантования
    bnb_4bit_compute_dtype=torch.bfloat16, # Используйте bfloat16 для вычислений (лучше, если GPU поддерживает)
    bnb_4bit_use_double_quant=True,    # Использовать двойное квантование для еще большей экономии
)

# --- 3. Загрузка токенизатора и модели ---
print(f"Загрузка токенизатора для {model_id}...")
tokenizer = AutoTokenizer.from_pretrained(model_id)

print(f"Загрузка модели {model_id}...")
model = AutoModelForCausalLM.from_pretrained(
    model_id,
    quantization_config=quant_config if torch.cuda.is_available() and 'bitsandbytes' in globals() else None, # Применяем квантование только если есть GPU и bitsandbytes
    torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float16, # Используем bfloat16 на GPU, иначе float32
    device_map="auto", # Автоматически распределяет модель по доступным устройствам (GPU/CPU)
)
print("Модель загружена.")

# --- 4. Проверка, на каком устройстве загружена модель ---
print(f"Модель загружена на: {model.device}")

# --- 5. Генерация текста ---
def generate_text(prompt, max_new_tokens=200):
    print(f"\nГенерация ответа на запрос: '{prompt}'")
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device) # Перемещаем ввод на то же устройство, что и модель
    outputs = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=True, top_k=50, top_p=0.95, temperature=0.7)
    generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
    print("Сгенерированный текст:")
    print(generated_text)
    return generated_text

# --- Изменения начинаются здесь ---

# --- 5.1. Цикл для ввода с клавиатуры ---
print("\n--- Режим интерактивной генерации ---")
print("Введите ваш запрос. Введите 'выход' для завершения.")

while True:
    user_input = input("Ваш запрос: ")
    if user_input.lower() == 'выход':
        break
    generate_text(user_input)

# --- 6. Пример для мультимодальных моделей (если модель поддерживает) ---
# ВНИМАНИЕ: Для Gemma 3, вам может понадобиться специализированная версия модели,
# например, `Gemma3ForConditionalGeneration` и/или `AutoProcessor`
# для обработки изображений. Этот раздел является ПРИМЕРОМ и может не работать
# напрямую с текущими текстовыми версиями Gemma 3 без адаптации.
# Если у вас есть мультимодальная модель, она, вероятно, будет иметь `AutoProcessor`
# для обработки изображения и текста вместе.

# from transformers import AutoProcessor
#
# def generate_from_image_and_text(image_path, text_prompt, max_new_tokens=200):
#     if not os.path.exists(image_path):
#         print(f"Ошибка: Файл изображения не найден по пути: {image_path}")
#         return
#
#     try:
#         image = Image.open(image_path).convert("RGB")
#     except Exception as e:
#         print(f"Ошибка при загрузке изображения: {e}")
#         return
#
#     # Для мультимодальных моделей используйте AutoProcessor
#     # processor = AutoProcessor.from_pretrained(model_id)
#     #
#     # # Подготовьте ввод для модели
#     # inputs = processor(images=image, text=text_prompt, return_tensors="pt").to(model.device)
#     #
#     # # Генерация
#     # outputs = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=True)
#     # generated_text = tokenizer.decode(outputs[0], skip_special_tokens=True)
#     # print(f"\nСгенерированный текст (по изображению и тексту):")
#     # print(generated_text)
#     print("\nМультимодальная генерация не активирована, так как это текстовая модель Gemma 3.")
#     print("Для мультимодальных моделей требуется специализированный класс модели и процессор.")
#
# # Создайте файл 'sample_image.jpg' для тестирования, если вы хотите попробовать мультимодальный режим
# # generate_from_image_and_text("sample_image.jpg", "Опиши, что происходит на этой картинке.")

print("\nЗавершено.")
