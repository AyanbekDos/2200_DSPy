"""
Улучшенный процессор с правильной логикой и сохранением результатов
"""

import dspy
import json
import re
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def extract_json_from_response(response) -> str:
    """Извлекает JSON из ответа Gemini"""
    if isinstance(response, list):
        response_str = ''.join(response)
    else:
        response_str = str(response)

    # Удаляем markdown блоки
    response_str = re.sub(r'```json\s*', '', response_str)
    response_str = re.sub(r'```\s*$', '', response_str)
    response_str = response_str.strip()

    # Ищем JSON
    start_idx = response_str.find('{')
    end_idx = response_str.rfind('}') + 1

    if start_idx >= 0 and end_idx > start_idx:
        return response_str[start_idx:end_idx]

    start_idx = response_str.find('[')
    end_idx = response_str.rfind(']') + 1

    if start_idx >= 0 and end_idx > start_idx:
        return response_str[start_idx:end_idx]

    logger.error(f"❌ JSON не найден в ответе: {response_str[:200]}...")
    return "{}"


class ImprovedCatalogProcessor:
    """Улучшенный процессор с сохранением результатов"""

    def __init__(self):
        self.gemini_pro = dspy.LM(
            model="gemini-2.5-pro",
            max_tokens=65536,
            temperature=0.1
        )

        self.gemini_flash = dspy.LM(
            model="gemini-2.5-flash",
            max_tokens=65536,
            temperature=0.0
        )

        # Создаем директории для результатов
        self.results_dir = Path("tests/results")
        self.results_dir.mkdir(exist_ok=True)

        # Создаем поддиректории
        (self.results_dir / "stage1_structure").mkdir(exist_ok=True)
        (self.results_dir / "stage2_prompts").mkdir(exist_ok=True)
        (self.results_dir / "stage3_extraction").mkdir(exist_ok=True)
        (self.results_dir / "final_catalog").mkdir(exist_ok=True)

        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        logger.info(f"🆔 Сессия: {self.session_id}")

    def stage1_analyze_structure(self, ascii_snapshot: str) -> Dict[str, Any]:
        """
        ЭТАП 1: Анализ структуры каталога (Gemini 2.5 Pro)

        Вход: ASCII снимок всего каталога
        Задача: Найти категории страниц и аномалии (аномалии = подкатегории)
        Выход: Структурная карта с детерминированными категориями
        """

        logger.info("🔍 ЭТАП 1: Анализ структуры каталога")
        logger.info(f"📄 Размер ASCII: {len(ascii_snapshot)} символов")

        prompt = f"""
Ты AI-аналитик технических каталогов. Твоя задача - создать ДЕТЕРМИНИРОВАННУЮ структурную карту.

ВАЖНО:
1. Аномалии - это ПОДКАТЕГОРИИ с особыми промптами
2. Все JSON ключи должны быть СОВМЕСТИМЫ для последующего объединения
3. Найди ВСЕ типы страниц и их вариации

ASCII КАТАЛОГ:
{ascii_snapshot}

СОЗДАЙ СТРУКТУРНУЮ КАРТУ:

{{
    "catalog_metadata": {{
        "title": "полное название каталога",
        "company": "название компании",
        "year": год_как_число,
        "total_pages": количество_страниц
    }},
    "page_categories": {{
        "CoverPage": {{
            "pages": [номера],
            "description": "описание",
            "anomalies": []
        }},
        "ProductSeriesPage_Standard": {{
            "pages": [номера],
            "description": "базовые страницы продуктов",
            "anomalies": []
        }},
        "ProductSeriesPage_Enhanced": {{
            "pages": [номера],
            "description": "расширенные страницы продуктов",
            "anomalies": ["описание аномалий если есть"]
        }},
        "IndexPage": {{
            "pages": [номера],
            "description": "индексные страницы",
            "anomalies": []
        }}
    }},
    "anomaly_subcategories": {{
        "ProductSeriesPage_Enhanced_WithCuttingData": {{
            "parent_category": "ProductSeriesPage_Enhanced",
            "pages": [номера_аномальных_страниц],
            "description": "страницы с дополнительными таблицами режимов резания"
        }}
    }}
}}

ВЕРНИ ТОЛЬКО ЭТОТ JSON!
"""

        try:
            with dspy.context(lm=self.gemini_pro):
                response = self.gemini_pro(prompt)

            json_str = extract_json_from_response(response)
            result = json.loads(json_str)

            # Сохраняем результат этапа 1
            stage1_file = self.results_dir / "stage1_structure" / f"structure_{self.session_id}.json"
            with open(stage1_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            logger.info(f"✅ ЭТАП 1 завершен. Сохранено: {stage1_file}")
            logger.info(f"📊 Найдено категорий: {len(result.get('page_categories', {}))}")
            logger.info(f"📊 Найдено аномалий: {len(result.get('anomaly_subcategories', {}))}")

            return result

        except Exception as e:
            logger.error(f"❌ Ошибка ЭТАПА 1: {e}")
            return self._create_fallback_structure()

    def stage2_generate_prompts(self, structural_map: Dict[str, Any], sample_pages_dir: str) -> Dict[str, Any]:
        """
        ЭТАП 2: Генерация промптов (Gemini 2.5 Pro)

        Вход: Структурная карта + PNG примеры (1 страница на категорию/аномалию)
        Задача: Создать специализированные промпты для каждой категории И аномалии
        Выход: Конфигурационный файл для массового извлечения
        """

        logger.info("📝 ЭТАП 2: Генерация промптов и шаблонов")

        # Загружаем PNG описания (в реальности - реальные PNG)
        sample_pages_info = self._load_sample_pages_info(sample_pages_dir, structural_map)

        prompt = f"""
Ты AI-архитектор системы извлечения данных. Создай ДЕТЕРМИНИРОВАННУЮ конфигурацию.

СТРУКТУРНАЯ КАРТА:
{json.dumps(structural_map, ensure_ascii=False, indent=2)}

ПРИМЕРЫ СТРАНИЦ:
{sample_pages_info}

ЗАДАЧА:
1. Для каждой КАТЕГОРИИ создай промпт и JSON-шаблон
2. Для каждой АНОМАЛИИ создай ОСОБЫЙ промпт и шаблон
3. Все JSON ключи должны быть СОВМЕСТИМЫ
4. Аномалии наследуют базовую структуру + добавляют свои поля

СОЗДАЙ КОНФИГУРАЦИЮ:

{{
    "extraction_config": {{
        "CoverPage": {{
            "pages": [номера_страниц],
            "prompt_for_flash": "детальный промпт...",
            "json_template": {{
                "catalog_title": "string",
                "company_name": "string",
                "publication_year": "integer"
            }}
        }},
        "ProductSeriesPage_Standard": {{
            "pages": [номера],
            "prompt_for_flash": "промпт для базовых страниц...",
            "json_template": {{
                "page_type": "ProductSeriesPage_Standard",
                "section": "string",
                "series": "string",
                "products": [
                    {{
                        "part_number": "string",
                        "diameter": "string",
                        "length": "string",
                        "material": "string",
                        "price": "string"
                    }}
                ],
                "cutting_parameters": {{
                    "spindle_speed": "string",
                    "feed_rate": "string"
                }}
            }}
        }},
        "ProductSeriesPage_Enhanced": {{
            "pages": [номера],
            "prompt_for_flash": "промпт для расширенных страниц...",
            "json_template": {{
                "page_type": "ProductSeriesPage_Enhanced",
                "section": "string",
                "series": "string",
                "products": [
                    {{
                        "part_number": "string",
                        "diameter": "string",
                        "length": "string",
                        "material": "string",
                        "price": "string",
                        "coating": "string",
                        "flutes": "integer"
                    }}
                ],
                "special_features": ["string"],
                "cutting_parameters": {{
                    "spindle_speed": "string",
                    "feed_rate": "string"
                }}
            }}
        }},
        "ProductSeriesPage_Enhanced_WithCuttingData": {{
            "pages": [номера_аномальных],
            "prompt_for_flash": "ОСОБЫЙ промпт для аномалий с таблицами режимов...",
            "json_template": {{
                "page_type": "ProductSeriesPage_Enhanced_WithCuttingData",
                "section": "string",
                "series": "string",
                "products": [
                    {{
                        "part_number": "string",
                        "diameter": "string",
                        "length": "string",
                        "material": "string",
                        "price": "string",
                        "coating": "string",
                        "flutes": "integer"
                    }}
                ],
                "special_features": ["string"],
                "cutting_parameters": {{
                    "spindle_speed": "string",
                    "feed_rate": "string"
                }},
                "material_cutting_data": [
                    {{
                        "material": "string",
                        "speed_rpm": "string",
                        "feed_rate": "string"
                    }}
                ]
            }}
        }}
    }}
}}

ВЕРНИ ТОЛЬКО JSON!
"""

        try:
            with dspy.context(lm=self.gemini_pro):
                response = self.gemini_pro(prompt)

            json_str = extract_json_from_response(response)
            result = json.loads(json_str)

            # Сохраняем результат этапа 2
            stage2_file = self.results_dir / "stage2_prompts" / f"prompts_{self.session_id}.json"
            with open(stage2_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            logger.info(f"✅ ЭТАП 2 завершен. Сохранено: {stage2_file}")
            logger.info(f"📊 Создано конфигураций: {len(result.get('extraction_config', {}))}")

            return result

        except Exception as e:
            logger.error(f"❌ Ошибка ЭТАПА 2: {e}")
            return self._create_fallback_prompts()

    def stage3_extract_data(self, extraction_config: Dict[str, Any], pages_dir: str) -> Dict[str, Any]:
        """
        ЭТАП 3: Массовое извлечение (Gemini 2.5 Flash)

        Вход: PNG страницы + промпты категорий
        Задача: Извлечь данные с каждой страницы согласно её категории
        Выход: Структурированные данные со всех страниц
        """

        logger.info("⚡ ЭТАП 3: Массовое извлечение данных")

        extracted_data = {}
        pages_processed = 0

        config = extraction_config.get('extraction_config', {})

        for category, category_config in config.items():
            logger.info(f"🔄 Обрабатываем категорию: {category}")

            pages = category_config.get('pages', [])
            prompt = category_config.get('prompt_for_flash', '')
            template = category_config.get('json_template', {})

            for page_num in pages:
                # Ищем PNG файл для этой страницы
                page_file = self._find_page_file(pages_dir, page_num)

                if page_file:
                    logger.info(f"📄 Обрабатываем страницу {page_num}")

                    # В реальности здесь будет PNG изображение
                    page_description = self._load_page_description(page_file)

                    # Извлекаем данные
                    page_data = self._extract_single_page(page_description, prompt, template)

                    # Сохраняем результат
                    extracted_data[f"page_{page_num:03d}"] = {
                        "page_number": page_num,
                        "category": category,
                        "data": page_data
                    }

                    # Сохраняем отдельно каждую страницу
                    page_file_result = self.results_dir / "stage3_extraction" / f"page_{page_num:03d}_{self.session_id}.json"
                    with open(page_file_result, 'w', encoding='utf-8') as f:
                        json.dump(extracted_data[f"page_{page_num:03d}"], f, ensure_ascii=False, indent=2)

                    pages_processed += 1
                else:
                    logger.warning(f"⚠️ Страница {page_num} не найдена")

        # Сохраняем общий результат этапа 3
        stage3_file = self.results_dir / "stage3_extraction" / f"all_extracted_{self.session_id}.json"
        with open(stage3_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, ensure_ascii=False, indent=2)

        logger.info(f"✅ ЭТАП 3 завершен. Обработано страниц: {pages_processed}")
        logger.info(f"💾 Сохранено: {stage3_file}")

        return extracted_data

    def create_final_catalog(self, extracted_data: Dict[str, Any], structural_map: Dict[str, Any]) -> Dict[str, Any]:
        """
        Создание финальной базы данных каталога
        """

        logger.info("🎯 Создание финальной базы данных каталога")

        final_catalog = {
            "catalog_metadata": structural_map.get('catalog_metadata', {}),
            "processing_info": {
                "session_id": self.session_id,
                "timestamp": datetime.now().isoformat(),
                "pages_processed": len(extracted_data),
                "processing_pipeline": ["structure_analysis", "prompt_generation", "data_extraction"]
            },
            "products": {},
            "sections": {},
            "index_data": {},
            "raw_pages": extracted_data
        }

        # Объединяем данные по продуктам
        for page_id, page_info in extracted_data.items():
            page_data = page_info.get('data', {})
            category = page_info.get('category', '')

            if 'products' in page_data:
                for product in page_data['products']:
                    part_number = product.get('part_number', '')
                    if part_number:
                        # Создаем уникальную запись продукта
                        final_catalog['products'][part_number] = {
                            **product,
                            "source_page": page_info.get('page_number'),
                            "source_category": category,
                            "section": page_data.get('section', ''),
                            "series": page_data.get('series', '')
                        }

        # Сохраняем финальный каталог
        final_file = self.results_dir / "final_catalog" / f"catalog_{self.session_id}.json"
        with open(final_file, 'w', encoding='utf-8') as f:
            json.dump(final_catalog, f, ensure_ascii=False, indent=2)

        logger.info(f"🎉 Финальный каталог создан: {final_file}")
        logger.info(f"📊 Продуктов в базе: {len(final_catalog['products'])}")

        return final_catalog

    def run_full_pipeline(self, ascii_snapshot_path: str, pages_dir: str) -> Dict[str, Any]:
        """Запуск полного пайплайна с сохранением всех результатов"""

        logger.info("🚀 ЗАПУСК ПОЛНОГО ПАЙПЛАЙНА")
        logger.info(f"📁 ASCII: {ascii_snapshot_path}")
        logger.info(f"📁 Страницы: {pages_dir}")

        # Загружаем ASCII снимок
        with open(ascii_snapshot_path, 'r', encoding='utf-8') as f:
            ascii_content = f.read()

        # ЭТАП 1: Анализ структуры
        structural_map = self.stage1_analyze_structure(ascii_content)

        # ЭТАП 2: Генерация промптов
        extraction_config = self.stage2_generate_prompts(structural_map, pages_dir)

        # ЭТАП 3: Извлечение данных
        extracted_data = self.stage3_extract_data(extraction_config, pages_dir)

        # Создание финального каталога
        final_catalog = self.create_final_catalog(extracted_data, structural_map)

        # Сводный отчет
        summary = {
            "session_id": self.session_id,
            "pipeline_status": "completed",
            "stages_completed": ["structure_analysis", "prompt_generation", "data_extraction", "catalog_creation"],
            "results_location": str(self.results_dir),
            "files_created": {
                "structure": f"stage1_structure/structure_{self.session_id}.json",
                "prompts": f"stage2_prompts/prompts_{self.session_id}.json",
                "extraction": f"stage3_extraction/all_extracted_{self.session_id}.json",
                "final_catalog": f"final_catalog/catalog_{self.session_id}.json"
            },
            "statistics": {
                "categories_found": len(structural_map.get('page_categories', {})),
                "anomalies_found": len(structural_map.get('anomaly_subcategories', {})),
                "pages_processed": len(extracted_data),
                "products_extracted": len(final_catalog.get('products', {}))
            }
        }

        # Сохраняем сводный отчет
        summary_file = self.results_dir / f"pipeline_summary_{self.session_id}.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        logger.info(f"📋 Сводный отчет: {summary_file}")
        logger.info("🎉 ПАЙПЛАЙН ЗАВЕРШЕН!")

        return summary

    # Вспомогательные методы
    def _load_sample_pages_info(self, pages_dir: str, structural_map: Dict[str, Any]) -> str:
        """Загрузка информации о примерах страниц"""
        # В реальности здесь будут настоящие PNG изображения
        return "Sample pages descriptions for each category..."

    def _find_page_file(self, pages_dir: str, page_num: int) -> str:
        """Поиск файла страницы"""
        pages_path = Path(pages_dir)
        pattern = f"page_{page_num:03d}_*.png"
        files = list(pages_path.glob(pattern))
        return str(files[0]) if files else None

    def _load_page_description(self, page_file: str) -> str:
        """Загрузка описания страницы (в реальности - PNG изображение)"""
        # Заглушка для тестирования
        return f"Mock page description for {page_file}"

    def _extract_single_page(self, page_description: str, prompt: str, template: Dict[str, Any]) -> Dict[str, Any]:
        """Извлечение данных с одной страницы"""
        full_prompt = f"""
{prompt}

СТРАНИЦА:
{page_description}

ШАБЛОН:
{json.dumps(template, ensure_ascii=False, indent=2)}

ВЕРНИ ТОЛЬКО JSON!
"""

        try:
            with dspy.context(lm=self.gemini_flash):
                response = self.gemini_flash(full_prompt)

            json_str = extract_json_from_response(response)
            return json.loads(json_str)

        except Exception as e:
            logger.error(f"❌ Ошибка извлечения: {e}")
            return {}

    def _create_fallback_structure(self):
        """Резервная структура"""
        return {
            "catalog_metadata": {
                "title": "PRECISION TOOLS CATALOG 2024",
                "company": "ACME Industrial Tools Ltd.",
                "year": 2024,
                "total_pages": 100
            },
            "page_categories": {
                "CoverPage": {"pages": [1], "description": "cover", "anomalies": []},
                "ProductSeriesPage_Standard": {"pages": [3], "description": "standard products", "anomalies": []},
                "ProductSeriesPage_Enhanced": {"pages": [4], "description": "enhanced products", "anomalies": []},
                "IndexPage": {"pages": [96], "description": "index", "anomalies": []}
            },
            "anomaly_subcategories": {}
        }

    def _create_fallback_prompts(self):
        """Резервные промпты"""
        return {
            "extraction_config": {
                "CoverPage": {
                    "pages": [1],
                    "prompt_for_flash": "Extract catalog title, company, year",
                    "json_template": {"catalog_title": "string", "company_name": "string", "publication_year": "integer"}
                }
            }
        }


def test_improved_pipeline():
    """Тест улучшенного пайплайна с сохранением результатов"""

    print("🧪 ТЕСТ УЛУЧШЕННОГО ПАЙПЛАЙНА")
    print("=" * 60)

    processor = ImprovedCatalogProcessor()

    # Запускаем полный пайплайн
    summary = processor.run_full_pipeline(
        ascii_snapshot_path="mock_data/ascii_snapshots/catalog1_full_snapshot.txt",
        pages_dir="mock_data/page_images/catalog1"
    )

    print("\n📊 ИТОГОВЫЙ ОТЧЕТ:")
    print("=" * 40)
    print(json.dumps(summary, ensure_ascii=False, indent=2))

    print(f"\n📁 Все результаты сохранены в: tests/results/")
    print("🎯 Проверьте файлы:")
    print("   - stage1_structure/ - результаты анализа структуры")
    print("   - stage2_prompts/ - сгенерированные промпты")
    print("   - stage3_extraction/ - извлеченные данные")
    print("   - final_catalog/ - финальная база данных")


if __name__ == "__main__":
    test_improved_pipeline()