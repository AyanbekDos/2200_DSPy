"""
Тест DSPy пайплайна на реальном каталоге Winstar
"""

import sys
from pathlib import Path

# Добавляем корневую директорию в путь
sys.path.append(str(Path(__file__).parent.parent))

from src.dspy_modules import CatalogProcessor
import dspy
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_real_winstar_catalog():
    """Тест на реальном каталоге Winstar"""

    print("🚀 ТЕСТ DSPy ПАЙПЛАЙНА НА РЕАЛЬНОМ КАТАЛОГЕ WINSTAR")
    print("=" * 60)

    # Проверяем наличие тестовых данных
    ascii_file = Path("test_data/winstar_test_catalog_ascii.txt")
    png_dir = Path("test_data/pages_png")

    if not ascii_file.exists():
        logger.error(f"❌ ASCII файл не найден: {ascii_file}")
        logger.error("💡 Запустите tests/create_test_catalog.py")
        return False

    if not png_dir.exists():
        logger.error(f"❌ PNG директория не найдена: {png_dir}")
        logger.error("💡 Запустите tests/pdf_to_png.py")
        return False

    png_files = list(png_dir.glob("*.png"))
    if not png_files:
        logger.error(f"❌ PNG файлы не найдены в: {png_dir}")
        return False

    logger.info(f"✅ ASCII файл: {ascii_file}")
    logger.info(f"✅ PNG директория: {png_dir}")
    logger.info(f"✅ PNG файлов: {len(png_files)}")

    # Проверяем размер ASCII файла
    ascii_size = ascii_file.stat().st_size
    logger.info(f"📄 Размер ASCII: {ascii_size:,} байт")

    # Настраиваем DSPy
    try:
        logger.info("🔧 Настройка DSPy...")

        # Создаем процессор
        processor = CatalogProcessor()

        logger.info("✅ DSPy процессор создан")

        # Запускаем полный пайплайн
        logger.info("🚀 Запуск полного пайплайна...")

        summary = processor.run_full_pipeline(
            ascii_snapshot_path=str(ascii_file),
            pages_dir=str(png_dir)
        )

        # Выводим результаты
        print("\n" + "=" * 60)
        print("📊 РЕЗУЛЬТАТЫ ОБРАБОТКИ РЕАЛЬНОГО КАТАЛОГА")
        print("=" * 60)

        print(f"🆔 Сессия: {summary['session_id']}")
        print(f"✅ Статус: {summary['pipeline_status']}")
        print(f"📁 Результаты: {summary['results_location']}")

        stats = summary['statistics']
        print(f"\n📊 СТАТИСТИКА:")
        print(f"   📋 Найдено групп шаблонов: {stats['template_groups_found']}")
        print(f"   📄 Обработано страниц: {stats['pages_processed']}")
        print(f"   🛠️ Извлечено продуктов: {stats['products_extracted']}")

        print(f"\n📁 СОЗДАННЫЕ ФАЙЛЫ:")
        for file_type, file_path in summary['files_created'].items():
            print(f"   {file_type}: {file_path}")

        # Показываем примеры результатов
        results_dir = Path(summary['results_location'])

        # Структурная карта
        structure_file = results_dir / summary['files_created']['structure']
        if structure_file.exists():
            with open(structure_file, 'r', encoding='utf-8') as f:
                structure = json.load(f)

            print(f"\n🔍 НАЙДЕННЫЕ КАТЕГОРИИ СТРАНИЦ:")
            for category, info in structure.get('page_categories', {}).items():
                pages = info.get('pages', [])
                print(f"   {category}: страницы {pages}")

            anomalies = structure.get('anomaly_subcategories', {})
            if anomalies:
                print(f"\n🚨 НАЙДЕННЫЕ АНОМАЛИИ:")
                for anomaly, info in anomalies.items():
                    pages = info.get('pages', [])
                    print(f"   {anomaly}: страницы {pages}")

        # Финальный каталог
        catalog_file = results_dir / summary['files_created']['final_catalog']
        if catalog_file.exists():
            with open(catalog_file, 'r', encoding='utf-8') as f:
                catalog = json.load(f)

            products = catalog.get('products', {})
            if products:
                print(f"\n🛠️ ПРИМЕРЫ ИЗВЛЕЧЕННЫХ ПРОДУКТОВ:")
                for i, (part_num, product) in enumerate(products.items()):
                    if i < 3:  # Показываем первые 3
                        print(f"   {part_num}: {product.get('section', '')}")

        print(f"\n🎉 ТЕСТ УСПЕШНО ЗАВЕРШЕН!")
        print(f"💾 Все результаты сохранены в: {results_dir}")

        return True

    except Exception as e:
        logger.error(f"❌ Ошибка тестирования: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Главная функция"""

    # Проверяем API ключ
    import os
    if not os.getenv('GOOGLE_API_KEY'):
        print("❌ GOOGLE_API_KEY не найден в переменных окружения")
        print("💡 Установите: export GOOGLE_API_KEY='your_api_key'")
        return False

    # Запускаем тест
    success = test_real_winstar_catalog()

    if success:
        print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ!")
        print("📊 Система готова к работе с реальными каталогами")
    else:
        print("\n❌ ТЕСТЫ ПРОВАЛЕНЫ!")
        print("🔧 Проверьте настройки и повторите попытку")

    return success


if __name__ == "__main__":
    success = main()
    if not success:
        exit(1)