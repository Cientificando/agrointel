---
code: TAD-001
title: Baseline Técnica
subtitle: Versões fixadas, estrutura do repositório e regras de entrega
version: 1.0
---

# TAD-001 · Baseline Técnica

Esta baseline fixa a tecnologia da Fase 0. Qualquer mudança de versão principal exige um ADR.

## 1. Pilha tecnológica

| Componente | Versão | Notas |
| --- | --- | --- |
| Python | 3.12 | Mesma versão da NEXA; mínimo suportado 3.10 em máquinas locais |
| Django | 5.2 LTS | Suporte de segurança até abril de 2028 |
| Django REST Framework | 3.16+ | API |
| djangorestframework-simplejwt | 5.x | JWT |
| drf-spectacular | 0.28+ | OpenAPI |
| django-filter | 25.x | Filtros |
| django-environ | 0.12+ | Configuração por ambiente |
| Pillow | 11+ | Imagens de diagnóstico e anúncios |
| Celery + Redis | 5.x / 7.x | Tarefas assíncronas (a partir da F1) |
| PostgreSQL | 16 | Staging e produção |
| pytest / pytest-django | 8+ / 4.9+ | Testes |
| Ruff | 0.8+ | Lint e formatação |
| mypy + django-stubs | 1.13+ | Tipos |
| Flutter | 3.x estável | App do produtor (F1) |

As versões exatas ficam em `requirements/*.txt` com `==` e são atualizadas por Dependabot com revisão.

## 2. Estrutura do repositório

```
agrointel/
├── apps/                    # módulos de domínio (AG-03)
├── config/settings/         # base.py, dev.py, test.py, prod.py
├── docs/                    # AG-00…AG-08, PRD, ADR, TAD em Markdown
├── brand/                   # agrointel-brand v1.0
├── requirements/            # base.txt, dev.txt, prod.txt
├── tests/
├── .github/workflows/ci.yml
├── docker-compose.yml       # PostgreSQL + Redis opcionais
├── Dockerfile
├── pyproject.toml           # Ruff, mypy, pytest
├── .env.example
├── CLAUDE.md                # instruções de implementação
└── README.md
```

## 3. Variáveis de ambiente

| Variável | Exemplo | Obrigatória em produção |
| --- | --- | --- |
| `SECRET_KEY` | valor aleatório de 50+ caracteres | Sim |
| `DEBUG` | `False` | Sim |
| `ALLOWED_HOSTS` | `api.agrointel.ao` | Sim |
| `DATABASE_URL` | `postgres://user:pass@db:5432/agrointel` | Sim |
| `REDIS_URL` | `redis://redis:6379/0` | A partir da F1 |
| `DIAGNOSIS_CLASSIFIER` | `apps.diagnosis...RemoteHTTPClassifier` | Sim |
| `DIAGNOSIS_SERVICE_URL` | `http://ai:8001/predict` | Com classificador remoto |
| `DIAGNOSIS_REVIEW_THRESHOLD` | `0.70` | Não |
| `WHATSAPP_TOKEN` | — | A partir da F1 |

## 4. Comandos padrão

| Ação | Comando |
| --- | --- |
| Instalar (dev) | `python -m venv .venv` → ativar → `pip install -r requirements/dev.txt` |
| Migrar e carregar catálogos | `python manage.py migrate` |
| Criar administrador | `python manage.py createsuperuser` |
| Servidor local | `python manage.py runserver` |
| Testes | `pytest` |
| Qualidade | `ruff check . && ruff format --check . && mypy apps` |

Em Windows usa-se sempre ambiente virtual (`.venv\Scripts\activate`) para evitar conflitos de dependências.

## 5. Pipeline de CI

1. Ruff (lint + formatação).
2. mypy.
3. pytest com SQLite e com PostgreSQL 16 (serviço do GitHub Actions).
4. Verificação de migrações em falta (`makemigrations --check`).
5. Geração do esquema OpenAPI sem avisos.
6. `pip-audit`.

Um pull request só entra em `main` com o pipeline verde e revisão.

## 6. Regras de entrega

- Incrementos pequenos e nomeados (ex.: "F0.3 · Caderno de campo"), cada um com testes.
- Entrega em zip com a estrutura real do repositório.
- Ficheiros com comentários acumulados recebem diff, nunca substituição completa.
- Commits convencionais com referência ao requisito; nunca reescrever o histórico.

## 7. Incrementos da Fase 0

| Incremento | Conteúdo | Requisitos |
| --- | --- | --- |
| F0.1 · Fundação | Estrutura, settings, CI, core, health check | PRD-08.3, PRD-08.5 |
| F0.2 · Identidade | Utilizador por telefone, registo, JWT, consentimentos | PRD-01.1–01.3, 01.6 |
| F0.3 · Território e catálogos | Províncias, municípios, culturas, pragas | PRD-02.1–02.3 |
| F0.4 · Caderno de campo | Explorações, parcelas, campanhas, atividades, colheitas, métricas | PRD-03.1–03.7 |
| F0.5 · Diagnóstico | Envio, classificador simulado, fila e revisão | PRD-04.1–04.6 |
| F0.6 · Mercado | Preços, anúncios, propostas, encomendas | PRD-06, PRD-07.1–07.4 |
