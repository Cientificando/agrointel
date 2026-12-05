---
code: AG-06
title: Frontend, Mobile & Design System
subtitle: Interfaces para o campo, o escritório e o telemóvel básico
version: 1.1
---

# AG-06 · Frontend, Mobile & Design System

A interface da AgroIntel é desenhada primeiro para um produtor com um telemóvel Android de gama baixa, rede intermitente e pouco tempo. Se funcionar aí, funciona em qualquer lado.

## 1. Princípios de interface

1. **Uma tarefa por ecrã.** Ações principais visíveis sem deslizar.
2. **Ícone + palavra.** Nunca só ícone; textos curtos em português simples.
3. **Alvos grandes.** Mínimo 48 × 48 dp; uso com uma mão e luvas.
4. **Legível ao sol.** Contraste WCAG AA no mínimo (4,5:1 no texto); modo claro por omissão.
5. **Offline visível.** O estado de sincronização está sempre à vista ("Guardado no telemóvel" / "Sincronizado").
6. **Números claros.** Kz, kg e ha sempre com unidade; separador de milhares com espaço (1 250 kg).
7. **Sem enfeites.** Sem ilustrações decorativas nem imagens com aspeto artificial; fotografias reais do campo.

## 2. Superfícies

| Superfície | Tecnologia | Público | Prioridade |
| --- | --- | --- | --- |
| App do produtor | Flutter + Drift (base local), offline-first | Produtores com smartphone | Fase 1 |
| Web | Django templates + HTMX, componentes do Design System | Compradores, fornecedores, cooperativas | Fase 1–2 |
| Painel interno | Django Admin personalizado | Equipa, técnicos | Fase 0 |
| WhatsApp | Mensagens com botões e listas interativas | Todos | Fase 1 |
| USSD | Menus numéricos (`*XXX#`) | Produtores sem smartphone | Fase 3 |

## 3. Navegação da app do produtor

Barra inferior com cinco destinos: **Início** (alertas e tarefas do dia), **Campo** (explorações e campanhas), **Diagnóstico** (câmara), **Mercado** (preços e anúncios), **Conta**. O botão de câmara é o elemento de maior destaque visual.

## 4. Design System — fundamentos

| Token | Valor |
| --- | --- |
| Cor primária | Terra Noite `#0B1D2E` |
| Cor de ação | Broto `#2E9D5B` (texto branco) |
| Destaque pontual | Colheita `#E0A43A` (nunca em texto pequeno sobre branco) |
| Fundo | Papel `#F8FAFB`; superfícies brancas |
| Texto | Tinta `#0E1116`; secundário Cinza 600 `#4A5563` |
| Estados | Sucesso Broto; Atenção Colheita; Crítico `#C8443A` |
| Tipografia | Inter (interface), Inter Display (títulos), JetBrains Mono (dados) |
| Escala tipográfica | 12 · 14 · 16 (base) · 20 · 24 · 32 · 40 |
| Espaçamento | Grelha de 4: 4 · 8 · 12 · 16 · 24 · 32 · 48 · 64 |
| Raios | 6 (campos) · 10 (botões, cartões) · 14 (folhas, símbolo) |
| Elevação | Bordas de 1 px `#D5DAE0` em vez de sombras; uma sombra suave só em folhas modais |

## 5. Componentes base

| Componente | Variantes | Regra |
| --- | --- | --- |
| Botão | Primário (Broto), Secundário (contorno Terra Noite), Texto, Perigo | Um só primário por ecrã |
| Campo | Texto, número com unidade, data, seleção | Etiqueta sempre visível, erro abaixo em português claro |
| Cartão de campanha | Cultura, parcela, estado, próxima tarefa | Estado com cor + palavra |
| Etiqueta de estado | Planeada, Em curso, Colhida, Perdida, A aguardar técnico | Nunca só cor |
| Alerta | Informação, Atenção, Crítico | Ícone + ação concreta ("Não pulverize amanhã") |
| Cartão de anúncio | Foto, título, quantidade, preço/unidade, província | Preço em Kz com unidade |
| Indicador de sincronização | Guardado localmente, A sincronizar, Sincronizado, Erro | Sempre visível na barra superior |

### App Flutter (F1.10)

`mobile/`: Flutter estável com `flutter_riverpod`, `go_router`, `dio`, `drift` (SQLite local), `image_picker` e `flutter_image_compress`; tokens AG-08 no tema e Inter embutida. Cada escrita vai para a base local e para a fila de operações; o motor de sincronização fala com `/api/v1/sync`. URL da API por `--dart-define=API_URL=...`; JWT em `flutter_secure_storage`.

### USSD (F3.6, ADR-017)

Menu principal: 1 Preços, 2 Alertas, 3 Registar colheita, 0 Sair. Cada ecrã tem no máximo 182 caracteres. A colheita registada por USSD fica com origem `ussd`.

### Bot WhatsApp (F1.9)

Webhook `POST /webhooks/whatsapp/` (verificação `GET` com `hub.challenge`; assinatura `X-Hub-Signature-256`). O utilizador é identificado pelo telefone. Comandos em texto: `PRECO <cultura>` (resumo dos últimos 30 dias na província do utilizador), `ALERTAS`, `AJUDA`; uma fotografia enviada cria um diagnóstico. Um número desconhecido recebe a instrução de registo.

### Implementação web (F1.8)

Django templates + HTMX 2 (alojado em `static/vendor/`), fonte Inter alojada em `static/fonts/` (sem CDN), tokens do AG-08 em `static/brand/tokens.css` e componentes em `templates/components/` (botão, campo, cartão de campanha, etiqueta de estado, alerta, cartão de anúncio, indicador de estado). Ecrãs: entrar, registar e OTP; início; explorações → parcelas → campanhas; diagnóstico e fila do técnico; mercado (feed com filtros, anúncio, propostas, encomendas); preços; assistente; notificações; conta, consentimentos e exportação. A navegação depende do perfil (AG-05 §4). Os números usam espaço como separador de milhares e vírgula decimal (filtro `num`).

## 6. Acessibilidade e língua

- Textos revistos para nível de leitura básico; termos do glossário AG-01.
- Suporte a leitores de ecrã (rótulos semânticos em Flutter e ARIA na web).
- Tamanho de letra do sistema respeitado até 200%.
- Preparado para tradução (i18n) desde o início: nenhuma cadeia de texto no código.
- Implementação (F3.7): gettext ativo com `pt-pt` como língua de origem; `umb` (Umbundu), `kmb` (Kimbundu) e `kg` (Kikongo) têm ficheiros `.po` vazios em `locale/`, à espera de tradução validada por falantes nativos. As mensagens de `DomainError` são extraídas pelo `makemessages` do projeto (palavras-chave `DomainError` e `RateLimited`) e traduzidas na fronteira (API e web).

## 7. Desempenho

- App instalada < 25 MB; arranque frio < 3 s em Android de gama baixa.
- Imagens comprimidas no cliente antes do envio (≤ 1280 px, JPEG 80%).
- Web: primeira renderização útil < 2,5 s em 3G; sem frameworks pesados no cliente.
