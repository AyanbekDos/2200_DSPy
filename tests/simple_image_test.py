#!/usr/bin/env python3
"""
Простой тест отправки изображения в Gemini
"""

import dspy
import os
import base64

def test_simple_image():
    """Простой тест изображения"""

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ GOOGLE_API_KEY не найден")
        return

    # Настройка DSPy с Gemini Vision
    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=500,
        temperature=0.1
    )

    # Загружаем PNG
    with open('test_data/pages_png/page_062.png', 'rb') as f:
        image_data = f.read()

    # Простой промпт без base64
    print("🔍 Тест 1: Простой текстовый промпт...")
    response1 = gemini_pro("Какую страницу ты видишь?")
    print(f"Ответ: {response1}")

    print("\n🔍 Тест 2: Проверка работы модели...")
    response2 = gemini_pro("Сколько будет 2+2?")
    print(f"Ответ: {response2}")

if __name__ == "__main__":
    test_simple_image()