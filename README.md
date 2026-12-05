<p align="center"><img src="brand/svg/agrointel-logo-horizontal.svg" alt="AgroIntel" width="300"></p>

<p align="center"><b>Inteligência para quem cultiva.</b><br>O sistema operativo do produtor angolano — uma iniciativa Cientificando.</p>

---

## O que é

A AgroIntel liga o produtor ao conhecimento, ao mercado e ao financiamento a partir do histórico real de cada exploração. Este repositório contém a **API e o painel de gestão** (Django), implementados segundo a [Documentação Oficial](docs/00-INDICE.md).

**Estado:** v1.0.0 — F1 (Produzir), F2 (Vender) e F3 (Financiar e Movimentar) construídas. As funcionalidades de F2 e F3 estão atrás de feature flags desligadas e ligam-se no painel quando cada gate do [AG-07](docs/AG-07-produto-mvp-roadmap.md) for cumprido ([ADR-011](docs/ADR-registo-de-decisoes.md)). Progresso em [`docs/PROGRESS.md`](docs/PROGRESS.md).

| Módulo | Contexto (AG-01) | O que faz |
| --- | --- | --- |
| `accounts` | Identidade | Registo por telefone, JWT, organizações, consentimentos |
| `geo` | Território | 21 províncias, municípios |
| `farms` | Produção | Explorações, parcelas (GeoJSON), catálogo de culturas |
| `seasons` | Produção | Caderno de campo: campanhas, atividades, colheitas, métricas |
| `diagnosis` | Sanidade vegetal | Diagnóstico por foto, revisão por técnico, pragas e tratamentos |
| `marketplace` | Comércio | Anúncios (produto, insumo, procura), propostas, encomendas |
| `prices` | Mercado | Preços de referência e resumo por produto/província |
| `messaging` | Comunicação | Notificações (app, WhatsApp, SMS), bot WhatsApp |
| `climate` | Clima e risco | Previsão, regras de alerta, pressão de praga |
| `sync` | Produção (offline) | Push/pull da app, exportação de dados |
| `advisory` | Aconselhamento | Assistente com fontes validadas |
| `payments`, `subscriptions`, `dashboards` | F2 | Pagamentos, planos, painéis |
| `finance`, `logistics`, `ussd` | F3 | Score, crédito, seguro, frete, USSD |

Fora do Django: [`services/ai`](services/ai/LEIA-ME.md) (classificador de imagens), [`mobile`](mobile/LEIA-ME.md) (app Flutter) e [`training`](training/LEIA-ME.md) (treino no Colab).

## Arranque rápido

Requisitos: Python 3.12 (mínimo 3.10). Docker é opcional.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements\dev.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

**Linux / macOS**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env
python manage.py migrate && python manage.py createsuperuser
python manage.py runserver
```

O `migrate` já carrega as 21 províncias, 15 culturas e 6 pragas prioritárias. O `createsuperuser` pede o telefone no formato `+2449XXXXXXXX`.

### Ver tudo a funcionar em 5 minutos

```powershell
python manage.py migrate
python manage.py seed_demo      # só com DEBUG=True; idempotente
python manage.py runserver
```

Todas as contas demo usam a palavra-passe `Demo-AgroIntel-2026`:

| Telefone | Perfil |
| --- | --- |
| +244923100000 | Equipa (acesso ao `/admin/`) |
| +244923100001 | Agricultora |
| +244923100002 | Cooperativa |
| +244923100003 | Comprador |
| +244923100004 | Fornecedor |
| +244923100005 | Técnica agrónoma (fila do técnico) |
| +244923100006 | Agente de campo |
| +244923100007 | Transportador |
| +244923100008 | Instituição financeira |

Entre em http://127.0.0.1:8000/entrar/ com o telefone (ex.: `923100001`). Para experimentar F2/F3, ligue as flags em `/admin/` → Funcionalidades (flags).

| Endereço | O quê |
| --- | --- |
| http://127.0.0.1:8000/ | Página inicial |
| http://127.0.0.1:8000/api/docs/ | Documentação interativa da API (Swagger) |
| http://127.0.0.1:8000/admin/ | Painel de gestão |
| http://127.0.0.1:8000/health/ | Estado do serviço |

**PostgreSQL (opcional):** `docker compose up -d db`, depois em `.env`: `DATABASE_URL=postgres://agrointel:agrointel@localhost:5432/agrointel`.

