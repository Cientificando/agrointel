# CLAUDE.md — AgroIntel · Construção completa (F1 a F3)

Este ficheiro é lido automaticamente pelo Claude Code e é a **especificação vinculativa** para construir a AgroIntel de ponta a ponta. Lê-o inteiro antes de mexer em qualquer ficheiro. Substitui o `CLAUDE.md` da F0 e mantém todas as regras dele.

---

## 0. Contexto em 10 linhas

- **Produto:** AgroIntel — "Inteligência para quem cultiva". Plataforma tudo-em-um para a agricultura em Angola: produzir, vender, financiar e movimentar, sobre os dados reais de cada exploração.
- **Organização:** Cientificando. **Responsável:** Diano C. Budimbo Já. Ele é o único dono do repositório e do histórico git.
- **Fonte de verdade:** `docs/` (AG-00 a AG-08, PRD, ADR, TAD-001). Lê pelo menos `docs/00-INDICE.md`, `AG-01`, `AG-03`, `AG-04`, `AG-05`, `AG-06`, `AG-07`, `ADR` e `TAD-001` antes de começar.
- **Estado de partida:** F0 concluída e validada (v0.1.0): `accounts`, `geo`, `farms`, `seasons`, `diagnosis`, `marketplace`, `prices`. Tem 60 testes, 93% de cobertura, Ruff, mypy e OpenAPI sem avisos.
- **Ambiente do Diano:** Windows 11, PowerShell, Python 3.12 em `.venv`, VS Code/Antigravity com Claude Code, PC com 8 GB de RAM. Docker, Redis e Flutter **podem não estar instalados**: verifica-o, não assumas.
- **Missão desta sessão:** construir todos os incrementos da secção 7 (F1, F2, F3), com testes, documentação e commits. No fim, entregar o relatório da secção 14.

---

## 1. Princípio que manda em tudo

**Construir tudo agora não é lançar tudo agora.** O AG-07 define gates de lançamento (piloto, retenção, comprador âncora). Por isso:

- Todo o código de F2 e F3 fica atrás de **feature flags desligadas por omissão** (secção 6.9).
- O primeiro incremento regista esta decisão como **ADR-011** antes de qualquer código.

---

## 2. Arranque (faz isto primeiro, por esta ordem)

1. **Verificações (só leitura):** `git --version`, `python --version`, `docker --version`, `flutter --version`, `redis-server --version`. Regista o que existe em `docs/PROGRESS.md`. A falta de Docker, Redis ou Flutter **não bloqueia** o arranque (ver secção 13).
2. **Identidade git:** `git config --global user.name` e `git config --global user.email`.
   - O email tem de ser o da conta GitHub do Diano, para os commits contarem no gráfico de contribuições. O esperado é `diano.budimboja@gmail.com`.
   - Se o email estiver vazio ou for diferente, **pára e pergunta** ao Diano qual usar. Nunca inventes uma identidade.
3. **Repositório:** se ainda não existir `.git`:
   - `git init -b main`;
   - confirma que o `.gitignore` exclui `.venv/`, `.env`, `db.sqlite3`, `media/`, caches e `.coverage`;
   - `git add -A` e `git status` (revê a lista: nenhum segredo, nenhum `.venv`);
   - primeiro commit, tal como está: `chore: F0 fundação AgroIntel v0.1.0 (F0.1–F0.6)`.

   Se `.git` já existir, não reinicies nada: continua a partir do último commit.
4. **Linha de base:** instala `requirements/dev.txt` na `.venv` e corre os portões da secção 11. Têm de estar todos verdes **antes** de começar a F1. Se algum falhar no Windows, corrige a causa num commit `fix:` próprio.
5. **Cria `docs/PROGRESS.md`** com a tabela de incrementos da secção 7 (estado: Por fazer / Em curso / Feito / Bloqueado) e atualiza-o no fim de cada incremento.

---

## 3. Regras do git (invioláveis)

