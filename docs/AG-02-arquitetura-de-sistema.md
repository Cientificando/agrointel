---
code: AG-02
title: Arquitetura de Sistema
subtitle: Canais, serviços, dados e integrações
version: 1.1
---

# AG-02 · Arquitetura de Sistema

Todos os canais usam uma única API e um único núcleo de dados. O sistema é um monólito modular em Django, com um serviço de IA separado e trabalho assíncrono em filas.

## 1. Visão de conjunto

| Camada | Componentes | Responsabilidade |
| --- | --- | --- |
| Canais | Web (Django), App Flutter offline, Bot WhatsApp, USSD/SMS, App do agente | Interação com cada tipo de utilizador |
| API | Django REST Framework, `/api/v1`, JWT, OpenAPI | Contrato único para todos os canais |
| Domínio | Apps Django por contexto (AG-01) | Regras de negócio |
| Assíncrono | Celery + Redis (modo eager em desenvolvimento, ADR-012) | Alertas, notificações, sincronização, relatórios |
| Inteligência | Serviço IA (FastAPI) | Classificação de imagens, assistente com RAG |
| Dados | PostgreSQL + PostGIS, pgvector, armazenamento de objetos (S3/MinIO), Redis | Persistência, geometria, embeddings, ficheiros, cache |
| Integrações | Open-Meteo, Multicaixa Express, WhatsApp Cloud API, operador SMS/USSD, bancos parceiros | Serviços externos |

## 2. Canais

| Canal | Utilizador | Funções no MVP | Ligação |
| --- | --- | --- | --- |
| App Flutter | Produtor com smartphone | Caderno de campo, diagnóstico, alertas, marketplace | API + sincronização offline |
| Web | Compradores, fornecedores, cooperativas, equipa | Marketplace, painéis, administração | Django + API |
| WhatsApp | Todos | Alertas, consulta de preços, envio de foto para diagnóstico | Webhook → API |
| USSD/SMS | Produtor sem smartphone | Preços, alertas, registo simples de colheita | Agregador → API |
| App do agente | Agente de campo | Registo assistido de produtores e campanhas | API + offline |

## 3. Sincronização offline

1. O cliente gera UUID para cada registo novo e guarda-o localmente com `updated_at`.
2. As alterações entram numa fila local de operações.
3. Com rede, o cliente envia o lote para `POST /api/v1/sync/push` e recebe `POST /api/v1/sync/pull?since=<cursor>`.
4. Conflitos: vence o `updated_at` mais recente por registo; eliminações usam marcação lógica (`deleted_at`).
5. O servidor devolve um novo cursor; o cliente marca as operações como confirmadas.

**Contrato (F1.4).** Entidades sincronizáveis: `farm`, `plot`, `season`, `activity`, `harvest`, `listing` (push e pull) e `diagnosis` (só pull, metadados; a fotografia sobe pelo endpoint próprio).

- `POST /api/v1/sync/push` com `{"operations": [{"op_id", "entity", "action": "upsert"|"delete", "id", "updated_at", "data"}]}` (máximo 500). Cada operação corre na sua própria transação e tem resultado próprio: `applied`, `stale` (o servidor tem uma versão mais recente, devolvida em `server`) ou `error` (com `code` e `detail`). Um erro não aborta o lote. Repetir um `op_id` devolve o resultado guardado (`replayed: true`).
- `GET /api/v1/sync/pull?since=<cursor>&limit=<n>` devolve `{"changes": [{"entity", "id", "updated_at", "deleted", "data"}], "next_cursor", "has_more"}`, ordenado por `updated_at`. O cursor é opaco.
- As regras de domínio (RD-01 a RD-07) aplicam-se no push exatamente como na API normal.

## 4. Eventos e funcionalidades por fase

- Os eventos de domínio (AG-01 §4) são publicados com `publish(event)` e entregues aos subscritores só depois do commit da transação (`transaction.on_commit`).
- As funcionalidades de F2 e F3 estão construídas mas escondidas por feature flags desligadas por omissão (ADR-011); com a flag desligada, o endpoint devolve 404.

## 5. Fluxos críticos

**Diagnóstico.** Foto → upload para armazenamento → registo `Diagnosis` → tarefa assíncrona chama o Serviço IA → confiança ≥ limiar e praga conhecida: resultado automático; caso contrário, fila do técnico → notificação ao produtor.

**Alerta climático.** Tarefa periódica (de 6 em 6 horas) obtém previsões por município → motor de regras avalia por cultura em curso → cria `Alert` → envia por WhatsApp/SMS aos produtores afetados.

**Venda.** Anúncio → proposta → aceitação → encomenda → (fase 2) pagamento por Multicaixa Express → entrega → avaliação mútua.

## 6. Ambientes e implantação

| Ambiente | Base de dados | Infraestrutura |
| --- | --- | --- |
| Local | SQLite (por omissão) ou PostgreSQL via Docker Compose | Máquina do programador, incluindo Windows |
| Staging | PostgreSQL + PostGIS | Docker Compose numa VPS |
| Produção | PostgreSQL gerido + backups diários | Contentores atrás de proxy HTTPS (Nginx/Caddy) |

Implantação por GitHub Actions: testes → imagem Docker → staging automático → produção com aprovação manual.

**Produção (F3.8, ADR-018).** `docker-compose.prod.yml`: Caddy (HTTPS), web (gunicorn), worker e beat (Celery), Redis, PostgreSQL 16 e serviço de IA. Passo a passo, variáveis, backups e rotação de segredos em `docs/DEPLOY.md`.

## 7. Requisitos de qualidade

| Atributo | Objetivo |
| --- | --- |
| Disponibilidade | 99,5% mensal na API |
| Latência | p95 < 500 ms nos endpoints de leitura |
| Rede fraca | App funcional sem rede; payloads comprimidos; imagens redimensionadas no cliente (≤ 1280 px) |
| Escala inicial | 50 000 produtores registados sem mudança de arquitetura |
| Observabilidade | Logs estruturados, métricas, rastreio de erros (Sentry) |
| Backups | Diários, retenção 30 dias, restauro testado mensalmente |
