"""
Конвертация тестового PDF каталога в PNG страницы
"""

import fitz  # PyMuPDF
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def convert_pdf_to_png(pdf_path: str, output_dir: str, dpi: int = 150):
    """Конвертирует PDF в PNG страницы"""

    logger.info(f"📖 Открываем PDF: {pdf_path}")

    # Открываем PDF
    doc = fitz.open(pdf_path)

    # Создаем выходную директорию
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    logger.info(f"📄 Количество страниц: {len(doc)}")
    logger.info(f"📁 Выходная директория: {output_path}")

    converted_count = 0

    for page_num in range(len(doc)):
        # Получаем страницу
        page = doc[page_num]

        # Создаем матрицу для рендеринга с заданным DPI
        mat = fitz.Matrix(dpi/72, dpi/72)  # 72 DPI - базовое разрешение PDF

        # Рендерим страницу в изображение
        pix = page.get_pixmap(matrix=mat)

        # Формируем имя файла
        png_filename = f"page_{page_num + 1:03d}.png"
        png_path = output_path / png_filename

        # Сохраняем PNG
        pix.save(str(png_path))

        logger.info(f"✅ Конвертирована страница {page_num + 1} → {png_filename}")
        converted_count += 1

    doc.close()

    logger.info(f"🎉 Конвертация завершена: {converted_count} страниц")

    return converted_count


def main():
    """Главная функция"""

    print("🖼️ КОНВЕРТАЦИЯ PDF В PNG СТРАНИЦЫ")
    print("=" * 50)

    # Пути
    pdf_path = "test_data/winstar_test_catalog.pdf"
    output_dir = "test_data/pages_png"

    # Проверяем наличие PDF
    if not Path(pdf_path).exists():
        logger.error(f"❌ PDF файл не найден: {pdf_path}")
        logger.error("💡 Сначала запустите tests/create_test_catalog.py")
        return False

    # Конвертируем
    try:
        converted_count = convert_pdf_to_png(pdf_path, output_dir, dpi=150)

        print("\n" + "=" * 50)
        print("📊 ОТЧЕТ О КОНВЕРТАЦИИ")
        print("=" * 50)
        print(f"📁 Исходный PDF: {pdf_path}")
        print(f"📁 PNG директория: {output_dir}")
        print(f"✅ Конвертировано страниц: {converted_count}")
        print(f"🖼️ Разрешение: 150 DPI")

        # Показываем созданные файлы
        png_files = list(Path(output_dir).glob("*.png"))
        print(f"\n📄 Созданные PNG файлы:")
        for png_file in sorted(png_files):
            file_size = png_file.stat().st_size
            print(f"   {png_file.name}: {file_size:,} байт")

        print(f"\n🎉 КОНВЕРТАЦИЯ УСПЕШНО ЗАВЕРШЕНА!")
        print(f"📁 Все PNG файлы в: {output_dir}")

        return True

    except Exception as e:
        logger.error(f"❌ Ошибка конвертации: {e}")
        return False


if __name__ == "__main__":
    success = main()
    if not success:
        exit(1)