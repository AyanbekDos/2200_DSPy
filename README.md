# DSPy + Gemini: Система обработки PDF каталогов

Система автоматизированного извлечения структурированных данных из PDF каталогов промышленных инструментов с использованием DSPy и Gemini API.

## 🏗️ Архитектура системы

### Пайплайн обработки:
1. **PDF → Amazon Textract** → Raw JSON
2. **ASCII Parser** → Текстовый снимок каталога
3. **DSPy + Gemini 2.5 Pro** → Структурная карта с категориями страниц
4. **DSPy + Gemini 2.5 Pro** → Промпты и JSON-шаблоны для извлечения
5. **DSPy + Gemini 2.5 Flash** → Массовое извлечение данных

### Модели Gemini:
- **Gemini 2.5 Pro** (этапы 1-2): анализ структуры и создание промптов
- **Gemini 2.5 Flash** (этап 3): быстрое массовое извлечение данных

## 📁 Структура проекта

```
2200_DSPy/
├── src/
│   └── dspy_modules.py           # Основные DSPy модули
├── tests/
│   ├── test_simple.py            # Простые тесты (без API)
│   └── test_catalog_processing.py # Полные тесты (с Gemini API)
├── temp/
│   └── create_mock_catalog_pages.py # Генератор PNG страниц
├── mock_data/
│   ├── ascii_snapshots/
│   │   └── catalog1_full_snapshot.txt # ASCII снимок каталога
│   └── page_images/catalog1/
│       ├── page_001_cover.png     # PNG страницы каталога
│       ├── page_002_toc.png
│       ├── page_003_endmills_standard.png
│       ├── page_004_endmills_enhanced.png
│       └── page_096_index.png
├── DSPy.md                       # Документация DSPy
├── лоигка_работы.md              # Логика работы системы
├── gemini_models.md              # Описание Gemini моделей
└── README.md                     # Этот файл
```

## 🚀 Быстрый старт

### 1. Установка зависимостей

```bash
pip install -U dspy pillow google-generativeai
```

### 2. Настройка API ключа

```bash
export GOOGLE_API_KEY='your_gemini_api_key_here'
```

### 3. Запуск простых тестов

```bash
python3 tests/test_simple.py
```

### 4. Запуск полных тестов (требует API ключ)

```bash
python3 tests/test_catalog_processing.py
```

## 🧪 Тестирование и отладка

### Простые тесты (без API):
- Проверка структуры мок-данных
- Валидация ASCII снимков
- Проверка PNG изображений
- Анализ категорий страниц

### Полные тесты (с Gemini API):
- Анализ структуры каталога (Gemini 2.5 Pro)
- Генерация промптов и шаблонов (Gemini 2.5 Pro)
- Извлечение данных со страниц (Gemini 2.5 Flash)
- Полный пайплайн обработки

## 📊 Мок-данные для отладки

### ASCII снимок каталога:
- **Файл**: `mock_data/ascii_snapshots/catalog1_full_snapshot.txt`
- **Размер**: ~9KB, 13 страниц
- **Содержание**: Полный каталог инструментов с различными типами страниц

### PNG страницы:
- **page_001_cover.png** - Обложка каталога
- **page_002_toc.png** - Содержание
- **page_003_endmills_standard.png** - Стандартная страница продуктов
- **page_004_endmills_enhanced.png** - Расширенная страница продуктов
- **page_096_index.png** - Индексная страница

## 🔧 Использование DSPy модулей

### Базовое использование:

```python
from src.dspy_modules import CatalogProcessor
import dspy

# Настройка Gemini
dspy.settings.configure(lm=dspy.LM("gemini-2.5-pro", api_key="your_key"))

# Создание процессора
processor = CatalogProcessor()

# Полный пайплайн
result = processor.process_full_catalog(
    ascii_snapshot_path="mock_data/ascii_snapshots/catalog1_full_snapshot.txt",
    page_images_dir="mock_data/page_images/catalog1"
)

print(f"Обработано страниц: {result['processing_summary']['total_pages_processed']}")
```

### Поэтапная обработка:

```python
# Этап 1: Анализ структуры (Gemini 2.5 Pro)
with open("ascii_snapshot.txt", 'r') as f:
    ascii_content = f.read()

structural_map = processor.analyze_catalog_structure(ascii_content)

# Этап 2: Генерация промптов (Gemini 2.5 Pro)
prompts_config = processor.generate_extraction_prompts(
    structural_map,
    page_images_info
)

# Этап 3: Извлечение данных (Gemini 2.5 Flash)
extracted_data = processor.extract_page_data(
    page_description,
    extraction_prompt,
    json_template
)
```

## 📈 Оптимизация и метрики

### Создание метрик качества:

```python
from src.dspy_modules import CatalogOptimizer

optimizer = CatalogOptimizer()
metric = optimizer.create_extraction_metric()

# Оптимизация пайплайна
optimized_processor = optimizer.optimize_extraction_pipeline(
    processor,
    training_examples
)
```

## 🎯 Ключевые особенности

### Этапы обработки:
1. **Анализ структуры** - Gemini 2.5 Pro анализирует ASCII снимок и выявляет категории страниц
2. **Генерация промптов** - Gemini 2.5 Pro создает специализированные промпты для каждой категории
3. **Массовое извлечение** - Gemini 2.5 Flash быстро обрабатывает все страницы

### Категории страниц:
- **CoverPage** - Обложки каталогов
- **TableOfContents** - Страницы содержания
- **ProductSeriesPage_Standard** - Базовые страницы продуктов
- **ProductSeriesPage_Enhanced** - Расширенные страницы с дополнительными данными
- **IndexPage** - Индексные страницы с перекрестными ссылками

### Извлекаемые данные:
- Артикулы и характеристики продуктов
- Параметры резания и обработки
- Материалы и покрытия
- Ценовая информация
- Перекрестные ссылки и индексы

## 🔄 Workflow разработки

1. **Создание мок-данных** - ASCII снимки + PNG изображения
2. **Разработка DSPy модулей** - Специализированные сигнатуры и модули
3. **Тестирование** - Простые тесты → полные тесты с API
4. **Оптимизация** - Настройка промптов и метрик качества
5. **Масштабирование** - Применение к реальным каталогам

## 📚 Документация

- **DSPy.md** - Полная документация по DSPy фреймворку
- **лоигка_работы.md** - Детальная логика работы системы
- **gemini_models.md** - Характеристики моделей Gemini

## 🛠️ Следующие шаги

1. Настройка реального Gemini API
2. Тестирование на больших каталогах
3. Оптимизация промптов под конкретные типы каталогов
4. Интеграция с системой обработки PDF
5. Создание веб-интерфейса для мониторинга

---

**Статус**: ✅ Мок-данные готовы, DSPy модули реализованы, тестовые скрипты созданы

**Готово к тестированию**: Система готова для тестирования с реальными Gemini API ключами