---
code: ADR
title: Registo de Decisões
subtitle: Decisões de arquitetura, contexto e consequências
version: 1.1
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
| ADR-011 | Construção antecipada de F2/F3 atrás de feature flags | Aceite | 05-12-2026 |
| ADR-012 | Celery + Redis, com modo eager em desenvolvimento e testes | Aceite | 05-12-2026 |
| ADR-013 | Recuperação do assistente por palavras-chave (BM25) e texto integral em PostgreSQL; pgvector preparado | Aceite | 05-12-2026 |
| ADR-014 | Serviço de IA com FastAPI, ONNX no servidor, TFLite na app e token partilhado | Aceite | 05-12-2026 |
| ADR-015 | Pagamentos por porta `PaymentProvider`; Multicaixa Express só com interface até haver documentação oficial | Aceite | 05-12-2026 |
| ADR-016 | Score agrícola por scorecard explicável, determinístico e versionado; API de parceiros com chave e consentimento | Aceite | 05-12-2026 |
| ADR-017 | Endpoint USSD genérico no formato dos agregadores comuns, sem estado no servidor além da sessão | Aceite | 05-12-2026 |
| ADR-018 | Produção numa VPS com Docker Compose: Caddy (HTTPS automático), gunicorn, Celery worker e beat, Redis, PostgreSQL 16 e serviço de IA | Aceite | 05-12-2026 |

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

## ADR-011 · Construção antecipada atrás de feature flags

**Contexto.** O AG-07 define gates de lançamento (piloto, retenção, comprador âncora, primeiro crédito). A equipa quer o código de F2 e F3 pronto antes desses gates, sem o expor aos utilizadores.
**Decisão.** Construir tudo agora, mas lançar por fases: cada funcionalidade de F2/F3 fica atrás de um `FeatureFlag` (`apps/core`) desligado por omissão. Com a flag desligada, os endpoints e ecrãs devolvem 404. As flags ligam-se no painel de gestão, uma a uma, quando o gate correspondente for cumprido.
**Consequências.** O lançamento continua a seguir o AG-07; o código fica testado (as flags ligam-se por fixture nos testes). Há uma consulta extra à base de dados por pedido a endpoints com flag, aceitável no volume atual.

## ADR-012 · Celery + Redis, modo eager em desenvolvimento

**Contexto.** Notificações, alertas, exportações e sincronização precisam de trabalho assíncrono (AG-02 §1). O Redis não corre nativamente no Windows, onde a equipa desenvolve (ADR-010).
**Decisão.** Celery 5 com Redis como broker (`REDIS_URL`). Em desenvolvimento e testes, `CELERY_TASK_ALWAYS_EAGER=True`: as tarefas correm no próprio processo, sem Redis. Em produção, worker e beat correm em contentores Linux. As tarefas são idempotentes e recebem o ID do objeto, nunca o objeto. Os eventos de domínio (AG-01 §4) usam um despachante simples em `apps/core` (`publish`/`subscribe`), chamado em `transaction.on_commit`; não se usa Kafka nem outro broker de eventos.
**Consequências.** O ambiente local continua a correr só com Python. Comportamentos que dependem de concorrência real entre workers só se observam em staging.

## ADR-013 · Recuperação do assistente sem embeddings obrigatórios

**Contexto.** O AG-04 §2 prevê pesquisa semântica com pgvector. A base de conhecimento começa vazia, cresce com fichas validadas e o desenvolvimento corre em SQLite no Windows (ADR-010), onde o pgvector não existe.
**Decisão.** A recuperação é uma porta `Retriever` com dois adaptadores: `KeywordRetriever` (BM25 em Python, funciona em SQLite) e `PostgresFullTextRetriever` (pesquisa de texto integral com a configuração `portuguese`). O pgvector fica preparado: um terceiro adaptador entra quando a base tiver volume que o justifique e houver PostgreSQL com a extensão, sem mudar o domínio. O LLM é outra porta (`LLMProvider`): `Fake` extrativo (devolve o excerto mais relevante com a fonte) e `Anthropic` (só com `ANTHROPIC_API_KEY`; modelo em `ANTHROPIC_MODEL`). Só documentos com estado "validado" e autor validador identificado são pesquisados.
**Consequências.** O assistente funciona sem chaves nem extensões. A qualidade da recuperação por palavras-chave é inferior à semântica em perguntas com sinónimos; mede-se no piloto antes de ativar embeddings (novo ADR).

## ADR-014 · Serviço de IA: FastAPI, ONNX no servidor, TFLite na app

**Contexto.** O ADR-006 separa o serviço de IA. É preciso escolher o formato do modelo no servidor e proteger o serviço, que fica na rede interna mas não deve aceitar pedidos de qualquer origem.
**Decisão.** `services/ai` é uma aplicação FastAPI com `POST /predict` (multipart `image`, `crop`) e `GET /health`. O treino (transferência de aprendizagem com MobileNetV3 ou EfficientNet-B0, em `training/`, para o Google Colab) exporta dois formatos: ONNX, servido com `onnxruntime` pelo `OnnxModel`, e TFLite, para a app (diagnóstico offline, fase posterior). A entrada do modelo é RGB 224 × 224 em `float32` no intervalo 0–255 (o pré-processamento fica dentro do modelo). Os rótulos vêm de `labels.txt` ao lado do modelo, com os códigos do catálogo de pragas. Todos os pedidos a `/predict` exigem `Authorization: Bearer <AI_SERVICE_TOKEN>`; sem token configurado no serviço, `/predict` recusa tudo. O `FakeModel` (determinístico pelo hash da imagem) existe só para testes.
**Consequências.** O servidor não precisa de TensorFlow. Nenhuma métrica é declarada até haver um conjunto de validação angolano (AG-04 §4); um modelo novo só entra se superar o atual nesse conjunto.

