#!/usr/bin/env bash
# Backup diário da base de dados (ADR-018, AG-02 §6): pg_dump comprimido, retenção de 30 dias.
# Cron na VPS:  15 2 * * *  cd /opt/agrointel && ./scripts/backup.sh >> /var/log/agrointel-backup.log 2>&1
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/opt/agrointel/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
COMPOSE="docker compose -f docker-compose.prod.yml"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FILE="${BACKUP_DIR}/agrointel-${STAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"
umask 077
$COMPOSE exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=plain --no-owner' | gzip -9 > "${FILE}.tmp"
mv "${FILE}.tmp" "${FILE}"
gzip -t "${FILE}"
find "${BACKUP_DIR}" -name 'agrointel-*.sql.gz' -type f -mtime +"${RETENTION_DAYS}" -delete
echo "$(date -u +%FT%TZ) backup concluído: ${FILE} ($(du -h "${FILE}" | cut -f1))"
