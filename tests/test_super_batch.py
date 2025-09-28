#!/usr/bin/env python3
"""
Тест СУПЕР-БАТЧ версии Stage 2
"""

import sys
import os
import json
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_super_batch():
    """Тестируем СУПЕР-БАТЧ Stage 2"""

    print("🚀 ТЕСТ СУПЕР-БАТЧ STAGE 2!")
    print("="*50)

    # Создаем процессор
    processor = CatalogProcessor()

    # Создаем минимальную структурную карту для тестирования
    test_structural_map = {
        "page_categories": {
            "Special_Reference_CoatingInfo": {
                "pages": [13],
                "description": "Reference page with coating information"
            },
            "StandardProductPage_WithCuttingData": {
                "pages": [62, 65, 66, 67],
                "description": "Standard product pages with cutting data"
            },
            "Special_Reference_Iconography": {
                "pages": [14],
                "description": "Icons reference page"
            }
        }
    }

    print("🔥 СУПЕР-БАТЧ будет анализировать:")
    for cat, info in test_structural_map["page_categories"].items():
        pages = info["pages"]
        rep_page = pages[0]
        print(f"  📁 {cat}: стр.{rep_page} (представляет {len(pages)} стр.)")

    try:
        print("\n⚡ Запуск СУПЕР-БАТЧ анализа...")

        # Тестируем только Stage 2
        result = processor.stage2_generate_prompts(
            test_structural_map,
            "test_data/pages_png"
        )

        print("\n" + "="*50)
        print("🎯 СУПЕР-БАТЧ РЕЗУЛЬТАТ")
        print("="*50)

        if "extraction_config" in result:
            config = result["extraction_config"]
            print(f"📊 Категорий обработано: {len(config)}")

            for category, cat_config in config.items():
                pages = cat_config.get('pages', [])
                mode = cat_config.get('processing_mode', 'unknown')
                skip = cat_config.get('skip_stage3', False)

                template_size = len(str(cat_config.get('json_template', {})))

                print(f"\n📋 {category}:")
                print(f"   Страницы: {pages}")
                print(f"   Режим: {mode}")
                print(f"   Stage 3: {'ПРОПУСК' if skip else 'ОБРАБОТКА'}")
                print(f"   Размер шаблона: {template_size:,} символов")

            print(f"\n🚀 СУПЕР-БАТЧ УСПЕШНО ОБРАБОТАЛ {len(config)} КАТЕГОРИЙ ЗА ОДИН ЗАПРОС!")
            return True
        else:
            print("❌ extraction_config не найден")
            return False

    except Exception as e:
        print(f"❌ Ошибка СУПЕР-БАТЧ: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_super_batch()
    exit(0 if success else 1)