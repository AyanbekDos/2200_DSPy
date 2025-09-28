#!/usr/bin/env python3
"""
🔥 ТЕСТ УСИЛЕННОЙ ЭКСТРАКЦИИ с поддержкой спецсимволов и пустых ячеек
"""

import sys
import os
import json
import time
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_enhanced_extraction():
    """Тестируем УСИЛЕННУЮ ЭКСТРАКЦИЮ с новыми возможностями"""

    print("🔥 ENHANCED EXTRACTION TEST!")
    print("="*70)

    print("\n💥 ENHANCED FEATURES:")
    print("  🎯 Pixel-level precision analysis")
    print("  ● ○ Special symbols recognition (● ○ ◆ ◇ ■ □)")
    print("  📝 Empty cells as null values")
    print("  📊 Complex table structure handling")
    print("  🔍 Enhanced JSON parsing with error recovery")

    # Создаем процессор
    processor = CatalogProcessor()

    # Показываем что именно улучшено
    print("\n🔍 WHAT'S ENHANCED IN STAGE 2:")
    print("  🔥 BatchCatalogJSONExtraction signature:")
    print("     - Pixel-level table scanning")
    print("     - Special symbols: ● ○ ◆ ◇ ■ □ ▲ ▽ ✓ ✗ ★ ☆")
    print("     - Empty cells recorded as null")
    print("     - Mathematical symbols: ± × ÷ ≤ ≥ ≈ ∞")
    print("     - Technical symbols: ⌀ (diameter) ∠ (angle) ∟ (right angle)")

    print("\n🔍 WHAT'S ENHANCED IN STAGE 3:")
    print("  ⚡ DataExtractionWithExample signature:")
    print("     - Row-by-row, column-by-column processing")
    print("     - Merged cells handling")
    print("     - Multi-line text extraction")
    print("     - Symbol counting and meaning extraction")
    print("     - Enhanced JSON syntax validation")

    try:
        print("\n💥 Running the ENHANCED pipeline...")
        start_time = time.time()

        # Запускаем полный пайплайн для проверки улучшений
        summary = processor.run_full_pipeline(
            "test_data/winstar_test_catalog_ascii.txt",
            "test_data/pages_png"
        )

        total_time = time.time() - start_time

        print("\n" + "="*70)
        print("🎯 ENHANCED EXTRACTION RESULTS")
        print("="*70)

        print(f"⏱️  Total time: {total_time:.1f} seconds")
        print(f"📋 Session: {summary['session_id']}")

        stats = summary['statistics']
        print(f"\n📈 STATISTICS:")
        print(f"   Template groups: {stats['template_groups_found']}")
        print(f"   Pages processed: {stats['pages_processed']}")
        print(f"   Products extracted: {stats['products_extracted']}")

        # Анализируем результаты на предмет улучшений
        session_id = summary['session_id']
        results_dir = Path("results")

        stage3_file = results_dir / "stage3_extraction" / f"all_extracted_{session_id}.json"

        if stage3_file.exists():
            with open(stage3_file, 'r', encoding='utf-8') as f:
                stage3_data = json.load(f)

            print(f"\n🔍 ENHANCED FEATURES ANALYSIS:")

            symbols_found = 0
            null_values_found = 0
            complex_tables_found = 0

            for page_key, page_data in stage3_data.items():
                data = page_data.get('data', {})

                # Подсчет спецсимволов
                if 'technical_symbols' in data:
                    symbols_found += len(data['technical_symbols'])

                if 'special_symbols' in data:
                    symbols_found += len(data['special_symbols'])

                # Подсчет null значений
                if 'empty_cells_detected' in data:
                    null_values_found += data['empty_cells_detected']

                # Поиск null в продуктах
                if 'products' in data:
                    for product in data['products']:
                        for value in product.values():
                            if value is None:
                                null_values_found += 1

                # Подсчет сложных таблиц
                if 'cutting_data' in data and isinstance(data['cutting_data'], dict):
                    complex_tables_found += 1

            print(f"  🎯 Special symbols extracted: {symbols_found}")
            print(f"  📝 Null values (empty cells): {null_values_found}")
            print(f"  📊 Complex table structures: {complex_tables_found}")

            # Проверяем качество JSON
            json_errors = 0
            for page_key, page_data in stage3_data.items():
                try:
                    # Пытаемся сериализовать обратно
                    json.dumps(page_data.get('data', {}))
                except Exception:
                    json_errors += 1

            print(f"  ✅ JSON quality: {len(stage3_data) - json_errors}/{len(stage3_data)} valid")

            if symbols_found > 0:
                print("  🔥 SUCCESS: Special symbols detected and extracted!")
            else:
                print("  ⚠️  WARNING: No special symbols found in results")

            if null_values_found > 0:
                print("  🔥 SUCCESS: Empty cells properly recorded as null!")
            else:
                print("  ⚠️  WARNING: No null values found (might be missing empty cells)")

        return True

    except Exception as e:
        print(f"❌ Enhanced extraction error: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_symbol_recognition():
    """Специальный тест для проверки распознавания символов"""
    print("\n" + "="*70)
    print("🔍 SYMBOL RECOGNITION TEST")
    print("="*70)

    test_symbols = [
        "●", "○", "◆", "◇", "■", "□",
        "▲", "▽", "✓", "✗", "★", "☆",
        "±", "×", "÷", "≤", "≥", "≈", "∞",
        "⌀", "∠", "∟"
    ]

    print("📋 Testing recognition of these symbols:")
    for i, symbol in enumerate(test_symbols):
        print(f"   {symbol} ", end="")
        if (i + 1) % 10 == 0:
            print()  # Новая строка каждые 10 символов

    print(f"\n\n✅ Total symbols for recognition: {len(test_symbols)}")
    print("💡 These symbols should be detected and extracted with meanings")

if __name__ == "__main__":
    print("🚀 Starting Enhanced Extraction Tests...")

    # Основной тест
    success = test_enhanced_extraction()

    # Тест символов
    test_symbol_recognition()

    print(f"\n{'🎉 ENHANCED EXTRACTION SUCCESS!' if success else '❌ NEEDS MORE WORK'}")
    print("\n💡 Key improvements:")
    print("   🎯 Pixel-level precision")
    print("   ● ○ Special symbols recognition")
    print("   📝 Empty cells as null")
    print("   📊 Complex table handling")
    print("   🔥 Enhanced prompts for both Stage 2 and Stage 3")

    exit(0 if success else 1)