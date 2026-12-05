---
code: PRD
title: Catálogo de Requisitos
subtitle: Requisitos funcionais e não funcionais com critérios de aceitação
version: 1.1
---

# PRD · Catálogo de Requisitos

Cada requisito tem identificador, prioridade (M = obrigatório no MVP, S = desejável, F = fase posterior) e critério de aceitação verificável por teste.

## PRD-01 · Identidade e contas

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-01.1 | Registo com telefone angolano (+2449XXXXXXXX), nome e tipo de conta | M | Telefone inválido é recusado; telefone duplicado é recusado |
| PRD-01.2 | Autorregisto só para agricultor, comprador, fornecedor, cooperativa e transportador | M | Pedido com tipo "agrónomo" devolve 400 |
| PRD-01.3 | Autenticação JWT com renovação | M | Token expirado devolve 401; renovação devolve novo par |
| PRD-01.4 | Verificação do telefone por OTP (SMS): 6 dígitos, válido 10 min, máximo 5 tentativas, limite de pedidos | S | Conta não verificada não publica anúncios; código errado, expirado ou com tentativas esgotadas é recusado |
| PRD-01.5 | Organizações com membros e papéis | S | Administrador adiciona membro; membro não remove administrador |
| PRD-01.6 | Consentimentos por âmbito, revogáveis | M | Após revogação, o parceiro recebe 403 ao ler dados |
| PRD-01.7 | Exportação dos próprios dados (JSON e CSV num zip), gerada em tarefa e descarregável por URL assinada válida 24 h | S | Ficheiro contém explorações, campanhas e colheitas do utilizador e nada de outros; URL adulterado ou expirado é recusado |

## PRD-02 · Território e catálogos

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-02.1 | Catálogo das 21 províncias e respetivos municípios | M | Lista pública devolve 21 províncias |
| PRD-02.2 | Catálogo de culturas com categoria e ciclo típico | M | Milho, feijão, tomate e mandioca disponíveis na instalação |
| PRD-02.3 | Catálogo de pragas e tratamentos validados | M | Tratamento químico tem cuidados de segurança preenchidos |
| PRD-02.4 | Carregamento da lista oficial de municípios por ficheiro CSV (`province_code,name`) | M | O comando é idempotente; código de província desconhecido aborta sem carregar nada |

## PRD-03 · Explorações e caderno de campo

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-03.1 | Criar, editar e listar explorações próprias | M | Utilizador não vê explorações de outros (404) |
| PRD-03.2 | Parcelas com área (ha > 0) e geometria GeoJSON opcional | M | Área 0 recusada; polígono não fechado recusado |
| PRD-03.3 | Município tem de pertencer à província da exploração | M | Combinação incoerente devolve 400 |
| PRD-03.4 | Campanhas por parcela e cultura, com estados | M | Colheita prevista antes da sementeira recusada |
| PRD-03.5 | Atividades com tipo, data, custo (Kz) e dias de trabalho | M | Custo negativo recusado |
| PRD-03.6 | Registo de colheita com qualidade e perdas; opção de fechar campanha | M | Colheita em campanha perdida devolve 400 |
| PRD-03.7 | Métricas da campanha: kg/ha, custo/ha, custo/kg, taxa de perdas | M | Valores calculados coincidem com o cálculo manual do teste |
| PRD-03.8 | Funcionamento offline com sincronização | M (app) | Registo criado sem rede aparece no servidor após sincronizar |

## PRD-04 · Diagnóstico

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-04.1 | Envio de fotografia (≤ 8 MB) com cultura e campanha opcionais | M | Ficheiro > 8 MB recusado |
| PRD-04.2 | Classificação automática com confiança e versão do modelo | M | Resposta inclui confiança e versão |
| PRD-04.3 | Confiança abaixo do limiar ou praga desconhecida → a aguardar técnico | M | Nesse estado a lista de tratamentos vem vazia |
| PRD-04.4 | Fila de revisão para técnicos | M | Utilizador sem perfil técnico recebe 403 |
| PRD-04.5 | Técnico confirma ou corrige; produtor é notificado | M | Estado passa a confirmado/corrigido; notificação criada |
| PRD-04.6 | Falha do serviço de IA não bloqueia o envio | M | Com o serviço em baixo, o diagnóstico fica a aguardar técnico |
| PRD-04.7 | O serviço de IA só aceita pedidos com o token partilhado (`AI_SERVICE_TOKEN`) | M | Pedido sem token ou com token errado devolve 401; imagem inválida ou > 8 MB devolve 4xx |
| PRD-04.8 | O Django funciona com o serviço de IA em baixo | M | Coberto pela PRD-04.6: o diagnóstico fica a aguardar técnico |