- **Nunca** reescrever o histórico: nada de `rebase`, `commit --amend` em commits já feitos, `reset --hard`, `push --force` nem `filter-branch`.
- **Nunca** fazer `git push`. Quem faz push é o Diano, depois de ler o relatório.
- Um commit por incremento, ou mais se fizer sentido, sempre em Conventional Commits com o requisito: `feat(climate): motor de alertas por regras (PRD-05.2)`.
- Nunca fazer commit de `.env`, chaves, tokens, `db.sqlite3`, `media/` ou `.venv/`.
- Cada commit deixa o projeto num estado em que os portões da secção 11 passam.

---

## 4. A documentação vem primeiro

Em cada incremento, antes do código:

1. Acrescenta ao `docs/PRD-catalogo-de-requisitos.md` os requisitos novos, com o ID, a prioridade e o critério de aceitação já definidos na secção 7.
2. Se o incremento tomar uma decisão estrutural (nova dependência, novo serviço, novo padrão), regista um ADR novo em `docs/ADR-registo-de-decisoes.md`, com contexto, decisão e consequências.
3. Atualiza o AG correspondente quando o comportamento mudar (ex.: AG-02 com os novos serviços).

No fim de tudo, sobe a versão do conjunto da documentação para **v1.1** no `docs/00-INDICE.md`, com uma linha no controlo de versões.

---

## 5. Arquitetura (resumo obrigatório do AG-03)

```
apps/<modulo>/
├── domain/            # enums (LabeledEnum), rules.py puras, ports.py (Protocol) — SEM Django
├── application/       # services.py — casos de uso, transações
├── infrastructure/    # django/models.py, django/admin.py, adaptadores (HTTP, gateways)
├── interfaces/
│   ├── api/           # serializers, views, urls (DRF)
│   └── web/           # views, urls e templates HTMX (só nos módulos com interface web)
├── models.py          # ponte → infrastructure/django/models.py
├── admin.py           # ponte → infrastructure/django/admin.py
└── migrations/
```

Serviços fora do Django:

```
services/ai/           # serviço de IA FastAPI (diagnóstico por imagem)
mobile/                # app Flutter do produtor
training/              # scripts de treino do modelo (para correr no Google Colab)
```

---

## 6. Convenções (obrigatórias)

1. **Enums:** `LabeledEnum` (`apps/core/domain/enums.py`) ao nível do módulo, em `domain/enums.py`. Nunca `TextChoices` aninhados dentro de modelos.
2. **Cada campo com `choices` tem `CheckConstraint`** com `__in=Enum.values()`. Valores numéricos com limites também (≥ 0, > 0, intervalos).
3. **UUID** como chave primária em todos os modelos de domínio; FK entre contextos por string (`"farms.Plot"`).
4. **Regras de negócio:** `raise DomainError(mensagem_em_português, code)`. A API devolve 400 `{"detail", "code"}`. Views e serializers não têm regras de negócio.
5. **Isolamento:** todo o `get_queryset` filtra pelo dono, organização ou consentimento, e tem a guarda `if getattr(self, "swagger_fake_view", False): return Model.objects.none()`.
6. **Portas e adaptadores:** cada integração externa é um `Protocol` com `@runtime_checkable` em `domain/ports.py`. Cada porta tem:
   - um adaptador **Fake** determinístico, usado em testes e em desenvolvimento;
   - o adaptador real configurado por `settings`/`.env`.

   Sem credenciais, usa-se o Fake e **nada pára**.
7. **Migrações de dados** congelam os valores no próprio ficheiro e nunca importam o domínio.
8. **Assíncrono:** Celery com Redis. Em desenvolvimento e testes, `CELERY_TASK_ALWAYS_EAGER=True`, para correr no Windows sem Redis. Em produção, worker e beat em contentores Linux. Tarefas idempotentes, com o ID do objeto como argumento (nunca o objeto).
9. **Feature flags:** `apps/core` ganha um `FeatureFlag` (chave, ativo, descrição) e o helper `is_enabled("payments")`. As views e endpoints de F2/F3 devolvem 404 quando a flag está desligada. Nos testes, a flag liga-se por fixture.
10. **Eventos de domínio** (AG-01 §4): um despachante simples em `apps/core` (`publish(event)` e `subscribe(event_type, handler)`), chamado depois do `transaction.on_commit`. Nada de Kafka nem de outras dependências pesadas.
11. **Dinheiro:** `Decimal` com 2 casas, em Kz; nunca `float`. **Datas:** fuso `Africa/Luanda`.
12. **Interface em português** (pt-AO/pt-PT); nomes no código em inglês; termos do glossário AG-01.
13. **Sem abstrações especulativas:** só se cria uma interface quando há duas implementações (Fake + real) ou um teste que a exija.
14. **Não inventar conteúdo de domínio sensível:**
    - tratamentos fitossanitários;
    - doses;
    - lista oficial de municípios;
    - textos agronómicos da base de conhecimento;
    - especificações de APIs de terceiros que não conheças com certeza (ex.: Multicaixa Express).

    Em vez disso, cria o mecanismo de carregamento (comando, CSV, painel) e regista a pendência no relatório.

