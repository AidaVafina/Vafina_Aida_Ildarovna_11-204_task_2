# Deployment Manual

Документ описывает, как преподавателю запустить код или проверить результат без запуска.

## 1) Быстрая проверка без запуска
В репозитории уже есть готовые артефакты:
- `pages.tar.gz` — архив с HTML‑страницами
- `index.txt` — соответствие «номер файла → URL»
- `tokens.txt` — список уникальных токенов (без дублей)
- `lemmatized_tokens.txt` — леммы и соответствующие токены
- `tokens_by_page/` — токены по каждой странице (файл соответствует странице)
- `lemmas_by_page/` — леммы по каждой странице (файл соответствует странице)

Можно просто открыть эти файлы и проверить формат:
- `tokens.txt`: одна строка — один токен
- `lemmatized_tokens.txt`: `<лемма> <токен1> <токен2> ...`
- `tokens_by_page/0001.txt`: токены конкретной страницы
- `lemmas_by_page/0001.txt`: леммы и токены конкретной страницы

## 2) Полный запуск с нуля (если нужно пересчитать)

### Требования
- Python 3.10+ (подойдёт 3.10/3.11)
- Интернет для скачивания страниц

### Установка зависимостей
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Шаг A. Сформировать список URL (один язык)
Пример: 150 русских страниц (чтобы гарантированно сохранить 100):
```bash
python prepare_list.py --count 150 --lang ru --output urls.txt --timeout 60 --retries 5
```

### Шаг B. Скачать страницы и создать `index.txt`
```bash
python crawler.py --input urls.txt --output-dir dump --index index.txt --max-pages 100 --delay 0.2 --timeout 30
```

### Шаг C. Токенизация и лемматизация
```bash
python process_texts.py --input-dir dump --tokens tokens.txt --lemmas lemmatized_tokens.txt
```

### Шаг D. Архивировать выкачку
```bash
tar -czf pages.tar.gz dump
```

## 3) Проверка результата
- Количество файлов: `dump/` должно содержать 100 файлов
- `index.txt` должен содержать 100 строк
- `tokens.txt` и `lemmatized_tokens.txt` должны быть непустыми
