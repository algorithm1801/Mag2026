# LLM Bench — Лабораторна 1

Локальний проєкт для задачі CourseGuide: за запитом студента визначити, яка офіційна сторінка курсу найкраще відповідає на нього. Мітка — один із `overview`, `coursework`, `lab1`, `lab2`, `lab3`, `lab4`, `safety`.

> Це стартовий пакет. Приклади й мітки запропоновані ШІ за стислими конспектами офіційних сторінок. Перед першим прогоном студент має перевірити кожну мітку за першоджерелом, персоналізувати формулювання і записати зміни в `docs/lab1/task.md`. Результати моделей не згенеровані наперед: їх треба отримати власним запуском і зберегти у `results/`.

## Локальний запуск

Потрібен Python 3.13+, Git і `uv`. Для локальних прогонів установіть Ollama та завантажте `qwen3:4b`; для другого провайдера налаштуйте ключ Gemini AI Studio. Покрокова інструкція для Windows лежить у `docs/lab1/local-run.md`. Не публікуйте `.env` або приватні дані.

```powershell
uv sync
uv run python scripts/validate_golden.py
uv run python scripts/check_env.py
uv run pytest
```

Після налаштування `.env`:

```powershell
uv run python -m bench.run --prompt prompts/v0.md --model local --split dev
uv run python -m bench.run --prompt prompts/v4.md --model local --split test --tag q15 --resume
uv run python -m bench.run --prompt prompts/v4.md --model gemini --api-mode native --split dev --json-mode
uv run python scripts/run_tools.py --model local --limit 8
uv run python scripts/report.py
```

Для Gemini є `--api-mode native` та `--api-mode openai`; структурований JSON mode вмикається через `--json-mode`.

Спершу працюйте лише з `dev`. Не запускайте `test`, доки промпти й правила оцінювання не зафіксовані в Git. Для повного виконання Л1 ще потрібні ручне порівняння чат-застосунків і скриншоти, щонайменше два справжні модельні прогони, матриця структурованих відповідей і інструментальний цикл. У звітах залишені місця для цих вимірів; числа не підставляються без реального запуску.

## Структура

- `data/golden.jsonl` — 8 dev і 25 test-прикладів; перші 15 test позначено `q15`.
- `data/source_docs.jsonl` — локальна копія стислих конспектів джерел і URL.
- `prompts/` — нульовий, правиловий, few-shot та injection-aware варіанти.
- `src/bench/` — читання даних, промпти, клієнти Ollama/Gemini і парсер відповіді.
- `scripts/` — перевірка набору, модельний прогін, keyword baseline, звіт і tool-loop.
- `docs/lab1/` — постановка задачі, локальна інструкція, журнал ШІ, картки моделей і звітні шаблони.
