# Roadmap e continuidade

Cada etapa deve ter PR próprio, revisão do diff, testes aplicáveis e registro de estado. Não avançar sobre falhas pendentes; atualizar este documento quando decisões mudarem. Não registrar inventários reais, logs pessoais ou dados de máquinas.

| Etapa | Entrega | Estado |
|---|---|---|
| 01 | Arquitetura, privacidade e contratos | Concluída |
| 02 | Estrutura, escolha de linguagem, testes simulados e CI | Concluída |
| 03 | Núcleo e planejamento de ações | Em revisão |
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
Após CI verde, revisão e merge da etapa 03, iniciar etapa 04: observação systemd por adaptador injetável, com testes simulados e sem mutações reais até validação das políticas e dependências. Contratos em [CORE.md](CORE.md); decisões tecnológicas em [DEVELOPMENT.md](DEVELOPMENT.md).

## Critérios de lançamento
CI verde, contratos documentados, teste manual de operações suportadas em ambiente Linux controlado, autenticação validada, nenhuma alteração surpresa durante instalação, privacidade revisada e limitações documentadas.
