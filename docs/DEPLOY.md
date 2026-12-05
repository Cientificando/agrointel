# Deploy da AgroIntel numa VPS

Guia passo a passo para pôr a AgroIntel em produção com `docker-compose.prod.yml` (ADR-018). Escrito para quem gere a VPS.

## 1. Requisitos

- VPS Linux (Ubuntu 24.04 LTS ou equivalente), 2 vCPU e 4 GB de RAM no mínimo.
- Domínio com um registo DNS `A` apontado para o IP da VPS (necessário para o HTTPS automático).
- Portas 80 e 443 abertas; acesso SSH por chave.

## 2. Preparar a máquina

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER   # sair e voltar a entrar
sudo mkdir -p /opt/agrointel && sudo chown $USER /opt/agrointel
git clone <URL do repositório> /opt/agrointel && cd /opt/agrointel
```

## 3. Variáveis de ambiente

```bash
cp .env.prod.example .env.prod
chmod 600 .env.prod
```

Preencher pelo menos:

| Variável | O quê |
| --- | --- |
| `DOMAIN`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `SITE_URL` | Domínio público |
| `SECRET_KEY` | `python3 -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `POSTGRES_PASSWORD` | Palavra-passe forte e única |
| `AI_SERVICE_TOKEN` | O mesmo valor para o Django e o serviço `ai` |
| `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN` | Da app Meta (WhatsApp Cloud API) |
| `SMS_HTTP_URL`, `SMS_HTTP_TOKEN`, `SMS_SENDER` | Do agregador SMS escolhido |
| `ANTHROPIC_API_KEY` | Opcional; sem ela o assistente responde em modo extrativo |
| `USSD_TOKEN` | Token partilhado com o agregador USSD |
| `SENTRY_DSN` | Opcional |

`POSTGRES_PASSWORD` e `DOMAIN` também são lidos pelo Compose: exporte-os ou use `docker compose --env-file .env.prod`.

## 4. Primeiro arranque

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml config --quiet   # valida a composição
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
docker compose --env-file .env.prod -f docker-compose.prod.yml exec web python manage.py createsuperuser
docker compose --env-file .env.prod -f docker-compose.prod.yml exec web python manage.py check --deploy
```

O serviço `web` aplica as migrações ao arrancar. O Caddy obtém o certificado HTTPS na primeira visita ao domínio.

Depois do arranque:

1. Carregar os municípios oficiais: `docker compose ... exec web python manage.py load_municipalities data/municipios.csv`.
2. No painel (`/admin/`), rever as feature flags: as de F2/F3 ficam desligadas até cada gate do AG-07.
3. Para o diagnóstico automático, copiar `modelo.onnx` e `labels.txt` para `./models/` e definir `MODEL_PATH` e `MODEL_VERSION`.

## 5. Atualizar

```bash
cd /opt/agrointel && git pull
docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build
```

## 6. Backups

`scripts/backup.sh` faz um `pg_dump` comprimido para `/opt/agrointel/backups` e apaga os ficheiros com mais de 30 dias.

```bash
crontab -e
15 2 * * * cd /opt/agrointel && ./scripts/backup.sh >> /var/log/agrointel-backup.log 2>&1
```

Copie os backups para fora da VPS (por exemplo, armazenamento de objetos), cifrados (AG-05 §5).

### Restaurar um backup (testar uma vez por mês, AG-02 §7)

```bash
docker compose --env-file .env.prod -f docker-compose.prod.yml stop web worker beat
gunzip -c backups/agrointel-AAAAMMDDTHHMMSSZ.sql.gz | \
  docker compose --env-file .env.prod -f docker-compose.prod.yml exec -T db \
  sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1'
docker compose --env-file .env.prod -f docker-compose.prod.yml start web worker beat
```

Para testar sem tocar na produção, restaure para uma base temporária (`createdb agrointel_teste`) e compare o número de registos das tabelas principais.

## 7. Rotação de segredos

| Segredo | Como rodar | Efeito |
| --- | --- | --- |
| `SECRET_KEY` | Novo valor em `.env.prod`, reiniciar `web`, `worker`, `beat` | Sessões e links assinados (exportações) deixam de ser válidos |
| `POSTGRES_PASSWORD` | `ALTER USER agrointel PASSWORD '...'` no `db`, depois `.env.prod` e reiniciar | Nenhum, se feito pela ordem indicada |
| `AI_SERVICE_TOKEN` | Mudar em `.env.prod` e reiniciar `web`, `worker` e `ai` em conjunto | Diagnósticos vão para o técnico enquanto os tokens não coincidem (PRD-04.6) |
| `WHATSAPP_*`, `SMS_*`, `USSD_TOKEN`, `PAYMENTS_WEBHOOK_SECRET` | Gerar no fornecedor, atualizar `.env.prod`, reiniciar | Atualizar também a configuração do lado do fornecedor |
| Chaves de parceiros | `python manage.py create_partner_key <organização> --escopos ...`; desativar a antiga no painel | A chave antiga deixa de funcionar de imediato |

Depois de qualquer suspeita de fuga: rodar o segredo, rever os logs e seguir o AG-05 §7.

## 8. Logs e erros

- `docker compose ... logs -f web worker` — logs em JSON (um objeto por linha).
- Com `SENTRY_DSN`, os erros vão para o Sentry, sem dados pessoais.
- `GET /health/` devolve o estado da base de dados (usado pelo healthcheck do `web`).