---

## 7. Incrementos (implementar por esta ordem)

Em cada incremento: documentação (secção 4) → implementação → testes → portões (secção 11) → commit → `docs/PROGRESS.md`.

### F1 · Produzir

**F1.0 · Feature flags, eventos e Celery.**
- ADR-011 (construção antecipada atrás de flags; o lançamento segue os gates do AG-07).
- ADR-012 (Celery + Redis, modo eager em desenvolvimento e testes).
- Implementa `FeatureFlag`, `is_enabled`, o despachante de eventos e a configuração Celery (`config/celery.py`).
- Requisitos: **PRD-08.6** (flags desligadas escondem endpoints: 404) e **PRD-08.7** (os eventos só disparam depois do commit; num rollback não disparam).

**F1.1 · Mensagens e notificações (`apps/messaging`).**
- Modelos: `Notification` (destinatário, canal, modelo, contexto JSON, estado: pendente/enviada/falhada, tentativas) e `NotificationPreference`.
- Porta `NotificationGateway` com os adaptadores `Fake`, `Console` e `WhatsAppCloud` (API Graph da Meta; só está ativo com `WHATSAPP_TOKEN` e `WHATSAPP_PHONE_ID`). Porta `SmsGateway` com `Fake` e um adaptador HTTP genérico configurável.
- Envio em tarefa Celery com repetição exponencial (máximo 5 tentativas).
- Liga os eventos `DiagnosisConfirmed`/`DiagnosisCorrected` (fecha a PRD-04.5: o produtor é notificado) e `OfferAccepted`.
- Requisitos:
  - **PRD-14.1:** notificação criada para cada evento subscrito;
  - **PRD-14.2:** uma falha do gateway não perde a notificação (estado `failed` e nova tentativa);
  - **PRD-14.3:** o utilizador vê e marca como lidas as suas notificações (API).

**F1.2 · Clima e alertas (`apps/climate`)**, conforme o AG-04 §3 e a PRD-05.
- Porta `WeatherProvider` com `Fake` e `OpenMeteo` (`https://api.open-meteo.com/v1/forecast`, sem chave), com cache por coordenadas arredondadas a 0,1° durante 1 h.
- `AlertRule` configurável no admin, com as 4 regras do AG-04 como dados iniciais.
- `Alert` guarda a regra e os dados que o originaram.
- A tarefa periódica (6 em 6 h) avalia as explorações com campanhas ativas e coordenadas.
- Explorações sem coordenadas não recebem alertas meteorológicos: regista isto e mostra o aviso "adicione a localização" na interface.
- Requisitos:
  - **PRD-05.1:** previsão em cache;
  - **PRD-05.2:** motor de regras;
  - **PRD-05.3:** alertas só para produtores com campanha ativa na zona, enviados pelo messaging;
  - **PRD-05.4:** alerta de pressão de praga a partir de diagnósticos confirmados (≥ 5 por município em 7 dias).

**F1.3 · Municípios.**
- Comando `python manage.py load_municipalities data/municipios.csv` (colunas `province_code,name`), idempotente.
- **Não inventes a lista:** cria o CSV só com o cabeçalho e um `data/LEIA-ME.md` a explicar que a lista oficial (Lei da Divisão Político-Administrativa em vigor) tem de ser fornecida pelo Diano.
- Requisito **PRD-02.4**.

