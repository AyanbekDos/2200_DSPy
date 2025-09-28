#!/usr/bin/env python3
"""
Рабочий тест с загрузкой .env файла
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
                    print(f"✅ Загружена переменная: {key}")

def test_working_image():
    """Рабочий тест Gemini"""

    # Загружаем .env
    load_env()

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("❌ GOOGLE_API_KEY не найден")
        return

    print(f"✅ API ключ найден: {api_key[:10]}...")

    # Настройка DSPy
    gemini_pro = dspy.LM(
        model="gemini/gemini-2.5-pro",
        max_tokens=1000,
        temperature=0.1
    )

    print("🔍 Тест: Простой запрос...")
    response = gemini_pro("Сколько будет 2+2? Ответь кратко.")
    print(f"Ответ: {response}")

if __name__ == "__main__":
    test_working_image()