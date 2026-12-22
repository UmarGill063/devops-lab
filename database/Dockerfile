FROM postgres:16
# Runs once, when the data volume is empty.
COPY init.sql /docker-entrypoint-initdb.d/
EXPOSE 5432