## PRD-05 · Clima e alertas

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-05.1 | Previsão por município a partir do Open-Meteo, em cache | M | Segundo pedido na mesma hora não chama o serviço externo |
| PRD-05.2 | Motor de regras configurável (AG-04 §3) | M | Regra "chuva > 5 mm" gera alerta com os dados de origem |
| PRD-05.3 | Envio de alertas por WhatsApp aos produtores afetados | M | Só recebem produtores com campanha ativa na zona |
| PRD-05.4 | Alerta de pressão de praga a partir de diagnósticos confirmados | M | ≥ 5 diagnósticos revistos da mesma praga no mesmo município em 7 dias geram um alerta |

## PRD-06 · Preços

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-06.1 | Registo de preço por produto, mercado, data e fonte | M | Preço sem fonte recusado |
| PRD-06.2 | Resumo por produto e província (mín., mediana, máx., últimos 30 dias) | M | Mediana correta para conjunto de teste |
| PRD-06.3 | Cada proposta aceite gera um preço observado de fonte `transaction`, em Kz/kg quando a unidade o permite (kg, t, saco de 50 kg); fica atrás da flag `orders_full` (ADR-011) | F | Unidades sem conversão para kg (caixa, litro, unidade) não geram preço; o mesmo evento não gera dois preços |

## PRD-07 · Marketplace

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-07.1 | Anúncios de produto, insumo e procura, com regras por tipo de conta (RD-05) | M | Fornecedor a publicar "produto" recebe 400 |
| PRD-07.2 | Feed público com filtros (tipo, província, cultura) e pesquisa | M | Anónimo lê anúncios ativos; não vê fechados por omissão |
| PRD-07.3 | Propostas; proibido propor ao próprio anúncio | M | Proposta própria devolve 400 |
| PRD-07.4 | Aceitar proposta cria encomenda e atualiza quantidade (RD-06, RD-07) | M | Quantidade a zero fecha anúncio e recusa pendentes |
| PRD-07.5 | Avaliação mútua após encomenda (1 a 5), uma por parte, só depois de entregue (flag `orders_full`) | S | Segunda avaliação da mesma parte recusada; avaliação antes de `delivered` recusada |
| PRD-07.6 | Pagamento por Multicaixa Express (flag `payments`) | F | Encomenda paga por `PaymentIntent` confirmado pelo webhook do fornecedor |
| PRD-07.7 | Reputação = média das avaliações recebidas e número de encomendas entregues, visível no anúncio (flag `orders_full`) | F | O anúncio mostra média e entregas do anunciante |
| PRD-07.8 | Transições de encomenda: `confirmed → in_transit → delivered` e `confirmed → cancelled`, com regras de quem as faz (flag `orders_full`) | F | Transição inválida ou feita pela parte errada devolve 400 com `code` |

## PRD-08 · Não funcionais

| ID | Requisito | Aceitação |
| --- | --- | --- |
| PRD-08.1 | p95 < 500 ms em leituras com 50 000 produtores simulados | Teste de carga no staging |
| PRD-08.2 | Isolamento de dados por dono em todos os endpoints | Testes de acesso cruzado em cada recurso |
| PRD-08.3 | Cobertura ≥ 85% em domínio e serviços | Relatório de cobertura no CI |
| PRD-08.4 | Interface e mensagens de erro em português | Revisão de cadeias de texto |
| PRD-08.5 | Documentação OpenAPI sempre atualizada | Esquema gerado sem avisos no CI |
| PRD-08.6 | Funcionalidades de F2/F3 atrás de feature flags desligadas por omissão (ADR-011) | Com a flag desligada, o endpoint devolve 404 |
| PRD-08.7 | Eventos de domínio só disparam depois do commit da transação | Num rollback, nenhum subscritor é chamado |
| PRD-08.9 | Configuração de produção sem avisos de segurança | `manage.py check --deploy` com `config.settings.prod` não devolve avisos |
| PRD-08.10 | Composição de produção válida (web, worker, beat, redis, db, ai, caddy) | `docker compose -f docker-compose.prod.yml config` valida (quando há Docker) |
| PRD-08.8 | Nenhuma cadeia de interface fica fora de `gettext`; `pt` completo; `umb`, `kmb` e `kg` preparados com `.po` vazios (sem tradução automática, AG-04 §2) | Nenhum texto visível nos templates fora de `translate`/`blocktranslate`; `makemessages` não encontra cadeias novas face ao `.po` de `pt` |