**F1.4 · Sincronização offline (`apps/sync`)**, conforme o AG-02 §3.
- Adiciona `deleted_at` (marcação lógica) e índice em `updated_at` às entidades sincronizáveis: `Farm`, `Plot`, `Season`, `Activity`, `Harvest`, `Diagnosis` (só metadados) e `Listing`.
- `POST /api/v1/sync/push`: lote de operações com UUID gerado no cliente; idempotente; vence o `updated_at` mais recente.
- `GET /api/v1/sync/pull?since=<cursor>`: alterações do próprio utilizador desde o cursor, paginadas, com `next_cursor`.
- Todas as regras de domínio continuam a aplicar-se no push. Um erro numa operação não aborta o lote: cada operação tem resultado próprio.
- Requisitos: **PRD-03.8**, **PRD-15.1** (idempotência), **PRD-15.2** (conflito LWW), **PRD-15.3** (isolamento: não se sincroniza o que não é seu), **PRD-15.4** (eliminações propagam-se).

**F1.5 · OTP e exportação de dados.**
- **PRD-01.4:** OTP de 6 dígitos por SMS, válido 10 min, no máximo 5 tentativas, com rate limit. Conta não verificada não publica anúncios.
- **PRD-01.7:** exportação dos próprios dados em JSON e CSV (zip), gerada em tarefa e descarregável por URL assinada com validade de 24 h.

**F1.6 · Assistente agronómico (`apps/advisory`)**, conforme o AG-04 §2.
- Modelos `KnowledgeDocument` (título, fonte, autor validador, data, estado) e `KnowledgeChunk`. Comando `ingest_knowledge <pasta>` para `.md`, `.txt` e `.pdf` (com `pypdf`).
- Recuperação por uma porta `Retriever`:
  - `KeywordRetriever` (BM25 simples, funciona em SQLite);
  - `PostgresFullTextRetriever` (português).
  - pgvector fica preparado num ADR, **não** é obrigatório.
- Porta `LLMProvider` com:
  - `Fake` (extrativa: devolve a passagem mais relevante com a citação);
  - `Anthropic` (`ANTHROPIC_API_KEY`, modelo configurável em `.env`).
- O prompt do sistema obriga a responder **só** com base nos excertos, em português, a citar a fonte e a recusar temas fora da agricultura.
- Sem excertos relevantes, responde "não tenho fonte validada" e sugere contactar um técnico.
- Contexto do produtor: culturas em curso e província.
- Requisitos:
  - **PRD-13.1:** cada resposta tem citações, ou recusa;
  - **PRD-13.2:** documentos não validados nunca são usados;
  - **PRD-13.3:** histórico de conversas por utilizador, isolado;
  - **PRD-13.4:** rate limit de 30 perguntas por hora.
- **Não escrevas conteúdo agronómico:** a base começa vazia.

**F1.7 · Serviço de IA (`services/ai`)**, conforme o AG-04 §1 e o ADR-006.
- FastAPI com `POST /predict` (multipart `image`, `crop`) que devolve `{pest_code, confidence, model_version}`, e `GET /health`.
- Interface `Model` com `FakeModel` (determinístico por hash da imagem, só para testes) e `TFLiteModel`/`OnnxModel`, que carrega o ficheiro de `MODEL_PATH`.
- Valida tipo e tamanho da imagem; o token partilhado `AI_SERVICE_TOKEN` vai no cabeçalho.
- Inclui `requirements.txt`, `Dockerfile` e `pytest` próprio.
- Atualiza o `RemoteHTTPClassifier` do Django para enviar o token.
- `training/`:
  - `train_classifier.py` e `AgroIntel_Treino_Colab.ipynb` (transfer learning MobileNetV3/EfficientNet-B0, com exportação TFLite e ONNX);
  - `training/LEIA-ME.md` com a estrutura de pastas do dataset e os passos no Colab.

  **Não corras o treino nem declares métricas.**
- Requisitos: **PRD-04.7** (o serviço recusa pedidos sem token) e **PRD-04.8** (o Django funciona com o serviço em baixo; já coberto pela PRD-04.6).

