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
| 11 | GUI leve (estrutura funcional inicial) | Concluída |
| 12A | Descoberta ampla de unidades e relações systemd (observação inicial) | Concluída |
| 12B | Identidade da distribuição e capacidades | Concluída |
| 12C | Esquema, validação e importação de contratos (API inicial) | Concluída |
| 12D | Coletor privado e contrato de referência Garuda (12D2-P revisão de referência; pesquisa de promoção aberta) | Em andamento |
| 12E | Blindagem fundamental e de distribuição (núcleo e fronteira inicial) | Concluída (infraestrutura) |
| 12F | Blindagem dinâmica, dependências e consumidores (12F3-C composição conservadora) | Em revisão |
| 12G | Executor restrito, revalidação e integração CLI/GUI | Pendente |
| 12H | Integrações específicas de aplicativos | Pendente |
| 12I | Auditoria periódica upstream e propostas revisáveis | Pendente |
| 12J | Atualizações autenticadas de contratos, histórico e manutenção | Pendente |
| 13 | Instalador e desinstalador | Pendente |
| 14 | Auditoria e validação Linux real | Pendente |
| 15 | Primeira versão estável | Pendente |

## Próxima ação
Após CI e merge de 12F3-C, aprofundar evidências de estados e consumidores. Composição preserva união, origem, vínculos e lacunas das análises; não autoriza operações. Restart tem fase distinta, sem previsão de jobs efetivos; semântica completa do manager permanece pendente. Estados anotados, não usados para descartar riscos; contexto terminal separado de fases potenciais. Impacto potencial tipado disponível, sem simulação integral de transações ou garantia de ausência de consumidores. Núcleo fundamental 12E concluído como infraestrutura bloqueante, não certificação operacional. Pesquisa 12D e confiança, atualidade, cobertura semântica, integração final e testes reais continuam bloqueadores do executor. Revisão de contexto integrada a todos os caminhos guarded; CLI sem coleta de contexto permanece bloqueada. Relógio UTC local não autenticado. Política provisória de 30 dias, reconstrução de composição e cobertura atual implementadas em API pura. Autenticidade, relógio confiável e evidências reais ainda bloqueiam executor. Pesquisa 12D continua aberta. Auditoria de referências diretas e testes de não contorno implementados; não constituem sandbox nem certificação. Fronteira operacional bloqueante disponível e CLI de documentos integrada; simuladores hipotéticos separados, GUI sem executor. Baseline ampliado e veto observado por aliases disponíveis; confiança operacional permanece bloqueada. Classificador inicial produz ESSENTIAL por correspondência positiva ou UNKNOWN; nunca NONESSENTIAL. Veto integrado à fronteira operacional; autenticidade, atualidade das observações e cobertura semântica pendentes. Critérios e responsáveis em [REFERENCE_REVIEW.md](REFERENCE_REVIEW.md). Não promover candidatos nem iniciar executor enquanto bloqueadores persistirem. Listas root/desktop-common/desktop e profile.conf consultadas em revisão fixa, evidência normalizada separada das regras. Resolução integral ISO (live/Mhwd, condições e dependências) não comprovada. Camada comum e Dr460nized revisão 2. KDE candidato v3 revisão 2 inclui login alternativo e proteção XDG preventiva. Não repetir pesquisa web idêntica sem mudança de estratégia. Revisar lacunas antes de promoção; manter bloqueio se fontes indisponíveis. Não ativar candidatos. Esquema v3 representa proteção XDG; checagem inicial de cobertura obrigatória implementada; seleção persistente, autenticação, aplicação efetiva, proteção fundamental e grafo dinâmico pendentes. Coleta XDG e consulta seletiva de relações validadas em ensaio consentido; única advertência foi seleção deliberadamente parcial. Não publicar contagens, estados, relações particulares ou inventários. Confirmar definições públicas versionadas dos candidatos adicionais, perfis ISO e empacotamento. Leitor XDG limitado por arquivo, diretório e raízes; symlinks finais e arquivos especiais são desconhecidos. Ainda sem prazo global de filesystem. Coleta básica e filtro validados em ensaio real após 12D2-F, sem falhas registradas. Contrato oficial, validação abrangente das relações e integração XDG ainda pendentes. Continuar pesquisa de perfis ISO e arquivos de pacotes. Fontes e lacunas em [GARUDA_RESEARCH.md](GARUDA_RESEARCH.md). Composição 12D2-D validada em CI. Continuar pesquisa pública Garuda, lista positiva verificada, auditoria consentida e revisão do contrato candidato. BUILD_ID e evidência de pacote de configuração tratados separadamente; composição aditiva disponível na API, checagem inicial de camadas disponível, sem inferir variante pela presença de pacote. Coletor 12D1 validado em CI; filtro não certifica proveniência. Manual do coletor em [AUDIT.md](AUDIT.md). Não solicitar nem publicar inventário bruto; preparar seleção positiva, comparar com fontes públicas e revisar candidato antes de publicar. Caso o acesso ao Garuda esteja indisponível, registrar bloqueio da validação real e desenvolver apenas infraestrutura independente sem simular aprovação. Importação já possui API privada, interface de revisão humana e seleção persistente permanecem pendentes antes do lançamento. Formato e manual em [contracts/README.md](../contracts/README.md). Contratos válidos não conferem autorização. Identidade e capacidades observadas em [ENVIRONMENT.md](ENVIRONMENT.md). Grafo canônico consolidado, efeitos transitivos e consumidores permanecem obrigatórios em 12F antes de qualquer executor. Contrato das relações em [RELATIONS.md](RELATIONS.md). Contrato do inventário em [INVENTORY.md](INVENTORY.md). Seguir 12B–12H em PRs incrementais; 12G depende da validação das proteções anteriores e testes isolados. Etapa 12D depende de acesso consentido a uma instalação Garuda; enquanto indisponível, desenvolver coletor e fixtures sintéticas, sem declarar contrato real validado. A numeração original 01–15 foi preservada, subdividindo 12 para explicitar o trabalho adicional. Estrutura e três temas da etapa 11A validados. Antes da versão estável, completar coleta de dependências, edição segura de políticas, perfis multirrecurso, integração XDG e executor revalidado; não tratar interfaces de planos bloqueados como execução funcional. Nenhuma mutação de serviços até cumprir as condições de segurança. Contrato em [CLI.md](CLI.md). Direção cromática da GUI registrada em [GUI_DESIGN.md](GUI_DESIGN.md). Contrato em [DIAGNOSTICS.md](DIAGNOSTICS.md). Contrato em [METRICS.md](METRICS.md). Contrato em [PROFILES.md](PROFILES.md). Contrato de dependências em [GROUPS.md](GROUPS.md); coleta real e validação de relações indiretas continuam pendentes antes do executor. Cadastro local em [REGISTRY.md](REGISTRY.md). Contrato XDG em [XDG.md](XDG.md). O executor de mutações será introduzido somente após validação de cadastro, políticas e dependências. Contratos em [CORE.md](CORE.md) e [SYSTEMD.md](SYSTEMD.md); decisões tecnológicas em [DEVELOPMENT.md](DEVELOPMENT.md).

