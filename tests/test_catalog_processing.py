"""
Тестовые скрипты для отладки системы обработки каталогов
"""

import os
import sys
import json
from pathlib import Path

# Добавляем корневую директорию в путь
sys.path.append(str(Path(__file__).parent.parent))

from src.dspy_modules import CatalogProcessor, CatalogOptimizer
import dspy


def setup_gemini_models():
    """Настройка Gemini моделей для тестирования"""

    # Проверяем наличие API ключа
    api_key = os.getenv('GOOGLE_API_KEY')
    if not api_key:
        print("❌ GOOGLE_API_KEY не найден в переменных окружения")
        print("💡 Установите: export GOOGLE_API_KEY='your_api_key'")
        return False

    try:
        # Настройка Gemini 2.5 Pro для анализа и планирования
        gemini_pro = dspy.LM(
            model="gemini-2.5-pro",
            api_key=api_key,
            max_tokens=65536,
            temperature=0.1
        )

        # Настройка Gemini 2.5 Flash для массового извлечения
        gemini_flash = dspy.LM(
            model="gemini-2.5-flash",
            api_key=api_key,
            max_tokens=65536,
            temperature=0.0
        )

        # Конфигурируем DSPy
        dspy.settings.configure(lm=gemini_pro)

        print("✅ Gemini модели настроены успешно")
        return True

    except Exception as e:
        print(f"❌ Ошибка настройки Gemini: {e}")
        return False


def test_ascii_snapshot_analysis():
    """Тест анализа ASCII снимка каталога"""

    print("\n🔍 ТЕСТ 1: Анализ структуры ASCII снимка")
    print("=" * 50)

    # Загружаем ASCII снимок
    snapshot_path = "mock_data/ascii_snapshots/catalog1_full_snapshot.txt"

    if not Path(snapshot_path).exists():
        print(f"❌ ASCII снимок не найден: {snapshot_path}")
        return False

    with open(snapshot_path, 'r', encoding='utf-8') as f:
        ascii_content = f.read()

    print(f"📄 Загружен ASCII снимок: {len(ascii_content)} символов")

    # Создаем процессор
    processor = CatalogProcessor()

    try:
        # Анализируем структуру (ЭТАП 1 - Gemini 2.5 Pro)
        print("🤖 Запуск анализа структуры (Gemini 2.5 Pro)...")
        structural_map = processor.analyze_catalog_structure(ascii_content[:5000])  # Ограничиваем для теста

        print("✅ Структурный анализ завершен:")
        print(json.dumps(structural_map, ensure_ascii=False, indent=2))

        return structural_map

    except Exception as e:
        print(f"❌ Ошибка анализа структуры: {e}")
        return False


def test_prompt_generation():
    """Тест генерации промптов и шаблонов"""

    print("\n📝 ТЕСТ 2: Генерация промптов для извлечения")
    print("=" * 50)

    # Простая структурная карта для теста
    test_structural_map = {
        "catalog_metadata": {
            "title": "PRECISION TOOLS CATALOG 2024",
            "company": "ACME Industrial Tools Ltd."
        },
        "page_categories": {
            "CoverPage": {
                "pages": [1],
                "typical_structure": "Title, company, year"
            },
            "ProductSeriesPage_Standard": {
                "pages": [3],
                "typical_structure": "Product table with part numbers, dimensions, materials"
            }
        }
    }

    # Информация о страницах
    page_images_info = """
    === page_001_cover.png ===
    Cover page with title, company name, and year

    === page_003_endmills_standard.png ===
    Product table with end mills specifications
    """

    processor = CatalogProcessor()

    try:
        # Генерируем промпты (ЭТАП 2 - Gemini 2.5 Pro)
        print("🤖 Генерация промптов и шаблонов (Gemini 2.5 Pro)...")
        prompts_config = processor.generate_extraction_prompts(test_structural_map, page_images_info)

        print("✅ Промпты сгенерированы:")
        print(json.dumps(prompts_config, ensure_ascii=False, indent=2))

        return prompts_config

    except Exception as e:
        print(f"❌ Ошибка генерации промптов: {e}")
        return False


