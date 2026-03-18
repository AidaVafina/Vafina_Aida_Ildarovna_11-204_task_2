# OIP Crawler

Небольшой краулер для загрузки HTML‑страниц из заранее подготовленного списка.

## Документация
- Deployment Manual: `DEPLOYMENT.md`
- Release Notes: `RELEASE_NOTES.md`

## Что делает
- Берёт список URL из `urls.txt`
- Скачивает страницы (сырой HTML, без очистки)
- Сохраняет каждую страницу в файл `dump/0001.txt`, `dump/0002.txt`, ...
- Пишет `index.txt` с соответствием **номер файла → URL**
- Токенизирует страницы и группирует токены по леммам (русский язык)

## Установка
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Шаг 1. Подготовить список URL (один язык)
Автоматически (пример: русская Википедия, 120 страниц):
```bash
python prepare_list.py --count 120 --lang ru --output urls.txt
```

Либо вручную заполните `urls.txt` (по одному URL в строке).

## Шаг 2. Скачать страницы
Пример для 100 страниц:
```bash
python crawler.py --input urls.txt --output-dir dump --index index.txt --max-pages 100
```

Дополнительно:
- `--delay 0.2` — пауза между запросами (в секундах)
- `--timeout 20` — таймаут запроса

Для генерации списка URL можно увеличить таймаут и число повторов:
```bash
python prepare_list.py --count 120 --lang ru --output urls.txt --timeout 60 --retries 5
```

Если часть URL не загрузилась, список будет в `report.txt`.

## Шаг 3. Упаковать «выкачку»
```bash
tar -czf pages.tar.gz dump
# или
zip -r pages.zip dump
```

## Шаг 4. Токенизация и лемматизация
```bash
python process_texts.py --input-dir dump --tokens tokens.txt --lemmas lemmatized_tokens.txt
```

Форматы:
- `tokens.txt`: `<токен>\\n`
- `lemmatized_tokens.txt`: `<лемма> <токен1> <токен2> ... <токенN>\\n`
- `tokens_by_page/0001.txt`: токены конкретной страницы
- `lemmas_by_page/0001.txt`: леммы и токены конкретной страницы

## Итоговые артефакты
- `dump/` — файлы страниц (HTML внутри)
- `index.txt` — номер файла и ссылка
- `pages.tar.gz` или `pages.zip` — архив
- `tokens.txt` — список токенов без дублей
- `lemmatized_tokens.txt` — токены, сгруппированные по леммам
- `tokens_by_page/` — токены по каждой странице
- `lemmas_by_page/` — леммы по каждой странице

## Проверка без запуска кода
Если преподавателю нужно посмотреть результат без запуска, достаточно открыть:
- `pages.tar.gz`
- `index.txt`
- `tokens.txt`
- `lemmatized_tokens.txt`
- `tokens_by_page/`
- `lemmas_by_page/`

## Примечания
- Все страницы должны быть одного языка. Для этого удобнее использовать один домен (например `ru.wikipedia.org`).
- Краулер сохраняет HTML как есть — без очистки.
