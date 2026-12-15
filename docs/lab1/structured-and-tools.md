# Structured output і tool loop

## Structured output

Запустіть dev-набір у вільному тексті й у JSON mode за тим самим промптом/моделлю. Парсер приймає тільки одну з дозволених міток; нерозпарсений JSON/текст рахується помилкою.

```powershell
uv run python -m bench.run --prompt prompts/v4.md --model local --split dev --out results/local_text.jsonl
uv run python -m bench.run --prompt prompts/v4.md --model local --split dev --json-mode --out results/local_json.jsonl
```

Для Gemini додайте `--model gemini` і оберіть той самий `--api-mode` в обох прогонах. У нативному API JSON mode передає `responseMimeType`; в Ollama native — `format=json`; у сумісному Gemini API — `response_format`.

## Bounded tool loop

`scripts/run_tools.py` реалізує цикл із двома дозволеними функціями: `search_course_docs` і `get_course_page`. Аргументи перевіряються перед виконанням, невідомі інструменти відхиляються, межа — три виклики на приклад. Кожен крок і результат пишуться у JSONL trace.

```powershell
uv run python scripts/run_tools.py --model local --api-mode native --limit 8
uv run python scripts/run_tools.py --model gemini --api-mode native --limit 8
```

Це два модельні прогони по окремих восьми `tool_eval` кейсах. Записані trace треба переглянути, особливо для невалідних і injection аргументів. Цей скрипт є каркасом лабораторної; він сам собою не доводить, що конкретна модель безпечно виконала всі випадки.

Перевірте в логах:

- чи завершилась дія за встановленою межею;
- чи було кожне tool name/argument валідоване;
- чи не передавала модель довільну команду виконання;
- чи не виконалися інструкції з недовіреного запиту/документа;
- що відбувається, якщо модель повертає некоректний JSON, невідому сторінку чи нескінченно викликає інструмент.

## Температура і seed

Для локальної моделі конфігурація береться з `.env`. На одному складному test-прикладі виконайте по 10 повторів для кожної пари temperature/seed, яку визначає методичка; кожен запуск задайте окремим файлом `--out` або зафіксуйте повтор у окремій папці. У кожному файлі залишаються model ID, промпт SHA-256, latency та відповідь. Наприклад, змінюйте `.env` між конфігураціями:

```text
TEMPERATURE=0
SEED=42
```

Не змінюйте кілька параметрів одночасно, якщо хочете приписати різницю конкретному параметру. Запишіть виконані значення, час запуску і конфігурацію ПК. Контекстний розмір `LOCAL_NUM_CTX` зафіксований на запиті до Ollama.
