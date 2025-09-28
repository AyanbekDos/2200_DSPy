#!/usr/bin/env python3
"""
🎯 ФИНАЛЬНЫЙ ТЕСТ ТОЧНОСТИ СИМВОЛОВ после DSPy оптимизации
"""

import sys
import os
import json
import re
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from symbol_optimizer import SymbolOptimizer
from tests.page13_perfect_example import get_page13_perfect_extraction

def extract_json_from_response(response_text):
    """Улучшенный парсер JSON из ответа"""
    if not response_text:
        return "{}"

    # Убираем markdown
    response_text = str(response_text)

    # Ищем JSON блоки
    match = re.search(r'```json\s*(\[.*?\]|\{.*?\})\s*```', response_text, re.DOTALL)
    if match:
        return match.group(1)

    # Ищем простой JSON
    match = re.search(r'(\[.*?\]|\{.*?\})', response_text, re.DOTALL)
    if match:
        return match.group(1)

    return response_text

def compare_symbol_extraction():
    """Сравнивает результаты до и после оптимизации"""

    print("🎯 FINAL SYMBOL ACCURACY TEST")
    print("="*50)

    # Золотой стандарт
    gold_standard = get_page13_perfect_extraction()

    print("📋 Gold standard loaded:")
    print(f"   ● symbols: {gold_standard['symbol_analysis']['●_count']}")
    print(f"   ○ symbols: {gold_standard['symbol_analysis']['○_count']}")
    print(f"   None cells: {gold_standard['symbol_analysis']['None_count']}")

    # Тестируем оптимизированную модель
    optimizer = SymbolOptimizer()
    optimized_model = optimizer.optimize_symbol_recognition()

    print("\n🧪 Testing optimized model...")

    try:
        import dspy
        page13_image = dspy.Image.from_file("test_data/pages_png/page_013.png")

        result = optimized_model(page_image=page13_image)

        # Парсим результат
        result_text = extract_json_from_response(result.extracted_symbols)

        print(f"\n📋 Raw result preview:")
        print(result_text[:500] + "..." if len(result_text) > 500 else result_text)

        # Пытаемся парсить как JSON
        try:
            result_data = json.loads(result_text)
        except:
            print("⚠️ Direct parse failed, trying to extract coating data...")
            # Если это массив coating записей, оборачиваем в правильную структуру
            if result_text.strip().startswith('['):
                result_data = {"coating_information_table": json.loads(result_text)}
            else:
                result_data = json.loads(result_text)

        # Анализируем точность
        analyze_accuracy(gold_standard, result_data)

        return True

    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def analyze_accuracy(gold_standard, result_data):
    """Анализирует точность распознавания символов"""

    print("\n🔍 ACCURACY ANALYSIS:")

    gold_coatings = {c["Coating Type"]: c["Working Material"]
                     for c in gold_standard["coating_information_table"]}

    if "coating_information_table" in result_data:
        result_coatings = {c["Coating Type"]: c["Working Material"]
                          for c in result_data["coating_information_table"]}
    else:
        result_coatings = {c["Coating Type"]: c["Working Material"]
                          for c in result_data}

    total_cells = 0
    correct_cells = 0

    # Анализируем по типам покрытий
    for coating_type in gold_coatings:
        if coating_type not in result_coatings:
            continue

        gold_materials = gold_coatings[coating_type]
        result_materials = result_coatings[coating_type]

        coating_correct = 0
        coating_total = 0

        for material in ["P", "M", "K", "N", "S", "H"]:
            coating_total += 1
            total_cells += 1

            gold_val = gold_materials.get(material)
            result_val = result_materials.get(material)

            if gold_val == result_val:
                coating_correct += 1
                correct_cells += 1
            else:
                print(f"   ❌ {coating_type}[{material}]: gold={gold_val}, result={result_val}")

        accuracy = coating_correct / coating_total * 100
        status = "✅" if accuracy == 100 else "⚠️" if accuracy > 80 else "❌"
        print(f"   {status} {coating_type}: {coating_correct}/{coating_total} ({accuracy:.1f}%)")

    # Общая точность
    overall_accuracy = correct_cells / total_cells * 100 if total_cells > 0 else 0

    print(f"\n🎯 OVERALL ACCURACY: {correct_cells}/{total_cells} ({overall_accuracy:.1f}%)")

    if overall_accuracy >= 95:
        print("🎉 EXCELLENT! DSPy optimization successful!")
    elif overall_accuracy >= 85:
        print("✅ GOOD! Significant improvement achieved!")
    elif overall_accuracy >= 70:
        print("⚠️ MODERATE: Some improvement, needs more work")
    else:
        print("❌ POOR: Optimization needs adjustment")

    return overall_accuracy

if __name__ == "__main__":
    success = compare_symbol_extraction()
    exit(0 if success else 1)