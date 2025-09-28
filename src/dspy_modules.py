
"""
Улучшенный процессор каталогов с DSPy-оптимизированной логкой группировки.

ЭТАПЫ:
1. Анализ структуры каталога (DSPy-оптимизированный, Gemini 2.5 Pro) - ASCII снимок → структурная карта
2. Генерация промптов (Gemini 2.5 Pro) - структура + PNG примеры → конфигурация
3. Массовое извлечение (Gemini 2.5 Flash) - PNG страницы + промпты → данные
"""

import dspy
import json
import re
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
import os
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def extract_json_from_response(response) -> str:
    """🔥 ENHANCED: Извлекает JSON из ответа Gemini с улучшенной обработкой ошибок и восстановлением."""
    if isinstance(response, list):
        response_str = ''.join(response)
    else:
        response_str = str(response)

    # Удаляем возможные markdown блоки
    match = re.search(r'```json\s*(\{.*\}|\[.*\])\s*```', response_str, re.DOTALL)
    if match:
        return match.group(1)

    # Ищем JSON объект
    start_idx = response_str.find('{')
    end_idx = response_str.rfind('}') + 1
    if start_idx != -1 and end_idx != 0:
        potential_json = response_str[start_idx:end_idx]
        # 🔥 ENHANCED: Пытаемся починить частые проблемы JSON
        potential_json = _fix_common_json_issues(potential_json)
        return potential_json

    # Ищем JSON массив
    start_idx = response_str.find('[')
    end_idx = response_str.rfind(']') + 1
    if start_idx != -1 and end_idx != 0:
        potential_json = response_str[start_idx:end_idx]
        potential_json = _fix_common_json_issues(potential_json)
        return potential_json

    logger.error(f"❌ JSON не найден в ответе: {response_str[:200]}...")
    return "{}"

def _fix_common_json_issues(json_str: str) -> str:
    """🔥 ENHANCED: Исправляет частые проблемы с JSON синтаксисом."""
    try:
        # Проверяем, что JSON валиден
        json.loads(json_str)
        return json_str
    except json.JSONDecodeError as e:
        logger.warning(f"⚠️ JSON syntax issue detected, attempting to fix: {str(e)[:100]}...")

        # Исправляем частые проблемы:

        # 1. Незакрытые строки с символами
        fixed_str = json_str

        # 2. Проблемы с экранированием символов ● ○
        fixed_str = fixed_str.replace('●', '\\u25cf')
        fixed_str = fixed_str.replace('○', '\\u25cb')
        fixed_str = fixed_str.replace('◆', '\\u25c6')
        fixed_str = fixed_str.replace('◇', '\\u25c7')

        # 3. Проблемы с математическими символами
        fixed_str = fixed_str.replace('±', '\\u00b1')
        fixed_str = fixed_str.replace('×', '\\u00d7')
        fixed_str = fixed_str.replace('÷', '\\u00f7')
        fixed_str = fixed_str.replace('⌀', '\\u2300')

        # 4. Исправляем trailing commas
        fixed_str = re.sub(r',\s*}', '}', fixed_str)
        fixed_str = re.sub(r',\s*]', ']', fixed_str)

        # 5. Исправляем незакрытые кавычки
        fixed_str = re.sub(r'\"([^\"]*?)\\n([^\"]*?)\"', r'\"\\1\\\\n\\2\"', fixed_str)

        try:
            json.loads(fixed_str)
            logger.info("✅ JSON syntax fixed successfully!")
            return fixed_str
        except:
            logger.error("❌ Could not fix JSON syntax, returning original")
            return json_str

# --- DSPy Signatures ---
class CatalogGrouperSignature(dspy.Signature):
    """
    Analyzes the entire catalog's ASCII content to group pages by the required JSON template type.
    """
    catalog_content = dspy.InputField(desc="The full ASCII content of an entire technical catalog.")
    template_groups = dspy.OutputField(
        desc="A JSON object grouping page numbers by the required template type (e.g., StandardProductPage, Special_TableOfContents)."
    )

