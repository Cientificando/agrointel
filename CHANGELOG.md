# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-PT/1.1.0/). Versões segundo SemVer.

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