## Qualidade

```bash
pytest --cov --cov-fail-under=85               # testes do Django, cobertura ≥ 85%
ruff check . && ruff format --check .          # lint e formatação
mypy apps config                               # tipos
python manage.py makemigrations --check        # migrações em falta
python manage.py spectacular --file schema.yml --validate --fail-on-warn
```

Serviço de IA: `cd services/ai; ruff check .; pytest`. App: `cd mobile; flutter analyze; flutter test`.

O CI (`.github/workflows/ci.yml`) corre tudo isto, com testes em SQLite e em PostgreSQL 16, o serviço de IA e a app Flutter.

## Produção

[`docs/DEPLOY.md`](docs/DEPLOY.md): VPS com `docker-compose.prod.yml` (Caddy com HTTPS, gunicorn, Celery, Redis, PostgreSQL 16, serviço de IA), backups diários e rotação de segredos.

## Arquitetura em 30 segundos

Monólito modular ([ADR-001](docs/ADR-registo-de-decisoes.md)). Cada módulo tem quatro camadas ([AG-03](docs/AG-03-arquitetura-de-software.md)):

```
apps/<modulo>/
├── domain/            # enums, regras puras, portas — sem Django
├── application/       # casos de uso (services.py)
├── infrastructure/    # django/models.py, django/admin.py, adaptadores
├── interfaces/api/    # serializers, views, urls
├── models.py          # ponte → infrastructure/django/models.py
└── admin.py           # ponte → infrastructure/django/admin.py
```

As regras de negócio levantam `DomainError`, convertido em `400 {"detail", "code"}`.

## Exemplo de uso da API

```bash
# 1. Registo e token
curl -X POST localhost:8000/api/v1/accounts/register/ -H "Content-Type: application/json" \
  -d '{"phone":"923111222","full_name":"Maria Kiala","account_type":"farmer","password":"Campo-Verde-2026"}'
curl -X POST localhost:8000/api/v1/auth/token/ -H "Content-Type: application/json" \
  -d '{"phone":"+244923111222","password":"Campo-Verde-2026"}'

# 2. Exploração → parcela → campanha → colheita → métricas (com Authorization: Bearer <token>)
POST /api/v1/farms/                 {"name":"Lavra do Bailundo","province":<id Huambo>}
POST /api/v1/farms/plots/           {"farm":"<uuid>","name":"Parcela A","area_ha":"2"}
POST /api/v1/seasons/               {"plot":"<uuid>","crop":<id milho>,"planting_date":"2026-11-15"}
POST /api/v1/seasons/activities/    {"season":"<uuid>","kind":"fertilizing","date":"2026-12-01","cost_kz":"50000"}
POST /api/v1/seasons/<uuid>/harvest/ {"date":"2027-03-10","quantity_kg":"3000","lost_kg":"600","close":true}
GET  /api/v1/seasons/<uuid>/metrics/
```

## Documentação

| Documento | |
| --- | --- |
| [Índice & Governação](docs/00-INDICE.md) | Registo e regras |
| [AG-00](docs/AG-00-visao-e-fundacao.md) … [AG-08](docs/AG-08-identidade-visual.md) | Visão, domínio, arquitetura, IA, segurança, interface, produto, marca |
| [PRD](docs/PRD-catalogo-de-requisitos.md) · [ADR](docs/ADR-registo-de-decisoes.md) · [TAD-001](docs/TAD-001-baseline-tecnica.md) | Requisitos, decisões, baseline |

Marca: [`brand/`](brand/) (SVG, PNG, `tokens.css`, `tokens.json`).

---

© 2026 AgroIntel · Cientificando · Luanda, Angola. Código proprietário — todos os direitos reservados.
