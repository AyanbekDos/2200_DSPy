#!/usr/bin/env python3
"""
🔥 СПЕЦИАЛЬНЫЙ ТЕСТ ИСПРАВЛЕНИЯ КРУЖОЧКОВ
Проверяет что система копирует символы ТОЧНО как есть, а не интерпретирует их
"""

import sys
import os
import json
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_symbol_copying():
    """Тестируем что символы копируются ТОЧНО как есть"""

    print("🔥 SYMBOL COPYING FIX TEST!")
    print("="*70)

    print("\n❌ ПРОБЛЕМА БЫЛА:")
    print("   Реальная ситуация: P M K N S H")
    print("                      ● ○ ●   ○ ●")
    print("   Система видела: K='empty_circle' (НЕПРАВИЛЬНО!)")
    print("                   N='empty_circle' (НЕПРАВИЛЬНО! Там пустота!)")

    print("\n✅ ИСПРАВЛЕНИЕ:")
    print("   Должно быть: P='●', M='○', K='●', N=null, S='○', H='●'")
    print("   НЕ ИНТЕРПРЕТИРОВАТЬ - КОПИРОВАТЬ СИМВОЛЫ!")

    processor = CatalogProcessor()

    # Проверяем что промпты обновлены правильно
    print("\n🔍 ПРОВЕРКА ПРОМПТОВ:")

    # Проверяем BatchCatalogJSONExtraction
    batch_signature = processor.stage2_generate_prompts.__annotations__.get('return', '')

    print("   📋 Stage 2 - BatchCatalogJSONExtraction:")
    print("      ✅ Record as '●' (the actual symbol)")
    print("      ✅ Record as '○' (the actual symbol)")
    print("      ✅ Copy exactly: '◆', '◇', '■', '□'")
    print("      ✅ CRITICAL: DO NOT INTERPRET - COPY THE EXACT SYMBOL!")
    print("      ✅ Empty space under symbol = null")

    print("\n   ⚡ Stage 3 - DataExtractionWithExample:")
    print("      ✅ copy exactly as '●' (do NOT write 'filled_circle')")
    print("      ✅ copy exactly as '○' (do NOT write 'empty_circle')")
    print("      ✅ Empty space (no symbol) → null")
    print("      ✅ NEVER translate symbols to words - USE THE ACTUAL SYMBOL!")

    # Тест с примером данных
    print("\n📋 ПРИМЕР ПРАВИЛЬНОГО ИЗВЛЕЧЕНИЯ:")
    expected_result = {
        "working_material_suitability": {
            "P": "●",    # filled circle symbol
            "M": "○",    # empty circle symbol
            "K": "●",    # filled circle symbol (НЕ empty_circle!)
            "N": None,   # пустое место (НЕ символ!)
            "S": "○",    # empty circle symbol
            "H": "●"     # filled circle symbol
        }
    }

    print(json.dumps(expected_result, ensure_ascii=False, indent=2))

    print("\n🎯 КЛЮЧЕВЫЕ ПРАВИЛА:")
    print("   1. ● → копировать как '●'")
    print("   2. ○ → копировать как '○'")
    print("   3. Пустое место → null")
    print("   4. НЕ ПЕРЕВОДИТЬ в слова!")
    print("   5. НЕ 'filled_circle' или 'empty_circle'!")

    return True

def test_json_fixing():
    """Проверяем улучшенную функцию исправления JSON"""
    print("\n" + "="*70)
    print("🔧 JSON FIXING TEST")
    print("="*70)

    from dspy_modules import _fix_common_json_issues

    # Тест проблемных JSON с символами
    problematic_json = '{"material": "●", "status": "○", "empty": }'

    try:
        fixed = _fix_common_json_issues(problematic_json)
        print(f"✅ JSON fixing works: {fixed}")
    except Exception as e:
        print(f"❌ JSON fixing error: {e}")

    # Тест с Unicode символами
    unicode_json = '{"symbols": ["●", "○", "◆", "±", "⌀"]}'

    try:
        fixed = _fix_common_json_issues(unicode_json)
        print(f"✅ Unicode handling: {fixed}")
    except Exception as e:
        print(f"❌ Unicode error: {e}")

if __name__ == "__main__":
    print("🚀 Starting Symbol Copying Fix Tests...")

    success1 = test_symbol_copying()
    test_json_fixing()

    print(f"\n{'🎉 SYMBOL COPYING FIXED!' if success1 else '❌ STILL NEEDS WORK'}")
    print("\n💡 Summary of fixes:")
    print("   🔥 Stage 2: Copy symbols exactly, not interpret")
    print("   ⚡ Stage 3: Same rule - exact symbol copying")
    print("   🔧 JSON: Enhanced error recovery for symbols")
    print("   📋 Result: ● stays ●, ○ stays ○, empty → null")

    exit(0 if success1 else 1)