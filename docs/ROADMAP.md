# Roadmap e continuidade

Cada etapa deve ter PR próprio, revisão do diff, testes aplicáveis e registro de estado. Não avançar sobre falhas pendentes; atualizar este documento quando decisões mudarem. Não registrar inventários reais, logs pessoais ou dados de máquinas.

| Etapa | Entrega | Estado |
|---|---|---|
| 01 | Arquitetura, privacidade e contratos | Concluída |
| 02 | Estrutura, escolha de linguagem, testes simulados e CI | Concluída |
| 03 | Núcleo e planejamento de ações | Concluída |
| 04 | Adaptadores systemd usuário/sistema/socket (consulta) | Concluída |
| 05 | Adaptador XDG Autostart (consulta) | Concluída |
| 06 | Descoberta e cadastro local | Concluída |
| 07 | Dependências e ações agrupadas | Concluída |
| 08 | Perfis e snapshots (persistência privada) | Concluída |
| 09 | Diagnósticos, memória e logs | Concluída |
| 10 | CLI (consultas e documentos) | Concluída |
| 11 | GUI leve (11C perfis e snapshots) | Em revisão |
| 12 | Integrações específicas de aplicativos | Pendente |
| 13 | Instalador e desinstalador | Pendente |
| 14 | Auditoria e validação Linux real | Pendente |
| 15 | Primeira versão estável | Pendente |

## Próxima ação
Após CI de núcleo e GUI verdes, revisão e merge da etapa 11C, iniciar 11D: diagnósticos pela GUI. Depois explicitar subetapas de descoberta, contratos e blindagem antes do executor. Estrutura e três temas da etapa 11A validados. Antes da versão estável, completar coleta de dependências, edição segura de políticas, perfis multirrecurso, integração XDG e executor revalidado; não tratar interfaces de planos bloqueados como execução funcional. Nenhuma mutação de serviços até cumprir as condições de segurança. Contrato em [CLI.md](CLI.md). Direção cromática da GUI registrada em [GUI_DESIGN.md](GUI_DESIGN.md). Contrato em [DIAGNOSTICS.md](DIAGNOSTICS.md). Contrato em [METRICS.md](METRICS.md). Contrato em [PROFILES.md](PROFILES.md). Contrato de dependências em [GROUPS.md](GROUPS.md); coleta real e validação de relações indiretas continuam pendentes antes do executor. Cadastro local em [REGISTRY.md](REGISTRY.md). Contrato XDG em [XDG.md](XDG.md). O executor de mutações será introduzido somente após validação de cadastro, políticas e dependências. Contratos em [CORE.md](CORE.md) e [SYSTEMD.md](SYSTEMD.md); decisões tecnológicas em [DEVELOPMENT.md](DEVELOPMENT.md).

## Diagnóstico e perfis
Na etapa 09, incluir amostras sob demanda antes e depois de aplicar perfis: memória disponível, swap ocupada e atividade de swap, CPU ociosa e memória por serviço quando disponível. Distinguir métricas cumulativas de intervalares e registrar condições de comparação. Sem monitor residente ou envio de medições; dados permanecem locais.

## Blindagem obrigatória antes do executor
Implementar e validar [PROTECTION.md](PROTECTION.md) em etapa própria antes de qualquer mutação real: descoberta ampla somente leitura, proteção crítica independente de permissões, análise de efeitos indiretos e consumidores ativos, bloqueio por incerteza e revalidação. Não postergar essa entrega para depois do executor.

## Compatibilidade e contratos de distribuição
Garuda Linux é plataforma prioritária; demais distribuições não são presumidas compatíveis. Implementar descoberta de capacidades e contratos declarativos versionados conforme [DISTRIBUTION_CONTRACTS.md](DISTRIBUTION_CONTRACTS.md), com README separado de autoria/importação e validação, antes do executor real. Contratos externos apenas acrescentam proteção e conhecimento conservador; nunca concedem autorização. Validação Garuda real é requisito de lançamento.

## Critérios de lançamento
CI verde, contratos documentados, teste manual de operações suportadas em ambiente Linux controlado, autenticação validada, nenhuma alteração surpresa durante instalação, privacidade revisada e limitações documentadas.
