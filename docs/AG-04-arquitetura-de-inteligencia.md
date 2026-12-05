---
code: AG-04
title: Arquitetura de Inteligência
subtitle: Diagnóstico por imagem, assistente agronómico e alertas
version: 1.0
---

# AG-04 · Arquitetura de Inteligência

A inteligência da AgroIntel tem três componentes: diagnóstico por imagem, assistente agronómico e motor de alertas. A regra que os governa é sempre a mesma: a IA sugere, o técnico confirma quando há incerteza ou risco.

## 1. Diagnóstico por imagem

| Aspeto | Decisão |
| --- | --- |
| Modelo | Rede convolucional leve (EfficientNet-B0 ou MobileNetV3), afinada por transferência de aprendizagem |
| Âmbito inicial | Milho, feijão e tomate; pragas prioritárias: lagarta-do-cartucho (*Spodoptera frugiperda*), *Tuta absoluta*, mosca-da-fruta, ferrugem e míldio, mais a classe "planta saudável" |
| Dados | Conjuntos públicos (ex.: PlantVillage) para pré-treino + fotografias reais angolanas recolhidas por agentes e validadas por técnicos |
| Saída | Código da praga + confiança (0–1) + versão do modelo |
| Limiar | 0,70 por omissão (`DIAGNOSIS_REVIEW_THRESHOLD`), ajustado por cultura com dados de validação |
| Serviço | FastAPI separado, `POST /predict` (multipart); versão TFLite embutida na app para uso offline |
| Contrato no Django | Porta `Classifier` (Protocol); implementações `HeuristicStubClassifier` (desenvolvimento) e `RemoteHTTPClassifier` |

**Implementação (F1.7, ADR-014).** `services/ai` (FastAPI) com `POST /predict` → `{pest_code, confidence, model_version}` e `GET /health`; token partilhado no cabeçalho; imagem validada por conteúdo e tamanho (≤ 8 MB). O `RemoteHTTPClassifier` do Django envia o token. O treino corre no Google Colab a partir de `training/`; nenhuma métrica é declarada antes da validação com fotografias angolanas.

### Política de decisão

1. Confiança ≥ limiar **e** praga existe no catálogo → resultado automático com tratamentos validados.
2. Caso contrário → estado "a aguardar técnico"; o produtor recebe confirmação de receção e prazo.
3. Tratamento químico → mostrado sempre com cuidados de segurança, dose da ficha técnica e equipamento de proteção.
4. Falha do serviço de IA → nunca bloqueia o produtor; o caso vai para a fila do técnico.

### Ciclo de melhoria

Cada revisão do técnico (confirmado / corrigido) gera um exemplo rotulado. Retreino trimestral; um modelo novo só entra em produção se superar o atual no conjunto de validação angolano (precisão por classe e taxa de falsos negativos nas pragas críticas).

## 2. Assistente agronómico

| Aspeto | Decisão |
| --- | --- |
| Arquitetura | RAG: pergunta → pesquisa semântica (pgvector) → LLM responde só com base nos documentos recuperados |
| Base de conhecimento | Fichas técnicas validadas (IDA, FAO, universidades angolanas), catálogo de pragas e tratamentos, calendário agrícola por província |
| Contexto do produtor | Culturas em curso, província, histórico de diagnósticos (com o consentimento implícito do próprio utilizador) |
| Língua | Português; umbundu e kimbundu na fase 3, com validação por falantes nativos |
| Citações | Cada resposta indica a fonte; sem fonte, o assistente diz que não sabe e sugere contacto com técnico |
| Limites | Não prescreve doses fora das fichas validadas; não responde a temas fora da agricultura |

**Implementação (F1.6, ADR-013).** A base começa vazia: os documentos entram com `python manage.py ingest_knowledge <pasta>` (`.md`, `.txt`, `.pdf`) em estado de rascunho e só são usados depois de validados no painel, com o nome do técnico validador. O assistente responde apenas com base nos excertos recuperados, em português, cita as fontes, recusa temas fora da agricultura e, sem excertos relevantes, diz que não tem fonte validada e sugere contactar um técnico. Limite: 30 perguntas por hora por utilizador.

## 3. Motor de alertas

Alertas determinísticos, por regras explícitas e auditáveis — não por modelo opaco.

| Regra (exemplo) | Condição | Mensagem |
| --- | --- | --- |
| Não pulverizar | Chuva prevista > 5 mm nas próximas 24 h | "Evite pulverizar amanhã: chuva prevista." |
| Stress térmico | Temperatura máx. > 35 °C durante 3 dias | Rega e sombreamento para hortícolas |
| Risco de fungos | Humidade > 85% e 18–28 °C durante 48 h | Vigiar míldio no tomate |
| Pressão de praga | ≥ 5 diagnósticos confirmados da mesma praga no município em 7 dias | Alerta de praga ativa na zona |

Fonte meteorológica inicial: Open-Meteo (gratuita, sem chave). Cada alerta guarda a regra e os dados que o originaram.

**Implementação (F1.2).** As regras vivem em `AlertRule` (configuráveis no painel; as quatro acima são carregadas por migração). A previsão é obtida pelas coordenadas da exploração, arredondadas a 0,1°, e fica em cache 1 hora. A tarefa periódica corre de 6 em 6 horas e só avalia explorações com campanha ativa e coordenadas; uma exploração sem coordenadas não recebe alertas meteorológicos e a interface pede "adicione a localização". A pressão de praga conta os diagnósticos revistos por técnico (evento `DiagnosisConfirmed`/`DiagnosisCorrected`) por município. Os alertas saem pelo evento `AlertRaised` para o módulo de mensagens.

**Seguro paramétrico (F3.3).** A mesma fonte meteorológica fornece a chuva diária observada (arquivo do Open-Meteo). O gatilho é uma regra explícita: chuva acumulada na janela da apólice abaixo de `chuva de referência × (1 − défice/100)`. Os parâmetros são do produto definido pelo parceiro segurador; a AgroIntel só verifica o gatilho e cria o pedido de indemnização, que o parceiro decide.

## 4. Avaliação e métricas

| Métrica | Objetivo no piloto |
| --- | --- |
| Precisão top-1 do diagnóstico (validação angolana) | ≥ 80% nas classes prioritárias |
| Falsos negativos em pragas críticas | ≤ 10% |
| Diagnósticos automáticos confirmados por técnico (amostra) | ≥ 90% |
| Respostas do assistente com fonte citada | 100% |
| Tempo médio de revisão humana | < 24 h |

## 5. Responsabilidade e ética

- Nenhuma recomendação química sem ficha validada por técnico identificado.
- As fotografias são usadas para treino apenas com aceitação dos termos pelo produtor; podem ser excluídas a pedido.
- Patrocínios de fornecedores nunca alteram o diagnóstico nem a ordem dos tratamentos; qualquer produto patrocinado é identificado como tal.
