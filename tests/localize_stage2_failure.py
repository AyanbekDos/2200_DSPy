
"""
Isolates and reproduces the failure in Stage 2, where the json_template
is generated incorrectly (it's too specific, not a generic template).
"""
import dspy
import json
import os
import re
from pathlib import Path
import logging
from typing import Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Copied from src/dspy_modules.py for isolation ---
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
    logger.error(f"JSON not found in response: {response_str[:200]}...")
    return "{}"

def load_page_description(page_file: str) -> str:
    import base64
    try:
        with open(page_file, 'rb') as f:
            image_data = f.read()
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        return f"data:image/png;base64,{image_base64}"
    except Exception as e:
        logger.warning(f"Could not load PNG {page_file}: {e}")
        return ""
# --- End of copied functions ---

def run_stage2_test():
    """Runs only Stage 2 to demonstrate the template generation issue."""
    logger.info("🚀 Localizing Stage 2 Failure...")

    # 1. Configure DSPy
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.error("❌ GOOGLE_API_KEY environment variable not set.")
        return
    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=8192,
        temperature=0.1
    )
    dspy.settings.configure(lm=gemini_pro)
    logger.info("✅ DSPy LM configured.")

    # 2. Hard-code the inputs for Stage 2
    logger.info("📋 Preparing hard-coded inputs for Stage 2.")
    
    # This is the output Stage 1 would produce for our target category
    structural_map = {
        "page_categories": {
            "StandardProductPage_WithCuttingData": {
                "pages": [62, 65, 66, 67, 68, 69, 70, 71, 72, 74],
                "description": "Standard product pages that include a primary product table and a secondary cutting data table.",
                "anomalies": []
            }
        }
    }

    # Load the single representative PNG for the target category
    rep_page_num = 62
    page_file = f'test_data/pages_png/page_{rep_page_num:03d}.png'
    png_data = load_page_description(page_file)
    if not png_data:
        return

    sample_pages_info = f"\nКАТЕГОРИЯ: StandardProductPage_WithCuttingData\nРЕПРЕЗЕНТАТИВНАЯ СТРАНИЦА: {rep_page_num}\nPNG ДАННЫЕ: {png_data[:100]}...\n"

    # 3. Define the problematic prompt for Stage 2
    prompt = f"""
Ты AI-архитектор шаблонов данных. Твоя задача — посмотреть на PNG-изображение страницы и создать JSON-шаблон, который ТОЧНО СООТВЕТСТВУЕТ ДАННЫМ НА ЭТОЙ СТРАНИЦЕ.

🚨 КРИТИЧЕСКИ ВАЖНЫЕ ПРАВИЛА:
- **НЕ ПРИДУМЫВАЙ** поля, которых нет на изображении.
- Каждый ключ в JSON должен соответствовать тексту, заголовку или колонке в таблице на картинке.
- Структура JSON должна отражать визуальную иерархию страницы.
- Если видишь таблицу с артикулами, создай массив объектов `products`, где ключи объекта - это названия колонок.
- Все ключи должны быть в формате `snake_case`.
- ВАЖНО: Посмотри на другие категории и постарайся сделать ключи и структуру похожими, где это уместно (например, `products` должны иметь одинаковую структуру во всех категориях).

СТРУКТУРНАЯ КАРТА:
{json.dumps(structural_map, ensure_ascii=False, indent=2)}

ПРИМЕРЫ СТРАНИЦ (PNG):
{sample_pages_info}

АЛГОРИТМ:
1. Для каждой КАТЕГОРИИ из `page_categories` внимательно изучи соответствующее ей PNG изображение.
2. Создай подробный и глубокий JSON-шаблон, который является точным отражением видимых на картинке данных.
3. Создай промпт для `gemini-flash`, который велит ему извлечь данные в соответствии с созданным тобой шаблоном.

Твоя задача — вернуть JSON, содержащий конфигурацию для извлечения.

ВЕРНИ ТОЛЬКО JSON, СТРОГО СЛЕДУЯ ЭТОЙ СТРУКТУРЕ:
{{
    "extraction_config": {{
        "CategoryName1": {{
            "pages": [ 1, 2, ... ],
            "prompt_for_flash": "Проанализируй изображение и извлеки все видимые данные в строгом соответствии с этим JSON-шаблоном. Не пропускай и не выдумывай поля.",
            "json_template": {{
                // Сюда помести ПОДРОБНЫЙ, ГЛУБОКИЙ, сгенерированный тобой шаблон, основанный на PNG.
            }}
        }},
        "CategoryName2": {{
            // ... и так далее для каждой категории
        }}
    }}
}}
"""

    # 4. Execute the prompt and print the output
    logger.info("▶️ Выполняю промпт для Этапа 2...")
    try:
        response = gemini_pro(prompt)
        json_str = extract_json_from_response(response)
        result = json.loads(json_str)

        print("\n" + "="*50)
        print("RAW JSON OUTPUT FROM STAGE 2")
        print("="*50)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print("\n" + "="*50)
        logger.info("✅ Тест локализации завершен. Выше представлен результат работы Этапа 2.")

    except Exception as e:
        logger.error(f"❌ Ошибка при выполнении Этапа 2: {e}", exc_info=True)

if __name__ == "__main__":
    run_stage2_test()
