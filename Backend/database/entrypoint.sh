#!/bin/bash

/opt/mssql/bin/sqlservr &

PID=$!

echo "⏳ SQL Server başlatılıyor..."
# Veritabanı hazır olana kadar bekle
for i in {1..30}; do
  /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "$SA_PASSWORD" -Q "SELECT 1" -C > /dev/null 2>&1
  if [ $? -eq 0 ]; then
    echo "✅ SQL Server hazır"
    break
  fi
  sleep 2
done

# ✅ init_db.sql sadece ilk sefer çalışsın
if [ ! -f /var/opt/mssql/data/.db_initialized ]; then
  echo "🚀 init_db.sql çalıştırılıyor (ilk sefer)..."
  /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "$SA_PASSWORD" -i /init_db.sql -C
  touch /var/opt/mssql/data/.db_initialized
else
  echo "✅ Veritabanı zaten başlatılmış, init atlanıyor."
fi

wait $PID