## PRD-13 · Assistente agronómico

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-13.1 | Cada resposta tem citações das fontes usadas, ou recusa | M | Sem excertos relevantes a resposta é "não tenho fonte validada" e sugere um técnico; com excertos, a resposta lista as fontes |
| PRD-13.2 | Documentos não validados nunca são usados | M | Um documento em rascunho nunca aparece nas citações |
| PRD-13.3 | Histórico de conversas por utilizador, isolado | M | Conversa de outro utilizador devolve 404 |
| PRD-13.4 | Limite de 30 perguntas por hora por utilizador | M | A 31.ª pergunta na mesma hora devolve 429 |

## PRD-14 · Mensagens e notificações

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-14.1 | Notificação criada para cada evento subscrito (diagnóstico revisto, proposta aceite, alerta) | M | `DiagnosisConfirmed`/`DiagnosisCorrected` e `OfferAccepted` criam notificação para o destinatário certo |
| PRD-14.2 | Uma falha do gateway não perde a notificação | M | Gateway em falha → estado `failed`, nova tentativa com espera exponencial, máximo 5 tentativas |
| PRD-14.3 | O utilizador vê e marca como lidas as suas notificações | M | API lista só as notificações do próprio; marcar como lida grava `read_at` |

## PRD-15 · Sincronização offline

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-15.1 | O push é idempotente por `op_id` gerado no cliente | M | Reenviar a mesma operação não cria duplicados e devolve o resultado original |
| PRD-15.2 | Conflitos resolvidos por "vence o `updated_at` mais recente" (LWW) | M | Uma alteração mais antiga do que a do servidor é ignorada e o cliente recebe a versão do servidor |
| PRD-15.3 | Isolamento: só se sincroniza o que pertence ao utilizador | M | Push sobre registo alheio devolve `not_found`; o pull nunca inclui registos de outros |
| PRD-15.4 | As eliminações propagam-se por marcação lógica (`deleted_at`) | M | Eliminar uma exploração marca as parcelas, campanhas, atividades e colheitas; o pull devolve-as com `deleted: true` |

## PRD-16 · Web do produtor e da equipa

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-16.1 | Cada ecrã responde ao perfil certo e é recusado ao errado, com navegação por perfil (AG-05 §4) | M | 200 ao perfil certo; 403 (ou 404 para objetos alheios) ao errado; anónimo é redirecionado para "Entrar" |
| PRD-16.2 | Formulários com erros de domínio mostram a mensagem do `DomainError` | M | A mensagem em português aparece no próprio formulário |
| PRD-16.3 | Sem dependências de CDN | M | Nenhum `script`, `link` ou `img` aponta para outro domínio; htmx e Inter alojados em `static/` |

## PRD-17 · Bot WhatsApp

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-17.1 | O webhook valida a assinatura `X-Hub-Signature-256` com `WHATSAPP_APP_SECRET` e o pedido de verificação `hub.challenge` | M | Assinatura inválida ou ausente → 403; token de verificação errado → 403 |
| PRD-17.2 | Comandos `PRECO <cultura>`, `ALERTAS`, `AJUDA` e imagem → diagnóstico; número desconhecido recebe instrução de registo | M | Respostas verificadas pelo gateway Fake |
| PRD-17.3 | Idempotência por ID da mensagem | M | A mesma mensagem entregue duas vezes gera uma só resposta |

## PRD-18 · App do produtor (Flutter)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-18.1 | Uma campanha criada sem rede aparece no servidor depois de sincronizar | M | Teste de integração do motor de sincronização com servidor simulado |
| PRD-18.2 | Código sem avisos de análise estática | M | `flutter analyze` sem avisos |
| PRD-18.3 | Ecrãs principais cobertos por testes de widgets | M | `flutter test` com testes de Entrar, barra inferior, Campo, Diagnóstico, Mercado e Conta |

## PRD-09 · Pagamentos (flag `payments`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-09.1 | Criação de pagamento idempotente por chave do cliente | F | A mesma chave devolve o mesmo `PaymentIntent`; nunca há dois pagamentos confirmados para a mesma encomenda |
| PRD-09.2 | O webhook de confirmação valida a assinatura e é idempotente | F | Assinatura inválida → 403; o mesmo evento duas vezes não altera nada |
| PRD-09.3 | O valor pago tem de coincidir com o total da encomenda | F | Valor diferente → pagamento `failed` com motivo `amount_mismatch` |

