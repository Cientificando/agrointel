---
code: AG-05
title: Segurança, Dados & Governação
subtitle: Propriedade dos dados, consentimento, acessos e proteção
version: 1.0
---

# AG-05 · Segurança, Dados & Governação

Os dados da exploração pertencem ao produtor. A AgroIntel guarda-os, protege-os e só os partilha com quem o produtor autorizar, para um fim concreto e de forma revogável.

## 1. Enquadramento legal

A plataforma cumpre a legislação angolana de proteção de dados pessoais (Lei n.º 22/11, de 17 de junho) e as orientações da Agência de Proteção de Dados (APD). Antes do lançamento público, a conformidade é revista por um jurista, incluindo a eventual notificação/autorização do tratamento junto da APD.

## 2. Classificação dos dados

| Classe | Exemplos | Proteção |
| --- | --- | --- |
| Pessoais | Nome, telefone, email, província | Acesso restrito ao próprio, equipa autorizada; nunca públicos |
| Produção | Parcelas, campanhas, custos, colheitas | Privados por omissão; partilha só com consentimento |
| Imagens | Fotografias de diagnóstico | Privadas; treino só com aceitação dos termos |
| Comerciais públicos | Anúncios ativos, nome de exibição do vendedor | Visíveis no marketplace |
| Agregados | Produção e pragas por província | Anonimizados, sem grupos com menos de 10 produtores |

## 3. Consentimento

- Registo `Consent` por âmbito: crédito, seguro, rastreabilidade para comprador, investigação.
- Cada consentimento identifica o parceiro, a data e permite revogação imediata.
- O acesso de um parceiro verifica um consentimento ativo em cada pedido, não apenas no momento da criação.
- O produtor vê a lista de quem tem acesso aos seus dados e o histórico de acessos.

## 4. Perfis e permissões

| Perfil | Pode | Não pode |
| --- | --- | --- |
| Agricultor / cooperativa | Gerir as suas explorações, campanhas, anúncios de produto e procura (cooperativa) | Ver dados de outros produtores |
| Comprador | Publicar procura, fazer propostas, ver encomendas próprias | Ver o caderno de campo de produtores sem consentimento |
| Fornecedor | Publicar insumos, responder a procura | Aceder a diagnósticos de produtores |
| Agente de campo | Registar produtores e campanhas atribuídos | Editar após confirmação do produtor |
| Técnico agrónomo | Rever diagnósticos, validar tratamentos | Alterar dados de produção |
| Instituição financeira | Ler score e histórico com consentimento ativo | Ler dados sem consentimento |
| Equipa (staff) | Administração e suporte, com registo de acessos | Exportar dados pessoais sem justificação registada |

Tipos de conta técnicos (agente, agrónomo, instituição financeira) não são de autorregisto: são criados e verificados pela equipa.

## 5. Segurança técnica

| Área | Medida |
| --- | --- |
| Transporte | HTTPS obrigatório (HSTS); cookies `Secure` |
| Autenticação | JWT de curta duração com rotação; OTP por SMS no registo e recuperação (fase 1) |
| Palavras-passe | Validadores do Django; hashing Argon2 em produção |
| Autorização | Filtragem por dono em todos os querysets; testes de acesso cruzado obrigatórios |
| Segredos | Variáveis de ambiente; nunca no repositório; `.env` no `.gitignore` |
| Ficheiros | Validação de tipo e tamanho (≤ 8 MB); armazenamento privado com URLs assinadas |
| Limites | Rate limiting: 60 pedidos/min anónimos, 600/min autenticados |
| Auditoria | Registo de acessos a dados pessoais e de alterações administrativas |
| Dependências | Atualizações de segurança semanais (Dependabot); `pip-audit` no CI |
| Backups | Diários, cifrados, restauro testado mensalmente |

## 6. Retenção e direitos do titular

- O produtor pode exportar os seus dados (JSON/CSV) e pedir a eliminação da conta. A exportação (F1.5) é gerada numa tarefa assíncrona, guardada em armazenamento privado (fora de `media/`) e descarregada por um URL assinado que expira em 24 horas.
- O código OTP nunca é guardado em claro: fica só o seu HMAC, e a mensagem SMS não é gravada nas notificações.
- Na eliminação, os dados pessoais são apagados em 30 dias; registos comerciais exigidos por lei são mantidos de forma pseudonimizada.
- Logs técnicos: retenção de 90 dias.

## 7. Resposta a incidentes

Deteção → contenção em 4 h → avaliação de impacto → notificação aos titulares afetados e à APD quando aplicável → relatório pós-incidente com ações corretivas registadas como ADR quando mudam a arquitetura.
