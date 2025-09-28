"""
Скрипт для создания тестового каталога из Winstar-Фрезерование
Вырезаем страницы 13, 14 и с 62 по 74 - там все интересные варианты
"""

import fitz  # PyMuPDF
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def extract_pages_from_pdf(input_pdf_path: str, pages_to_extract: list, output_pdf_path: str):
    """Извлекает указанные страницы из PDF и создает новый PDF"""

    logger.info(f"📖 Открываем PDF: {input_pdf_path}")

    # Открываем исходный PDF
    doc = fitz.open(input_pdf_path)

    # Создаем новый PDF документ
    new_doc = fitz.open()

    logger.info(f"📄 Общее количество страниц в источнике: {len(doc)}")
    logger.info(f"📋 Страницы для извлечения: {pages_to_extract}")

    extracted_count = 0

    for page_num in pages_to_extract:
        # PyMuPDF использует 0-индексацию, а мы 1-индексацию
        page_index = page_num - 1

        if 0 <= page_index < len(doc):
            # Получаем страницу
            page = doc[page_index]

            # Вставляем страницу в новый документ
            new_doc.insert_pdf(doc, from_page=page_index, to_page=page_index)

            logger.info(f"✅ Извлечена страница {page_num}")
            extracted_count += 1
        else:
            logger.warning(f"⚠️ Страница {page_num} не существует (всего {len(doc)} страниц)")

    # Сохраняем новый PDF
    new_doc.save(output_pdf_path)
    new_doc.close()
    doc.close()

    logger.info(f"💾 Тестовый каталог сохранен: {output_pdf_path}")
    logger.info(f"📊 Извлечено страниц: {extracted_count}")

    return extracted_count


def extract_ascii_pages(input_ascii_path: str, pages_to_extract: list, output_ascii_path: str):
    """Извлекает указанные страницы из ASCII файла"""

    logger.info(f"📖 Читаем ASCII файл: {input_ascii_path}")

    with open(input_ascii_path, 'r', encoding='utf-8') as f:
        content = f.read()

    logger.info(f"📄 Размер ASCII файла: {len(content)} символов")

    # Разбиваем на страницы
    pages = content.split('PAGE ')
    logger.info(f"📋 Найдено страниц в ASCII: {len(pages) - 1}")  # -1 так как первый элемент до PAGE

    # Создаем новый ASCII файл
    extracted_pages = []

    # Добавляем заголовок (до первой PAGE)
    if pages[0].strip():
        extracted_pages.append(pages[0])

    extracted_count = 0

    for page_num in pages_to_extract:
        # Ищем страницу в ASCII
        page_found = False

        for i, page_content in enumerate(pages[1:], 1):  # начинаем с 1, так как 0 - заголовок
            if page_content.strip().startswith(f'{page_num}'):
                extracted_pages.append('PAGE ' + page_content)
                logger.info(f"✅ Извлечена ASCII страница {page_num}")
                extracted_count += 1
                page_found = True
                break

        if not page_found:
            logger.warning(f"⚠️ ASCII страница {page_num} не найдена")

    # Сохраняем новый ASCII файл
    new_content = ''.join(extracted_pages)

    with open(output_ascii_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

    logger.info(f"💾 Тестовый ASCII сохранен: {output_ascii_path}")
    logger.info(f"📊 Извлечено ASCII страниц: {extracted_count}")
    logger.info(f"📄 Размер нового файла: {len(new_content)} символов")

    return extracted_count


def create_test_catalog():
    """Создает тестовый каталог"""

    print("🏗️ СОЗДАНИЕ ТЕСТОВОГО КАТАЛОГА WINSTAR")
    print("=" * 50)

    # Пути к файлам
    source_pdf = "pdfs/Winstar-Фрезерование.pdf"
    source_ascii = "textract_ascii_output/Winstar-фрезирование-raw-textract_trp_ascii_summary.txt"

    # Создаем директорию для тестовых данных
    test_dir = Path("test_data")
    test_dir.mkdir(exist_ok=True)

    # Выходные файлы
    output_pdf = test_dir / "winstar_test_catalog.pdf"
    output_ascii = test_dir / "winstar_test_catalog_ascii.txt"

    # Страницы для извлечения (13, 14, 62-74)
    pages_to_extract = [13, 14] + list(range(62, 75))  # 62-74 включительно

    logger.info(f"🎯 Целевые страницы: {pages_to_extract}")
    logger.info(f"🎯 Всего страниц для извлечения: {len(pages_to_extract)}")

    # Проверяем наличие исходных файлов
    if not Path(source_pdf).exists():
        logger.error(f"❌ PDF файл не найден: {source_pdf}")
        return False

    if not Path(source_ascii).exists():
        logger.error(f"❌ ASCII файл не найден: {source_ascii}")
        return False

    # Извлекаем страницы из PDF
    print("\n📖 Извлечение страниц из PDF...")
    try:
        pdf_count = extract_pages_from_pdf(source_pdf, pages_to_extract, str(output_pdf))
    except Exception as e:
        logger.error(f"❌ Ошибка извлечения PDF: {e}")
        return False

    # Извлекаем страницы из ASCII
    print("\n📄 Извлечение страниц из ASCII...")
    try:
        ascii_count = extract_ascii_pages(source_ascii, pages_to_extract, str(output_ascii))
    except Exception as e:
        logger.error(f"❌ Ошибка извлечения ASCII: {e}")
        return False

    # Итоговый отчет
    print("\n" + "=" * 50)
    print("📊 ОТЧЕТ О СОЗДАНИИ ТЕСТОВОГО КАТАЛОГА")
    print("=" * 50)
    print(f"📁 Исходный PDF: {source_pdf}")
    print(f"📁 Исходный ASCII: {source_ascii}")
    print(f"📁 Тестовый PDF: {output_pdf}")
    print(f"📁 Тестовый ASCII: {output_ascii}")
    print(f"📋 Целевые страницы: {pages_to_extract}")
    print(f"✅ PDF страниц извлечено: {pdf_count}")
    print(f"✅ ASCII страниц извлечено: {ascii_count}")

    if pdf_count > 0 and ascii_count > 0:
        print("\n🎉 ТЕСТОВЫЙ КАТАЛОГ УСПЕШНО СОЗДАН!")
        print(f"📁 Результаты в директории: {test_dir}")

        # Создаем также директорию для PNG страниц
        png_dir = test_dir / "pages_png"
        png_dir.mkdir(exist_ok=True)
        print(f"📁 Директория для PNG страниц: {png_dir}")

        print("\n💡 СЛЕДУЮЩИЕ ШАГИ:")
        print("1. Конвертируйте PDF в PNG страницы")
        print("2. Запустите DSPy пайплайн на тестовых данных")
        print("3. Проверьте результаты обработки")

        return True
    else:
        print("\n❌ ОШИБКА СОЗДАНИЯ ТЕСТОВОГО КАТАЛОГА")
        return False


if __name__ == "__main__":
    try:
        success = create_test_catalog()
        if not success:
            exit(1)
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        exit(1)