def test_data_extraction():
    """Тест извлечения данных со страницы"""

    print("\n⚡ ТЕСТ 3: Извлечение данных со страницы")
    print("=" * 50)

    # Тестовое описание страницы
    page_description = """
    SECTION A - END MILLS
    2-Flute Standard Series

    Part Number | Diameter | Length | Material | Price
    EM2F-001    | 1.0mm   | 10mm   | HSS      | $12.50
    EM2F-002    | 1.5mm   | 12mm   | HSS      | $14.80
    EM2F-003    | 2.0mm   | 15mm   | HSS      | $16.90

    Cutting Parameters:
    Spindle Speed: 12000-18000 RPM
    Feed Rate: 0.05-0.12 mm/rev
    """

    # Тестовый промпт для извлечения
    extraction_prompt = """
    Извлеки информацию о продуктах из этой страницы каталога.
    Найди таблицу с артикулами и их характеристиками.
    Также извлеки параметры резания если они есть.
    """

    # Тестовый JSON шаблон
    json_template = {
        "section": "string",
        "series": "string",
        "products": [
            {
                "part_number": "string",
                "diameter": "string",
                "length": "string",
                "material": "string",
                "price": "string"
            }
        ],
        "cutting_parameters": {
            "spindle_speed": "string",
            "feed_rate": "string"
        }
    }

    processor = CatalogProcessor()

    try:
        # Извлекаем данные (ЭТАП 3 - Gemini 2.5 Flash)
        print("🤖 Извлечение данных (Gemini 2.5 Flash)...")
        extracted_data = processor.extract_page_data(page_description, extraction_prompt, json_template)

        print("✅ Данные извлечены:")
        print(json.dumps(extracted_data, ensure_ascii=False, indent=2))

        return extracted_data

    except Exception as e:
        print(f"❌ Ошибка извлечения данных: {e}")
        return False


def test_full_pipeline():
    """Тест полного пайплайна обработки"""

    print("\n🔄 ТЕСТ 4: Полный пайплайн обработки")
    print("=" * 50)

    processor = CatalogProcessor()

    try:
        # Запускаем полный пайплайн
        print("🤖 Запуск полного пайплайна...")

        result = processor.process_full_catalog(
            ascii_snapshot_path="mock_data/ascii_snapshots/catalog1_full_snapshot.txt",
            page_images_dir="mock_data/page_images/catalog1"
        )

        print("✅ Полный пайплайн завершен:")
        print(f"📊 Обработано страниц: {result['processing_summary']['total_pages_processed']}")
        print(f"📋 Найдено категорий: {result['processing_summary']['categories_found']}")
        print(f"🤖 Вызовов Gemini Pro: {result['processing_summary']['gemini_pro_calls']}")
        print(f"⚡ Вызовов Gemini Flash: {result['processing_summary']['gemini_flash_calls']}")

        # Сохраняем результат для анализа
        output_path = "tests/full_pipeline_result.json"
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        print(f"💾 Результат сохранен: {output_path}")

        return result

    except Exception as e:
        print(f"❌ Ошибка полного пайплайна: {e}")
        return False


def test_image_reading():
    """Тест чтения PNG изображений"""

    print("\n🖼️ ТЕСТ 5: Проверка PNG изображений")
    print("=" * 50)

    png_dir = Path("mock_data/page_images/catalog1")
    png_files = list(png_dir.glob("*.png"))

    if not png_files:
        print("❌ PNG файлы не найдены")
        return False

    print(f"✅ Найдено PNG файлов: {len(png_files)}")

    for png_file in png_files:
        file_size = png_file.stat().st_size
        print(f"   📄 {png_file.name}: {file_size} байт")

    return True


def run_all_tests():
    """Запуск всех тестов"""

    print("🚀 НАЧАЛО ТЕСТИРОВАНИЯ СИСТЕМЫ DSPy + GEMINI")
    print("=" * 60)

    # Создаем директорию для результатов
    Path("tests").mkdir(exist_ok=True)

    # Проверяем PNG изображения
    if not test_image_reading():
        print("❌ Тест PNG изображений провален")
        return

    # Настраиваем модели
    if not setup_gemini_models():
        print("❌ Настройка Gemini моделей провалена")
        print("💡 Продолжаем тестирование без реальных API вызовов...")

    # Запускаем тесты по очереди
    tests = [
        ("Анализ ASCII снимка", test_ascii_snapshot_analysis),
        ("Генерация промптов", test_prompt_generation),
        ("Извлечение данных", test_data_extraction),
        ("Полный пайплайн", test_full_pipeline)
    ]

    results = {}

    for test_name, test_func in tests:
        print(f"\n▶️ Запуск теста: {test_name}")
        try:
            result = test_func()
            results[test_name] = result is not False
            print(f"{'✅' if results[test_name] else '❌'} Тест '{test_name}': {'ПРОЙДЕН' if results[test_name] else 'ПРОВАЛЕН'}")
        except Exception as e:
            results[test_name] = False
            print(f"❌ Тест '{test_name}' провален с ошибкой: {e}")

    # Итоговый отчет
    print("\n" + "=" * 60)
    print("📊 ИТОГОВЫЙ ОТЧЕТ ТЕСТИРОВАНИЯ")
    print("=" * 60)

    passed = sum(results.values())
    total = len(results)

    for test_name, passed_status in results.items():
        status = "✅ ПРОЙДЕН" if passed_status else "❌ ПРОВАЛЕН"
        print(f"{status} | {test_name}")

    print(f"\n🎯 Результат: {passed}/{total} тестов пройдено ({passed/total*100:.1f}%)")

    if passed == total:
        print("🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ! Система готова к работе.")
    else:
        print("⚠️ Некоторые тесты провалены. Требуется доработка.")


if __name__ == "__main__":
    run_all_tests()