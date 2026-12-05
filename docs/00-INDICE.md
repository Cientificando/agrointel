---
code: ÍNDICE
title: Índice & Governação
subtitle: Registo da documentação oficial e regras de controlo
version: 1.1
---

# Índice & Governação

A documentação oficial da AgroIntel define o produto antes do código. O desenvolvimento implementa apenas o que está aprovado nestes documentos, e qualquer mudança estrutural entra primeiro no Registo de Decisões (ADR).

## Registo de documentos

| Código | Título | Âmbito | Versão |
| --- | --- | --- | --- |
| AG-00 | Visão & Fundação | Missão, problema, público, princípios, limites do produto | 1.0 |
| AG-01 | Domínio Agrícola & Linguagem Ubíqua | Glossário, contextos delimitados, regras do domínio | 1.1 |
| AG-02 | Arquitetura de Sistema | Canais, API, serviços, integrações, implantação | 1.1 |
| AG-03 | Arquitetura de Software | Monólito modular, camadas, convenções de código | 1.0 |
| AG-04 | Arquitetura de Inteligência | Diagnóstico por imagem, assistente, alertas, revisão humana | 1.1 |
| AG-05 | Segurança, Dados & Governação | Propriedade dos dados, consentimento, perfis, proteção | 1.1 |
| AG-06 | Frontend, Mobile & Design System | Web, app offline, WhatsApp, USSD, padrões de interface | 1.1 |
| AG-07 | Produto, MVP & Roadmap | Âmbito do MVP, piloto, fases e gates | 1.0 |
| AG-08 | Identidade Visual | Símbolo, logótipo, cor, tipografia, aplicações | 1.0 |
| PRD | Catálogo de Requisitos | Requisitos funcionais e não funcionais com critérios de aceitação | 1.1 |
| ADR | Registo de Decisões | Decisões de arquitetura numeradas | 1.1 |
| TAD-001 | Baseline Técnica | Versões, estrutura do repositório, regras de entrega | 1.0 |
| DEPLOY | Deploy em produção | VPS passo a passo, variáveis, backups, restauro, rotação de segredos | 1.0 |

Entregáveis associados: pacote **agrointel-brand v1.0** (logótipos SVG/PNG, `tokens.json`, `tokens.css`).

## Organização em volumes

| Volume | Conteúdo |
| --- | --- |
| Volume I — Arquitetura e Identidade Visual | AG-00 a AG-08 |
| Volume II — Requisitos e Especificações Técnicas | PRD, ADR, TAD-001 |
| Edição completa | Volumes I e II num só ficheiro |

## Regras de governação

- **Os documentos mandam, o código segue.** Quando divergem, corrige-se o código ou aprova-se primeiro um ADR que altera o documento.
- **Versionamento `MAJOR.MINOR`.** MINOR acrescenta ou clarifica; MAJOR altera uma decisão. A versão do conjunto sobe sempre que um documento muda.
- **Aprovação.** Diano C. Budimbo Já (Founder & Software Engineer) aprova os documentos normativos. Decisões de produto e negócio são revistas com a equipa fundadora.
- **Rastreabilidade.** Cada requisito tem um identificador (ex.: `PRD-03.2`) citado nos testes e nos commits que o implementam.
- **Conteúdo verificável.** Números de mercado citam fonte e data. Recomendações agronómicas são validadas por um técnico antes de entrarem no produto.
- **Ordem de execução.** Documentação aprovada → TAD-001 → código por incrementos, cada incremento com testes a passar.

## Controlo de versões do conjunto

| Data | Versão | Alteração |
| --- | --- | --- |
| 29-11-2026 | 1.0 | Primeira edição oficial: AG-00 a AG-08, PRD, ADR, TAD-001 e pacote de marca. |
| 05-12-2026 | 1.1 | Construção F1–F3 (v1.0.0 do código): ADR-011 a ADR-018; PRD-01.4/01.7 detalhados, PRD-02.4, 03.8, 04.7–04.8, 05.4, 06.3, 07.5–07.8, 08.6–08.10, 09 a 22; RD-10 e RD-11 no AG-01; contrato de sincronização e produção no AG-02; implementação de alertas, assistente, IA e seguro no AG-04; exportação e OTP no AG-05; web, app, WhatsApp, USSD e i18n no AG-06; novo `DEPLOY.md` e `PROGRESS.md`. |
