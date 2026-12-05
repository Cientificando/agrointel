# Progresso da construção (F1 a F3)

Registo vivo da execução do `CLAUDE.md`. Atualizado no fim de cada incremento.
Para retomar uma sessão interrompida: `continua a partir do docs/PROGRESS.md` (último "Feito" + `git log`).

## Ambiente verificado (05-12-2026)

| Ferramenta | Resultado |
| --- | --- |
| git | 2.55.0.windows.3 |
| Python | 3.12.0 (`.venv`) |
| Docker | CLI 29.6.2 instalado; daemon **não está a correr** → testes só em SQLite |
| Flutter | 3.47.0 estável (Dart 3.13.0) |
| Redis | **não instalado** → Celery em modo eager |
| PostgreSQL (`psql`) | **não instalado** |
| Identidade git | Diano C. Budimbo Já · email confirmado |

## Linha de base (antes da F1)

Ruff, formatação, mypy, migrações e OpenAPI verdes; pytest: 60 testes, cobertura 93,03%.

## Incrementos

| Incremento | Estado | Requisitos | Commit |
| --- | --- | --- | --- |
| F1.0 · Feature flags, eventos e Celery | Feito | PRD-08.6, PRD-08.7 |  3b5a62d |
| F1.1 · Mensagens e notificações | Feito | PRD-14.1–14.3, PRD-04.5 |  16edaf3 |
| F1.2 · Clima e alertas | Feito | PRD-05.1–05.4 |  66c18bd |
| F1.3 · Municípios | Feito | PRD-02.4 |  27de7ed |
| F1.4 · Sincronização offline | Feito | PRD-03.8, PRD-15.1–15.4 |  c3b6e56 |
| F1.5 · OTP e exportação de dados | Feito | PRD-01.4, PRD-01.7 |  5d00a50, b21932a |
| F1.6 · Assistente agronómico | Feito | PRD-13.1–13.4 |  92bbbf5 |
| F1.7 · Serviço de IA | Feito | PRD-04.7, PRD-04.8 |  cca0c54 |
| F1.8 · Web do produtor e da equipa | Feito | PRD-16.1–16.3 |  2c35391 |
| F1.9 · Bot WhatsApp | Feito | PRD-17.1–17.3 |  8b70dc2 |
| F1.10 · App Flutter do produtor | Feito | PRD-18.1–18.3 |  659b768 |
| F2.1 · Encomendas completas e reputação | Feito | PRD-07.5, 07.7, 07.8 |  5bc62e5 |
| F2.2 · Pagamentos | Feito | PRD-09.1–09.3, PRD-07.6 |  990e770 |
| F2.3 · Rastreabilidade | Feito | PRD-10.1, 10.2 |  de46f39 |
| F2.4 · Planos Pro e Business | Feito | PRD-11.1, 11.2 |  601b00e |
| F2.5 · Preços das transações | Feito | PRD-06.3 |  8cb07fd |
| F2.6 · Painéis | Feito | PRD-12.1, 12.2 |  68e6c0a |
| F3.1 · Score agrícola | Feito | PRD-19.1–19.4 |  0bbc2d0 |
| F3.2 · Pedidos de crédito | Feito | PRD-19.5 |  9dd1e25 |
| F3.3 · Seguro paramétrico de clima | Feito | PRD-20.1 |  e90b4fc |
| F3.4 · Logística | Feito | PRD-21.1, 21.2 |  f60adee |
| F3.5 · Compras agregadas de insumos | Feito | PRD-21.3 |  40d6767 |
| F3.6 · USSD | Feito | PRD-22.1, 22.2 |  85a2b16 |
| F3.7 · Internacionalização | Feito (parcial) | PRD-08.8 |  3bd764e |
| F3.8 · Produção | Feito | PRD-08.9, 08.10 |  736e41b |

Estados: Por fazer · Em curso · Feito · Bloqueado.

## Extras

| Item | Commit |
| --- | --- |
| `seed_demo` (CLAUDE.md §9) | ed5bd07 |
| Documentação final v1.1, README, CHANGELOG 1.0.0 | (este commit) |

## Notas e pendências

- **F1.5:** o commit `5d00a50` entrou com o portão `ruff format` a falhar num ficheiro de settings; `b21932a` repôs todos os portões verdes (sem reescrever o histórico).
- **F3.1:** o commit `0bbc2d0` foi criado pela sessão anterior à retoma desta sessão.
- **F3.7 (parcial):** o GNU gettext (`xgettext`, `msgmerge`) não está instalado nesta máquina e a instalação automática dos binários foi recusada pelo controlo de segurança do Claude Code. Falta gerar `locale/pt_PT/LC_MESSAGES/django.po` com `python manage.py makemessages -l pt_PT` e fazer commit; o teste `test_makemessages_finds_no_new_strings_prd_08_8` fica ignorado até lá (o CI já instala o gettext). A auditoria dos templates (nenhum texto fora de `translate`) corre e passa.
- **PostgreSQL:** os testes só correram em SQLite; o Docker Desktop está instalado mas parado (o CI corre-os em PostgreSQL 16).
- **Windows com acentos no caminho:** `flutter analyze` e `build_runner` (AOT) falham com caminhos não-ASCII; ver `mobile/LEIA-ME.md` (`subst` e `--force-jit`).
- Conteúdo que não foi inventado e tem de ser fornecido: lista oficial de municípios (`data/LEIA-ME.md`), tratamentos validados por agrónomo, base de conhecimento do assistente, protocolo da Multicaixa Express, preços dos planos, traduções das línguas nacionais e o modelo de IA treinado.
