FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y postgresql postgresql-contrib && rm -rf /var/lib/apt/lists/*

# Копируем скрипт инициализации и entrypoint
COPY ./init-scripts/init.sql /init.sql
COPY ./init-scripts/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Разрешаем подключения снаружи (из других контейнеров)
USER postgres
RUN /usr/lib/postgresql/16/bin/initdb -D /var/lib/postgresql/data
RUN echo "host all all 0.0.0.0/0 md5" >> /var/lib/postgresql/data/pg_hba.conf && \
    echo "listen_addresses='*'"        >> /var/lib/postgresql/data/postgresql.conf

EXPOSE 5432

USER root
ENTRYPOINT ["/entrypoint.sh"]
