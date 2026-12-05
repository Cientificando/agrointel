---
code: AG-03
title: Arquitetura de Software
subtitle: Monólito modular, camadas e convenções de código
version: 1.0
---

# AG-03 · Arquitetura de Software

O código segue as convenções de engenharia da Cientificando, já validadas na NEXA: monólito modular, módulos isolados por contexto, quatro camadas por módulo e regras de negócio fora das views.

## 1. Estrutura do repositório

```
agrointel/
├── config/                 # settings (base, dev, test, prod), urls, wsgi, asgi
├── apps/
│   ├── core/               # modelos base, permissões, utilitários
│   ├── accounts/           # Identidade
│   ├── geo/                # Território
│   ├── farms/  seasons/    # Produção
│   ├── diagnosis/          # Sanidade vegetal
│   ├── advisory/  climate/ # Aconselhamento, Clima e risco
│   ├── prices/  marketplace/  messaging/
│   └── finance/  logistics/   # fase 3
├── tests/                  # testes de integração transversais
├── docs/                   # esta documentação em Markdown + ADR
├── brand/                  # pacote agrointel-brand
└── .github/workflows/      # CI/CD
```

## 2. Camadas por módulo

```
apps/<modulo>/
├── domain/              # entidades, enums, regras puras (sem Django ORM)
├── application/         # serviços / casos de uso (orquestram domínio + repositórios)
├── infrastructure/
│   └── django/          # models, admin, repositórios ORM, migrations
├── interfaces/
│   └── api/             # serializers, views, urls
├── models.py            # ponte: reexporta infrastructure/django/models
└── admin.py             # ponte: reexporta infrastructure/django/admin
```

| Camada | Pode depender de | Não pode depender de |
| --- | --- | --- |
| domain | biblioteca padrão | Django, DRF, outros módulos |
| application | domain, portas (Protocol) | views, serializers |
| infrastructure | domain, application, Django | interfaces |
| interfaces | application | ORM diretamente para escrever |

## 3. Convenções obrigatórias

- **Chaves primárias UUID** em todos os modelos (sincronização offline, ADR-003).
- **`TextChoices` ao nível do módulo**, nunca aninhados dentro da classe do modelo (evita o erro de âmbito do corpo de classe já encontrado na NEXA).
- **`CheckConstraint` espelha `choices`** como defesa ao nível da base de dados.
- **Chaves estrangeiras entre contextos por referência textual** (`"farms.Plot"`).
- **Lógica de negócio em `application/services.py`**; views e serializers só validam formato e delegam.
- **Portas como `Protocol` com `@runtime_checkable`** quando se usa `isinstance`.
- **Campos de auditoria** em dados de produção: `created_at`, `updated_at`, `created_by`, `source`.
- **Sem abstrações especulativas.** Uma interface só existe se houver duas implementações ou um teste que a exija.
- **Nomes em inglês no código, interface em português.** O glossário AG-01 faz a ponte.

## 4. API

- Versionada em `/api/v1/`; quebras de contrato criam `/api/v2/`.
- Autenticação JWT (acesso 30 min, renovação 30 dias com rotação).
- Paginação por página (20 itens), filtros `django-filter`, pesquisa e ordenação.
- Esquema OpenAPI em `/api/schema/`, documentação navegável em `/api/docs/`.
- Erros no formato `{"detail": "...", "code": "..."}` com mensagens em português.

## 5. Testes

| Tipo | Ferramenta | Alvo |
| --- | --- | --- |
| Unitários de domínio | pytest | Regras puras, sem base de dados |
| Serviços | pytest-django | Casos de uso com base de dados |
| API | DRF APIClient | Permissões, contratos, erros |
| Restrições | pytest-django | `PROTECT`, `CheckConstraint`, unicidade |

Cobertura mínima: 85% em `domain/` e `application/`. Cada teste cita o requisito: `# PRD-03.2`.

## 6. Qualidade e entrega

- Ruff (lint + formatação), mypy com `django-stubs`, pytest — obrigatórios no CI.
- Commits convencionais (`feat(seasons): ...`) com referência ao requisito.
- Nunca reescrever o histórico do Git.
- Entregas num zip com a estrutura real do repositório; ficheiros com comentários acumulados (ex.: settings) recebem diff, nunca substituição integral.
