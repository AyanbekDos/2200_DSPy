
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

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def extract_json_from_response(response) -> str:
    """Извлекает JSON из ответа Gemini, удаляя markdown."""
    if isinstance(response, list):
        response_str = ''.join(response)
    else:
        response_str = str(response)

    match = re.search(r'```json\s*(\{.*\}|\[.*\])\s*```', response_str, re.DOTALL)
    if match:
        return match.group(1)

    start_idx = response_str.find('{')
    end_idx = response_str.rfind('}') + 1
    if start_idx != -1 and end_idx != 0:
        return response_str[start_idx:end_idx]

    start_idx = response_str.find('[')
    end_idx = response_str.rfind(']') + 1
    if start_idx != -1 and end_idx != 0:
        return response_str[start_idx:end_idx]
        
    logger.error(f"❌ JSON не найден в ответе: {response_str[:200]}...")
    return "{}"

# --- DSPy Signatures ---
class CatalogGrouperSignature(dspy.Signature):
    """
    Analyzes the entire catalog's ASCII content to group pages by the required JSON template type.
    """
    catalog_content = dspy.InputField(desc="The full ASCII content of an entire technical catalog.")
    template_groups = dspy.OutputField(
        desc="A JSON object grouping page numbers by the required template type (e.g., StandardProductPage, Special_TableOfContents)."
    )

class BatchCatalogAnalysis(dspy.Signature):
    """БАТЧ-АНАЛИЗ: Проанализируй МНОЖЕСТВЕННЫЕ страницы каталога и создай JSON-шаблоны для каждой категории ЗА ОДИН ЗАПРОС"""

    page_images: str = dspy.InputField(desc="Множественные PNG изображения страниц каталога с описанием категорий")

    batch_templates: str = dspy.OutputField(desc="""Создай JSON-шаблоны для ВСЕХ переданных категорий страниц ЗА ОДИН РАЗ!

🔍 ТРЕБОВАНИЯ (ИЗВЛЕКАЙ ВСЕ НАХУЙ!):
1. ВСЕ ТАБЛИЦЫ - каждая колонка, каждая строка, каждый заголовок
2. ВСЕ ИКОНКИ и СИМВОЛЫ - опиши их расположение и значение
3. ВСЕ СХЕМЫ и ДИАГРАММЫ - включи их описание и размеры
4. ВСЕ ТЕКСТОВЫЕ БЛОКИ - заголовки, подзаголовки, примечания, сноски
5. ВСЕ ЧИСЛА И ЕДИНИЦЫ ИЗМЕРЕНИЯ - размеры, допуски, параметры
6. ВСЕ МАТЕРИАЛЫ И ПОКРЫТИЯ - описания, характеристики
7. ВСЕ ФОРМУЛЫ И РАСЧЕТЫ - если есть математические выражения
8. ЛОГОТИПЫ, БРЕНДЫ, СЕРИЙНЫЕ НОМЕРА - все визуальные элементы
9. ЦВЕТА, если они значимы (например, цветовое кодирование)
10. ЛЮБЫЕ ДРУГИЕ ВИЗУАЛЬНЫЕ ЭЛЕМЕНТЫ

🎯 СТРУКТУРИРУЙ ВСЕ ПО СЕКЦИЯМ:
- page_header: заголовки, логотипы, навигация
- product_info: основная информация о продуктах
- specifications: технические таблицы
- cutting_data: режимы резания если есть
- diagrams: схемы и диаграммы
- icons_and_symbols: все иконки с описанием
- notes_and_warnings: примечания, предупреждения
- footer: нижняя часть страницы

НЕ ПРОПУСКАЙ НИ ОДНОГО ЭЛЕМЕНТА! Верни JSON-шаблон который захватывает МАКСИМУМ информации.

🔗 ВАЖНО ДЛЯ СВЯЗНОСТИ ДАННЫХ:
- Используй стандартные названия для иконок и символов (например: "hardness_icon", "coating_symbol")
- Создавай единообразные поля для материалов (material_grade, hardness_range)
- Стандартизируй единицы измерения (rpm, feed_rate, cutting_speed)
- Используй общие названия для покрытий и технологий""")

