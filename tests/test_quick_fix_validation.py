#!/usr/bin/env python3
"""
🔥 БЫСТРАЯ ПРОВЕРКА ИСПРАВЛЕНИЙ - только Stage 2
"""

import sys
import os
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_stage2_only():
    """Быстрый тест только Stage 2 для проверки исправлений"""

    print("🔥 QUICK STAGE 2 SYMBOL FIX TEST!")
    print("="*50)

    processor = CatalogProcessor()

    # Тестовые данные
    with open("test_data/winstar_test_catalog_ascii.txt", 'r', encoding='utf-8') as f:
        ascii_content = f.read()

    print("📋 Running Stage 1...")
    structural_map = processor.stage1_analyze_structure(ascii_content)

    # Адаптируем для Stage 2
    adapted_map = {
        "catalog_metadata": structural_map.get("catalog_metadata", {}),
        "page_categories": {}
    }

    for group_name, group_info in structural_map.get("template_groups", {}).items():
        adapted_map["page_categories"][group_name] = {
            "pages": group_info.get("pages", []),
            "description": group_info.get("description", ""),
            "anomalies": []
        }

    print("🔥 Running Stage 2 with SYMBOL FIXES...")
    extraction_config = processor.stage2_generate_prompts(adapted_map, "test_data/pages_png")

    # Анализируем результаты
    session_id = processor.session_id
    stage2_file = Path("results/stage2_prompts") / f"prompts_{session_id}.json"

    if stage2_file.exists():
        with open(stage2_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        print("\n🔍 ПРОВЕРКА РЕЗУЛЬТАТОВ:")

        symbols_fixed = False
        null_handling = False

        for category, config in data.get('extraction_config', {}).items():
            extracted_data = config.get('pro_extracted_data', {})

            print(f"\n📋 {category}:")

            # Ищем символы в данных
            data_str = json.dumps(extracted_data, ensure_ascii=False)

            if '●' in data_str or '○' in data_str:
                print("   ✅ FOUND EXACT SYMBOLS: ● ○")
                symbols_fixed = True

            if 'filled_circle' in data_str or 'empty_circle' in data_str:
                print("   ❌ STILL USING WORDS: filled_circle/empty_circle")

            if 'null' in data_str.lower():
                print("   ✅ NULL VALUES DETECTED")
                null_handling = True

            # Показываем пример данных
            if 'working_material' in data_str.lower():
                print("   📋 Material data found - checking symbols...")

        print(f"\n🎯 SUMMARY:")
        print(f"   Exact symbols (●○): {'✅ YES' if symbols_fixed else '❌ NO'}")
        print(f"   Null handling: {'✅ YES' if null_handling else '❌ NO'}")

        return symbols_fixed and null_handling

    return False

if __name__ == "__main__":
    success = test_stage2_only()
    print(f"\n{'🎉 FIXES WORKING!' if success else '❌ NEED MORE WORK'}")
    exit(0 if success else 1)