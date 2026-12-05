---
code: ADR
title: Registo de Decisões
subtitle: Decisões de arquitetura, contexto e consequências
version: 1.0
---

# ADR · Registo de Decisões

Cada decisão estrutural fica registada aqui antes de entrar no código. Estados possíveis: Proposta, Aceite, Substituída, Rejeitada.

| ADR | Decisão | Estado | Data |
| --- | --- | --- | --- |
| ADR-001 | Monólito modular em Django | Aceite | 29-11-2026 |
| ADR-002 | API única REST versionada com JWT | Aceite | 29-11-2026 |
| ADR-003 | Chaves primárias UUID para sincronização offline | Aceite | 29-11-2026 |
| ADR-004 | Geometria em GeoJSON até à migração para PostGIS | Aceite | 29-11-2026 |
| ADR-005 | Dados pertencem ao produtor; partilha só com consentimento | Aceite | 29-11-2026 |
| ADR-006 | Serviço de IA separado atrás de uma porta `Classifier` | Aceite | 29-11-2026 |
| ADR-007 | Revisão humana obrigatória abaixo do limiar de confiança | Aceite | 29-11-2026 |
| ADR-008 | Alertas por regras determinísticas, não por modelo | Aceite | 29-11-2026 |
| ADR-009 | Login por telefone em vez de email | Aceite | 29-11-2026 |
| ADR-010 | SQLite em desenvolvimento local, PostgreSQL em staging e produção | Aceite | 29-11-2026 |

## ADR-001 · Monólito modular em Django

**Contexto.** Equipa de 6 pessoas, das quais 2–3 programadores, com prazos curtos e experiência em Django.
**Decisão.** Um só projeto Django, com módulos por contexto (AG-01) e camadas internas (AG-03).
**Consequências.** Implantação e depuração simples; fronteiras mantidas por convenção e testes. Um módulo pode ser extraído para serviço próprio se a carga o justificar.

## ADR-002 · API única REST versionada com JWT

**Contexto.** Cinco canais (web, app, WhatsApp, USSD, agente) partilham as mesmas regras.
**Decisão.** Django REST Framework em `/api/v1/`, JWT para clientes externos, sessão para a web interna.
**Consequências.** Nenhuma regra duplicada por canal; alterações incompatíveis exigem `/api/v2/`.

## ADR-003 · Chaves primárias UUID

**Contexto.** A app cria registos sem rede.
**Decisão.** UUID v4 como chave primária em todos os modelos de domínio.
**Consequências.** Sem colisões na sincronização; índices ligeiramente maiores; testes comparam UUID no formato com hífens.

## ADR-004 · Geometria em GeoJSON

**Contexto.** GDAL/PostGIS é difícil de instalar em Windows, onde parte da equipa trabalha.
**Decisão.** Polígonos das parcelas em `JSONField` (GeoJSON), validados na API.
**Consequências.** Sem consultas espaciais no MVP. Migração para `PolygonField` (PostGIS) quando a produção correr em PostgreSQL; requer novo ADR.

## ADR-005 · Propriedade dos dados

**Contexto.** A confiança do produtor é o ativo principal; parceiros financeiros vão querer dados.
**Decisão.** Dados de produção privados por omissão; acesso de terceiros só com `Consent` ativo por âmbito, verificado em cada pedido.
**Consequências.** Mais trabalho de implementação; argumento forte junto de produtores e financiadores.

## ADR-006 · Serviço de IA separado

**Contexto.** Modelos de visão têm dependências pesadas e escalam de forma diferente da API.
**Decisão.** Serviço FastAPI independente; o Django só conhece a porta `Classifier` (Protocol).
**Consequências.** Modelo substituível sem tocar no domínio; em desenvolvimento usa-se um classificador simulado.

## ADR-007 · Revisão humana abaixo do limiar

**Contexto.** Um diagnóstico errado pode levar a uso indevido de pesticidas.
**Decisão.** Confiança < 0,70 ou praga fora do catálogo → fila do técnico; sem tratamentos visíveis até revisão.
**Consequências.** Necessidade de técnicos parceiros; cada revisão melhora o conjunto de treino.

## ADR-008 · Alertas por regras

**Contexto.** Os alertas devem ser explicáveis ao produtor e auditáveis.
**Decisão.** Motor de regras explícitas sobre dados meteorológicos e diagnósticos confirmados.
**Consequências.** Previsível e testável; regras afinadas com agrónomos. Modelos preditivos só com novo ADR.

## ADR-009 · Login por telefone

**Contexto.** A maioria dos produtores tem telemóvel, poucos usam email.
**Decisão.** `USERNAME_FIELD = "phone"` com validação do formato angolano.
**Consequências.** Recuperação de acesso por SMS; email opcional.

## ADR-010 · Bases de dados por ambiente

**Contexto.** Máquinas de desenvolvimento modestas, em Windows, sem Docker obrigatório.
**Decisão.** SQLite por omissão em local; PostgreSQL em staging e produção, configurado por `DATABASE_URL`.
**Consequências.** O CI corre os testes também contra PostgreSQL para apanhar diferenças de comportamento.
