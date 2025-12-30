import torch
from transformers import AutoProcessor, AutoModelForImageTextToText

GEMMA_MODEL_ID = "google/gemma-3n-E2b-it"

processor = AutoProcessor.from_pretrained(GEMMA_MODEL_ID, device_map="cuda",)
#model = AutoModelForImageTextToText.from_pretrained(
#            GEMMA_MODEL_ID, torch_dtype='auto', device_map="cuda")

model = AutoModelForImageTextToText.from_pretrained(
    GEMMA_MODEL_ID,
    quantization_config=quant_config if torch.cuda.is_available() and 'bitsandbytes' in globals() else None, # Применяем квантование только если есть GPU и bitsandbytes
    torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float16, # Используем bfloat16 на GPU, иначе float32
    device_map="auto", # Автоматически распределяет модель по доступным устройствам (GPU/CPU)
)


messages = [
    {
        "role": "user",
        "content": [
            {"type": "audio", "audio": "http://localhost:8000/output_xenia.wav"},
            #{"type": "audio", "audio": "http://localhost:8000/dmitry_voice.wav"},
           # {"type": "audio", "audio": "http://localhost:8000/Xenia_voice.wav"},
            {"type": "text", "text": "Распознай текст до первой точки"},
        ]
    }
]

input_ids = processor.apply_chat_template(
        messages,
        add_generation_prompt=True,
        tokenize=True, return_dict=True,
        return_tensors="pt",
)
input_ids = input_ids.to(model.device, dtype=model.dtype)

outputs = model.generate(**input_ids, max_new_tokens=200, )

text = processor.batch_decode(
    outputs,
    skip_special_tokens=False,
    clean_up_tokenization_spaces=False
)
print(text[0])
