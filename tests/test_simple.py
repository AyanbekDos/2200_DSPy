"""
Простой тест для проверки базовой функциональности без внешних зависимостей
"""

import json
from pathlib import Path
import sys

# Добавляем корневую директорию в путь
sys.path.append(str(Path(__file__).parent.parent))


def test_mock_data_structure():
    """Проверка структуры мок-данных"""
    print("📁 ТЕСТ: Структура мок-данных")
    print("-" * 40)

    # Проверяем наличие основных файлов и директорий
    base_dir = Path(".")
    mock_dir = base_dir / "mock_data"

    checks = [
        (mock_dir / "ascii_snapshots" / "catalog1_full_snapshot.txt", "ASCII снимок каталога"),
        (mock_dir / "page_images" / "catalog1", "Директория PNG страниц"),
        (mock_dir / "page_images" / "catalog1" / "page_001_cover.png", "PNG обложка"),
        (mock_dir / "page_images" / "catalog1" / "page_003_endmills_standard.png", "PNG страница продуктов"),
        (mock_dir / "page_images" / "catalog1" / "page_096_index.png", "PNG индекс"),
    ]

    all_passed = True

    for path, description in checks:
        exists = path.exists()
        status = "✅" if exists else "❌"
        print(f"{status} {description}: {path}")

        if not exists:
            all_passed = False

    return all_passed


