from livekit.agents.llm import function_tool
from typing import Dict, Any, List
import json
import logging
import time # Добавлен, так как используется в create_new_ticket

logger = logging.getLogger("CustomTools")

# --- МОКОВЫЕ ДАННЫЕ (из вашего agent_handlers.py) ---
# В реальной системе это были бы вызовы API
STAFF_DB = {
    "0001": {"id" : "koldashev", "first_name":"Дмитрий"},
    "0002": {"id" : "kabargin", "first_name":"Андрей"},
    "0003": {"id" : "nata", "first_name":"Наталья"},
    "0004": {"id" : "xenia", "first_name":"Ксения"},
}

TICKET_DB = {
    "koldashev": [
        {"id": 101, "address": "ул. Гагарина, д. 5", "problem": "Нет интернета"},
        {"id": 102, "address": "пр. Ленина, д. 12", "problem": "Низкая скорость"},
    ],
    "kabargin": [
        {"id": 101, "address": "ул. Гагарина, д. 5", "problem": "Нет интернета"},
        {"id": 102, "address": "пр. Ленина, д. 12", "problem": "Низкая скорость"},
    ],
    "nata": [
        {"id": 201, "address": "ул. Мира, д. 7", "problem": "Повреждение кабеля"},
    ],
    "xenia": [ # Добавлен сотрудник xenia (без активных заявок)
        # Заявок нет - ожидаем ответ: "Активных заявок на исполнение не найдено."
    ],
}
# --- КОНЕЦ МОКОВЫХ ДАННЫХ ---


# 1. verify_employee_surname (ШАГ 1)
@function_tool(
    name="verify_employee_surname",
    description="Проверяет, существует ли сотрудник с указанным личным номером (ID).",
)
async def verify_employee_surname(personal_id: str) -> str:
    """
    Возвращает JSON-объект с результатом верификации.
    'employee_data' содержит 'id' и 'first_name' если сотрудник найден.
    """
    personal_id = personal_id.zfill(4) # Убедимся, что 4 символа
    
    if personal_id in STAFF_DB:
        data = STAFF_DB[personal_id]
        logger.info(f"Verified employee {personal_id}: {data['id']}")
        return json.dumps({
            "is_employee": True,
            "employee_data": data
        })
    else:
        logger.warning(f"Failed to verify employee: {personal_id}")
        return json.dumps({
            "is_employee": False,
            "error_message": "Сотрудник не найден."
        })


# 2. get_active_tickets (ШАГ 4A)
@function_tool(
    name="get_active_tickets",
    description="Возвращает список активных тикетов для сотрудника, используя его внутренний ID.",
)
async def get_active_tickets(employee_id: str) -> str:
    tickets = TICKET_DB.get(employee_id, [])
    
    result = {
        "employee_id": employee_id,
        "tickets": tickets
    }
    
    return json.dumps(result)


# 3. create_new_ticket (ШАГ 4B)
@function_tool(
    name="create_new_ticket",
    description="Создает новую заявку на ремонт. Требует номер лицевого счета (6 цифр), телефон и описание проблемы.",
)
async def create_new_ticket(account_number: str, phone: str, description: str) -> str:
    # Здесь была бы логика создания тикета. Мокаем ID.
    new_ticket_id = f"{int(time.time()) % 100000}"
    logger.info(f"New ticket created: {new_ticket_id}")
    return json.dumps({
        "status": "success",
        "new_ticket_id": new_ticket_id
    })


# 4. transfer_call (ШАГ 4C)
@function_tool(
    name="transfer_call",
    description="Переводит текущий звонок на указанный внутренний номер оператора. После вызова этого инструмента разговор считается завершенным.",
)
async def transfer_call(extension_number: str) -> str:
    """
    Сигнализирует основному обработчику о необходимости вызова LiveKit API для перевода звонка.
    """
    logger.info(f"Команда на перевод звонка на другой номер: {extension_number}.")
    # Возвращаем сигнал для gemini_tools.py
    return json.dumps({
        "status": "transfer_initiated",
        "extension_number": extension_number,
        "message": f"Перевод звонка на внутренний номер {extension_number} инициирован."
    })


# 5. end_conversation_tool
# Используется для завершения диалога согласно протоколу (ШАГ 2, 3, 4A, 4B)
@function_tool(
    name="end_conversation_tool",
    description="ОБЯЗАТЕЛЬНО вызывается для вежливого завершения разговора с сотрудником.",
)
async def end_conversation_tool() -> str:
    """
    Сигнализирует основному обработчику о необходимости вызова LiveKit API для завершения звонка.
    """
    logger.info("Посылаем команду на отключение от комнаты")
    # Возвращаем сигнал для gemini_tools.py
    return json.dumps({
        "status": "hangup_initiated",
        "message": "Разговор завершен по протоколу. Инициирован разрыв соединения."
    })

# Список всех тулзов для передачи в AgentSession
ALL_CUSTOM_TOOLS = [
    verify_employee_surname,
    end_conversation_tool,
    get_active_tickets,
    create_new_ticket,
    transfer_call,
]
