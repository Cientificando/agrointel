# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-PT/1.1.0/). Versões segundo SemVer.

## [1.0.0] — 05-12-2026 · F1 Produzir, F2 Vender, F3 Financiar e Movimentar

Construído agora, lançado por fases: tudo o que é F2/F3 está atrás de feature flags desligadas (ADR-011).

### Adicionado
- **F1.0** Feature flags (`FeatureFlag`, `is_enabled`, 404 com a flag desligada), eventos de domínio depois do commit e Celery em modo eager (ADR-011, ADR-012).
- **F1.1** Notificações na app, WhatsApp e SMS, com repetição exponencial até 5 tentativas; o produtor é notificado da revisão do diagnóstico.
- **F1.2** Clima: previsão Open-Meteo em cache, as 4 regras do AG-04 por migração, alertas só para campanhas ativas e pressão de praga (≥ 5 por município em 7 dias).
- **F1.3** Comando `load_municipalities` (a lista oficial não foi inventada).
- **F1.4** Sincronização offline: `deleted_at`, push idempotente com LWW, pull por cursor.
- **F1.5** OTP por SMS (só o HMAC é guardado) e exportação dos próprios dados por URL assinada de 24 h.
- **F1.6** Assistente agronómico com documentos validados, BM25, citações e Claude opcional (ADR-013); a base começa vazia.
- **F1.7** Serviço de IA FastAPI com token partilhado e pasta de treino para o Colab (ADR-014); sem métricas declaradas.
- **F1.8** Interface web Django + HTMX, sem CDN, com navegação por perfil.
- **F1.9** Bot WhatsApp com assinatura e idempotência.
- **F1.10** App Flutter offline-first com motor de sincronização.
- **F2.1–F2.6** Encomendas completas e reputação, pagamentos (Multicaixa Express só com interface, ADR-015), rastreabilidade com QR, planos Pro/Business (preços a definir), preços das transações, painéis com k ≥ 10 e CSV.
- **F3.1–F3.8** Score agrícola explicável e API de parceiros (ADR-016), pedidos de crédito decididos só pelo parceiro, seguro paramétrico de chuva, logística por rota, compras agregadas de insumos, USSD (ADR-017), i18n preparado para umbundu, kimbundu e kikongo, e produção com Caddy, Celery, PostgreSQL 16, backups e logs JSON (ADR-018).
- Comando `seed_demo` com uma conta por perfil.

### Pendente (ver `docs/PROGRESS.md`)
- `locale/pt_PT` por gerar com `makemessages` (falta o GNU gettext nesta máquina).
- Conteúdos a fornecer: municípios, tratamentos validados, base de conhecimento, protocolo Multicaixa Express, preços dos planos, traduções e modelo de IA treinado.

## [0.1.0] — 29-11-2026 · Fase 0 · Fundação

### Adicionado
- **F0.1 Fundação:** monólito modular em quatro camadas, settings por ambiente, `/health/`, OpenAPI em `/api/docs/`, CI com Ruff, mypy, pytest (SQLite e PostgreSQL 16), verificação de migrações, esquema sem avisos e pip-audit.
- **F0.2 Identidade:** utilizador por telefone angolano (normalização `+2449XXXXXXXX`), registo restrito a tipos de autosserviço, JWT com rotação, organizações e consentimentos revogáveis.
- **F0.3 Território e catálogos:** 21 províncias, 15 culturas e 6 pragas prioritárias carregadas por migração.
- **F0.4 Caderno de campo:** explorações, parcelas com GeoJSON validado, campanhas com estados, atividades com custo, colheitas com perdas, métricas (kg/ha, Kz/ha, Kz/kg, taxa de perdas).
- **F0.5 Diagnóstico:** envio de foto (≤ 8 MB), porta `Classifier` com classificador simulado e remoto, decisão automática vs. revisão humana, fila do técnico e revisão.
- **F0.6 Mercado:** preços de referência com fonte obrigatória e resumo (mín./mediana/máx.); marketplace com anúncios por tipo de conta, propostas, aceitação com bloqueio transacional e encomendas.
- Identidade visual AgroIntel v1.0 na página inicial e em `brand/`.
- Documentação Oficial v1.0 em `docs/`.
