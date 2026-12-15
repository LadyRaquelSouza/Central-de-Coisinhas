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
| 12F | Blindagem dinâmica, dependências e consumidores (12F6-E3 consulta CLI) | Em revisão |
| 12G | Executor restrito, revalidação e integração CLI/GUI | Pendente |
| 12H | Integrações específicas de aplicativos | Pendente |
| 12I | Auditoria periódica upstream e propostas revisáveis | Pendente |
| 12J | Atualizações autenticadas de contratos, histórico e manutenção | Pendente |
| 13 | Instalador e desinstalador | Pendente |
| 14 | Auditoria e validação Linux real | Pendente |
| 15 | Primeira versão estável | Pendente |

## Próxima ação
Após CI e merge de 12F6-E3, integrar consulta explícita somente leitura à GUI, seguida de revisão do Marco I. Diagnósticos de inspeção vinculados à fronteira bloqueante. Orquestração local explícita disponível com orçamento cooperativo. Cobertura descritiva por fonte disponível. Intervalos cgroup preservados e verificados na projeção. Matriz e sequência em [OPERATIONAL_BLOCKERS.md](OPERATIONAL_BLOCKERS.md). Executor permanece bloqueado. Fronteira guarded recebe contexto dinâmico apenas como restrição descritiva; validação real e confiança pendentes. Impacto e contexto de comunicação compostos sem alterar dependências. Projeção por alvo disponível na referência original da revisão. Consolidação tipada disponível, sem inferência de consumo. Correlação contextual D-Bus/unidades disponível, preservando intervalos e escopos. Associação candidata por PID e identidade disponível, sem prova de domínio ou consumo. Observação limitada de proprietários D-Bus disponível, sem prova de continuidade ou consumo. Coleta limitada de contexto D-Bus disponível; validação real pendente. Modelo puro de contexto D-Bus disponível, sem prova de comunicação. Revisão de pares UNIX recíprocos disponível, sem prova de consumo. Correlação estruturada disponível, sem prova de consumo. Transporte limitado no namespace corrente disponível; validação real pendente. Correlação UNIX por inode disponível apenas como candidata não autenticada. Tabelas UNIX limitadas disponíveis, sem caminhos retidos; limites de registros não autenticados. Candidatos a pares TCP recíprocos disponíveis, com ambiguidades e limites explícitos, sem prova de direção de consumo. Correlação integrada por inode, identidade, indícios de namespace e intervalo disponível, sem prova de propriedade ou consumo. Tabelas TCP IPv4/IPv6 e indícios de namespace disponíveis, sem atribuição de propriedade; Pares UNIX estruturados e D-Bus pendentes. Descritores observados não comprovam pares, tráfego ou consumo. Correlação contextual com ControlGroup disponível, sem inferir propriedade ou consumo. Coleta contextual v2 limitada disponível; namespace e continuidade não comprovados. Identificação local por PID/starttime em duas leituras disponível como indício, sem prova de boot, namespace ou continuidade. Contexto direto de consumidores declarados disponível, sem fabricar atualidade ou inferir uso efetivo. Modelo de alegações e cobertura incompleta disponível; não inferir uso efetivo de dependência declarada nem ausência a partir de falta de observações. Integração descritiva de coleta, revisão e impacto disponível, sem autorização. Coletor explícito e limitado verifica identidade e aliases, com intervalos monotônicos locais; validação real pendente. Revisão pura de evidências e janela provisória de 30 segundos disponíveis, sem autenticação ou garantia de atualidade. Composição preserva união, origem, vínculos e lacunas das análises; não autoriza operações. Restart tem fase distinta, sem previsão de jobs efetivos; semântica completa do manager permanece pendente. Estados anotados, não usados para descartar riscos; contexto terminal separado de fases potenciais. Impacto potencial tipado disponível, sem simulação integral de transações ou garantia de ausência de consumidores. Núcleo fundamental 12E concluído como infraestrutura bloqueante, não certificação operacional. Pesquisa 12D e confiança, atualidade, cobertura semântica, integração final e testes reais continuam bloqueadores do executor. Revisão de contexto integrada a todos os caminhos guarded; CLI sem coleta de contexto permanece bloqueada. Relógio UTC local não autenticado. Política provisória de 30 dias, reconstrução de composição e cobertura atual implementadas em API pura. Autenticidade, relógio confiável e evidências reais ainda bloqueiam executor. Pesquisa 12D continua aberta. Auditoria de referências diretas e testes de não contorno implementados; não constituem sandbox nem certificação. Fronteira operacional bloqueante disponível e CLI de documentos integrada; simuladores hipotéticos separados, GUI sem executor. Baseline ampliado e veto observado por aliases disponíveis; confiança operacional permanece bloqueada. Classificador inicial produz ESSENTIAL por correspondência positiva ou UNKNOWN; nunca NONESSENTIAL. Veto integrado à fronteira operacional; autenticidade, atualidade das observações e cobertura semântica pendentes. Critérios e responsáveis em [REFERENCE_REVIEW.md](REFERENCE_REVIEW.md). Não promover candidatos nem iniciar executor enquanto bloqueadores persistirem. Listas root/desktop-common/desktop e profile.conf consultadas em revisão fixa, evidência normalizada separada das regras. Resolução integral ISO (live/Mhwd, condições e dependências) não comprovada. Camada comum e Dr460nized revisão 2. KDE candidato v3 revisão 2 inclui login alternativo e proteção XDG preventiva. Não repetir pesquisa web idêntica sem mudança de estratégia. Revisar lacunas antes de promoção; manter bloqueio se fontes indisponíveis. Não ativar candidatos. Esquema v3 representa proteção XDG; checagem inicial de cobertura obrigatória implementada; seleção persistente, autenticação, aplicação efetiva, proteção fundamental e grafo dinâmico pendentes. Coleta XDG e consulta seletiva de relações validadas em ensaio consentido; única advertência foi seleção deliberadamente parcial. Não publicar contagens, estados, relações particulares ou inventários. Confirmar definições públicas versionadas dos candidatos adicionais, perfis ISO e empacotamento. Leitor XDG limitado por arquivo, diretório e raízes; symlinks finais e arquivos especiais são desconhecidos. Ainda sem prazo global de filesystem. Coleta básica e filtro validados em ensaio real após 12D2-F, sem falhas registradas. Contrato oficial, validação abrangente das relações e integração XDG ainda pendentes. Continuar pesquisa de perfis ISO e arquivos de pacotes. Fontes e lacunas em [GARUDA_RESEARCH.md](GARUDA_RESEARCH.md). Composição 12D2-D validada em CI. Continuar pesquisa pública Garuda, lista positiva verificada, auditoria consentida e revisão do contrato candidato. BUILD_ID e evidência de pacote de configuração tratados separadamente; composição aditiva disponível na API, checagem inicial de camadas disponível, sem inferir variante pela presença de pacote. Coletor 12D1 validado em CI; filtro não certifica proveniência. Manual do coletor em [AUDIT.md](AUDIT.md). Não solicitar nem publicar inventário bruto; preparar seleção positiva, comparar com fontes públicas e revisar candidato antes de publicar. Caso o acesso ao Garuda esteja indisponível, registrar bloqueio da validação real e desenvolver apenas infraestrutura independente sem simular aprovação. Importação já possui API privada, interface de revisão humana e seleção persistente permanecem pendentes antes do lançamento. Formato e manual em [contracts/README.md](../contracts/README.md). Contratos válidos não conferem autorização. Identidade e capacidades observadas em [ENVIRONMENT.md](ENVIRONMENT.md). Grafo canônico consolidado, efeitos transitivos e consumidores permanecem obrigatórios em 12F antes de qualquer executor. Contrato das relações em [RELATIONS.md](RELATIONS.md). Contrato do inventário em [INVENTORY.md](INVENTORY.md). Seguir 12B–12H em PRs incrementais; 12G depende da validação das proteções anteriores e testes isolados. Etapa 12D depende de acesso consentido a uma instalação Garuda; enquanto indisponível, desenvolver coletor e fixtures sintéticas, sem declarar contrato real validado. A numeração original 01–15 foi preservada, subdividindo 12 para explicitar o trabalho adicional. Estrutura e três temas da etapa 11A validados. Antes da versão estável, completar coleta de dependências, edição segura de políticas, perfis multirrecurso, integração XDG e executor revalidado; não tratar interfaces de planos bloqueados como execução funcional. Nenhuma mutação de serviços até cumprir as condições de segurança. Contrato em [CLI.md](CLI.md). Direção cromática da GUI registrada em [GUI_DESIGN.md](GUI_DESIGN.md). Contrato em [DIAGNOSTICS.md](DIAGNOSTICS.md). Contrato em [METRICS.md](METRICS.md). Contrato em [PROFILES.md](PROFILES.md). Contrato de dependências em [GROUPS.md](GROUPS.md); coleta real e validação de relações indiretas continuam pendentes antes do executor. Cadastro local em [REGISTRY.md](REGISTRY.md). Contrato XDG em [XDG.md](XDG.md). O executor de mutações será introduzido somente após validação de cadastro, políticas e dependências. Contratos em [CORE.md](CORE.md) e [SYSTEMD.md](SYSTEMD.md); decisões tecnológicas em [DEVELOPMENT.md](DEVELOPMENT.md).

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
Proposta reformulada em [FOCUS.md](FOCUS.md): gerenciador residente abandonado; geração futura de sessões independentes, fora dos requisitos 1.0. Experimentos suspensos. Caminho crítico e estimativa indicativa em [RELEASE_PATH.md](RELEASE_PATH.md).

