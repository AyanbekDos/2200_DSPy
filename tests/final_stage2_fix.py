#!/usr/bin/env python3
"""
ФИНАЛЬНОЕ исправление Stage 2 с правильной загрузкой изображений
"""

import dspy
import json
import os
import re
from pathlib import Path
import base64

def load_env():
    """Загружает переменные из .env файла"""
    env_file = Path('.env')
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                if '=' in line and not line.startswith('#'):
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

def extract_json_from_response(response) -> str:
    if isinstance(response, list):
        response_str = ''.join(response)
    else:
        response_str = str(response)

    match = re.search(r'```json\s*(\{.*\}|\[.*\])\s*```', response_str, re.DOTALL)
    if match:
        return match.group(1)

    start_idx = response_str.find('{')
    end_idx = response_str.rfind('}') + 1
    if start_idx != -1 and end_idx != 0:
        return response_str[start_idx:end_idx]

    print(f"❌ JSON не найден: {response_str[:200]}...")
    return "{}"

def test_final_stage2():
    """Финальный тест Stage 2 с правильной обработкой изображений"""

    print("🚀 ФИНАЛЬНОЕ исправление Stage 2...")

    # Загружаем .env
    load_env()

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ GOOGLE_API_KEY не найден")
        return

    print(f"✅ API ключ найден: {api_key[:10]}...")

    # Настройка DSPy
    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=4000,
        temperature=0.1
    )

    # Загружаем PNG в base64
    with open('test_data/pages_png/page_062.png', 'rb') as f:
        image_data = f.read()
    image_base64 = base64.b64encode(image_data).decode('utf-8')

    print("✅ PNG изображение загружено")

    # ИСПРАВЛЕННЫЙ ПРОМПТ для Stage 2
    prompt = f"""
🚨 ЗАДАЧА: Создать ТОЧНЫЙ JSON-шаблон для извлечения данных

Ты видишь PNG изображение страницы технического каталога. Внимательно изучи ВСЕ элементы этой страницы и создай JSON-шаблон, который ТОЧНО отражает каждую таблицу, каждый заголовок, каждый элемент.

ИЗОБРАЖЕНИЕ (base64): data:image/png;base64,{image_base64}

🔍 ТРЕБОВАНИЯ:
1. Изучи изображение и найди ВСЕ таблицы на странице
2. Для КАЖДОЙ таблицы создай отдельную секцию в JSON
3. Используй ТОЧНЫЕ названия колонок из изображения
4. Включи ВСЕ строки таблиц (не только первую!)
5. Найди ВСЕ заголовки, описания, схемы
6. НЕ ВЫДУМЫВАЙ поля - только то, что видно на изображении

СОЗДАЙ JSON-КОНФИГУРАЦИЮ:
{{
    "extraction_config": {{
        "StandardProductPage_WithCuttingData": {{
            "pages": [62, 65, 66, 67, 68, 69, 70, 71, 72, 74],
            "prompt_for_flash": "Извлеки ВСЕ данные со страницы согласно JSON-шаблону. НЕ пропускай ни одной строки таблиц!",
            "json_template": {{
                // СЮДА ПОМЕСТИ ДЕТАЛЬНЫЙ ШАБЛОН НА ОСНОВЕ РЕАЛЬНОГО PNG ИЗОБРАЖЕНИЯ
                // Включи ВСЕ элементы, которые ты видишь на странице
                // Используй ТОЧНЫЕ названия колонок из таблиц
            }}
        }}
    }}
}}

ВЕРНИ ТОЛЬКО JSON!
"""

    print("🔄 Отправляю запрос к Gemini...")

    try:
        response = gemini_pro(prompt)
        json_str = extract_json_from_response(response)
        result = json.loads(json_str)

        print("\n" + "="*60)
        print("🎯 ИСПРАВЛЕННЫЙ JSON-ШАБЛОН STAGE 2")
        print("="*60)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print("\n" + "="*60)

        # Сохраняем результат
        with open('tests/final_stage2_result.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        print("✅ Результат сохранен в tests/final_stage2_result.json")

    except Exception as e:
        print(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    test_final_stage2()