#!/usr/bin/env python3
"""
Тест СУПЕР-БЫСТРОГО параллельного пайплайна
"""

import sys
import os
import json
import time
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_parallel_pipeline():
    """Тестируем СУПЕР-БЫСТРЫЙ параллельный пайплайн"""

    print("🚀 ТЕСТ СУПЕР-БЫСТРОГО ПАРАЛЛЕЛЬНОГО ПАЙПЛАЙНА")
    print("="*60)

    print("\n🔥 АКТИВНЫЕ СУПЕР-ОПТИМИЗАЦИИ:")
    print("  ⚡ СУПЕР-БАТЧ Stage 2: Все категории за 1 запрос")
    print("  🔀 ПАРАЛЛЕЛЬНЫЙ Stage 3: 4 потока одновременно")
    print("  🎯 УМНАЯ ФИЛЬТРАЦИЯ: Pro для 1 стр, Flash для многих")
    print("  🔗 МАСТЕР-СЛОВАРЬ: Связность данных")
    print("  💎 60K ТОКЕНОВ: Полная детализация")

    # Проверяем входные данные
    ascii_file = "test_data/winstar_test_catalog_ascii.txt"
    pages_dir = "test_data/pages_png"

    if not Path(ascii_file).exists():
        print(f"❌ Не найден ASCII файл: {ascii_file}")
        return False

    if not Path(pages_dir).exists():
        print(f"❌ Не найдена папка с PNG: {pages_dir}")
        return False

    png_files = list(Path(pages_dir).glob("*.png"))
    print(f"\n✅ Входные данные: {len(png_files)} PNG файлов")

    try:
        print("\n🚀 Запуск СУПЕР-БЫСТРОГО пайплайна...")
        start_time = time.time()

        processor = CatalogProcessor()
        summary = processor.run_full_pipeline(ascii_file, pages_dir)

        total_time = time.time() - start_time

        print("\n" + "="*60)
        print("🎯 РЕЗУЛЬТАТЫ СУПЕР-БЫСТРОГО ПАЙПЛАЙНА")
        print("="*60)

        print(f"⏱️  ОБЩЕЕ ВРЕМЯ: {total_time:.1f} секунд")
        print(f"📋 Сессия: {summary['session_id']}")
        print(f"📊 Статус: {summary['pipeline_status']}")

        stats = summary['statistics']
        print(f"\n📈 СТАТИСТИКА:")
        print(f"   Групп шаблонов: {stats['template_groups_found']}")
        print(f"   Страниц обработано: {stats['pages_processed']}")
        print(f"   Продуктов извлечено: {stats['products_extracted']}")

        # Рассчитываем производительность
        pages_per_second = stats['pages_processed'] / total_time if total_time > 0 else 0
        print(f"   ⚡ Производительность: {pages_per_second:.2f} страниц/сек")

        # Проверяем файлы
        session_id = summary['session_id']
        results_dir = Path("results")

        print(f"\n📁 ПРОВЕРКА ФАЙЛОВ:")

        files_to_check = [
            ("stage1_structure", f"structure_{session_id}.json"),
            ("stage2_prompts", f"prompts_{session_id}.json"),
            ("stage2_prompts", f"master_dictionary_{session_id}.json"),
            ("stage3_extraction", f"all_extracted_{session_id}.json"),
            ("final_catalog", f"catalog_{session_id}.json")
        ]

        all_files_exist = True
        for folder, filename in files_to_check:
            file_path = results_dir / folder / filename
            if file_path.exists():
                size = file_path.stat().st_size
                print(f"   ✅ {filename}: {size:,} байт")
            else:
                print(f"   ❌ {filename}: НЕ НАЙДЕН")
                all_files_exist = False

        # Анализ режимов обработки
        stage2_file = results_dir / "stage2_prompts" / f"prompts_{session_id}.json"
        if stage2_file.exists():
            with open(stage2_file, 'r', encoding='utf-8') as f:
                stage2_data = json.load(f)

            print(f"\n🔍 АНАЛИЗ РЕЖИМОВ ОБРАБОТКИ:")
            config = stage2_data.get('extraction_config', {})

            pro_only = 0
            parallel_flash = 0

            for category, cat_config in config.items():
                pages = cat_config.get('pages', [])
                skip = cat_config.get('skip_stage3', False)

                if skip:
                    mode = "ТОЛЬКО PRO"
                    pro_only += len(pages)
                else:
                    mode = "ПАРАЛЛЕЛЬНЫЙ FLASH"
                    parallel_flash += len(pages)

                print(f"   📄 {category}: {len(pages)} стр. → {mode}")

            print(f"\n📊 ИТОГО:")
            print(f"   🎯 Pro-обработка: {pro_only} страниц")
            print(f"   ⚡ Параллельная Flash: {parallel_flash} страниц")

        efficiency = (stats['pages_processed'] / len(png_files)) * 100 if png_files else 0
        print(f"\n🎉 ЭФФЕКТИВНОСТЬ: {efficiency:.1f}% страниц обработано")

        if all_files_exist and efficiency > 80:
            print("\n🚀 СУПЕР-БЫСТРЫЙ ПАЙПЛАЙН РАБОТАЕТ ИДЕАЛЬНО!")
            return True
        else:
            print("\n⚠️ Есть проблемы с пайплайном")
            return False

    except Exception as e:
        print(f"\n❌ ОШИБКА ПАЙПЛАЙНА: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_parallel_pipeline()
    exit(0 if success else 1)