def test_ascii_content():
    """Проверка содержимого ASCII снимка"""
    print("\n📄 ТЕСТ: Содержимое ASCII снимка")
    print("-" * 40)

    ascii_file = Path("mock_data/ascii_snapshots/catalog1_full_snapshot.txt")

    if not ascii_file.exists():
        print("❌ ASCII файл не найден")
        return False

    with open(ascii_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Проверяем ключевые элементы
    checks = [
        ("PRECISION TOOLS CATALOG 2024", "Название каталога"),
        ("ACME Industrial Tools", "Название компании"),
        ("PAGE 1", "Разметка страниц"),
        ("TABLE OF CONTENTS", "Содержание"),
        ("Part Number", "Таблицы продуктов"),
        ("EM2F-001", "Артикулы продуктов"),
        ("Cutting Parameters", "Параметры резания"),
        ("ALPHABETICAL INDEX", "Индекс"),
        ("Icon Reference", "Справочник иконок"),
    ]

    all_passed = True

    for search_text, description in checks:
        found = search_text in content
        status = "✅" if found else "❌"
        print(f"{status} {description}: '{search_text}'")

        if not found:
            all_passed = False

    print(f"\n📊 Размер ASCII файла: {len(content)} символов")
    print(f"📊 Количество страниц: {content.count('PAGE ')}")

    return all_passed


def test_png_files():
    """Проверка PNG файлов"""
    print("\n🖼️ ТЕСТ: PNG файлы")
    print("-" * 40)

    png_dir = Path("mock_data/page_images/catalog1")

    if not png_dir.exists():
        print("❌ Директория PNG не найдена")
        return False

    png_files = list(png_dir.glob("*.png"))

    if not png_files:
        print("❌ PNG файлы не найдены")
        return False

    expected_files = [
        "page_001_cover.png",
        "page_002_toc.png",
        "page_003_endmills_standard.png",
        "page_004_endmills_enhanced.png",
        "page_096_index.png"
    ]

    all_passed = True

    for expected_file in expected_files:
        file_path = png_dir / expected_file
        exists = file_path.exists()
        status = "✅" if exists else "❌"

        if exists:
            size = file_path.stat().st_size
            print(f"{status} {expected_file}: {size} байт")
        else:
            print(f"{status} {expected_file}: ОТСУТСТВУЕТ")
            all_passed = False

    return all_passed


def test_project_structure():
    """Проверка структуры проекта"""
    print("\n🏗️ ТЕСТ: Структура проекта")
    print("-" * 40)

    expected_structure = [
        ("src/dspy_modules.py", "DSPy модули"),
        ("tests/test_catalog_processing.py", "Основные тесты"),
        ("temp/create_mock_catalog_pages.py", "Генератор PNG"),
        ("DSPy.md", "Документация DSPy"),
        ("лоигка_работы.md", "Логика работы"),
        ("gemini_models.md", "Описание Gemini моделей"),
    ]

    all_passed = True

    for file_path, description in expected_structure:
        path = Path(file_path)
        exists = path.exists()
        status = "✅" if exists else "❌"
        print(f"{status} {description}: {file_path}")

        if not exists:
            all_passed = False

    return all_passed


def test_catalog_page_categories():
    """Анализ категорий страниц в ASCII снимке"""
    print("\n📋 ТЕСТ: Анализ категорий страниц")
    print("-" * 40)

    ascii_file = Path("mock_data/ascii_snapshots/catalog1_full_snapshot.txt")

    if not ascii_file.exists():
        print("❌ ASCII файл не найден")
        return False

    with open(ascii_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Анализируем страницы
    pages = content.split("====================")
    page_info = {}

    for page in pages:
        if "PAGE " in page:
            lines = page.strip().split('\n')
            page_line = next((line for line in lines if "PAGE " in line), None)
            if page_line:
                try:
                    page_num = int(page_line.split("PAGE ")[1].split()[0])

                    # Определяем тип страницы по содержимому
                    if "CATALOG" in page and "2024" in page:
                        page_type = "Cover"
                    elif "TABLE OF CONTENTS" in page:
                        page_type = "TableOfContents"
                    elif "Part Number" in page and "Diameter" in page:
                        if "Special Features" in page or "Coating" in page:
                            page_type = "ProductSeriesPage_Enhanced"
                        else:
                            page_type = "ProductSeriesPage_Standard"
                    elif "ALPHABETICAL INDEX" in page:
                        page_type = "IndexPage"
                    elif "TECHNICAL SPECIFICATIONS" in page:
                        page_type = "TechnicalPage"
                    elif "WARRANTY" in page:
                        page_type = "WarrantyPage"
                    else:
                        page_type = "Other"

                    page_info[page_num] = page_type
                except (ValueError, IndexError):
                    continue

    # Выводим результаты
    categories = {}
    for page_num, page_type in sorted(page_info.items()):
        if page_type not in categories:
            categories[page_type] = []
        categories[page_type].append(page_num)
        print(f"📄 Страница {page_num:3d}: {page_type}")

    print(f"\n📊 Найдено категорий: {len(categories)}")
    for category, pages in categories.items():
        print(f"   {category}: {len(pages)} страниц {pages}")

    return True


def run_simple_tests():
    """Запуск простых тестов без внешних зависимостей"""
    print("🧪 ПРОСТЫЕ ТЕСТЫ СИСТЕМЫ")
    print("=" * 50)

    tests = [
        ("Структура мок-данных", test_mock_data_structure),
        ("Содержимое ASCII", test_ascii_content),
        ("PNG файлы", test_png_files),
        ("Структура проекта", test_project_structure),
        ("Категории страниц", test_catalog_page_categories),
    ]

    results = {}
    for test_name, test_func in tests:
        try:
            result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f"❌ Ошибка в тесте '{test_name}': {e}")
            results[test_name] = False

    # Итоги
    print("\n" + "=" * 50)
    print("📊 РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
    print("=" * 50)

    passed = sum(results.values())
    total = len(results)

    for test_name, status in results.items():
        icon = "✅" if status else "❌"
        print(f"{icon} {test_name}")

    print(f"\n🎯 Пройдено: {passed}/{total} ({passed/total*100:.1f}%)")

    if passed == total:
        print("🎉 ВСЕ ПРОСТЫЕ ТЕСТЫ ПРОЙДЕНЫ!")
        print("💡 Мок-данные готовы для тестирования DSPy пайплайна")
    else:
        print("⚠️ Некоторые тесты провалены. Проверьте структуру данных.")


if __name__ == "__main__":
    run_simple_tests()