<p align="center"><img src="brand/svg/agrointel-logo-horizontal.svg" alt="AgroIntel" width="300"></p>

<p align="center"><b>Inteligência para quem cultiva.</b><br>O sistema operativo do produtor angolano — uma iniciativa Cientificando.</p>

---

## O que é

A AgroIntel liga o produtor ao conhecimento, ao mercado e ao financiamento a partir do histórico real de cada exploração. Este repositório contém a **API e o painel de gestão** (Django), implementados segundo a [Documentação Oficial](docs/00-INDICE.md).

**Estado:** Fase 0 · Fundação (incrementos F0.1 a F0.6 da [TAD-001](docs/TAD-001-baseline-tecnica.md)).

| Módulo | Contexto (AG-01) | O que faz |
| --- | --- | --- |
| `accounts` | Identidade | Registo por telefone, JWT, organizações, consentimentos |
| `geo` | Território | 21 províncias, municípios |
| `farms` | Produção | Explorações, parcelas (GeoJSON), catálogo de culturas |
| `seasons` | Produção | Caderno de campo: campanhas, atividades, colheitas, métricas |
| `diagnosis` | Sanidade vegetal | Diagnóstico por foto, revisão por técnico, pragas e tratamentos |
| `marketplace` | Comércio | Anúncios (produto, insumo, procura), propostas, encomendas |
| `prices` | Mercado | Preços de referência e resumo por produto/província |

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

| Endereço | O quê |
| --- | --- |
| http://127.0.0.1:8000/ | Página inicial |
| http://127.0.0.1:8000/api/docs/ | Documentação interativa da API (Swagger) |
| http://127.0.0.1:8000/admin/ | Painel de gestão |
| http://127.0.0.1:8000/health/ | Estado do serviço |

**PostgreSQL (opcional):** `docker compose up -d db`, depois em `.env`: `DATABASE_URL=postgres://agrointel:agrointel@localhost:5432/agrointel`.

## Qualidade

```bash
pytest --cov                                   # 60 testes, cobertura ≥ 85%
ruff check . && ruff format --check .          # lint e formatação
mypy apps config                               # tipos
python manage.py makemigrations --check        # migrações em falta
python manage.py spectacular --file schema.yml --validate --fail-on-warn
```

O CI (`.github/workflows/ci.yml`) corre tudo isto, com testes em SQLite e em PostgreSQL 16.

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
