FROM python:3.12-slim

# Установка системных зависимостей для сборки psycopg2 (драйвер Postgres)
RUN apt-get update && apt-get install -y gcc libpq-dev && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Копируем список зависимостей и устанавливаем их отдельным слоем —
# Docker закэширует этот слой и не будет переустанавливать пакеты
# при каждом изменении main.py
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    --trusted-host pypi.org \
    --trusted-host files.pythonhosted.org \
    --trusted-host pypi.python.org

# Копируем исполняемый код бэкенда
COPY main.py .
COPY templates/ ./templates/

# Запуск через Gunicorn с uvicorn-воркерами внутри контейнера на порту 8000
CMD ["gunicorn", "main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000"]
