---
code: AG-01
title: Domínio Agrícola & Linguagem Ubíqua
subtitle: O vocabulário único partilhado por produto, código e campo
version: 1.0
---

# AG-01 · Domínio Agrícola & Linguagem Ubíqua

Cada termo deste documento tem um só significado, igual na interface, no código, na base de dados e na conversa com o produtor. O nome no código aparece entre parênteses e é obrigatório.

## 1. Glossário

| Termo (código) | Definição | Regra |
| --- | --- | --- |
| Produtor (`Farmer`) | Pessoa ou entidade que cultiva e é dona de explorações | Um utilizador com tipo de conta agricultor ou cooperativa |
| Exploração (`Farm`) | Unidade agrícola de um produtor, localizada numa província e município | Pertence a exatamente um dono |
| Parcela (`Plot`) | Área contínua dentro de uma exploração, com área em hectares | Área > 0; geometria opcional (GeoJSON Polygon) |
| Cultura (`Crop`) | Espécie cultivada do catálogo (milho, feijão, mandioca…) | Catálogo gerido pela equipa agronómica |
| Campanha (`Season`) | Ciclo de uma cultura numa parcela, da sementeira ao fecho | Estados: planeada → em curso → colhida ou perdida |
| Atividade (`Activity`) | Operação registada numa campanha, com data e custo | Custo ≥ 0 em Kz |
| Colheita (`Harvest`) | Quantidade colhida numa data, com qualidade e perdas | Só em campanhas não perdidas |
| Caderno de campo | Conjunto de campanhas, atividades e colheitas de um produtor | É o núcleo de dados da plataforma |
| Praga / doença (`Pest`) | Agente que causa dano (insecto, fungo, bactéria, vírus, deficiência) | Catálogo validado por técnico |
| Diagnóstico (`Diagnosis`) | Análise de uma fotografia com praga prevista e confiança | Abaixo do limiar → revisão humana |
| Tratamento (`Treatment`) | Recomendação validada para uma praga | Químico exige aviso de segurança |
| Anúncio (`Listing`) | Oferta de venda (produto ou insumo) ou de compra (procura) | Tipo condicionado pelo tipo de conta |
| Proposta (`Offer`) | Resposta a um anúncio com quantidade e preço | Não se propõe ao próprio anúncio |
| Encomenda (`Order`) | Acordo criado quando o dono do anúncio aceita uma proposta | Imutável quanto a preço e quantidade |
| Preço de referência (`PricePoint`) | Preço observado de um produto num mercado e data | Tem sempre fonte |
| Alerta (`Alert`) | Aviso acionável por clima ou risco de praga, por província | Severidade: informação, atenção, crítico |
| Consentimento (`Consent`) | Autorização explícita para partilhar dados com um parceiro | Revogável a qualquer momento |
| Agente de campo (`Agent`) | Pessoa que regista e apoia produtores sem smartphone | Os registos levam origem "agente" |
| Origem (`source`) | Canal que criou o registo: app, web, agente, USSD, WhatsApp, sistema | Obrigatória em dados de produção |

## 2. Contextos delimitados

| Contexto | Responsabilidade | Módulo |
| --- | --- | --- |
| Identidade | Utilizadores, organizações, papéis, consentimentos | `accounts` |
| Território | Províncias e municípios | `geo` |
| Produção | Explorações, parcelas, culturas, caderno de campo | `farms`, `seasons` |
| Sanidade vegetal | Pragas, tratamentos, diagnósticos, revisão | `diagnosis` |
| Aconselhamento | Assistente agronómico, base de conhecimento | `advisory` |
| Clima e risco | Previsões, regras, alertas | `climate` |
| Mercado | Preços de referência | `prices` |
| Comércio | Anúncios, propostas, encomendas, avaliações | `marketplace` |
| Comunicação | Mensagens e notificações multicanal | `messaging` |
| Finanças | Score, pedidos de crédito, parceiros (fase 3) | `finance` |
| Logística | Pedidos de frete e rotas (fase 3) | `logistics` |

Os contextos comunicam por serviços de aplicação e eventos de domínio, nunca acedendo diretamente às tabelas uns dos outros.

## 3. Regras de domínio

- **RD-01.** Uma parcela pertence a uma só exploração; uma exploração a um só dono.
- **RD-02.** Uma campanha só pode ser criada numa parcela do próprio produtor.
- **RD-03.** A colheita prevista não pode ser anterior à sementeira.
- **RD-04.** Não se registam colheitas numa campanha perdida.
- **RD-05.** Quem pode publicar: produto — agricultor ou cooperativa; insumo — fornecedor; procura — comprador ou cooperativa.
- **RD-06.** Aceitar uma proposta cria uma encomenda e reduz a quantidade disponível; a zero, o anúncio fecha e as propostas pendentes são recusadas.
- **RD-07.** Num anúncio de procura o dono é o comprador; num anúncio de venda o dono é o vendedor.
- **RD-08.** Um diagnóstico com confiança abaixo do limiar ou sem praga no catálogo fica "a aguardar técnico" e não mostra tratamentos.
- **RD-09.** Um parceiro só lê dados individuais de um produtor com consentimento ativo para esse âmbito.
- **RD-10.** Encomenda (F2): o vendedor marca "em transporte"; o comprador confirma a entrega; qualquer das partes cancela enquanto está confirmada. Cancelar devolve a quantidade ao anúncio.
- **RD-11.** Avaliação (`Review`): uma por parte e por encomenda, de 1 a 5, só depois da entrega.

## 4. Eventos de domínio

| Evento | Emitido por | Consumidores |
| --- | --- | --- |
| `SeasonStarted` | Produção | Clima (alertas por cultura), Aconselhamento |
| `HarvestRecorded` | Produção | Comércio (sugerir anúncio), Finanças (histórico) |
| `DiagnosisNeedsReview` | Sanidade | Comunicação (fila do técnico) |
| `DiagnosisConfirmed` | Sanidade | Comunicação (notificar produtor), Clima (mapa de pragas) |
| `OfferAccepted` | Comércio | Comunicação, Mercado (preço observado) |
| `AlertRaised` | Clima | Comunicação (WhatsApp/SMS) |

## 5. Unidades e convenções

Área em hectares (ha, 3 casas decimais); massa em kg; moeda em kwanzas (Kz, 2 casas decimais); datas no fuso `Africa/Luanda`; coordenadas WGS84 `[longitude, latitude]`.