**F1.8 · Web do produtor e da equipa (Django templates + HTMX)**, conforme o AG-06 e o AG-08.
- Base: `templates/base.html` com `static/brand/tokens.css`, a fonte Inter (alojada em `static/fonts/`, sem CDN) e `htmx.min.js` alojado em `static/vendor/`. Sem frameworks JS pesados.
- Componentes do AG-06 §5 em `templates/components/`: botão, campo, cartão de campanha, etiqueta de estado, alerta, cartão de anúncio e indicador de estado.
- Ecrãs:
  - entrar, registar e OTP;
  - início com alertas e tarefas;
  - explorações → parcelas → campanhas (atividades, colheitas, métricas);
  - diagnóstico (upload e histórico);
  - mercado (feed, filtros, anúncio, propostas, encomendas);
  - preços;
  - assistente;
  - notificações;
  - fila do técnico (só agrónomos);
  - conta, consentimentos e exportação.
- Navegação por perfil, conforme o AG-05 §4 (ex.: um fornecedor não vê o caderno de campo).
- Mobile-first, alvos de 48 px, contraste AA, `<label>` sempre visível e mensagens de erro em português claro.
- Segurança: CSRF, sessão `HttpOnly`/`Secure`/`SameSite=Lax` em produção, uploads validados.
- Requisitos: **PRD-16.1** (todos os ecrãs respondem 200 ao perfil certo e 403/redirecionam ao errado), **PRD-16.2** (formulários com erros de domínio mostram a mensagem do `DomainError`) e **PRD-16.3** (sem dependências de CDN).

**F1.9 · Bot WhatsApp.**
- Webhook `POST /webhooks/whatsapp/`, com verificação `GET` (hub.challenge) e assinatura `X-Hub-Signature-256` validada com `WHATSAPP_APP_SECRET`.
- Comandos em texto:
  - `PRECO <cultura>` → resumo de preços da província do utilizador;
  - `ALERTAS` → alertas ativos;
  - `AJUDA`;
  - imagem recebida → diagnóstico.
- Utilizador identificado pelo número de telefone; um número desconhecido recebe uma instrução de registo.
- Requisitos: **PRD-17.1** (assinatura inválida → 403), **PRD-17.2** (comandos com respostas testadas pelo gateway Fake) e **PRD-17.3** (idempotência por ID da mensagem).

**F1.10 · App Flutter do produtor (`mobile/`)**, conforme o AG-06 §2–3 e §7. Faz este incremento **por último** se o Flutter não estiver instalado (secção 13).
- Flutter estável, `flutter_riverpod`, `go_router`, `dio`, `drift` (SQLite local) e `image_picker`. Usa `flutter_image_compress` para comprimir as imagens a ≤ 1280 px e JPEG 80%.
- Tema com os tokens AG-08 (cores, Inter, raios, espaçamento).
- Barra inferior com: Início, Campo, Diagnóstico (botão de câmara em destaque), Mercado e Conta.
- Offline-first: cada escrita vai para a base local e para a fila de operações; o motor de sincronização fala com `/api/v1/sync`. O indicador de estado de sincronização fica sempre visível.
- Autenticação JWT com armazenamento seguro (`flutter_secure_storage`).
- O URL da API é configurável (`--dart-define=API_URL=...`).
- Requisitos:
  - **PRD-18.1:** uma campanha criada sem rede aparece no servidor depois de sincronizar (teste de integração do motor com servidor simulado);
  - **PRD-18.2:** `flutter analyze` sem avisos;
  - **PRD-18.3:** widget tests dos ecrãs principais.

### F2 · Vender (flags: `orders_full`, `payments`, `traceability`, `subscriptions`, `dashboards`)

**F2.1 · Encomendas completas e reputação.**
- Transições `confirmed → in_transit → delivered` e `confirmed → cancelled`, com regras de quem pode fazer cada uma.
- **PRD-07.5:** avaliação mútua de 1 a 5, uma por parte, só depois de `delivered`.
- **PRD-07.7:** reputação = média das avaliações e número de encomendas entregues, visível no anúncio.
- **PRD-07.8:** transições inválidas devolvem 400 com `code`.

