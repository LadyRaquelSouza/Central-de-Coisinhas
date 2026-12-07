# Roadmap e continuidade

Cada etapa deve ter PR próprio, revisão do diff, testes aplicáveis e registro de estado. Não avançar sobre falhas pendentes; atualizar este documento quando decisões mudarem. Não registrar inventários reais, logs pessoais ou dados de máquinas.

| Etapa | Entrega | Estado |
|---|---|---|
| 01 | Arquitetura, privacidade e contratos | Em revisão |
| 02 | Estrutura, escolha de linguagem, testes simulados e CI | Pendente |
| 03 | Núcleo e planejamento de ações | Pendente |
| 04 | Adaptadores systemd usuário/sistema/socket | Pendente |
| 05 | Adaptador XDG Autostart | Pendente |
| 06 | Descoberta e cadastro local | Pendente |
| 07 | Dependências e ações agrupadas | Pendente |
| 08 | Perfis e snapshots | Pendente |
| 09 | Diagnósticos, memória e logs | Pendente |
| 10 | CLI | Pendente |
| 11 | GUI leve | Pendente |
| 12 | Integrações específicas de aplicativos | Pendente |
| 13 | Instalador e desinstalador | Pendente |
| 14 | Auditoria e validação Linux real | Pendente |
| 15 | Primeira versão estável | Pendente |

## Próxima ação
Após aprovação e merge da etapa 01, iniciar etapa 02. Selecionar linguagem mediante simplicidade, segurança, disponibilidade em Linux e testabilidade; implementar somente infraestrutura e testes sem mutações reais.

## Critérios de lançamento
CI verde, contratos documentados, teste manual de operações suportadas em ambiente Linux controlado, autenticação validada, nenhuma alteração surpresa durante instalação, privacidade revisada e limitações documentadas.
