# Task 6 — статический анализ и CI

Публичный репозиторий: https://github.com/JaneNazarova/Task6

Проект содержит исправленный Python-клиент, исходные и регрессионные тесты,
комплектный Java-сервер и последовательную проверку качества в GitHub Actions.

## Запуск

Нужны Python 3.14 и JDK 21. Команды выполняются из корня проекта.

```console
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts/run_checks.py
.\.venv\Scripts\python.exe scripts/analyze_tests.py
```

Linux/macOS:

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python scripts/run_checks.py
.venv/bin/python scripts/analyze_tests.py
```

Java должна быть доступна через `JAVA_HOME` или `PATH`. Системные тесты сами
запускают `server/HomeTask04Java.jar`, ждут готовности HTTP API на порту 7000
и завершают свой процесс сервера. Для уже работающего сервера можно задать
`SERVER_URL`. Для полного воспроизведения проверки эту переменную задавать не нужно.

Только тесты:

```console
python -m pytest -q
```

## Результаты и отчёты

- [Аналитическая часть](reports/analysis.md): замечания до исправления,
  изменения кода, конфигурации, исключения и ограничения.
- [Фактическая часть](reports/static-analysis.md): автоматически созданный
  полный вывод шести анализаторов и pytest с кодами завершения.
- [Анализ тестов](reports/test-analysis.md): дополнительные проверки Vulture
  и Bandit с классификацией ложных срабатываний.
- `reports/before/`: неизменённый исходный вывод всех инструментов.
- `reports/after/`: дополнительные диагностические данные после исправлений.

[Workflow](.github/workflows/static-analysis.yml) запускается при `push` и
`pull_request`. Порядок: Black → Flake8 → когнитивная сложность → Pyrefly →
Vulture → Bandit → pytest. Первый ненулевой код останавливает цепочку и делает
job неуспешным. Отчёт доступен в Summary запуска и в artifact
`static-analysis-report`; при ошибке сохраняется частичный отчёт.

Дополнительный анализ `tests/` сохраняет все реальные предупреждения без
фильтрации правил и принимает только объяснённые в отчёте категории.
Неизвестные замечания завершают этот шаг с ошибкой.
