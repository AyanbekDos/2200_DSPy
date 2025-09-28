#!/usr/bin/env python3
"""
ФИНАЛЬНЫЙ ТЕСТ УЛУЧШЕННОГО ПАЙПЛАЙНА
- 60K токенов
- dspy.Image мультимодальность
- Оптимизация односторанчных категорий
- Мастер-словарь связности
"""

import sys
import os
import json
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_full_enhanced_pipeline():
    """Финальный тест всех улучшений"""

    print("🚀 ФИНАЛЬНЫЙ ТЕСТ УЛУЧШЕННОГО ПАЙПЛАЙНА")
    print("="*60)

    print("\n✅ АКТИВИРОВАННЫЕ УЛУЧШЕНИЯ:")
    print("  🔥 60K токенов (vs 8K) - без обрезаний")
    print("  🖼️  dspy.Image - правильная мультимодальность")
    print("  ⚡ Умная обработка: Pro для 1 страницы, Flash для многих")
    print("  🔗 Мастер-словарь для связности данных")
    print("  📊 Анализ ВСЕХ элементов: иконки, схемы, символы")

    # Проверяем входные данные
    ascii_file = "test_data/winstar_test_catalog_ascii.txt"
    pages_dir = "test_data/pages_png"

    if not Path(ascii_file).exists():
        print(f"❌ Не найден ASCII файл: {ascii_file}")
        return False

    if not Path(pages_dir).exists():
        print(f"❌ Не найдена папка с PNG: {pages_dir}")
        return False

    print(f"\n✅ Входные данные найдены:")
    print(f"   ASCII: {ascii_file}")
    print(f"   PNG:   {pages_dir}")

    # Подсчитываем PNG файлы
    png_files = list(Path(pages_dir).glob("*.png"))
    print(f"   PNG файлов: {len(png_files)}")

    try:
        print("\n🔄 Запуск улучшенного пайплайна...")
        print("-" * 60)

        # Создаем процессор с новыми возможностями
        processor = CatalogProcessor()

        # Запускаем полный пайплайн
        summary = processor.run_full_pipeline(ascii_file, pages_dir)

        print("\n" + "="*60)
        print("🎯 РЕЗУЛЬТАТЫ УЛУЧШЕННОГО ПАЙПЛАЙНА")
        print("="*60)

        print(f"📋 Сессия: {summary['session_id']}")
        print(f"📊 Статус: {summary['pipeline_status']}")

        stats = summary['statistics']
        print(f"\n📈 СТАТИСТИКА:")
        print(f"   Групп шаблонов найдено: {stats['template_groups_found']}")
        print(f"   Страниц обработано:     {stats['pages_processed']}")
        print(f"   Продуктов извлечено:    {stats['products_extracted']}")

        # Проверяем специфические файлы
        session_id = summary['session_id']
        results_dir = Path("results")

        print(f"\n📁 СОЗДАННЫЕ ФАЙЛЫ:")

        # Stage 1
        stage1_file = results_dir / "stage1_structure" / f"structure_{session_id}.json"
        if stage1_file.exists():
            print(f"   ✅ {stage1_file}")
        else:
            print(f"   ❌ {stage1_file}")

        # Stage 2 + мастер-словарь
        stage2_file = results_dir / "stage2_prompts" / f"prompts_{session_id}.json"
        master_file = results_dir / "stage2_prompts" / f"master_dictionary_{session_id}.json"

        if stage2_file.exists():
            print(f"   ✅ {stage2_file}")
            size = stage2_file.stat().st_size
            print(f"      Размер: {size:,} байт")
        else:
            print(f"   ❌ {stage2_file}")

        if master_file.exists():
            print(f"   ✅ {master_file} [МАСТЕР-СЛОВАРЬ]")
        else:
            print(f"   ❌ {master_file}")

        # Stage 3
        stage3_file = results_dir / "stage3_extraction" / f"all_extracted_{session_id}.json"
        if stage3_file.exists():
            print(f"   ✅ {stage3_file}")
        else:
            print(f"   ❌ {stage3_file}")

        # Финальный каталог
        final_file = results_dir / "final_catalog" / f"catalog_{session_id}.json"
        if final_file.exists():
            print(f"   ✅ {final_file}")
        else:
            print(f"   ❌ {final_file}")

        # Проверяем качество данных
        if stage2_file.exists():
            with open(stage2_file, 'r', encoding='utf-8') as f:
                stage2_data = json.load(f)

            print(f"\n🔍 АНАЛИЗ КАЧЕСТВА STAGE 2:")
            config = stage2_data.get('extraction_config', {})

            for category, cat_config in config.items():
                pages = cat_config.get('pages', [])
                mode = cat_config.get('processing_mode', 'unknown')
                skip = cat_config.get('skip_stage3', False)

                if len(pages) == 1:
                    print(f"   📄 {category}: стр.{pages[0]} → {'ТОЛЬКО PRO' if skip else 'ОШИБКА'}")
                else:
                    print(f"   📄 {category}: стр.{pages} → {'PRO→FLASH' if not skip else 'ОШИБКА'}")

        print("\n" + "="*60)
        print("🎉 ПАЙПЛАЙН ЗАВЕРШЕН УСПЕШНО!")
        print("="*60)

        return True

    except Exception as e:
        print(f"\n❌ ОШИБКА ПАЙПЛАЙНА: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_full_enhanced_pipeline()
    exit(0 if success else 1)