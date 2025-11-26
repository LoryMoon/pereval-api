# Pereval API

REST API для добавления данных о горных перевалах.

## Установка
1. `pip install -r requirements.txt`
2. Создайте базу `pereval` в PostgreSQL
3. Настройте `.env` файл
4. `python init_database.py`
5. `python main.py`

## API
- `GET /` - проверка работы
- `GET /health` - здоровье приложения
- `POST /submitData` - добавление перевала