class BatchCatalogJSONExtraction(dspy.Signature):
    """🔥 ENHANCED Revolutionary approach: Complete pixel-level JSON data extraction from catalog pages with advanced symbol recognition."""

    context_prompt: str = dspy.InputField(desc="The textual context and instructions for the batch extraction task.")
    page_images: List[dspy.Image] = dspy.InputField(desc="A list of PNG images of catalog pages to be processed.")

    extracted_json_data: str = dspy.OutputField(desc='''🔥 ENHANCED EXTRACTION: Extract COMPLETE and ACCURATE JSON data from ALL pages with PIXEL-LEVEL PRECISION.

**🎯 FOCUS ON TECHNICAL DATA WITH MAXIMUM PRECISION:**

1.  **📋 TABLES**: Extract ALL tables row-by-row, column-by-column with pixel precision:
    - Main product tables
    - Cutting data tables
    - Specification tables
    - **EMPTY CELLS**: Record as null (very important - empty cells ARE data!)
    - **MERGED CELLS**: Handle correctly across rows/columns
    - **MULTI-LINE CELLS**: Extract complete content

2.  **🎯 EXACT SYMBOL REPRODUCTION**: Copy symbols EXACTLY as they appear:
    - ● (filled circle) - Record as "●" (the actual symbol)
    - ○ (empty circle) - Record as "○" (the actual symbol)
    - ◆ ◇ ■ □ ▲ △ ▼ ▽ - Copy exactly: "◆", "◇", "■", "□", "▲", "△", "▼", "▽"
    - ✓ ✗ ★ ☆ - Copy exactly: "✓", "✗", "★", "☆"
    - Mathematical symbols: Copy exactly: "±", "×", "÷", "≤", "≥", "≈", "∞"
    - Technical symbols: Copy exactly: "⌀", "∠", "∟"
    - **CRITICAL: DO NOT INTERPRET - COPY THE EXACT SYMBOL CHARACTER!**
    - **Empty space under symbol = null (not a symbol)**

3.  **📐 TECHNICAL DRAWINGS**: Extract with maximum precision:
    - All dimension lines and values
    - Angle measurements
    - Radius and diameter callouts
    - Material specifications
    - Surface finish symbols
    - Tolerance symbols

4.  **📝 TEXT CONTENT**: Extract all technical text:
    - Product titles and part numbers
    - Technical descriptions
    - Material specifications
    - Coating information
    - Feature lists and bullet points

5.  **🔢 NUMBERS & MEASUREMENTS**: Precise extraction with units:
    - All numerical values with their units (mm, m/min, RPM, etc.)
    - Ranges (e.g., "10-20 mm")
    - Tolerances (e.g., "±0.1")
    - Decimal precision maintained

**🚫 EXTRACTION RULES:**
- **NEVER IGNORE empty cells** - they are valuable data points (use null)
- **EXTRACT ALL SYMBOLS** - each has technical meaning
- **IGNORE decorative colors** unless part of technical codes
- **Output must be in ENGLISH**
- **Maintain exact numerical precision**

**📊 RETURN FORMAT:**
{
  "extracted_pages": {
    "CategoryFromPrompt1": {
      "pages": [page_numbers],
      "representative_page": representative_page_number,
      "extracted_data": {
        "page_title": "actual_title_in_english",
        "products": [
          {
            "order_no": "actual_order_number",
            "diameter_mm": "actual_size_or_null",
            "symbols_exact": ["●", "○", "●"],  // EXACT symbols as they appear
            "empty_field": null,  // IMPORTANT: empty cells as null
            "tolerance": "±0.05",
            // ALL OTHER REAL TECHNICAL FIELDS
          }
        ],
        "cutting_data": {
          "parameters": [
            {
              "material": "actual_material_or_null",
              "speed_rpm": "actual_value_or_null",
              "feed_mmmin": "actual_value_or_null",
              "symbols": ["●", "○"]  // EXACT symbols only
            }
          ]
        },
        "symbol_analysis": {
          "●_count": 3,  // Count of ● symbols
          "○_count": 2,  // Count of ○ symbols
          "null_count": 1  // Count of empty positions
        },
        "empty_cells_detected": 12  // Count of null values found
      }
    }
  }
}

**🔥 CRITICAL: Every symbol ● ○ ◆ and every empty cell is TECHNICAL DATA - do not skip!**''')

