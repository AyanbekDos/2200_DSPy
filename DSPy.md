Документация для программиста по DSPy: от установки до продвинутых пайплайнов
Эта инструкция покрывает весь жизненный цикл работы с DSPy — от базовой установки, создания модулей, до оценки и оптимизации. Она предназначена для разработчика, который впервые сталкивается с этим фреймворком.

1. Что такое DSPy?
DSPy — это декларативный Python-фреймворк для работы с языковыми моделями (LLM), разработанный Stanford NLP Lab. Его основная идея — строить решения не через "промптинг", а через программирование модулей, которые автоматически оптимизируются для вашей задачи.

DSPy разбивает задачу на:

Signatures (Сигнатуры) — описание входов и выходов.

Modules (Модули) — логическая цепочка обработки (Prompt, ChainOfThought и др.).

Optimizers (Оптимизаторы) — улучшение промпта и демонстраций на основе метрик качества.

2. Установка и настройка
Установка пакета
bash
pip install -U dspy
Для RAG и многомодальных задач могут понадобиться дополнительные пакеты, например faiss-cpu, httpx.

Конфигурация LLM
Для OpenAI, Gemini, Ollama, Anthropic и других моделей используются разные параметры:

python
import dspy
lm = dspy.LM("openai/gpt-4o", api_key="YOUR_KEY", model_type="chat", max_tokens=4000)
dspy.settings.configure(lm=lm)
Можно передавать ключи через переменные окружения (например, OPENAI_API_KEY).

Если используете Ollama локально:

bash
curl -fsSL https://ollama.ai/install.sh | sh
ollama run llama3.2:1b
3. Базовая архитектура. Сигнатуры и модули
Сигнатуры
Сигнатура — декларативное описание входных/выходных данных.

Строковая форма:

python
sig = "question -> answer"
qa = dspy.Predict(sig)
res = qa(question="Где используется язык гуарани?")
print(res.answer)
Класс-основа:

python
from typing import Literal
class Emotion(dspy.Signature):
    sentence: str = dspy.InputField()
    sentiment: Literal['sadness', 'joy', 'anger'] = dspy.OutputField()
classify = dspy.Predict(Emotion)
print(classify(sentence="I feel happy!").sentiment)
Модули
Модули — ядро программы DSPy. Они реализуют разные логики вызова LLM:

Predict — базовое предсказание.

ChainOfThought — промежуточные рассуждения.

ReAct — пошаговые действия с агентом.

Пример Chain of Thought:

python
cot = dspy.ChainOfThought("question -> answer")
result = cot(question="Сколько будет 2+2?")
print(result.answer)
Можно создавать собственные модули — комбинируя базовые для ваших пайплайнов:

python
class MyPipe(dspy.Module):
    def __init__(self):
        super().__init__()
        self.step1 = dspy.Predict("data -> preview")
        self.step2 = dspy.ChainOfThought("preview -> summary")
    def forward(self, data):
        preview = self.step1(data=data).preview
        summary = self.step2(preview=preview).summary
        return summary
4. Многозадачные и последовательные пайплайны
Вы можете объединять модули в цепочки, реализовывать multi-hop RAG, агентные системы, сложные бизнес-логики. В DSPy это делается через Module как класс, где forward — основной метод с последовательными вызовами.

5. Оценка и метрики
Для систематической работы требуется метрика — Python-функция, которая принимает пример и вывод вашей системы, возвращает оценку качества (bool/float/int):

python
def validate_answer(example, pred):
    return example.answer.lower() == pred.answer.lower()
Могут быть сложные метрики:

python
def complex_metric(example, pred, trace=None):
    score = 0.0
    if 'articles' in pred: score += 0.5
    # ... дополнительные проверки ...
    return score
Можно использовать встроенные метрики DSPy:

python
import dspy.evaluate.metrics
dspy.evaluate.metrics.answer_exact_match
6. Оптимизация: выбор оптимизатора и компиляция
Оптимизаторы автоматически улучшают промпты, примеры, инструкции:

BootstrapFewShot — автоматически подбирает лучшие few-shot примеры.

BootstrapFewShotWithRandomSearch — добавляет случайный перебор.

COPRO — координатная оптимизация инструкций.

MIPROv2 — оптимизация инструкций + демонстраций (рекомендуется для сложных пайплайнов и >200 данных).

Ensemble — объединяет несколько программ.

Пример компиляции:

python
from dspy.teleprompt import MIPROv2

optimizer = MIPROv2(metric=complex_metric, auto="medium", max_bootstrapped_demos=4)
optimized_program = optimizer.compile(MyPipe(), trainset=training_examples)
Если у вас мало данных (<50), используйте BootstrapFewShot, при >200 — MIPROv2.

7. Работа с данными и тестированием
Экземпляры:

python
example = dspy.Example(
    question="Что такое DSPy?",
    answer="Декларативный фреймворк для работы с LLM."
)
Запуск теста:

python
result = optimized_program(question="Какой оптимизатор для 10 примеров?")
print(result)
Для запуска пайплайна в асинхронном режиме (например, для FastAPI):

python
optimized_program = dspy.asyncify(optimized_program)
8. Деплой, сохранение и загрузка
Сохранение программы:

python
optimized_program.save("my-model-path")
Загрузка:

python
loaded_program = MyPipe()
loaded_program.load("my-model-path")
Для деплоя доступны FastAPI, MLflow, REST API — см. официальные туториалы.

9. Практические советы, best practices
Стройте пайплайн через небольшие самостоятельные модули, затем объединяйте.

Обязательно определяйте метрику, она влияет на качество оптимизации.

Для сложных пайплайнов используйте классы (module), а не только Predict/ChainOfThought.

Оптимизируйте только на релевантном датасете и по реальной метрике бизнеса.

10. Где учиться дальше
Официальная документация DSPy: https://dspy.ai/learn/

Примеры на GitHub: https://github.com/stanfordnlp/dspy