class CatalogProcessor(dspy.Module):
    """Улучшенный процессор каталогов с DSPy-оптимизированной логикой."""

    def __init__(self):
        super().__init__()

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
        ЭТАП 2: Генерация промптов с dspy.Image (Gemini 2.5 Pro)
        """
        logger.info("📝 ЭТАП 2: Генерация промптов с dspy.Image")

        # Загружаем .env для API ключа
        self._load_env()

        # Создаем анализатор изображений
        analyzer = dspy.Predict(CatalogPageAnalysis)

        extraction_config = {"extraction_config": {}}

        # Обрабатываем каждую категорию из структурной карты
        for category, info in structural_map.get('page_categories', {}).items():
            logger.info(f"🔄 Обрабатываем категорию: {category}")

            pages = info.get('pages', [])
            if not pages:
                logger.warning(f"⚠️ Нет страниц для категории {category}")
                continue

            # Берем первую страницу как репрезентативную
            rep_page = pages[0]
            page_file = self._find_page_file(sample_pages_dir, rep_page)

            if not page_file:
                logger.warning(f"⚠️ Не найден файл для страницы {rep_page}")
                continue

            try:
                # Загружаем изображение через dspy.Image
                img = dspy.Image.from_file(page_file)
                logger.info(f"✅ Загружено изображение для страницы {rep_page}")

                # Анализируем изображение
                with dspy.context(lm=self.gemini_pro):
                    result = analyzer(page_image=img)

                # Извлекаем JSON-шаблон
                json_str = extract_json_from_response(result.json_template)
                json_template = json.loads(json_str)

                # Добавляем конфигурацию для категории
                # Если только 1 страница - данные уже извлечены Gemini Pro в Stage 2
                if len(pages) == 1:
                    extraction_config["extraction_config"][category] = {
                        "pages": pages,
                        "processing_mode": "ALREADY_PROCESSED_BY_PRO",
                        "pro_extracted_data": json_template,  # Данные уже извлечены
                        "skip_stage3": True
                    }
                    logger.info(f"✅ Односторанчная категория {category} - данные уже извлечены Pro")
                else:
                    extraction_config["extraction_config"][category] = {
                        "pages": pages,
                        "processing_mode": "MASS_EXTRACTION_BY_FLASH",
                        "prompt_for_flash": "Извлеки ВСЕ данные со страницы согласно JSON-шаблону. НЕ пропускай ни одной строки таблиц!",
                        "json_template": json_template,
                        "skip_stage3": False
                    }
                    logger.info(f"✅ Многостраничная категория {category} - будет обработана Flash в Stage 3")

                logger.info(f"✅ Создан шаблон для категории {category}")

            except Exception as e:
                logger.error(f"❌ Ошибка обработки категории {category}: {e}")
                continue

        # Сохраняем результат
        stage2_file = self.results_dir / "stage2_prompts" / f"prompts_{self.session_id}.json"
        with open(stage2_file, 'w', encoding='utf-8') as f:
            json.dump(extraction_config, f, ensure_ascii=False, indent=2)

        logger.info(f"✅ ЭТАП 2 завершен. Сохранено: {stage2_file}")

        # Создаем мастер-словарь для связности шаблонов
        master_dict = self._create_master_dictionary(extraction_config)

        return extraction_config

    def stage3_extract_data(self, extraction_config: Dict[str, Any], pages_dir: str) -> Dict[str, Any]:
        """
        ЭТАП 3: Массовое извлечение (Gemini 2.5 Flash)
        """
        logger.info("⚡ ЭТАП 3: Массовое извлечение данных")
        # ... (rest of the function is unchanged)
        extracted_data = {}
        pages_processed = 0
        config = extraction_config.get('extraction_config', {})
        for category, category_config in config.items():
            logger.info(f"🔄 Обрабатываем категорию: {category}")

            # Пропускаем односторанчные категории - они уже обработаны Pro в Stage 2
            if category_config.get('skip_stage3', False):
                logger.info(f"⏭️ Пропускаем {category} - уже обработано Gemini Pro")
                pages = category_config.get('pages', [])
                for page_num in pages:
                    # Сохраняем данные из Stage 2 как готовый результат
                    extracted_data[f"page_{page_num:03d}"] = {
                        "page_number": page_num,
                        "category": category,
                        "processing_mode": "PRO_STAGE2_ONLY",
                        "data": category_config.get('pro_extracted_data', {})
                    }
                    pages_processed += 1
                continue

            pages = category_config.get('pages', [])
            prompt = category_config.get('prompt_for_flash', '')
            template = category_config.get('json_template', {})
            for page_num in pages:
                page_file = self._find_page_file(pages_dir, page_num)
                if page_file:
                    logger.info(f"📄 Обрабатываем страницу {page_num}")
                    page_image = self._load_page_description(page_file)
                    page_data = self._extract_single_page(page_image, prompt, template)
                    extracted_data[f"page_{page_num:03d}"] = {
                        "page_number": page_num,
                        "category": category,
                        "data": page_data
                    }
                    page_file_result = self.results_dir / "stage3_extraction" / f"page_{page_num:03d}_{self.session_id}.json"
                    with open(page_file_result, 'w', encoding='utf-8') as f:
                        json.dump(extracted_data[f"page_{page_num:03d}"], f, ensure_ascii=False, indent=2)
                    pages_processed += 1
                else:
                    logger.warning(f"⚠️ Страница {page_num} не найдена")
        stage3_file = self.results_dir / "stage3_extraction" / f"all_extracted_{self.session_id}.json"
        with open(stage3_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, ensure_ascii=False, indent=2)
        logger.info(f"✅ ЭТАП 3 завершен. Обработано страниц: {pages_processed}")
        return extracted_data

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
            """Извлекает данные со страницы каталога согласно JSON-шаблону"""
            page_image: dspy.Image = dspy.InputField(desc="PNG изображение страницы каталога")
            extracted_data: str = dspy.OutputField(desc=f"{prompt}\n\nИспользуй этот JSON-шаблон: {json.dumps(template, ensure_ascii=False, indent=2)}\n\nВЕРНИ ТОЛЬКО JSON!")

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
Проанализируй JSON-шаблоны каталога и создай мастер-словарь для стандартизации:

{combined_text}

Создай JSON со стандартными обозначениями:
{{
    "standard_icons": {{"icon_name": "description", ...}},
    "standard_materials": {{"material_code": "full_name", ...}},
    "standard_coatings": {{"coating_code": "description", ...}},
    "standard_units": {{"field_name": "unit", ...}},
    "standard_fields": {{"concept": "standard_field_name", ...}}
}}

Найди повторяющиеся элементы и создай единый словарь.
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