**F2.2 · Pagamentos (`apps/payments`).**
- `PaymentIntent` (encomenda, valor, estado `pending/paid/failed/refunded`, chave de idempotência).
- Porta `PaymentProvider` com `Fake` (simula o webhook) e `MulticaixaExpressProvider`.
  - **Só a interface e a configuração;** os métodos levantam `NotConfigured` até o Diano fornecer a documentação oficial e as credenciais do integrador. **Não inventes o protocolo.**
- O webhook de confirmação valida a assinatura e é idempotente.
- Requisitos: **PRD-09.1** (idempotência), **PRD-09.2** (o webhook com assinatura inválida é rejeitado), **PRD-09.3** (o valor pago tem de coincidir com o total da encomenda), **PRD-07.6**.

**F2.3 · Rastreabilidade.**
- Cada encomenda ligada a uma `Harvest` gera um código de lote curto.
- A página pública `/rastreio/<codigo>/` mostra a cultura, a província, o mês da colheita e o produtor.
  - O nome do produtor só aparece com `Consent` de âmbito `buyer` ativo; sem ele aparece "Produtor verificado AgroIntel".
- O QR code é gerado com a biblioteca `segno`.
- Requisitos: **PRD-10.1** e **PRD-10.2** (o consentimento é verificado a cada visualização).

**F2.4 · Planos Pro e Business (`apps/subscriptions`).**
- `Plan` (código, preço em Kz, funcionalidades), `Subscription` (estado, período) e `Entitlement`.
- O helper `has_entitlement(user, "feature")` protege as funcionalidades pagas.
- A cobrança usa a porta de pagamentos. Os preços ficam configuráveis no admin, **sem valores inventados** (o seed fica a 0 com uma nota).
- Requisitos: **PRD-11.1** e **PRD-11.2** (a funcionalidade paga devolve 402/403 sem subscrição ativa).

**F2.5 · Preços das transações.**
- O evento `OfferAccepted` cria um `PricePoint` com fonte `transaction`, convertido para preço por kg quando a unidade o permitir.
- Requisito **PRD-06.3**.

**F2.6 · Painéis.**
- Cooperativa: produção dos membros por cultura e estado das campanhas.
- Comprador: encomendas e fornecedores.
- Institucional: agregados anonimizados por província, **suprimindo grupos com menos de 10 produtores** (AG-05 §2).
- Requisitos: **PRD-12.1** (k ≥ 10 testado) e **PRD-12.2** (exportação CSV).

### F3 · Financiar e Movimentar (flags: `credit_score`, `credit`, `insurance`, `logistics`, `group_buying`, `ussd`)

**F3.1 · Score agrícola (`apps/finance`).**
- Scorecard **explicável e determinístico**, com versão (`score_version`), calculado só com dados de produção e comércio:
  - campanhas concluídas;
  - regularidade dos registos;
  - produtividade face à mediana provincial da mesma cultura;
  - encomendas entregues;
  - avaliações.
- **Proibido** usar atributos pessoais protegidos.
- Devolve a pontuação de 0 a 1000 e as razões principais em português.
- A API de parceiros usa `PartnerApiKey` (com hash e escopos) e exige um `Consent` ativo de âmbito `credit` por produtor, verificado a cada pedido. Cada acesso fica em `AccessLog`.
- Requisitos: **PRD-19.1** (sem consentimento → 403), **PRD-19.2** (o score é reprodutível para os mesmos dados e versão), **PRD-19.3** (as razões explicam ≥ 80% da pontuação) e **PRD-19.4** (os acessos ficam registados).

**F3.2 · Pedidos de crédito.**
- `LoanApplication`: produtor → parceiro → decisão do parceiro (aprovado/recusado, com motivo). A AgroIntel **nunca** concede crédito (AG-00 §6).
- Requisito **PRD-19.5**.

**F3.3 · Seguro paramétrico de clima.**
- Produto definido pelo parceiro: gatilho de défice de chuva acumulada numa janela, percentagem e indemnização.
- Cotação, apólice e verificação automática do gatilho com os dados do clima.
- Ao disparar, cria um pedido de indemnização para o parceiro decidir.
- Requisito **PRD-20.1** (o gatilho é testado com séries meteorológicas Fake).

