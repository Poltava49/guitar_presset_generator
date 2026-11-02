# Проверки проекта

Основа — workflow-ы [best-offer-bot](https://github.com/Poltava49/best-offer-bot/tree/main/.github/workflows).
Проверки запускаются для pull request, после push в `main` и вручную. У CI только доступ на чтение содержимого.

| Референс | Новый проект | Назначение |
| --- | --- | --- |
| pytest + coverage | Tests, Python 3.12–3.14 | Тесты и минимум 80% покрытия |
| ruff | lint | Ошибки Python и стиль |
| format | format-check | Проверка форматирования без изменения файлов |
| mypy | types | Статическая проверка типов |
| security | Security | Bandit для исходников и pip-audit для зависимостей |
| markdownlint | Markdown | Структура Markdown |
| Node built-in tests | Audio preview, Node24 | WAV bounds, playback lifecycle and mock audio graph |
| dotenv-linter | dotenv | Синтаксис `.env.example` |
| sql-check, chktex | Не добавлены | В проекте нет SQL и LaTeX |
| gpt-reviewer | Не добавлен | Внешний AI-review требует отдельной настройки доступа и секретов |

Для CI используется `pip install -e '.[dev]'`; Node не нужен для приложения и локальных Python-проверок.
В CI Markdown проверяет отдельный GitHub Action. Dependabot еженедельно проверяет Python-зависимости и Actions.

## Локально

Установите Node.js24 для JS-проверок, активируйте `.venv`, установите dev-зависимости и выполните `make check`.
`make format` применяет форматирование. `make test-cov` печатает пропущенные строки и создаёт `coverage.xml`.
Не уменьшайте порог покрытия ради зелёного CI: добавляйте проверки важных сценариев или обосновывайте исключение в PR.

## Git workflow

1. Создайте issue с критериями приёмки.
2. Создайте ветку `feat/<issue>-<name>` или `fix/<issue>-<name>`.
3. Сделайте коммиты с ссылкой на issue.
4. Откройте PR с `Closes #<issue>` и результатами проверок.
5. Дождитесь CI и ревью, затем merge.

Защиту `main` на GitHub следует настроить с обязательными статусами CI.
Наличие workflow само по себе не запрещает прямой push и не включает branch protection.