class CatalogProcessor(dspy.Module):
    """🔥 ENHANCED: Процессор каталогов с DSPy-оптимизацией для точного распознавания символов."""

    def __init__(self, use_symbol_optimization=True):
        super().__init__()
        self.use_symbol_optimization = use_symbol_optimization

        # --- Настройка DSPy ---
        self.gemini_pro = dspy.LM(
            model="gemini/gemini-2.5-pro",
            max_tokens=60000,  # Увеличено до 60K для детального анализа
            temperature=0.1
        )
        self.gemini_flash = dspy.LM(
            model="gemini/gemini-2.5-flash",
            max_tokens=65536, # Increased from 8192 to the model's max limit
            temperature=0.0
        )
        dspy.settings.configure(lm=self.gemini_pro)
        
        # --- Настройка директорий ---
        self.results_dir = Path("results")
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._setup_directories()
        logger.info(f"🆔 Сессия: {self.session_id}")

        # --- Компиляция группировщика ---
        self.grouper = self._compile_grouper()

        # --- Оптимизированный экстрактор символов ---
        self.optimized_extractor = None
        if self.use_symbol_optimization:
            logger.info("🎯 Загружаю оптимизированную модель для символов...")
            self._setup_symbol_optimizer()


    def _setup_symbol_optimizer(self):
        """Настраивает оптимизированный экстрактор символов"""
        try:
            from symbol_optimizer import SymbolOptimizer
            optimizer = SymbolOptimizer()
            self.optimized_extractor = optimizer.optimize_symbol_recognition()
            logger.info("✅ Оптимизированная модель символов загружена")
        except Exception as e:
            logger.warning(f"⚠️ Не удалось загрузить оптимизатор символов: {e}")
            logger.info("📋 Используем базовую модель")
            self.optimized_extractor = None

    def _setup_directories(self):
        """Создает все необходимые директории для результатов."""
        self.results_dir.mkdir(exist_ok=True)
        (self.results_dir / "stage1_structure").mkdir(exist_ok=True)
        (self.results_dir / "stage2_prompts").mkdir(exist_ok=True)
        (self.results_dir / "stage3_extraction").mkdir(exist_ok=True)
        (self.results_dir / "final_catalog").mkdir(exist_ok=True)

    def _compile_grouper(self) -> dspy.Module:
        """
        Создает и компилирует DSPy модуль для группировки страниц каталога.
        Использует BootstrapFewShot для поиска оптимального промпта.
        """
        logger.info("🛠️ Компиляция DSPy группировщика... (может быть долго только в первый раз)")

        # 1. Загружаем данные для "золотого" примера
        try:
            with open("test_data/winstar_test_catalog_ascii.txt", 'r', encoding='utf-8') as f:
                full_ascii_text = f.read()
        except FileNotFoundError:
            logger.error("❌ Не найден файл для обучения 'test_data/winstar_test_catalog_ascii.txt'. Невозможно скомпилировать группировщик.")
            return None

        # 2. Создаем "золотой" пример
        golden_template_groups = {
          "template_groups": {
            "Special_Reference_CoatingInfo": {
              "description": "Reference page with a table of information about material coatings.",
              "pages": [13]
            },
            "Special_Reference_Iconography": {
              "description": "Reference page explaining the meaning of icons used in the catalog.",
              "pages": [14]
            },
            "StandardProductPage_WithCuttingData": {
              "description": "Standard product pages that include a primary product table and a secondary cutting data table.",
              "pages": [62, 65, 66, 67, 68, 69, 70, 71, 72, 74]
            },
            "StandardProductPage_NoCuttingData": {
              "description": "Product pages that have a main product table but are missing the detailed cutting data table at the bottom.",
              "pages": [63, 64]
            },
            "Special_SelectionGuide": {
              "description": "A high-level table for selecting tool series, not a detailed product list with part numbers.",
              "pages": [73]
            }
          }
        }
        
        train_example = dspy.Example(
            catalog_content=full_ascii_text,
            template_groups=json.dumps(golden_template_groups, indent=2)
        ).with_inputs("catalog_content")
        trainset = [train_example]

        # 3. Определяем метрику и оптимизатор
        def validation_logic(gold, pred, trace=None):
            try:
                pred_json = json.loads(pred.template_groups)
                return "template_groups" in pred_json
            except (json.JSONDecodeError, AttributeError):
                return False

        optimizer = dspy.BootstrapFewShot(metric=validation_logic, max_bootstrapped_demos=1)
        
        # 4. Компилируем модель
        student_model = dspy.Predict(CatalogGrouperSignature)
        compiled_grouper = optimizer.compile(student=student_model, trainset=trainset)
        
        logger.info("✅ Группировщик успешно скомпилирован.")
        return compiled_grouper

    def stage1_analyze_structure(self, ascii_snapshot: str) -> Dict[str, Any]:
        """
        ЭТАП 1: Анализ структуры каталога с помощью DSPy-оптимизированного модуля.
        """
        logger.info("🔍 ЭТАП 1: Анализ структуры каталога (DSPy Optimized)")
        
        if not self.grouper:
            logger.error("❌ Группировщик не был скомпилирован. Пропускаем ЭТАП 1.")
            return self._create_fallback_structure()

        try:
            # Используем наш скомпилированный модуль
            prediction = self.grouper(catalog_content=ascii_snapshot)
            json_str = extract_json_from_response(prediction.template_groups)
            result = json.loads(json_str)

            # Добавляем метаданные, т.к. новая сигнатура их не извлекает
            result['catalog_metadata'] = {
                "title": "Winstar Milling Catalog (auto-detected)",
                "company": "Winstar",
                "year": 2025,
                "total_pages": len(re.findall(r"--- PAGE \d+ ---", ascii_snapshot))
            }

            # Сохраняем результат
            stage1_file = self.results_dir / "stage1_structure" / f"structure_{self.session_id}.json"
            with open(stage1_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            logger.info(f"✅ ЭТАП 1 завершен. Сохранено: {stage1_file}")
            logger.info(f"📊 Найдено групп шаблонов: {len(result.get('template_groups', {}))}")

            return result

        except Exception as e:
            logger.error(f"❌ Ошибка ЭТАПА 1: {e}", exc_info=True)
            return self._create_fallback_structure()

    def stage2_generate_prompts(self, structural_map: Dict[str, Any], sample_pages_dir: str) -> Dict[str, Any]:
        """
        ЭТАП 2: РЕВОЛЮЦИЯ! ПОЛНОЕ ИЗВЛЕЧЕНИЕ JSON-ДАННЫХ (Gemini 2.5 Pro)
        """
        logger.info("🔥 ЭТАП 2: РЕВОЛЮЦИЯ! ПОЛНОЕ ИЗВЛЕЧЕНИЕ JSON-ДАННЫХ с dspy.Image")

        # Загружаем .env для API ключа
        self._load_env()

        # Собираем ВСЕ репрезентативные изображения для батч-анализа
        batch_images = []
        batch_categories = []

        for category, info in structural_map.get('page_categories', {}).items():
            pages = info.get('pages', [])
            if not pages:
                logger.warning(f"⚠️ Нет страниц для категории {category}")
                continue

            rep_page = pages[0]
            page_file = self._find_page_file(sample_pages_dir, rep_page)

            if page_file:
                try:
                    img = dspy.Image.from_file(page_file)
                    batch_images.append(img)
                    batch_categories.append({
                        "category": category,
                        "pages": pages,
                        "rep_page": rep_page,
                        "description": info.get('description', '')
                    })
                    logger.info(f"📁 Добавлено в батч: {category} (стр.{rep_page})")
                except Exception as e:
                    logger.error(f"❌ Ошибка загрузки {page_file}: {e}")

        if not batch_images:
            logger.error("❌ Нет изображений для батч-анализа!")
            return {"extraction_config": {}}

        logger.info(f"🔥 БАТЧ из {len(batch_images)} изображений готов к анализу!")

        # Создаем РЕВОЛЮЦИОННЫЙ извлекатель данных
        data_extractor = dspy.Predict(BatchCatalogJSONExtraction)

        # Create the text prompt with descriptions of all categories
        categories_description = "\n".join([
            f"CATEGORY {i+1}: {cat['category']}\n"
            f"  Pages in category: {cat['pages']}\n"
            f"  Representative page: {cat['rep_page']}\n"
            f"  Description: {cat['description']}\n"
            for i, cat in enumerate(batch_categories)
        ])

        batch_prompt = f"""
🔥 REVOLUTIONARY BATCH ANALYSIS of {len(batch_images)} CATALOG IMAGES!

CATEGORIES FOR COMPLETE DATA EXTRACTION:
{categories_description}

TASK: Extract all REAL, TECHNICAL data from each image!
DO NOT create templates - EXTRACT COMPLETE JSON DATA!

The images are provided in the same order as the category descriptions.
The output JSON and all its fields must be in ENGLISH.
"""

        try:
            logger.info("🔥 Launching REVOLUTIONARY data extraction...")

            # REVOLUTIONARY REQUEST with multiple, separate inputs for text and images
            with dspy.context(lm=self.gemini_pro):
                result = data_extractor(context_prompt=batch_prompt, page_images=batch_images)

            # Извлекаем результат
            json_str = extract_json_from_response(result.extracted_json_data)
            extracted_data = json.loads(json_str)

            # Преобразуем в новый формат для совместимости
            extraction_config = {"extraction_config": {}}

            if "extracted_pages" in extracted_data:
                for category, page_data in extracted_data["extracted_pages"].items():
                    pages = page_data.get("pages", [])
                    real_data = page_data.get("extracted_data", {})

                    # РЕВОЛЮЦИОННАЯ ЛОГИКА: репрезентативная страница готова, остальные - для Flash
                    rep_page = batch_categories[list(extracted_data["extracted_pages"].keys()).index(category)]["rep_page"]
                    remaining_pages = [p for p in pages if p != rep_page]

                    if len(remaining_pages) == 0:
                        # Только репрезентативная страница - полностью готово
                        extraction_config["extraction_config"][category] = {
                            "pages": pages,
                            "processing_mode": "SINGLE_PAGE_PRO_COMPLETE",
                            "skip_stage3": True,
                            "pro_extracted_data": real_data
                        }
                        logger.info(f"🔥 {category}: ОДНА СТРАНИЦА - ПОЛНОСТЬЮ ГОТОВО PRO")
                    else:
                        # Есть дополнительные страницы - Flash с реальным примером
                        extraction_config["extraction_config"][category] = {
                            "pages": pages,
                            "representative_page": rep_page,
                            "remaining_pages": remaining_pages,
                            "processing_mode": "PRO_EXAMPLE_FLASH_REMAINING",
                            "skip_stage3": False,
                            "pro_extracted_data": real_data,
                            "real_json_example": real_data,  # РЕАЛЬНЫЙ пример для Flash
                            "prompt_for_flash": f"Use this REAL JSON example from page {rep_page} to extract data from similar pages. DO NOT copy the data from the example; extract the actual data from the new page, following the same structure. The output must be in English."
                        }
                        logger.info(f"🔥 {category}: PRO стр.{rep_page} готова, Flash обработает {len(remaining_pages)} остальных")

            # Сохраняем результат
            stage2_file = self.results_dir / "stage2_prompts" / f"prompts_{self.session_id}.json"
            with open(stage2_file, 'w', encoding='utf-8') as f:
                json.dump(extraction_config, f, ensure_ascii=False, indent=2)

            logger.info(f"🚀 СУПЕР-БАТЧ завершен! Сохранено: {stage2_file}")

            # Создаем мастер-словарь
            master_dict = self._create_master_dictionary(extraction_config)

            return extraction_config

        except Exception as e:
            logger.error(f"❌ Ошибка СУПЕР-БАТЧ анализа: {e}")
            import traceback
            traceback.print_exc()
            return {"extraction_config": {}}

    def stage3_extract_data(self, extraction_config: Dict[str, Any], pages_dir: str) -> Dict[str, Any]:
        """
        ЭТАП 3: СУПЕР-БЫСТРОЕ параллельное извлечение (Gemini 2.5 Flash)
        """
        logger.info("🚀 ЭТАП 3: СУПЕР-БЫСТРОЕ параллельное извлечение данных")

        extracted_data = {}
        pages_processed = 0
        config = extraction_config.get('extraction_config', {})

        # Собираем задачи для параллельной обработки
        parallel_tasks = []

        for category, category_config in config.items():
            logger.info(f"🔄 Обрабатываем категорию: {category}")

            # Обрабатываем репрезентативную страницу из Stage 2
            rep_page = category_config.get('representative_page')
            if rep_page:
                # Сохраняем данные репрезентативной страницы из Stage 2
                extracted_data[f"page_{rep_page:03d}"] = {
                    "page_number": rep_page,
                    "category": category,
                    "processing_mode": "PRO_STAGE2_COMPLETE",
                    "data": category_config.get('pro_extracted_data', {})
                }
                pages_processed += 1
                logger.info(f"✅ Страница {rep_page} уже готова из Stage 2")

            # Пропускаем категории без дополнительных страниц
            if category_config.get('skip_stage3', False):
                logger.info(f"⏭️ {category} - полностью обработано Stage 2")
                # Для односторанчных категорий
                if not rep_page:
                    pages = category_config.get('pages', [])
                    for page_num in pages:
                        extracted_data[f"page_{page_num:03d}"] = {
                            "page_number": page_num,
                            "category": category,
                            "processing_mode": "SINGLE_PAGE_PRO_COMPLETE",
                            "data": category_config.get('pro_extracted_data', {})
                        }
                        pages_processed += 1
                continue

            # Обрабатываем ОСТАВШИЕСЯ страницы с реальным JSON-примером
            remaining_pages = category_config.get('remaining_pages', [])
            if not remaining_pages:
                logger.info(f"⚠️ Нет оставшихся страниц для {category}")
                continue

            prompt = category_config.get('prompt_for_flash', '')
            real_example = category_config.get('real_json_example', {})

            # Добавляем ОСТАВШИЕСЯ страницы для параллельной обработки с реальным примером
            for page_num in remaining_pages:
                page_file = self._find_page_file(pages_dir, page_num)
                if page_file:
                    parallel_tasks.append({
                        'page_num': page_num,
                        'page_file': page_file,
                        'category': category,
                        'prompt': prompt,
                        'real_example': real_example,  # РЕАЛЬНЫЙ JSON-пример вместо шаблона
                        'rep_page': rep_page
                    })
                    logger.info(f"📄 Добавлена для обработки: стр.{page_num} (пример: стр.{rep_page})")
                else:
                    logger.warning(f"⚠️ Страница {page_num} не найдена")

        # ПАРАЛЛЕЛЬНАЯ ОБРАБОТКА!
        if parallel_tasks:
            logger.info(f"🚀 Запуск параллельной обработки {len(parallel_tasks)} страниц...")

            with ThreadPoolExecutor(max_workers=4) as executor:  # 4 потока параллельно
                # Запускаем задачи
                future_to_task = {
                    executor.submit(self._process_page_parallel, task): task
                    for task in parallel_tasks
                }

                # Собираем результаты
                for future in as_completed(future_to_task):
                    task = future_to_task[future]
                    try:
                        result = future.result()
                        if result:
                            page_key = f"page_{task['page_num']:03d}"
                            extracted_data[page_key] = result
                            pages_processed += 1

                            # Сохраняем индивидуальный файл
                            page_file_result = self.results_dir / "stage3_extraction" / f"{page_key}_{self.session_id}.json"
                            with open(page_file_result, 'w', encoding='utf-8') as f:
                                json.dump(result, f, ensure_ascii=False, indent=2)

                            logger.info(f"✅ Параллельно обработана страница {task['page_num']}")
                    except Exception as e:
                        logger.error(f"❌ Ошибка параллельной обработки страницы {task['page_num']}: {e}")

        # Сохраняем общий результат
        stage3_file = self.results_dir / "stage3_extraction" / f"all_extracted_{self.session_id}.json"
        with open(stage3_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, ensure_ascii=False, indent=2)

        logger.info(f"🚀 ПАРАЛЛЕЛЬНЫЙ ЭТАП 3 завершен! Обработано страниц: {pages_processed}")
        return extracted_data

    def _process_page_parallel(self, task: Dict[str, Any]) -> Dict[str, Any]:
        """Обрабатывает одну страницу в параллельном потоке с РЕАЛЬНЫМ JSON-примером"""
        try:
            page_image = self._load_page_description(task['page_file'])

            # Используем РЕАЛЬНЫЙ JSON-пример вместо шаблона
            real_example = task.get('real_example', {})
            rep_page = task.get('rep_page', 'неизвестно')

            page_data = self._extract_single_page_with_example(
                page_image,
                task['prompt'],
                real_example,
                rep_page,
                task['page_num']
            )

            return {
                "page_number": task['page_num'],
                "category": task['category'],
                "processing_mode": "FLASH_WITH_REAL_EXAMPLE",
                "example_page": rep_page,
                "data": page_data
            }
        except Exception as e:
            logger.error(f"❌ Ошибка обработки страницы {task['page_num']}: {e}")
            return None

    def _extract_single_page_with_example(self, page_image: dspy.Image, prompt: str, real_example: Dict[str, Any], rep_page: int, current_page: int) -> Dict[str, Any]:
        """Извлекает данные со страницы используя РЕАЛЬНЫЙ JSON-пример"""
        if page_image is None:
            logger.error("❌ Изображение страницы не загружено")
            return {}

        # Создаем сигнатуру для извлечения с реальным примером
        class DataExtractionWithExample(dspy.Signature):
            """🔥 ENHANCED: Extracts data with pixel-level precision using REAL JSON example, including all symbols and empty cells."""
            page_image: dspy.Image = dspy.InputField(desc="PNG image of the catalog page.")
            extracted_data: str = dspy.OutputField(desc=f"""
{prompt}

🔥 USE THIS REAL JSON EXAMPLE FROM PAGE {rep_page}:
{json.dumps(real_example, ensure_ascii=False, indent=2)}

📋 ENHANCED EXTRACTION TASK:
1.  Study the structure of the REAL example above
2.  Extract data from page {current_page} into EXACT SAME structure
3.  DO NOT copy - extract REAL data from current page
4.  Maintain same field structure and key names
5.  Output must be valid JSON in ENGLISH

**🎯 PIXEL-LEVEL TABLE EXTRACTION:**
- **ROW-BY-ROW**: Process each table row systematically
- **COLUMN-BY-COLUMN**: Extract every cell value precisely
- **EMPTY CELLS**: Record as null (NOT skip!) - they are data!
- **MERGED CELLS**: Handle spanning across rows/columns
- **MULTI-LINE TEXT**: Extract complete content from wrapped cells

**🔍 EXACT SYMBOL COPYING (CRITICAL):**
- ● → copy exactly as "●" (do NOT write "filled_circle")
- ○ → copy exactly as "○" (do NOT write "empty_circle")
- ◆ ◇ ■ □ ▲ △ ▼ ▽ → copy exactly: "◆", "◇", "■", "□", "▲", "△", "▼", "▽"
- ✓ ✗ ★ ☆ → copy exactly: "✓", "✗", "★", "☆"
- ⌀ ∠ ∟ ± × ÷ → copy exactly: "⌀", "∠", "∟", "±", "×", "÷"
- **Empty space (no symbol) → null**
- **NEVER translate symbols to words - USE THE ACTUAL SYMBOL!**

**📊 COMPLEX TABLE HANDLING:**
- **Nested headers**: Extract hierarchical column structure
- **Sub-tables**: Handle tables within tables
- **Footnotes**: Link symbols to explanatory text
- **Units**: Associate each number with its unit
- **Ranges**: Handle "min-max" values properly
- **Tolerances**: Extract ±values correctly

**🚨 CRITICAL RULES:**
- Empty cell = null (DO NOT skip empty cells!)
- Copy every symbol exactly as it appears (● ○ ◆)
- Maintain exact numerical precision
- Preserve original units and formatting
- JSON syntax must be perfect (escape quotes properly)

**🎯 QUALITY CHECKS:**
- Count symbols extracted vs visible in image
- Verify no empty cells were skipped
- Check all table cells have corresponding JSON entries
- Validate numerical precision maintained

RETURN ONLY THE ENHANCED JSON with complete data from page {current_page}!
""")

        try:
            extractor = dspy.Predict(DataExtractionWithExample)
            with dspy.context(lm=self.gemini_pro):
                result = extractor(page_image=page_image)

            json_str = extract_json_from_response(result.extracted_data)
            return json.loads(json_str)
        except Exception as e:
            logger.error(f"❌ Ошибка извлечения с примером: {e}")
            return {}

    def create_final_catalog(self, extracted_data: Dict[str, Any], structural_map: Dict[str, Any]) -> Dict[str, Any]:
        """Создание финальной базы данных каталога"""
        # ... (function is unchanged)
        logger.info("🎯 Создание финальной базы данных каталога")
        final_catalog = {
            "catalog_metadata": structural_map.get('catalog_metadata', {}),
            "processing_info": {
                "session_id": self.session_id,
                "timestamp": datetime.now().isoformat(),
            },
            "products": {},
            "raw_pages": extracted_data
        }
        for page_id, page_info in extracted_data.items():
            page_data = page_info.get('data', {})
            if 'products' in page_data:
                for product in page_data['products']:
                    part_number = product.get('part_number', '')
                    if part_number:
                        final_catalog['products'][part_number] = {
                            **product,
                            "source_page": page_info.get('page_number'),
                            "source_category": page_info.get('category', '')
                        }
        final_file = self.results_dir / "final_catalog" / f"catalog_{self.session_id}.json"
        with open(final_file, 'w', encoding='utf-8') as f:
            json.dump(final_catalog, f, ensure_ascii=False, indent=2)
        logger.info(f"🎉 Финальный каталог создан: {final_file}")
        return final_catalog

    def run_full_pipeline(self, ascii_snapshot_path: str, pages_dir: str) -> Dict[str, Any]:
        """Запуск полного пайплайна с сохранением всех результатов"""
        logger.info("🚀 ЗАПУСК ПОЛНОГО ПАЙПЛАЙНА")
        with open(ascii_snapshot_path, 'r', encoding='utf-8') as f:
            ascii_content = f.read()

        # ЭТАП 1: Анализ структуры
        structural_map = self.stage1_analyze_structure(ascii_content)

        # --- АДАПТЕР для Этапа 2 ---
        # Этап 2 ожидает формат `page_categories`, а наш новый Этап 1 выдает `template_groups`.
        # Создадим совместимую карту.
        adapted_map = {
            "catalog_metadata": structural_map.get("catalog_metadata", {}),
            "page_categories": {},
            "anomaly_subcategories": {} # Оставляем пустым, т.к. новая логика не использует аномалии
        }
        for group_name, group_info in structural_map.get("template_groups", {}).items():
            adapted_map["page_categories"][group_name] = {
                "pages": group_info.get("pages", []),
                "description": group_info.get("description", ""),
                "anomalies": []
            }
        logger.info("🔄 Структурная карта адаптирована для Этапа 2.")
        
        # ЭТАП 2: Генерация промптов
        extraction_config = self.stage2_generate_prompts(adapted_map, pages_dir)

        # ЭТАП 3: Извлечение данных
        extracted_data = self.stage3_extract_data(extraction_config, pages_dir)

        # Создание финального каталога
        final_catalog = self.create_final_catalog(extracted_data, structural_map)

        # ... (rest of the function is unchanged)
        summary = {
            "session_id": self.session_id,
            "pipeline_status": "completed",
            "results_location": str(self.results_dir),
            "files_created": {
                "structure": f"stage1_structure/structure_{self.session_id}.json",
                "prompts": f"stage2_prompts/prompts_{self.session_id}.json",
                "extraction": f"stage3_extraction/all_extracted_{self.session_id}.json",
                "final_catalog": f"final_catalog/catalog_{self.session_id}.json"
            },
            "statistics": {
                "template_groups_found": len(structural_map.get('template_groups', {})),
                "pages_processed": len(extracted_data),
                "products_extracted": len(final_catalog.get('products', {}))
            }
        }
        summary_file = self.results_dir / f"pipeline_summary_{self.session_id}.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        logger.info(f"📋 Сводный отчет: {summary_file}")
        logger.info("🎉 ПАЙПЛАЙН ЗАВЕРШЕН!")
        return summary

    # --- Вспомогательные методы ---
    def _load_env(self):
        """Загружает переменные из .env файла"""
        env_file = Path('.env')
        if env_file.exists():
            with open(env_file, 'r') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        os.environ[key] = value

    def _load_sample_pages_info(self, pages_dir: str, structural_map: Dict[str, Any]) -> str:
        """УСТАРЕВШИЙ МЕТОД - теперь используется dspy.Image напрямую"""
        return "Используется новый подход с dspy.Image"

    def _find_page_file(self, pages_dir: str, page_num: int) -> str:
        pages_path = Path(pages_dir)
        for ext in ['.png', '.jpg', '.jpeg']:
            found = list(pages_path.glob(f"page_{page_num:03d}{ext}"))
            if found: return str(found[0])
            found = list(pages_path.glob(f"page_{page_num:03d}_*{ext}"))
            if found: return str(found[0])
        return None

    def _load_page_description(self, page_file: str) -> dspy.Image:
        """Загружает изображение через dspy.Image"""
        try:
            return dspy.Image.from_file(page_file)
        except Exception as e:
            logger.warning(f"⚠️ Ошибка загрузки PNG {page_file}: {e}")
            # Возвращаем None, чтобы обработать ошибку в вызывающем коде
            return None

    def _extract_single_page(self, page_image: dspy.Image, prompt: str, template: Dict[str, Any]) -> Dict[str, Any]:
        """Извлекает данные со страницы используя dspy.Image и мультимодальность"""
        if page_image is None:
            logger.error("❌ Изображение страницы не загружено")
            return {}

        # Создаем сигнатуру для извлечения данных
        class DataExtraction(dspy.Signature):
            """Extracts data from a catalog page according to a JSON template."""
            page_image: dspy.Image = dspy.InputField(desc="PNG image of the catalog page.")
            extracted_data: str = dspy.OutputField(desc=f"{prompt}\n\nUse this JSON template: {json.dumps(template, ensure_ascii=False, indent=2)}\n\nRETURN ONLY THE JSON IN ENGLISH!")

        try:
            extractor = dspy.Predict(DataExtraction)
            with dspy.context(lm=self.gemini_flash):
                result = extractor(page_image=page_image)

            json_str = extract_json_from_response(result.extracted_data)
            return json.loads(json_str)
        except Exception as e:
            logger.error(f"❌ Ошибка извлечения: {e}", exc_info=True)
            return {}

    def _create_fallback_structure(self):
        return {"template_groups": {"fallback": {"pages": [], "description": "Error during processing"}}}

    def _create_fallback_prompts(self):
        return {"extraction_config": {"fallback": {"pages": [], "prompt_for_flash": "Error", "json_template": {}}}}

    def _create_master_dictionary(self, extraction_config: Dict[str, Any]) -> Dict[str, Any]:
        """Создает мастер-словарь для связности между шаблонами"""
        logger.info("🔗 Создание мастер-словаря для связности шаблонов...")

        master_dict = {
            "standard_icons": {},
            "standard_materials": {},
            "standard_coatings": {},
            "standard_units": {},
            "standard_fields": {}
        }

        config = extraction_config.get('extraction_config', {})
        all_template_texts = []

        # Собираем все шаблоны для анализа
        for category, category_config in config.items():
            if 'json_template' in category_config:
                template_str = str(category_config['json_template'])
                all_template_texts.append(f"Категория {category}: {template_str}")

        # Анализируем общие паттерны с помощью Gemini
        if all_template_texts:
            combined_text = "\n\n".join(all_template_texts)

            analysis_prompt = f"""
Analyze the following JSON templates from a catalog and create a master dictionary for standardization.

{combined_text}

Create a JSON object with standard notations in English:
{{
    "standard_icons": {{"icon_name": "description", ...}},
    "standard_materials": {{"material_code": "full_name", ...}},
    "standard_coatings": {{"coating_code": "description", ...}},
    "standard_units": {{"field_name": "unit", ...}},
    "standard_fields": {{"concept": "standard_field_name", ...}}
}}

Find repeating elements and create a unified dictionary. The output must be in English.
"""

            try:
                with dspy.context(lm=self.gemini_pro):
                    response = self.gemini_pro(analysis_prompt)

                json_str = extract_json_from_response(response)
                master_dict = json.loads(json_str)

                # Сохраняем мастер-словарь
                dict_file = self.results_dir / "stage2_prompts" / f"master_dictionary_{self.session_id}.json"
                with open(dict_file, 'w', encoding='utf-8') as f:
                    json.dump(master_dict, f, ensure_ascii=False, indent=2)

                logger.info(f"✅ Мастер-словарь создан: {dict_file}")

            except Exception as e:
                logger.error(f"❌ Ошибка создания мастер-словаря: {e}")

        return master_dict