## ADR-015 · Pagamentos atrás de uma porta, sem protocolo inventado

**Contexto.** O AG-07 prevê pagamentos por Multicaixa Express na F2. A especificação técnica do integrador e as credenciais ainda não foram fornecidas; inventar o protocolo seria um risco financeiro e de segurança.
**Decisão.** O módulo `payments` define a porta `PaymentProvider` (`start` e `parse_webhook`). O `FakePaymentProvider` simula o ciclo completo, com webhook assinado por HMAC, para desenvolvimento e testes. O `MulticaixaExpressProvider` existe só com a interface e a configuração (`MCX_*`); os seus métodos levantam `NotConfigured` até o Diano fornecer a documentação oficial e as credenciais. Cada `PaymentIntent` tem uma chave de idempotência; o webhook verifica a assinatura, é idempotente por ID do evento e recusa valores diferentes do total da encomenda.
**Consequências.** O fluxo de pagamento fica testado de ponta a ponta com o Fake. A ativação real exige implementar o adaptador a partir da documentação oficial, sem mudar o domínio nem a API.

## ADR-016 · Score agrícola explicável e API de parceiros

**Contexto.** Parceiros financeiros licenciados querem avaliar o risco dos produtores (AG-00 §4). A AgroIntel não concede crédito (AG-00 §6) e não pode usar atributos pessoais protegidos nem expor dados sem consentimento (ADR-005).
**Decisão.** Score de 0 a 1000 por um scorecard aditivo, puro e determinístico (`apps/finance/domain/scorecard.py`), com versão (`score_version = "agro-v1"`). Usa apenas dados de produção e comércio: campanhas concluídas (até 250 pontos), regularidade dos registos (até 150), produtividade face à mediana provincial da mesma cultura (até 250), encomendas entregues (até 200) e avaliações recebidas (até 150). Os pesos são uma decisão de produto da versão `agro-v1`, a rever com os parceiros e os dados do piloto; qualquer mudança cria uma nova versão. Cada resposta traz as razões principais, que explicam pelo menos 80% da pontuação. Os parceiros acedem com `PartnerApiKey` (só o hash é guardado; escopos `credit_score` e `credit`), com consentimento `credit` ativo verificado a cada pedido, e cada acesso fica em `AccessLog`, visível para o produtor.
**Consequências.** O score é auditável e reprodutível. Não é um modelo estatístico validado: não substitui a análise de risco do parceiro.

## ADR-017 · Endpoint USSD genérico

**Contexto.** O USSD chega através de um agregador ligado aos operadores. Ainda não está escolhido o agregador, mas os mais comuns usam o mesmo padrão de pedido e resposta.
**Decisão.** `POST /webhooks/ussd/` recebe um formulário (`application/x-www-form-urlencoded`) com `sessionId`, `serviceCode`, `phoneNumber` e `text`, em que `text` acumula as escolhas do utilizador separadas por `*` (vazio no primeiro ecrã). A resposta é `text/plain` e começa por `CON ` (continua a sessão) ou `END ` (termina), com no máximo 182 caracteres. O pedido tem de trazer o token partilhado `USSD_TOKEN` no cabeçalho `X-USSD-Token` ou, se o agregador não permitir cabeçalhos, no parâmetro `token` do URL configurado. A máquina de estados é pura (o estado é o próprio `text`); o servidor só guarda a sessão para não duplicar a colheita registada. O utilizador é identificado pelo telefone. Existe um simulador em `/ussd/simulador/` para a equipa.
**Consequências.** Mudar de agregador exige, no máximo, um adaptador fino do formato de pedido. As mensagens ficam limitadas e curtas por desenho.

## ADR-018 · Topologia de produção

**Contexto.** O AG-02 §6 prevê contentores atrás de um proxy HTTPS. A equipa é pequena e o primeiro ambiente de produção é uma VPS.
**Decisão.** `docker-compose.prod.yml` com sete serviços: `caddy` (HTTPS automático com Let's Encrypt, serve `/static/` e as fotografias públicas dos anúncios), `web` (gunicorn), `worker` e `beat` (Celery), `redis`, `db` (PostgreSQL 16) e `ai` (serviço de IA, só na rede interna). Logs em JSON no stdout (`python-json-logger`), Sentry opcional por `SENTRY_DSN` sem dados pessoais, `pg_dump` diário com retenção de 30 dias (`scripts/backup.sh`). As fotografias de diagnóstico e as exportações ficam privadas.
**Consequências.** Deploy reprodutível numa só máquina; a passagem para PostgreSQL gerido ou para vários nós (AG-02 §6) muda só a composição e as variáveis de ambiente.