**F3.4 · Logística (`apps/logistics`).**
- `FreightRequest`: origem e destino (província/município), carga e janela de datas.
- `Carrier` (contas transportador) e agrupamento por rota (mesma origem e destino com janelas sobrepostas).
- Proposta e aceitação de frete; a encomenda pode ligar-se a um frete.
- Requisitos: **PRD-21.1** (agrupamento) e **PRD-21.2** (só transportadores propõem).

**F3.5 · Compras agregadas de insumos.**
- A cooperativa agrega os pedidos de insumos dos membros num anúncio de procura único.
- Requisito **PRD-21.3**.

**F3.6 · USSD.**
- Endpoint genérico `POST /webhooks/ussd/` (sessionId, phoneNumber, text com `*` como separador; formato compatível com os agregadores comuns, documentado num ADR).
- Máquina de estados com os menus: 1 Preços, 2 Alertas, 3 Registar colheita, 0 Sair.
- Respostas `CON`/`END` com ≤ 182 caracteres.
- Simulador web em `/ussd/simulador/` (só staff).
- Requisitos: **PRD-22.1** (cada menu tem ≤ 182 caracteres, testado) e **PRD-22.2** (o registo de colheita por USSD cria `Harvest` com `source=ussd`).

**F3.7 · Internacionalização.**
- gettext ativo com `pt` completo.
- `umb`, `kmb` e `kg` ficam preparados com ficheiros `.po` vazios. **Não traduzas automaticamente:** o AG-04 exige validação por falantes nativos.
- Requisito **PRD-08.8** (nenhuma cadeia de interface fica fora de `gettext`; verificado com `makemessages` sem cadeias novas).

**F3.8 · Produção.**
- `docker-compose.prod.yml` com web (gunicorn), worker, beat, redis, db (PostgreSQL 16), ai e Caddy (HTTPS automático).
- Também:
  - `scripts/backup.sh` (pg_dump diário, retenção de 30 dias);
  - Sentry opcional via `SENTRY_DSN`;
  - logs estruturados JSON;
  - `docs/DEPLOY.md` (VPS passo a passo, variáveis, restauro de backup, rotação de segredos).
- Requisitos: **PRD-08.9** (`check --deploy` sem avisos) e **PRD-08.10** (o compose de produção valida com `docker compose config`, se houver Docker).

---

## 8. Dependências permitidas

Backend:
- `celery[redis]`, `redis`;
- `segno`, `pypdf`;
- `anthropic` (opcional, importado só no adaptador);
- `sentry-sdk` (opcional);
- `python-json-logger`;
- `argon2-cffi` (já existe).

Serviço de IA: `fastapi`, `uvicorn`, `python-multipart`, `pillow`, `numpy`, `onnxruntime` (opcional), `httpx` e `pytest`.

Mobile: as da F1.10.

Qualquer outra dependência exige um ADR. Fixa as versões com `==` nos `requirements/*.txt`.

---

## 9. Dados e seeds

- Catálogos já existentes: províncias, culturas e pragas.
- Regras de alerta: as 4 do AG-04 §3, por migração de dados.
- Planos: só a estrutura, com preço 0 e nota de que falta definir.
- Comando `python manage.py seed_demo` (só com `DEBUG=True`): cria utilizadores de cada perfil com a palavra-passe `Demo-AgroIntel-2026`, uma cooperativa, explorações, campanhas, anúncios, preços e um diagnóstico pendente, para o Diano ver tudo a funcionar em 5 minutos. É idempotente.

---

## 10. Testes

- Cada requisito novo tem pelo menos um teste com o ID no nome (`test_..._prd_15_2`).
- Cada endpoint novo testa:
  - o caminho feliz;
  - a validação;
  - sem autenticação (401);
  - perfil sem permissão (403);
  - objeto de outro utilizador (404);
  - flag desligada (404), quando aplicável.
- As integrações externas são testadas com os adaptadores Fake. Os adaptadores reais têm testes com o transporte HTTP simulado, sem rede.
- Concorrência (aceitar propostas, pagamentos, sync) também em PostgreSQL, quando existir.

