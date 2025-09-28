#!/usr/bin/env python3
"""
Простой тест мультимодальности DSPy с dspy.Image
"""

import dspy
import os
from pathlib import Path

def load_env():
    """Загружает переменные из .env файла"""
    env_file = Path('.env')
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                if '=' in line and not line.startswith('#'):
                    key, value = line.strip().split('=', 1)
                    os.environ[key] = value

# Простая сигнатура для описания изображения
class ImageDescription(dspy.Signature):
    """Опиши что видишь на изображении"""
    image: dspy.Image = dspy.InputField(desc="Изображение для анализа")
    description: str = dspy.OutputField(desc="Краткое описание содержимого изображения")

def test_simple_multimodal():
    """Простой тест мультимодальности"""

    print("🔍 Простой тест dspy.Image...")

    # Загружаем .env
    load_env()

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ GOOGLE_API_KEY не найден")
        return

    print(f"✅ API ключ найден: {api_key[:10]}...")

    # Настройка мультимодального DSPy
    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=1000,
        temperature=0.1
    )
    dspy.configure(lm=gemini_pro)

    # Создаем описатель
    describer = dspy.Predict(ImageDescription)

    # Загружаем изображение
    img = dspy.Image.from_file('test_data/pages_png/page_062.png')
    print("✅ PNG изображение загружено через dspy.Image")

    try:
        # Простой вызов
        result = describer(image=img)

        print(f"🎯 Описание изображения:")
        print(f"   {result.description}")

        return result.description

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_simple_multimodal()