## PRD-10 · Rastreabilidade (flag `traceability`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-10.1 | Cada encomenda ligada a uma colheita gera um código de lote curto, com página pública e QR code | F | `/rastreio/<código>/` mostra cultura, província, mês da colheita e produtor |
| PRD-10.2 | O nome do produtor só aparece com consentimento de âmbito `buyer` ativo, verificado a cada visualização | F | Sem consentimento (ou depois de revogado) aparece "Produtor verificado AgroIntel" |

## PRD-11 · Planos Pro e Business (flag `subscriptions`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-11.1 | Planos com preço em Kz e funcionalidades, configuráveis no painel; subscrição cobrada pela porta de pagamentos | F | Pagamento confirmado ativa a subscrição pelo período do plano; plano sem preço definido não se subscreve |
| PRD-11.2 | Funcionalidades pagas protegidas por `has_entitlement(user, feature)` | F | Sem subscrição ativa a funcionalidade devolve 402 |

## PRD-12 · Painéis (flag `dashboards`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-12.1 | Painel institucional com agregados anonimizados por província e cultura, sem grupos com menos de 10 produtores (AG-05 §2); painéis de cooperativa (plano Pro) e comprador (plano Business) | F | Um grupo com 9 produtores não aparece e é contado em `suppressed_groups` |
| PRD-12.2 | Exportação CSV de cada painel | F | `?export=csv` devolve `text/csv` com cabeçalho |

## PRD-19 · Score agrícola e crédito com parceiros (flags `credit_score`, `credit`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-19.1 | A API de parceiros (chave com hash e escopos) só devolve o score com consentimento ativo de âmbito `credit` para essa instituição, verificado a cada pedido | F | Sem consentimento (ou revogado) → 403 |
| PRD-19.2 | O score é determinístico e versionado (`score_version`), calculado só com dados de produção e comércio | F | Os mesmos dados e versão dão o mesmo score; nenhum atributo pessoal protegido entra no cálculo |
| PRD-19.3 | O score (0–1000) vem com as razões principais em português | F | A soma dos pontos das razões explica ≥ 80% da pontuação |
| PRD-19.4 | Cada acesso de um parceiro fica registado | F | `AccessLog` com instituição, chave, produtor, recurso e resultado; o produtor vê o histórico |
| PRD-19.5 | Pedido de crédito: produtor → instituição parceira → decisão da instituição (aprovado/recusado, com motivo); a AgroIntel nunca concede crédito (AG-00 §6) | F | Só a chave da instituição destinatária decide; produtor, equipa ou outra instituição não conseguem decidir |

## PRD-20 · Seguro paramétrico de clima (flag `insurance`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-20.1 | Produto definido pelo parceiro (janela, chuva de referência, défice de gatilho, indemnização, taxa de prémio); cotação e apólice; verificação automática do gatilho com a chuva observada; ao disparar, cria um pedido de indemnização para o parceiro decidir | F | Testado com séries meteorológicas Fake: défice acima do gatilho cria um pedido; chuva normal não cria nenhum |

## PRD-21 · Logística e compras agregadas (flags `logistics`, `group_buying`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-21.1 | Pedidos de frete agrupados por rota: mesma origem e destino (província) com janelas de datas sobrepostas | F | Pedidos com janelas sobrepostas ficam no mesmo grupo; janelas separadas ou destinos diferentes ficam em grupos distintos |
| PRD-21.2 | Só contas de transportador fazem propostas de frete; o requerente aceita uma e as restantes são recusadas | F | Proposta de outro tipo de conta devolve 400 `not_transporter` |
| PRD-21.3 | A cooperativa agrega os pedidos de insumos dos membros num único anúncio de procura | F | O anúncio soma as quantidades dos pedidos abertos com a mesma descrição e unidade; os pedidos ficam ligados a ele; só o administrador da cooperativa agrega |

## PRD-22 · USSD (flag `ussd`)

| ID | Requisito | Prior. | Aceitação |
| --- | --- | --- | --- |
| PRD-22.1 | Menus USSD (1 Preços, 2 Alertas, 3 Registar colheita, 0 Sair) com respostas `CON`/`END` de no máximo 182 caracteres | F | Cada ecrã da máquina de estados é testado com ≤ 182 caracteres |
| PRD-22.2 | O registo de colheita por USSD cria uma `Harvest` com `source=ussd` | F | Depois de confirmar, existe a colheita com a quantidade indicada e origem USSD; repetir o pedido da mesma sessão não duplica |