---

## 11. Portões de qualidade (antes de cada commit)

Backend:

```powershell
ruff check .
ruff format --check .
mypy apps config
python manage.py makemigrations --check --dry-run
python manage.py spectacular --file schema.yml --validate --fail-on-warn
pytest --cov --cov-fail-under=85
```

Com PostgreSQL disponível (Docker ou local), corre também `pytest` com `TEST_DATABASE_URL` definido.

Serviço de IA (a partir da F1.7): `cd services/ai; ruff check .; pytest`.

Mobile (F1.10): `flutter analyze` sem avisos; `flutter test`.

Regras:
- **Nunca** apagar, saltar (`skip`/`xfail`) ou enfraquecer um teste existente para ficar verde. Encontra a causa. Se o teste estava errado, corrige-o e explica porquê no commit.
- **Nunca** declarar um resultado que não viste no output.
- O CI (`.github/workflows/ci.yml`) cobre os novos portões (serviço de IA; Flutter num job separado com `subosito/flutter-action`).

---

## 12. Segurança mínima

- Tudo o que está no AG-05 §5.
- Webhooks (WhatsApp, pagamentos, USSD) com assinatura ou token e idempotência.
- Rate limit em login, registo, OTP, assistente e webhooks.
- Nenhum segredo em logs; erros de fornecedores externos sanitizados antes de chegarem ao cliente.
- Uploads validados por conteúdo (Pillow abre a imagem), não pela extensão.
- Chaves de API de parceiros guardadas só com hash.

---

## 13. Quando parar e perguntar ao Diano

Só nestes casos. Fora deles, decide com base nestes documentos e segue.

1. **Identidade git** vazia ou diferente de `diano.budimboja@gmail.com` (secção 2).
2. **Flutter não instalado:** faz todos os outros incrementos primeiro. No fim, pára e pede ao Diano que instale o Flutter (https://docs.flutter.dev/get-started/install/windows) e corra `flutter doctor`. Depois implementa a F1.10. **Não** escrevas a app sem a validar com `flutter analyze` e `flutter test`.
3. **Operação destrutiva** sobre dados ou histórico git que este documento não autorize.
4. **Contradição real** entre este documento e a documentação em `docs/` que mude o âmbito. Na dúvida, vale `docs/` e registas um ADR.

Docker, Redis ou chaves de API em falta **não** são motivo para parar: usa SQLite, o modo eager e os adaptadores Fake, e regista no relatório.

Se a sessão acabar a meio, o Diano escreve `continua a partir do docs/PROGRESS.md`. Retoma a partir do último incremento marcado como "Feito" e do `git log`.

---

## 14. Relatório final

Em português, curto e factual, só com o que viste no output:

1. **O que funciona de ponta a ponta**, com os comandos para ver tudo em 5 minutos (`migrate`, `seed_demo`, `runserver`, contas demo, URLs).
2. **Commits criados:** `git log --oneline`.
3. **Resultados reais:** Ruff, mypy, pytest em SQLite (número de testes e cobertura), pytest em PostgreSQL (se correu), OpenAPI, serviço de IA, Flutter (se correu).
4. **Pendências e limitações**, com o motivo. Inclui sempre:
   - a lista de municípios;
   - os tratamentos validados por agrónomo;
   - a base de conhecimento;
   - o protocolo da Multicaixa Express;
   - os preços dos planos;
   - as traduções das línguas nacionais;
   - o modelo de IA treinado.
5. **O que o Diano tem de fazer**, com as variáveis `.env` exatas:
   - `WHATSAPP_*`;
   - `ANTHROPIC_API_KEY`;
   - `SMS_*`;
   - `AI_SERVICE_TOKEN`;
   - `SENTRY_DSN`;
   - além de `git push` (normal, nunca `--force`) e do deploy (`docs/DEPLOY.md`).
6. Antes de terminar, atualiza `docs/PROGRESS.md`, `README.md`, `CHANGELOG.md` (versão **1.0.0**) e `docs/00-INDICE.md` (v1.1).
