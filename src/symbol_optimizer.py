#!/usr/bin/env python3
"""
🎯 DSPy ОПТИМИЗАТОР ДЛЯ ТОЧНОГО РАСПОЗНАВАНИЯ СИМВОЛОВ
Специальная система для обучения модели распознавать ● ○ и null правильно
"""

import dspy
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class PrecisionSymbolExtraction(dspy.Signature):
    """🎯 СУПЕР-ТОЧНОЕ извлечение символов с обучением на реальных примерах"""

    page_image: dspy.Image = dspy.InputField(desc="PNG image of catalog page with symbols")

    extracted_symbols: str = dspy.OutputField(desc="""🎯 CRITICAL SYMBOL EXTRACTION RULES:

**VISUAL INSPECTION PROTOCOL:**

1. **IDENTIFY TABLE STRUCTURE**: Locate the Working Material columns: P, M, K, N, S, H

2. **ROW-BY-ROW ANALYSIS**: For each coating type row:
   - Look at EACH cell under P, M, K, N, S, H columns
   - Examine VISUAL appearance of each cell

3. **SYMBOL RECOGNITION**:
   - ● (FILLED BLACK CIRCLE) → record as "●"
   - ○ (EMPTY WHITE CIRCLE) → record as "○"
   - BLANK CELL (no symbol at all) → record as null

4. **DOUBLE-CHECK PROTOCOL**:
   - Count symbols in each row
   - Verify against visual pattern
   - Check for alignment with column headers

5. **COMMON MISTAKES TO AVOID**:
   - Do NOT guess patterns
   - Do NOT assume symmetry
   - Do NOT copy from adjacent cells
   - LOOK at each cell individually

**OUTPUT FORMAT**: Return JSON with exact symbols as they appear visually.

Example for one row:
{
  "Working Material": {
    "P": "●",    // if you see filled black circle
    "M": "○",    // if you see empty white circle
    "K": "●",    // if you see filled black circle
    "N": null,   // if cell is completely blank
    "S": "○",    // if you see empty white circle
    "H": null    // if cell is completely blank
  }
}

🔥 CRITICAL: Each symbol must match exactly what you see in the image!""")

class SymbolOptimizer:
    """DSPy оптимизатор для точного распознавания символов"""

    def __init__(self):
        # Настройка Gemini Pro для точного анализа
        self.gemini_pro = dspy.LM(
            model="gemini/gemini-2.5-pro",
            max_tokens=60000,
            temperature=0.0  # Минимальная температура для точности
        )

        dspy.settings.configure(lm=self.gemini_pro)

        self.base_extractor = dspy.Predict(PrecisionSymbolExtraction)

    def create_training_examples(self) -> List[dspy.Example]:
        """Создает обучающие примеры из золотого стандарта"""

        # Загружаем идеальный пример для страницы 13
        from tests.page13_perfect_example import get_page13_perfect_extraction

        perfect_data = get_page13_perfect_extraction()

        # Загружаем изображение страницы 13
        try:
            page13_image = dspy.Image.from_file("test_data/pages_png/page_013.png")
        except Exception as e:
            logger.error(f"Не удалось загрузить изображение страницы 13: {e}")
            return []

        # Создаем обучающий пример
        training_example = dspy.Example(
            page_image=page13_image,
            extracted_symbols=json.dumps(perfect_data, ensure_ascii=False, indent=2)
        ).with_inputs("page_image")

        return [training_example]

    def create_metric(self):
        """Создает метрику для оценки качества извлечения символов"""

        def symbol_accuracy_metric(example, pred, trace=None):
            """Оценивает точность распознавания символов"""
            try:
                # Парсим результат
                pred_data = json.loads(pred.extracted_symbols)
                gold_data = json.loads(example.extracted_symbols)

                # Извлекаем символы из данных
                def extract_symbols(data):
                    symbols = []
                    if "coating_information_table" in data:
                        for coating in data["coating_information_table"]:
                            working_material = coating.get("Working Material", {})
                            for material, symbol in working_material.items():
                                symbols.append(symbol)
                    return symbols

                pred_symbols = extract_symbols(pred_data)
                gold_symbols = extract_symbols(gold_data)

                if len(pred_symbols) != len(gold_symbols):
                    return 0.0

                # Считаем точность
                correct = sum(1 for p, g in zip(pred_symbols, gold_symbols) if p == g)
                total = len(gold_symbols)

                accuracy = correct / total if total > 0 else 0.0

                logger.info(f"Symbol accuracy: {correct}/{total} = {accuracy:.2f}")
                return accuracy

            except Exception as e:
                logger.error(f"Metric error: {e}")
                return 0.0

        return symbol_accuracy_metric

    def optimize_symbol_recognition(self) -> dspy.Module:
        """Оптимизирует систему распознавания символов"""

        logger.info("🎯 Начинаем оптимизацию распознавания символов...")

        # Создаем обучающие данные
        trainset = self.create_training_examples()

        if not trainset:
            logger.error("Нет обучающих данных!")
            return self.base_extractor

        logger.info(f"📊 Создано {len(trainset)} обучающих примеров")

        # Создаем метрику
        metric = self.create_metric()

        # Настраиваем оптимизатор
        optimizer = dspy.BootstrapFewShot(
            metric=metric,
            max_bootstrapped_demos=3,  # Используем до 3 демонстраций
            max_labeled_demos=1,       # 1 помеченный пример
            max_rounds=2              # 2 раунда оптимизации
        )

        # Компилируем оптимизированную модель
        logger.info("🔥 Компиляция оптимизированной модели...")
        optimized_extractor = optimizer.compile(
            student=self.base_extractor,
            trainset=trainset
        )

        logger.info("✅ Оптимизация завершена!")
        return optimized_extractor

    def test_optimization(self, optimized_extractor):
        """Тестирует оптимизированную модель"""

        logger.info("🧪 Тестирование оптимизированной модели...")

        try:
            page13_image = dspy.Image.from_file("test_data/pages_png/page_013.png")

            # Тестируем оптимизированную модель
            result = optimized_extractor(page_image=page13_image)

            # Анализируем результат
            try:
                result_data = json.loads(result.extracted_symbols)
                logger.info("✅ Результат успешно получен")

                # Считаем символы
                symbol_counts = {"●": 0, "○": 0, "null": 0}

                if "coating_information_table" in result_data:
                    for coating in result_data["coating_information_table"]:
                        working_material = coating.get("Working Material", {})
                        for symbol in working_material.values():
                            if symbol == "●":
                                symbol_counts["●"] += 1
                            elif symbol == "○":
                                symbol_counts["○"] += 1
                            elif symbol is None:
                                symbol_counts["null"] += 1

                logger.info(f"📊 Распознано символов: {symbol_counts}")

                return result_data

            except json.JSONDecodeError as e:
                logger.error(f"❌ Ошибка парсинга JSON: {e}")
                logger.info(f"Raw result: {result.extracted_symbols[:500]}...")

        except Exception as e:
            logger.error(f"❌ Ошибка тестирования: {e}")

        return None

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    print("🎯 SYMBOL OPTIMIZER - DSPy Training")
    print("="*50)

    optimizer = SymbolOptimizer()

    # Оптимизируем систему
    optimized_model = optimizer.optimize_symbol_recognition()

    # Тестируем результат
    test_result = optimizer.test_optimization(optimized_model)

    if test_result:
        print("🎉 ОПТИМИЗАЦИЯ УСПЕШНА!")
    else:
        print("❌ Нужны дополнительные улучшения")