#!/usr/bin/env python3
"""
ПРАВИЛЬНАЯ реализация Stage 2 с dspy.Image для мультимодальности
"""

import dspy
import json
import os
import re
from pathlib import Path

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

# DSPy сигнатура для анализа изображения каталога
class CatalogPageAnalysis(dspy.Signature):
    """Проанализируй страницу технического каталога и создай детальный JSON-шаблон для извлечения данных"""

    page_image: dspy.Image = dspy.InputField(desc="PNG изображение страницы каталога")

    json_template: str = dspy.OutputField(desc="""Создай ТОЧНЫЙ JSON-шаблон для извлечения ВСЕХ данных со страницы.

🔍 ТРЕБОВАНИЯ:
1. Изучи изображение и найди ВСЕ таблицы, заголовки, описания
2. Для КАЖДОЙ таблицы создай отдельную секцию с точными названиями колонок
3. Включи ВСЕ строки таблиц (не только первую!)
4. НЕ ВЫДУМЫВАЙ поля - только то, что видно на изображении
5. Используй точные названия колонок из таблиц

Верни JSON в формате:
{
    "extraction_config": {
        "StandardProductPage_WithCuttingData": {
            "pages": [62, 65, 66, 67, 68, 69, 70, 71, 72, 74],
            "prompt_for_flash": "Извлеки ВСЕ данные со страницы согласно JSON-шаблону",
            "json_template": {
                // ДЕТАЛЬНЫЙ шаблон на основе реального изображения
            }
        }
    }
}""")

def test_correct_multimodal_stage2():
    """Правильный тест Stage 2 с dspy.Image"""

    print("🚀 ПРАВИЛЬНАЯ реализация Stage 2 с dspy.Image...")

    # Загружаем .env
    load_env()

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ GOOGLE_API_KEY не найден")
        return

    print(f"✅ API ключ найден: {api_key[:10]}...")

    # Настройка мультимодального DSPy
    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=4000,
        temperature=0.1
    )
    dspy.configure(lm=gemini_pro)

    # Создаем анализатор
    analyzer = dspy.Predict(CatalogPageAnalysis)

    # Загружаем изображение через dspy.Image
    img = dspy.Image.from_file('test_data/pages_png/page_062.png')
    print("✅ PNG изображение загружено через dspy.Image")

    print("🔄 Анализируем изображение с помощью Gemini...")

    try:
        # Вызываем анализ с правильной мультимодальностью
        result = analyzer(page_image=img)

        print(f"📝 Сырой ответ: {result.json_template[:200]}...")

        # Извлекаем JSON
        json_str = extract_json_from_response(result.json_template)
        parsed_result = json.loads(json_str)

        print("\n" + "="*60)
        print("🎯 ПРАВИЛЬНЫЙ JSON-ШАБЛОН STAGE 2 (dspy.Image)")
        print("="*60)
        print(json.dumps(parsed_result, ensure_ascii=False, indent=2))
        print("\n" + "="*60)

        # Сохраняем результат
        with open('tests/correct_stage2_result.json', 'w', encoding='utf-8') as f:
            json.dump(parsed_result, f, ensure_ascii=False, indent=2)

        print("✅ Результат сохранен в tests/correct_stage2_result.json")
        return parsed_result

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_correct_multimodal_stage2()