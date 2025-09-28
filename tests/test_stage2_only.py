#!/usr/bin/env python3
"""
Тест только Stage 2 с одной категорией
"""

import sys
import os
import json
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_stage2_only():
    """Тестируем только Stage 2 с одной категорией"""

    print("🔬 Тест Stage 2 с одной категорией (StandardProductPage_WithCuttingData)...")

    # Создаем процессор
    processor = CatalogProcessor()

    # Создаем минимальную структурную карту для тестирования
    test_structural_map = {
        "page_categories": {
            "StandardProductPage_WithCuttingData": {
                "pages": [62],  # Только страница 062
                "description": "Standard product pages with cutting data"
            }
        }
    }

    try:
        # Тестируем только Stage 2
        result = processor.stage2_generate_prompts(
            test_structural_map,
            "test_data/pages_png"
        )

        print("\n" + "="*60)
        print("🎯 STAGE 2 РЕЗУЛЬТАТ (dspy.Image)")
        print("="*60)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print("\n" + "="*60)

        # Проверяем качество шаблона
        if "extraction_config" in result:
            config = result["extraction_config"]
            if "StandardProductPage_WithCuttingData" in config:
                template = config["StandardProductPage_WithCuttingData"]["json_template"]
                print(f"✅ Шаблон создан! Количество полей: {len(str(template))}")

                # Проверяем наличие ключевых элементов
                template_str = str(template)
                if "products" in template_str:
                    print("✅ Найдено поле 'products'")
                if "cutting_data" in template_str or "cutting" in template_str.lower():
                    print("✅ Найдены поля cutting data")
                if "tool_series" in template_str or "series" in template_str.lower():
                    print("✅ Найдены поля series")

                return result
            else:
                print("❌ Категория не найдена в результате")
        else:
            print("❌ extraction_config не найден")

    except Exception as e:
        print(f"❌ Ошибка Stage 2: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_stage2_only()