## Atualização 12F6-E4
Após aprovação, revisar integração do Marco I (12F6-F). GUI Recursos oferece avaliação de encerramento de unidade e botão de encerramento permanentemente desabilitado até executor protegido. Requisito futuro de avaliação e encerramento condicionado registrado em GUI_DESIGN.md; processos individuais exigem política própria.

## Atualização 12F6-F
Revisão de integração do Marco I: restrições fundamentais positivas no resumo compartilhado, resultado GUI descartado se seleção divergente. Após CI e merge, retomar 12D/E: pesquisa Garuda versionada e criticidade positiva por recurso/ação, sem autorização. Ver RELEASE_PATH.md e OPERATIONAL_BLOCKERS.md. Validação real permanece pendente.

## Atualização 12E2-A
Marco I de implementação aprovado e incorporado (#89); ensaios reais pendentes. Modelo de alegações positivas por recurso/ação submetido a revisão. Após CI e merge, detalhar critérios verificáveis e política explícita; trilha 12D de promoção continua aberta. Não iniciar executor.

## Atualização 12E2-B
Critérios independentes de política e evidência submetidos a revisão. Após CI e merge, integrar diagnósticos à fronteira guarded e preparar edição segura de política local; pesquisa Garuda e confiança continuam bloqueadoras. Sem executor.

## Atualização 12E2-C
Critérios independentes integrados aos caminhos guarded, sem autorização. Após CI e merge, preparar edição segura e explícita de políticas locais, preservando proteções obrigatórias. Pesquisa Garuda, confiança e validação real pendentes.

## Atualização 12E2-D
Edição explícita de política local e CLI submetidas a revisão. Após CI e merge, integrar editor à GUI e leitura efetiva no planejamento em incrementos limitados; pesquisa Garuda, autenticação e validação permanecem bloqueadoras.

## Atualização 12E2-E
Editor visual de políticas submetido a revisão. Após CI e merge, integrar leitura efetiva do registro ao planejamento/avaliação; depois retomar pesquisa Garuda e confiança. Sem executor.

## Atualização 12E2-F
Leitura efetiva de políticas na investigação CLI/GUI e encaminhamento ao planejamento de documentos submetidos a revisão. Após CI e merge, retomar pesquisa Garuda 12D em fontes públicas fixadas e infraestrutura de confiança 12J. Validação real, concorrência do armazenamento e executor pendentes.

## Atualização 12D3-A
12E2-F incorporada (#95). Pesquisa pública de manutenção e distinção Live/Mhwd registrada, sem promoção. Após CI e merge, matriz de cobertura e critérios de promoção; seguir infraestrutura de confiança 12J. Validação real pendente.

## Atualização 12D3-B
Matriz documental em REFERENCE_COVERAGE.md e contracts/research/coverage-matrix.json: 12 identidades candidatas em três camadas, lacunas explícitas e seis categorias de requisitos de promoção. Nenhuma nova verificação upstream, promoção ou autorização. Após CI e merge, iniciar 12J antecipada (modelo de confiança e autenticação), mantendo B01 aberto e validação real pendente.

## Atualização 12J-A
Modelo inicial de vínculo exato de artefato e revisão declarada submetido a revisão; dez testes. Autenticidade sempre falsa e nenhuma autorização. Ver CONTRACT_TRUST.md. Após CI e merge, 12J-B: manifesto estrito assinado, antes da verificação criptográfica. B01/B03 e validação real permanecem abertos.

## Atualização 12J-B
Manifesto v1 canônico e domínio de assinatura separado, vínculo de identidade, revisão, esquema e SHA-256. Doze testes; sem verificação criptográfica, âncoras ou autorização. Após CI e merge, 12J-C: seleção e verificação criptográfica com biblioteca mantida. B01/B03 e validação real abertos.

## Atualização 12J-C
Verificação Ed25519 por biblioteca cryptography, âncoras explícitas com escopo por contrato, assinatura e integridade separadas. Doze testes sintéticos, CI com dependência. Nenhuma chave de produção, proveniência de âncora ou autorização estabelecida. Após CI e merge, 12J-D: importação e revisão vinculadas; B01/B03 e validação real abertos.

## Atualização 12J-D
Revisão explícita de bundle e armazenamento privado create-only por revisão, com revalidação de assinatura ao carregar. Onze testes. Proveniência das âncoras, autenticidade do revisor, concorrência, histórico e seleção persistente pendentes; nenhuma autorização. Após CI e merge, 12J-E: histórico e proteção contra regressões. B01/B03 e validação real abertos.

## Atualização 12J-E
Histórico descritivo persistente de seleção, três camadas obrigatórias e rejeição de regressão relativa ao histórico íntegro. Doze testes. Não protege contra remoção/restauração do próprio histórico ou concorrência; âncoras, atualidade, compatibilidade e validação real pendentes. Após CI e merge, 12J-F integração diagnóstica; nenhum executor.

## Atualização 12J-F
Diagnóstico consolidado de seleção, bundles verificados, composição e atualidade; fronteira guarded recebe motivos adicionais sem dispensar bloqueios independentes. Sete testes, incluindo fluxo real com chave efêmera e três camadas. Sem interface CLI/GUI de provisionamento, âncoras de produção, autenticação de revisor, resistência a rollback local ou tempo confiável. B01/B03 permanecem abertos. Após CI e merge, iniciar auditoria pré-executor, priorizando lacunas de confiança e armazenamento; nenhuma mutação habilitada.

## Auditoria pré-executor A
Bloqueios consultivos Linux flock, não bloqueantes, em arquivos privados estáveis por registro e seleção. CLI/GUI usam transações de leitura-modificação-publicação; comparação de política esperada ocorre dentro do bloqueio. Seleção revalida e publica sob bloqueio. Oito testes de contenção e falhas. Não remover arquivos de lock durante uso. Escritores cooperantes apenas; não protege contra mesmo usuário malicioso, troca de ancestrais, rollback local ou escritores antigos. API de substituição integral sem expected continua disponível para uso explícito. Perfis e demais armazenamentos ainda requerem auditoria. Após CI e merge, revisar identidade, atualidade e orçamento de observações, sem habilitar executor.

## Auditoria pré-executor A2
Perfis serializados por flock e comparação opcional de documento esperado; preflight de ancestrais em armazenamento privado, quatro testes adicionais. Ainda não é percurso por descritores resistente a corrida nem proteção contra mesmo UID. Substituição integral explícita CLI/GUI mantida. Roteiro ampliado em PRE_EXECUTOR_AUDIT.md; próxima revisão deve completar segurança de caminhos por descritores antes de B. Sem executor.

## Auditoria A3.1
Primitivas de armazenamento por descritor: percurso desde raiz com O_DIRECTORY/O_NOFOLLOW, validação de cada inode e criação relativa; leitura privada e substituição atômica relativa ao mesmo descritor do flock. Registro migrado integralmente; sete testes incluindo renomeação de diretório durante transação. Operação continua no inode original se renomeado, não garante que caminho nominal permaneça atual. Não é fronteira contra mesmo UID, root, alterações de montagem ou escritores não cooperantes. Outros stores ainda reabrem por caminho após validação; próximo A3.2 migrar seleção, bundles e documentos/contratos legados por incrementos. Sem executor.

## Reafirmação de escopo da mantenedora (2026-12-15)
A Central 1.0 tem dupla finalidade de igual importância: liberar recursos por encerramento/desativação explícita e ativar serviços/ambientes sob demanda (Ateliê Editorial e outros projetos cadastrados). START e STOP são casos de aceitação de primeira classe; RESTART, ENABLE e DISABLE são ações distintas, com políticas e revalidação próprias. Fluxos de projeto devem considerar dependências, estados prévios, ordem segura, falhas parciais e serviços compartilhados; não inferir exclusividade ou posse. Ativação de ambiente não implica habilitar inicialização automática. Não inventar nomes de serviços do Ateliê, nem operar máquina real sem validação e consentimento. Focus de sessões especializadas continua fora de 1.0. Próximo B3.4, depois C1, mantendo bloqueios.
