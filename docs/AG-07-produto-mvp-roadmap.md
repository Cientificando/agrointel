---
code: AG-07
title: Produto, MVP & Roadmap
subtitle: O que se constrói primeiro, onde se testa e como se decide avançar
version: 1.0
---

# AG-07 · Produto, MVP & Roadmap

O MVP prova uma coisa: que o produtor volta todas as semanas porque a AgroIntel o ajuda a produzir e a vender melhor. Tudo o que não serve esta prova fica para depois.

## 1. Âmbito do MVP

| Incluído no MVP | Fora do MVP |
| --- | --- |
| Registo por telefone; perfis agricultor, comprador, fornecedor, cooperativa | Perfis de instituição financeira e transportador |
| Explorações, parcelas, caderno de campo (atividades, custos, colheitas) | Geometria desenhada no mapa (só área em ha) |
| Diagnóstico por foto com revisão por técnico | Diagnóstico offline no telemóvel |
| Alertas de clima por WhatsApp | USSD |
| Preços de referência recolhidos por agentes | Integração com dados oficiais de preços |
| Marketplace: anúncios, propostas, encomendas | Pagamentos integrados, logística |
| Painel interno (Django Admin) | Painéis institucionais |

## 2. Piloto

| Parâmetro | Definição |
| --- | --- |
| Culturas | Milho, feijão, tomate |
| Províncias | Huambo e Malanje (a confirmar com parceiros de terreno) |
| Produtores | 300 ativos |
| Agentes de campo | 6 (3 por província) |
| Técnicos | 1–2 agrónomos parceiros para revisão de diagnósticos |
| Compradores âncora | Pelo menos 1 com carta de intenção de compra |
| Duração | 12 semanas por campanha |

## 3. Roadmap

| Fase | Período | Entregáveis | Gate de saída |
| --- | --- | --- | --- |
| F0 · Fundação | Dez 2026 – Jan 2027 | Repositório, monólito modular, API v1, JWT, catálogos (províncias, culturas, pragas), caderno de campo, CI/CD | API e caderno em produção com testes ≥ 85% |
| F1 · Produzir | Fev – Abr 2027 | App Flutter offline, diagnóstico + fila do técnico, alertas WhatsApp, preços, marketplace básico | 300 produtores no piloto; retenção a 30 dias ≥ 40% |
| F2 · Vender | Mai – Ago 2027 | Encomendas completas, pagamentos Multicaixa Express, rastreabilidade, planos Pro e Business | Comprador âncora a comprar pela plataforma |
| F3 · Financiar | Set – Nov 2027 | Score agrícola, crédito com parceiro, seguro de clima, USSD, línguas nacionais, expansão provincial | Primeiro crédito originado com parceiro licenciado |

Uma fase só começa quando o gate anterior é cumprido. Se não for, o calendário desliza; não se acumula dívida técnica para cumprir datas.

## 4. Métricas

| Métrica | Definição | Alvo no piloto |
| --- | --- | --- |
| Campanhas ativas (norte) | Parcelas com campanha em curso | ≥ 400 |
| Produtores ativos mensais | Pelo menos 1 registo ou consulta no mês | ≥ 250 |
| Retenção a 30 dias | % de produtores ativos 30 dias após registo | ≥ 40% |
| Diagnósticos revistos em < 24 h | % da fila do técnico | ≥ 90% |
| Volume transacionado | Soma das encomendas confirmadas (Kz) | Medir linha de base |
| Diferença de preço | Preço pago ao produtor vs. preço do intermediário | Medir linha de base |

## 5. Modelo de receitas

| Fonte | Quem paga | Fase |
| --- | --- | --- |
| Comissão por transação | Comprador e/ou vendedor | 1–2 |
| AgroIntel Pro (subscrição) | Agricultor comercial, cooperativa | 2 |
| AgroIntel Business (SaaS) | Agro-indústria, compradores | 2 |
| Destaque patrocinado (identificado) | Fornecedor de insumos | 2 |
| Originação de crédito e seguro | Parceiros financeiros | 3 |
| Painéis institucionais anonimizados | Governo, ONG, doadores | 2–3 |

Percentagens e preços a definir com testes de disposição a pagar durante o piloto.

## 6. Riscos

| Risco | Mitigação |
| --- | --- |
| Marketplace sem liquidez | Compradores âncora antes de abrir; agentes ativam oferta |
| Modelo de IA fraco em condições locais | Revisão humana obrigatória; recolha de fotos angolanas desde o dia 1 |
| Baixa adesão digital | Agentes de campo, WhatsApp, USSD |
| Equipa pequena dispersa | Gates por fase; nada fora do MVP antes do gate F1 |
| Financiamento dos programas públicos abaixo das metas | Receitas privadas (comissões, SaaS) não dependem deles |
