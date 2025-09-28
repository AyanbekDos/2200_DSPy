#!/usr/bin/env python3
"""
Тест для проверки правильной отправки изображений в Gemini через DSPy
"""

import dspy
import os
import base64
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_image_sending():
    """Тестирует отправку изображения в Gemini"""

    # Настройка DSPy
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.error("❌ GOOGLE_API_KEY не найден")
        return

    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=1000,
        temperature=0.1
    )

    # Загружаем изображение
    with open('test_data/pages_png/page_062.png', 'rb') as f:
        image_data = f.read()

    image_base64 = base64.b64encode(image_data).decode('utf-8')

    # Тест 1: Простое описание изображения
    logger.info("🔍 Тест 1: Описание изображения...")

    prompt1 = f"""
Опиши что ты видишь на этом изображении технической страницы.

Изображение: data:image/png;base64,{image_base64}

Назови:
1. Основной заголовок страницы
2. Серию продукта (большими буквами)
3. Первый артикул в таблице
"""

    try:
        response1 = gemini_pro(prompt1)
        print("\n🎯 ОТВЕТ GEMINI (описание):")
        print(response1)
        print("\n" + "="*50)

    except Exception as e:
        logger.error(f"❌ Ошибка тест 1: {e}")

    # Тест 2: Альтернативный способ отправки
    logger.info("🔍 Тест 2: Альтернативный формат...")

    try:
        # Попробуем другой формат
        message = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Какой заголовок у этой страницы?"},
                    {"type": "image", "image": f"data:image/png;base64,{image_base64}"}
                ]
            }
        ]

        response2 = gemini_pro(message)
        print("\n🎯 ОТВЕТ GEMINI (альтернативный):")
        print(response2)
        print("\n" + "="*50)

    except Exception as e:
        logger.error(f"❌ Ошибка тест 2: {e}")

if __name__ == "__main__":
    test_image_sending()