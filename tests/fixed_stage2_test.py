#!/usr/bin/env python3
"""
ИСПРАВЛЕННЫЙ тест Stage 2 с новым детальным промптом
"""

import dspy
import json
import os
import re
from pathlib import Path
import logging
import base64

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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

    logger.error(f"JSON не найден: {response_str[:200]}...")
    return "{}"

def load_page_as_base64(page_file: str) -> str:
    try:
        with open(page_file, 'rb') as f:
            image_data = f.read()
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        return f"data:image/png;base64,{image_base64}"
    except Exception as e:
        logger.error(f"Ошибка загрузки {page_file}: {e}")
        return ""

def run_fixed_stage2_test():
    """Тестирует исправленный Stage 2 с детальным промптом"""

    logger.info("🚀 ИСПРАВЛЕННЫЙ тест Stage 2...")

    # Настройка DSPy
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.error("❌ GOOGLE_API_KEY не найден")
        return

    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=8192,
        temperature=0.1
    )
    dspy.settings.configure(lm=gemini_pro)

    # Загружаем PNG страницу 062
    page_file = 'test_data/pages_png/page_062.png'
    png_base64 = load_page_as_base64(page_file)
    if not png_base64:
        return

    logger.info("✅ PNG страница загружена")

    # НОВЫЙ ИСПРАВЛЕННЫЙ ПРОМПТ для Stage 2
    prompt = f"""
🚨 КРИТИЧЕСКАЯ ЗАДАЧА: Создать ТОЧНЫЙ JSON-шаблон для извлечения данных

Ты видишь PNG изображение технической страницы каталога. Твоя задача - создать JSON-шаблон, который АБСОЛЮТНО ТОЧНО отражает ВСЕ данные на этой странице.

🔍 ОБЯЗАТЕЛЬНЫЕ ПРАВИЛА:
1. Изучи изображение ВНИМАТЕЛЬНО - каждый заголовок, каждую таблицу, каждый элемент
2. Для КАЖДОЙ таблицы создай массив объектов, где ключи = точные названия колонок
3. Включи ВСЕ строки таблиц (не только первую!)
4. НЕ ВЫДУМЫВАЙ поля - только то, что реально видно
5. Используй точные названия колонок как ключи JSON

PNG ИЗОБРАЖЕНИЕ: {png_base64}

СОЗДАЙ JSON-КОНФИГУРАЦИЮ:
{{
    "extraction_config": {{
        "StandardProductPage_WithCuttingData": {{
            "pages": [62, 65, 66, 67, 68, 69, 70, 71, 72, 74],
            "prompt_for_flash": "Извлеки ВСЕ данные со страницы в точном соответствии с JSON-шаблоном. НЕ пропускай ни одной строки таблиц!",
            "json_template": {{
                // СЮДА ПОМЕСТИ ДЕТАЛЬНЫЙ ШАБЛОН ОСНОВАННЫЙ НА РЕАЛЬНОМ PNG
                // Включи ВСЕ элементы: заголовки, описания, таблицы (со ВСЕМИ строками), схемы
                // Используй РЕАЛЬНЫЕ названия колонок из изображения
            }}
        }}
    }}
}}

ВЕРНИ ТОЛЬКО JSON!
"""

    logger.info("🔄 Выполняю исправленный промпт...")

    try:
        response = gemini_pro(prompt)
        json_str = extract_json_from_response(response)
        result = json.loads(json_str)

        print("\n" + "="*60)
        print("🎯 ИСПРАВЛЕННЫЙ JSON-ШАБЛОН ОТ STAGE 2")
        print("="*60)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print("\n" + "="*60)

        logger.info("✅ Исправленный тест завершен!")

        # Сохраняем результат
        with open('tests/fixed_stage2_result.json', 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        logger.info("💾 Результат сохранен в tests/fixed_stage2_result.json")

    except Exception as e:
        logger.error(f"❌ Ошибка: {e}")

if __name__ == "__main__":
    run_fixed_stage2_test()