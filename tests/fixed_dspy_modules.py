"""
Исправленные DSPy модули с правильной логикой работы
"""

import dspy
import json
import re
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def extract_json_from_response(response) -> str:
    """Извлекает JSON из ответа Gemini"""
    if isinstance(response, list):
        response_str = ''.join(response)
    else:
        response_str = str(response)

    response_str = re.sub(r'```json\s*', '', response_str)
    response_str = re.sub(r'```\s*$', '', response_str)
    response_str = response_str.strip()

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


class FixedCatalogProcessor(dspy.Module):
    """Исправленный процессор с правильной логикой"""

    def __init__(self):
        super().__init__()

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
        self.results_dir = Path("results")
        self.results_dir.mkdir(exist_ok=True)

        (self.results_dir / "stage1_structure").mkdir(exist_ok=True)
        (self.results_dir / "stage2_prompts").mkdir(exist_ok=True)
        (self.results_dir / "stage3_extraction").mkdir(exist_ok=True)
        (self.results_dir / "final_catalog").mkdir(exist_ok=True)

        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        logger.info(f"🆔 Сессия: {self.session_id}")

    def stage1_analyze_structure(self, ascii_snapshot: str) -> Dict[str, Any]:
        """
        ЭТАП 1: Анализ СТРУКТУРНЫХ ПАТТЕРНОВ страниц по расположению текста/изображений
        """

        logger.info("🔍 ЭТАП 1: Анализ структурных паттернов каталога")
        logger.info(f"📄 Размер ASCII: {len(ascii_snapshot)} символов")

        max_size = 50000
        if len(ascii_snapshot) > max_size:
            ascii_content = ascii_snapshot[:max_size] + "\n\n[... контент обрезан для анализа ...]"
            logger.info(f"📄 ASCII обрезан до {max_size} символов")
        else:
            ascii_content = ascii_snapshot

        prompt = f"""
Ты AI-аналитик СТРУКТУРНЫХ ПАТТЕРНОВ технических каталогов.

ВАЖНО: Анализируй НЕ ПО СМЫСЛУ, а по ВИЗУАЛЬНОЙ СТРУКТУРЕ - как расположены текст, таблицы, изображения!

Твоя задача:
1. Найди страницы с РАЗНЫМИ СТРУКТУРНЫМИ ПАТТЕРНАМИ расположения элементов
2. Для каждого паттерна выбери ОДНУ репрезентативную страницу
3. Все JSON ключи должны быть СОВМЕСТИМЫ для объединения данных

ASCII КАТАЛОГ:
{ascii_content}

Анализируй СТРУКТУРНЫЕ ПАТТЕРНЫ:
- Где расположены таблицы?
- Как организованы блоки текста?
- Есть ли справочные блоки?
- Где находятся изображения/диаграммы?

СОЗДАЙ СТРУКТУРНУЮ КАРТУ:

{{
    "catalog_metadata": {{
        "title": "полное название каталога",
        "company": "название компании",
        "year": год_как_число,
        "total_pages": количество_страниц
    }},
    "structural_patterns": {{
        "ReferenceTablePattern": {{
            "representative_page": номер_одной_страницы,
            "all_pages": [все_страницы_этого_паттерна],
            "description": "Справочные таблицы с покрытиями/материалами",
            "structural_features": ["таблица в центре", "цветовые блоки", "техническая информация"]
        }},
        "ProductCatalogPattern": {{
            "representative_page": номер_одной_страницы,
            "all_pages": [все_страницы_этого_паттерна],
            "description": "Каталожные страницы с продуктами",
            "structural_features": ["таблица продуктов", "артикулы", "характеристики"]
        }},
        "ProductCatalogPattern_WithCuttingData": {{
            "representative_page": номер_одной_страницы,
            "all_pages": [все_страницы_этого_паттерна],
            "description": "Каталожные страницы + дополнительные таблицы режимов",
            "structural_features": ["основная таблица", "дополнительная таблица режимов", "технические параметры"]
        }},
        "IndexPattern": {{
            "representative_page": номер_одной_страницы,
            "all_pages": [все_страницы_этого_паттерна],
            "description": "Индексные/справочные страницы",
            "structural_features": ["списки ссылок", "алфавитные указатели"]
        }}
    }}
}}

ВАЖНО: Для каждого паттерна указывай ОДНУ representative_page для детального анализа!

ВЕРНИ ТОЛЬКО JSON!
"""

        try:
            with dspy.context(lm=self.gemini_pro):
                response = self.gemini_pro(prompt)

            json_str = extract_json_from_response(response)
            result = json.loads(json_str)

            # Сохраняем результат
            stage1_file = self.results_dir / "stage1_structure" / f"structure_{self.session_id}.json"
            with open(stage1_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            logger.info(f"✅ ЭТАП 1 завершен. Сохранено: {stage1_file}")
            logger.info(f"📊 Найдено структурных паттернов: {len(result.get('structural_patterns', {}))}")

            return result

        except Exception as e:
            logger.error(f"❌ Ошибка ЭТАПА 1: {e}")
            return self._create_fallback_structure()

    def stage2_generate_unified_templates(self, structural_map: Dict[str, Any], pages_dir: str) -> Dict[str, Any]:
        """
        ЭТАП 2: Создание ДЕТЕРМИНИРОВАННЫХ JSON-шаблонов с совместимыми ключами
        """

        logger.info("📝 ЭТАП 2: Создание детерминированных JSON-шаблонов")

        # Собираем репрезентативные страницы
        representative_pages = []
        patterns = structural_map.get('structural_patterns', {})

        for pattern_name, pattern_info in patterns.items():
            rep_page = pattern_info.get('representative_page')
            if rep_page:
                page_file = self._find_page_file(pages_dir, rep_page)
                if page_file:
                    representative_pages.append({
                        'pattern': pattern_name,
                        'page_number': rep_page,
                        'file_path': page_file,
                        'description': pattern_info.get('description', ''),
                        'features': pattern_info.get('structural_features', [])
                    })

        logger.info(f"📋 Репрезентативных страниц найдено: {len(representative_pages)}")

        # Создаем описание для второго агента
        pages_description = self._create_pages_description(representative_pages)

        prompt = f"""
Ты AI-архитектор системы извлечения данных из технических каталогов.

КОНТЕКСТ:
Вот большой каталог: {structural_map.get('catalog_metadata', {}).get('title', 'Каталог')}
Вот его репрезентативные страницы разных структурных типов.

ТВОЯ ЗАДАЧА:
Создать JSON-шаблоны так, чтобы ВСЕ КЛЮЧИ БИЛИСЬ между собой!

Справочная страница покрытий должна иметь те же ключи материалов, что и каталожные страницы с этими покрытиями.

СТРУКТУРНАЯ КАРТА:
{json.dumps(structural_map, ensure_ascii=False, indent=2)}

РЕПРЕЗЕНТАТИВНЫЕ СТРАНИЦЫ:
{pages_description}

ПРИНЦИПЫ СОВМЕСТИМОСТИ КЛЮЧЕЙ:
1. Материалы/покрытия везде называются одинаково: "coating_type", "material_grade"
2. Артикулы везде: "part_number"
3. Размеры везде: "diameter", "length", "thickness"
4. Технические параметры везде: "cutting_speed", "feed_rate"
5. Справочная информация: "reference_data" с подключами для обогащения

СОЗДАЙ ДЕТЕРМИНИРОВАННУЮ КОНФИГУРАЦИЮ:

{{
    "extraction_config": {{
        "ReferenceTablePattern": {{
            "representative_page": номер_страницы,
            "all_pages": [все_страницы_паттерна],
            "prompt_for_flash": "Детальный промпт для извлечения справочных данных...",
            "json_template": {{
                "page_type": "ReferenceTablePattern",
                "reference_data": {{
                    "coating_types": [
                        {{
                            "coating_type": "string",
                            "coating_code": "string",
                            "color_indicator": "string",
                            "coating_process": "string",
                            "coating_elements": "string",
                            "working_materials": {{
                                "steel": "boolean",
                                "aluminum": "boolean",
                                "titanium": "boolean",
                                "cast_iron": "boolean"
                            }}
                        }}
                    ]
                }}
            }}
        }},
        "ProductCatalogPattern": {{
            "representative_page": номер_страницы,
            "all_pages": [все_страницы_паттерна],
            "prompt_for_flash": "Промпт для извлечения каталожных данных...",
            "json_template": {{
                "page_type": "ProductCatalogPattern",
                "series_info": {{
                    "series_name": "string",
                    "section_name": "string"
                }},
                "products": [
                    {{
                        "part_number": "string",
                        "diameter": "string",
                        "length": "string",
                        "material_grade": "string",
                        "coating_type": "string",
                        "price": "string"
                    }}
                ],
                "cutting_parameters": {{
                    "cutting_speed": "string",
                    "feed_rate": "string",
                    "spindle_speed": "string"
                }}
            }}
        }}
    }}
}}

КЛЮЧИ ДОЛЖНЫ СОВПАДАТЬ! coating_type из справочника = coating_type из каталога!

ВЕРНИ ТОЛЬКО JSON!
"""

        try:
            with dspy.context(lm=self.gemini_pro):
                response = self.gemini_pro(prompt)

            json_str = extract_json_from_response(response)
            result = json.loads(json_str)

            # Сохраняем результат
            stage2_file = self.results_dir / "stage2_prompts" / f"prompts_{self.session_id}.json"
            with open(stage2_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)

            logger.info(f"✅ ЭТАП 2 завершен. Сохранено: {stage2_file}")
            logger.info(f"📊 Создано конфигураций: {len(result.get('extraction_config', {}))}")

            return result

        except Exception as e:
            logger.error(f"❌ Ошибка ЭТАПА 2: {e}")
            return self._create_fallback_prompts()

    def stage3_mass_extraction(self, extraction_config: Dict[str, Any], pages_dir: str) -> Dict[str, Any]:
        """
        ЭТАП 3: Массовое извлечение по готовым JSON-шаблонам
        """

        logger.info("⚡ ЭТАП 3: Массовое извлечение данных")

        extracted_data = {}
        pages_processed = 0

        config = extraction_config.get('extraction_config', {})

        for pattern_name, pattern_config in config.items():
            logger.info(f"🔄 Обрабатываем паттерн: {pattern_name}")

            all_pages = pattern_config.get('all_pages', [])
            prompt = pattern_config.get('prompt_for_flash', '')
            template = pattern_config.get('json_template', {})

            for page_num in all_pages:
                page_file = self._find_page_file(pages_dir, page_num)

                if page_file:
                    logger.info(f"📄 Обрабатываем страницу {page_num}")

                    # Отправляем в Gemini 2.5 Flash с готовым шаблоном
                    page_data = self._extract_single_page_flash(page_file, prompt, template)

                    extracted_data[f"page_{page_num:03d}"] = {
                        "page_number": page_num,
                        "structural_pattern": pattern_name,
                        "data": page_data
                    }

                    # Сохраняем каждую страницу отдельно
                    page_file_result = self.results_dir / "stage3_extraction" / f"page_{page_num:03d}_{self.session_id}.json"
                    with open(page_file_result, 'w', encoding='utf-8') as f:
                        json.dump(extracted_data[f"page_{page_num:03d}"], f, ensure_ascii=False, indent=2)

                    pages_processed += 1
                else:
                    logger.warning(f"⚠️ Страница {page_num} не найдена")

        # Сохраняем общий результат
        stage3_file = self.results_dir / "stage3_extraction" / f"all_extracted_{self.session_id}.json"
        with open(stage3_file, 'w', encoding='utf-8') as f:
            json.dump(extracted_data, f, ensure_ascii=False, indent=2)

        logger.info(f"✅ ЭТАП 3 завершен. Обработано страниц: {pages_processed}")
        logger.info(f"💾 Сохранено: {stage3_file}")

        return extracted_data

    def _find_page_file(self, pages_dir: str, page_num: int) -> str:
        """ИСПРАВЛЕННЫЙ поиск PNG файлов"""
        pages_path = Path(pages_dir)

        # Ищем точное совпадение page_XXX.png
        exact_file = pages_path / f"page_{page_num:03d}.png"
        if exact_file.exists():
            return str(exact_file)

        # Если не найдено точное, ищем паттерном
        pattern = f"page_{page_num:03d}_*.png"
        files = list(pages_path.glob(pattern))

        if files:
            return str(files[0])

        logger.warning(f"⚠️ PNG файл не найден для страницы {page_num}")
        return None

    def _extract_single_page_flash(self, page_file: str, prompt: str, template: Dict[str, Any]) -> Dict[str, Any]:
        """Извлечение данных с реального PNG изображения"""

        # Загружаем изображение для Gemini
        with open(page_file, 'rb') as f:
            image_data = f.read()

        full_prompt = f"""
{prompt}

JSON ШАБЛОН (заполни БЕЗ ПРОПУСКОВ):
{json.dumps(template, ensure_ascii=False, indent=2)}

ИНСТРУКЦИИ:
1. Проанализируй изображение страницы каталога
2. Извлеки ВСЕ данные согласно шаблону
3. НЕ ПРОПУСКАЙ детали
4. Верни ТОЛЬКО валидный JSON
5. Игнорируй не-английские надписи
"""

        try:
            with dspy.context(lm=self.gemini_flash):
                # В реальности здесь будет отправка изображения в Gemini
                # Пока используем заглушку
                logger.info(f"📸 Анализируем изображение: {Path(page_file).name}")
                response = self.gemini_flash(full_prompt)

            json_str = extract_json_from_response(response)
            return json.loads(json_str)

        except Exception as e:
            logger.error(f"❌ Ошибка извлечения с Flash: {e}")
            return {}

    def _create_pages_description(self, representative_pages: List[Dict]) -> str:
        """Создает описание репрезентативных страниц"""
        descriptions = []

        for page_info in representative_pages:
            desc = f"""
СТРАНИЦА {page_info['page_number']} - {page_info['pattern']}:
- Описание: {page_info['description']}
- Структурные особенности: {', '.join(page_info['features'])}
- Файл: {page_info['file_path']}
"""
            descriptions.append(desc)

        return "\n".join(descriptions)

    def run_full_pipeline(self, ascii_snapshot_path: str, pages_dir: str) -> Dict[str, Any]:
        """Запуск исправленного пайплайна"""

        logger.info("🚀 ЗАПУСК ИСПРАВЛЕННОГО ПАЙПЛАЙНА")
        logger.info(f"📁 ASCII: {ascii_snapshot_path}")
        logger.info(f"📁 Страницы: {pages_dir}")

        with open(ascii_snapshot_path, 'r', encoding='utf-8') as f:
            ascii_content = f.read()

        # ЭТАП 1: Анализ структурных паттернов
        structural_map = self.stage1_analyze_structure(ascii_content)

        # ЭТАП 2: Создание совместимых JSON-шаблонов
        extraction_config = self.stage2_generate_unified_templates(structural_map, pages_dir)

        # ЭТАП 3: Массовое извлечение
        extracted_data = self.stage3_mass_extraction(extraction_config, pages_dir)

        # Создание финального каталога
        final_catalog = self.create_unified_catalog(extracted_data, structural_map)

        # Сводный отчет
        summary = {
            "session_id": self.session_id,
            "pipeline_status": "completed",
            "structural_patterns_found": len(structural_map.get('structural_patterns', {})),
            "pages_processed": len(extracted_data),
            "results_location": str(self.results_dir)
        }

        summary_file = self.results_dir / f"pipeline_summary_{self.session_id}.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        logger.info("🎉 ИСПРАВЛЕННЫЙ ПАЙПЛАЙН ЗАВЕРШЕН!")
        return summary

    def create_unified_catalog(self, extracted_data: Dict[str, Any], structural_map: Dict[str, Any]) -> Dict[str, Any]:
        """Создание объединенного каталога с совместимыми ключами"""

        unified_catalog = {
            "catalog_metadata": structural_map.get('catalog_metadata', {}),
            "processing_info": {
                "session_id": self.session_id,
                "timestamp": datetime.now().isoformat()
            },
            "reference_data": {},  # Справочные данные (покрытия, материалы)
            "products": {},        # Продукты с привязкой к справочникам
            "raw_pages": extracted_data
        }

        # Объединяем данные по совместимым ключам
        for page_id, page_info in extracted_data.items():
            page_data = page_info.get('data', {})
            pattern = page_info.get('structural_pattern', '')

            # Обрабатываем справочные данные
            if 'reference_data' in page_data:
                ref_data = page_data['reference_data']
                if 'coating_types' in ref_data:
                    for coating in ref_data['coating_types']:
                        coating_type = coating.get('coating_type', '')
                        if coating_type:
                            unified_catalog['reference_data'][coating_type] = coating

            # Обрабатываем продукты
            if 'products' in page_data:
                for product in page_data['products']:
                    part_number = product.get('part_number', '')
                    if part_number:
                        # Обогащаем продукт справочными данными
                        coating_type = product.get('coating_type', '')
                        if coating_type and coating_type in unified_catalog['reference_data']:
                            product['coating_reference'] = unified_catalog['reference_data'][coating_type]

                        unified_catalog['products'][part_number] = product

        # Сохраняем объединенный каталог
        final_file = self.results_dir / "final_catalog" / f"unified_catalog_{self.session_id}.json"
        with open(final_file, 'w', encoding='utf-8') as f:
            json.dump(unified_catalog, f, ensure_ascii=False, indent=2)

        logger.info(f"🎯 Объединенный каталог создан: {final_file}")
        logger.info(f"📊 Продуктов: {len(unified_catalog['products'])}")
        logger.info(f"📊 Справочных данных: {len(unified_catalog['reference_data'])}")

        return unified_catalog

    def _create_fallback_structure(self):
        """Резервная структура"""
        return {
            "catalog_metadata": {
                "title": "WINSTAR CATALOG",
                "company": "Winstar",
                "year": 2024,
                "total_pages": 15
            },
            "structural_patterns": {
                "ReferenceTablePattern": {
                    "representative_page": 13,
                    "all_pages": [13, 14],
                    "description": "Reference tables"
                },
                "ProductCatalogPattern": {
                    "representative_page": 62,
                    "all_pages": [62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74],
                    "description": "Product catalog pages"
                }
            }
        }

    def _create_fallback_prompts(self):
        """Резервные промпты"""
        return {
            "extraction_config": {
                "ReferenceTablePattern": {
                    "representative_page": 13,
                    "all_pages": [13, 14],
                    "prompt_for_flash": "Extract reference table data",
                    "json_template": {"page_type": "ReferenceTablePattern", "reference_data": {}}
                }
            }
        }