#!/usr/bin/env python3
"""
Тест исправленного пайплайна с dspy.Image
"""

import sys
import os
from pathlib import Path

# Добавляем src в путь
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dspy_modules import CatalogProcessor

def test_fixed_pipeline():
    """Тестируем полный исправленный пайплайн"""

    print("🚀 Тест исправленного пайплайна с dspy.Image...")

    # Проверяем файлы
    ascii_file = "test_data/winstar_test_catalog_ascii.txt"
    pages_dir = "test_data/pages_png"

    if not Path(ascii_file).exists():
        print(f"❌ Не найден ASCII файл: {ascii_file}")
        return

    if not Path(pages_dir).exists():
        print(f"❌ Не найдена папка с PNG: {pages_dir}")
        return

    print("✅ Все файлы найдены")

    # Создаем процессор
    processor = CatalogProcessor()

    try:
        # Запускаем полный пайплайн
        summary = processor.run_full_pipeline(ascii_file, pages_dir)

        print("\n" + "="*60)
        print("🎯 ИСПРАВЛЕННЫЙ ПАЙПЛАЙН ЗАВЕРШЕН!")
        print("="*60)
        print(f"Сессия: {summary['session_id']}")
        print(f"Статус: {summary['pipeline_status']}")
        print(f"Групп шаблонов: {summary['statistics']['template_groups_found']}")
        print(f"Страниц обработано: {summary['statistics']['pages_processed']}")
        print(f"Продуктов извлечено: {summary['statistics']['products_extracted']}")
        print("\n" + "="*60)

        return summary

    except Exception as e:
        print(f"❌ Ошибка пайплайна: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_fixed_pipeline()