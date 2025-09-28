"""
Переименование PNG файлов в соответствии с реальными номерами страниц из ASCII
"""

import re
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def extract_page_numbers_from_ascii(ascii_file: str) -> list:
    """Извлекает реальные номера страниц из ASCII файла в порядке их появления"""

    with open(ascii_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # Ищем все "PAGE X" в порядке появления
    page_pattern = r'PAGE\s+(\d+)'
    matches = re.findall(page_pattern, content)

    # Конвертируем в числа
    page_numbers = [int(match) for match in matches]

    logger.info(f"📄 Найдено страниц в ASCII: {len(page_numbers)}")
    logger.info(f"📋 Номера страниц: {page_numbers}")

    return page_numbers


def rename_png_files(png_dir: str, page_numbers: list):
    """Переименовывает PNG файлы согласно реальным номерам страниц"""

    png_path = Path(png_dir)

    # Находим все PNG файлы в порядке их номеров
    png_files = sorted(png_path.glob("page_*.png"))

    logger.info(f"🖼️ Найдено PNG файлов: {len(png_files)}")

    if len(png_files) != len(page_numbers):
        logger.error(f"❌ Несоответствие количества файлов: {len(png_files)} PNG vs {len(page_numbers)} страниц")
        return False

    # Создаем временные имена для избежания конфликтов
    temp_files = []

    # Этап 1: Переименовываем во временные имена
    for i, png_file in enumerate(png_files):
        temp_name = png_path / f"temp_{i:03d}.png"
        png_file.rename(temp_name)
        temp_files.append(temp_name)
        logger.info(f"🔄 {png_file.name} → {temp_name.name}")

    # Этап 2: Переименовываем в финальные имена
    for i, temp_file in enumerate(temp_files):
        real_page_num = page_numbers[i]
        final_name = png_path / f"page_{real_page_num:03d}.png"

        temp_file.rename(final_name)
        logger.info(f"✅ {temp_file.name} → {final_name.name}")

    logger.info("🎉 Переименование завершено!")
    return True


def main():
    """Главная функция"""

    print("🔧 ИСПРАВЛЕНИЕ ИМЕН PNG ФАЙЛОВ")
    print("=" * 50)

    ascii_file = "test_data/winstar_test_catalog_ascii.txt"
    png_dir = "test_data/pages_png"

    # Проверяем файлы
    if not Path(ascii_file).exists():
        logger.error(f"❌ ASCII файл не найден: {ascii_file}")
        return False

    if not Path(png_dir).exists():
        logger.error(f"❌ PNG директория не найдена: {png_dir}")
        return False

    # Извлекаем номера страниц
    page_numbers = extract_page_numbers_from_ascii(ascii_file)

    if not page_numbers:
        logger.error("❌ Номера страниц не найдены в ASCII файле")
        return False

    # Показываем сопоставление
    png_files = sorted(Path(png_dir).glob("page_*.png"))

    print(f"\n📋 СОПОСТАВЛЕНИЕ ФАЙЛОВ:")
    print(f"{'Текущее имя':<15} | {'Новое имя':<15} | {'Реальная страница'}")
    print("-" * 55)

    for i, png_file in enumerate(png_files):
        if i < len(page_numbers):
            real_page = page_numbers[i]
            new_name = f"page_{real_page:03d}.png"
            print(f"{png_file.name:<15} | {new_name:<15} | {real_page}")

    # Подтверждение
    print(f"\n🤔 Переименовать {len(png_files)} файлов? (y/n): ", end="")
    confirm = input().lower().strip()

    if confirm != 'y':
        logger.info("❌ Переименование отменено")
        return False

    # Переименовываем
    success = rename_png_files(png_dir, page_numbers)

    if success:
        print(f"\n🎉 ПЕРЕИМЕНОВАНИЕ УСПЕШНО ЗАВЕРШЕНО!")

        # Показываем результат
        final_files = sorted(Path(png_dir).glob("page_*.png"))
        print(f"\n📁 ИТОГОВЫЕ ФАЙЛЫ:")
        for png_file in final_files:
            print(f"   {png_file.name}")

        print(f"\n💡 Теперь DSPy пайплайн сможет найти страницы по их реальным номерам!")

    return success


if __name__ == "__main__":
    success = main()
    if not success:
        exit(1)