## Diagnóstico e perfis
Na etapa 09, incluir amostras sob demanda antes e depois de aplicar perfis: memória disponível, swap ocupada e atividade de swap, CPU ociosa e memória por serviço quando disponível. Distinguir métricas cumulativas de intervalares e registrar condições de comparação. Sem monitor residente ou envio de medições; dados permanecem locais.

## Blindagem obrigatória antes do executor
Implementar e validar [PROTECTION.md](PROTECTION.md) em etapa própria antes de qualquer mutação real: descoberta ampla somente leitura, proteção crítica independente de permissões, análise de efeitos indiretos e consumidores ativos, bloqueio por incerteza e revalidação. Não postergar essa entrega para depois do executor.

## Compatibilidade e contratos de distribuição
Garuda Linux é plataforma prioritária; demais distribuições não são presumidas compatíveis. Implementar descoberta de capacidades e contratos declarativos versionados conforme [DISTRIBUTION_CONTRACTS.md](DISTRIBUTION_CONTRACTS.md), com README separado de autoria/importação e validação, antes do executor real. Contratos externos apenas acrescentam proteção e conhecimento conservador; nunca concedem autorização. Validação Garuda real é requisito de lançamento.

## Critérios de lançamento
CI verde, contratos documentados, teste manual de operações suportadas em ambiente Linux controlado, autenticação validada, nenhuma alteração surpresa durante instalação, privacidade revisada e limitações documentadas.

## Manutenção sustentável
Conforme [MAINTENANCE.md](MAINTENANCE.md), versionamento independente e proveniência em 12D, divergências locais e invalidação de planos em 12F como bloqueadores do executor 12G. Política de atualidade conservadora antes do executor. 12I: workflow semanal e manual no GitHub, sem merge automático de proteção. 12J: atualizações oficiais opcionais, autenticadas e revisadas, histórico e recuperação segura. Ambas antes do lançamento. Sem monitor residente ou transmissão de dados particulares. A numeração 12I/12J amplia o roadmap; não representa trabalho já implementado.

## Identidade do produto
Central prioriza ecossistemas personalizados: serviços criados ou incorporados pelo usuário, projetos e automações (inclusive vibe coding), dependências compartilhadas e desempenho. Administração de serviços do sistema é complementar e sujeita à blindagem. Em 12E/12F, separar origem, escopo e criticidade, sem presumir segurança de recursos personalizados. Em 12H, priorizar agrupamento por projeto, integrações, consumidores e perfis de utilização; revisar navegação, cadastro e diagnóstico antes do lançamento para destacar esse fluxo. Não ampliar escopo para gerenciador de pacotes ou substituto de ferramentas da distribuição. Ver [ARCHITECTURE.md](ARCHITECTURE.md).

## Aprimoramentos de diagnóstico
Antes do lançamento, distinguir serviço oneshot de consumidor persistente, sem sugerir desativação apenas por estar habilitado. Investigar diagnóstico ZRAM somente leitura (capacidade lógica, dados originais/comprimidos, memória física alocada, overhead e atividade de swap); não confundir ocupação de swap comprimida com pressão de memória. Não alterar configuração de ZRAM. Sem medições particulares no repositório.

## Central Focus (expansão futura)
Proposta e continuidade em [FOCUS.md](FOCUS.md). Experimentos suspensos; revisar em 12H sem antecipar executor nem ampliar requisitos de lançamento sem decisão explícita. Monitor temporário opt-in é proposta futura, não alteração da política atual contra monitor residente.
