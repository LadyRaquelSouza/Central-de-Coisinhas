# E — Consolidação pré-executor e validação local

Base: D2 (#125), CI e GUI smoke aprovados. Auditoria de implementação encerrada no recorte A–D; não é certificação operacional.

## Matriz de saída

| Bloqueador | Infraestrutura existente | Evidência ainda exigida |
|---|---|---|
| B01 | Contratos candidatos e cobertura parcial | Fontes versionadas, revisão técnica e confronto com Garuda real |
| B02 | Critérios por ação e intenção local | Evidência positiva autenticada e revalidação por recurso/ação |
| B03 | Assinaturas, referências, seleção e histórico descritivos | Autoridade aprovada, canal independente, custódia, recuperação, tempo e proteção contra regressão |
| B04 | Identidade e janelas temporais | Ensaios reais, proveniência e revalidação na fronteira operacional |
| B05 | Intervalos preservados | Ensaios reais de processos e cgroups |
| B06 | Cobertura parcial explícita | Limites aceitos por ação, nunca ausência como prova |
| B07 | CLI/GUI descritivas | Revisão de pontos de entrada e paridade START/STOP |
| B08 | Coletores e testes sintéticos | Leitura real e ensaios descartáveis de ABI, jobs e corridas |
| B09 | Veto independente | Executor restrito somente após gates aplicáveis; revisão de call sites |
| B10 | Pesquisa e revisão documentadas | Processo de manutenção e atualização autenticada |

## Prioridade funcional

Lenovo/Garuda KDE como referência, não depender da recuperação do Vivobook. Centralizar inicializadores e serviços próprios, organizar projetos, iniciar e encerrar sob demanda, preservar dependências compartilhadas e estados anteriores. Não confundir START/STOP com ENABLE/DISABLE. Sem monitor residente obrigatório. Ateliê é exemplo, não inventário confirmado. Não assumir que qualquer aplicativo arbitrário já seja suportado.

## Sequência

1. E1: kit de leitura local, sem sudo, sem rede, sem escrita de configuração, saída minimizada e revisada pela mantenedora antes de compartilhar. Primeiro preflight de plataforma; depois ensaios dos coletores.
2. E2: revisão de contratos e decisões humanas de ANCHOR_PROVISIONING; nenhuma chave privada em chat, CI ou GitHub.
3. E3: consolidar evidência real e decidir gates aplicáveis; não iniciar 12G operacional enquanto pendentes. Fixtures puras e preparação documental podem prosseguir pelo celular.
4. 12G: executor restrito, ensaios em ambiente descartável, depois GUI e computador principal com consentimento explícito.

## Preflight manual opcional

Executar como usuário comum, sem sudo:

```sh
grep -E '^(ID|VERSION_ID)=' /etc/os-release
uname -m
systemctl --version | head -n 1
python3 --version
printf 'Desktop: %s; sessão: %s\n' "$XDG_CURRENT_DESKTOP" "$XDG_SESSION_TYPE"
systemctl --user is-system-running
systemctl is-system-running
free -h
```

Comandos apenas de leitura, não testam coletores da Central, não autenticam o ambiente e não certificam segurança. Estado degraded não implica por si só falha da Central. Não enviar logs, nomes de serviços privados, chaves ou identificadores de máquina. Nenhuma execução realizada por esta entrega.

A autoridade editorial da mantenedora é proposta, não decisão aprovada. Nenhum provisionamento real. Todos os bloqueadores operacionais permanecem abertos.

## E1.1 — preflight e evidência manual
Relato da mantenedora: Garuda x86_64, KDE Wayland, Python 3.14.10, systemd 262.2; gerenciador de usuário degraded e sistema running. Três unidades autostart falhas, incluindo nomes com escapes systemd; modelo atual rejeita barra invertida, requer revisão específica sem relaxar validação geral. ZRAM zstd e swap física, contagens 37/30 serviços running; não equivalem a processos ou prova de dispensabilidade. Caminhos e ancestrais aparentam compatíveis; GetId manual com auto-start=no funcionou. Não registrar identificador do barramento, nomes privados ou logs. Evidência relatada, não execução independente. Exemplo manual corrigido para fish. Em checkout revisado, executar da raiz `python3 -m central_de_coisinhas.validation_preflight` sem sudo; usa verificadores reais de caminho e boot, não executa comandos externos nem coletores. Saída minimizada, revisar antes de compartilhar. Próxima E1.2: ensaios dos coletores e revisão de nomes escapados. CI pendente; nenhum gate liberado.

## E1.1 — retorno do Lenovo em 2026-12-16
A mantenedora clonou a `main` e executou `python3 -m central_de_coisinhas.validation_preflight` sob Python 3.14.10 e x86_64. Relatório: todos os três `command_paths` como `compatible`, `boot_clock_issues: []`, `safe_for_mutation: false`. Evidência observacional fornecida pela mantenedora, não atestação remota de integridade nem liberação de qualquer gate operacional. Não foi registrado nenhum identificador de boot.

## E1.2 — ensaio D-Bus de usuário, sujeito ao CI
Executar, **somente após merge na main**, a partir do checkout atualizado, sem sudo: `python3 -m central_de_coisinhas.validation_dbus`. O ensaio chama o coletor `dbus_collector.collect` real com escopo `Scope.SESSION` e seleção fixa `org.freedesktop.systemd1`: GetId, ListNames, ListActivatableNames e GetId, cada um via busctl restrito com `--auto-start=no`, sem autorização interativa, prazo e tamanho limitados. A seleção não confere autorização. A saída indica apenas sucesso descritivo, indisponibilidade ou informação temporal obsoleta; **não** transmite bus ID, nomes retornados ou erros crus. Há conexão local ao barramento da sessão; não abre rede externa intencionalmente nem altera configuração, mas não equivale a isolamento formal. A ausência de nome selecionado não prova ausência de processo. Ensaios de systemd, unidades escapadas e ABI permanecem pendentes. Sempre revisar a saída antes de compartilhar.

## E1.2 — retorno real
Lenovo, main 64d4e6c: status reviewed-descriptive-only, auto_start false, raw_identifiers_included false, safe_for_mutation false. Relato da mantenedora; coletor de sessão executado com sucesso descritivo, sem autenticação do endpoint ou prova de dependência.

## E1.3 — observador systemd
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_systemd` na raiz atualizada, sem sudo. Usa SystemdObserver existente com systemctl show de dbus.service (usuário) e systemd-journald.service (sistema), sem start/stop. Consulta de metadados pode carregar definição de unidade no gerenciador, não solicita ativação. Prazo de 10s por consulta, captura existente não limitada em bytes; não é ensaio de inventário nem de nomes escapados. Alias ou estado não reconhecido pode produzir unavailable/unknown; não corrigir automaticamente. Saída apenas estados por escopo, sem nomes ou detalhes de erros. Nenhum gate liberado.

## E1.3a — identidade canônica no Lenovo
Relato real main 71504af: sistema active/static; usuário unavailable/unavailable. Consultas manuais de ambos os nomes públicos dbus.service e dbus-broker.service retornaram Id=dbus-broker.service, Names=dbus-broker.service dbus.service, loaded/active/disabled. A divergência explica a rejeição pelo parse_observation, que exige Id exato; não prova falha do barramento. Alterar somente o alvo fixo do ensaio para dbus-broker.service, mantendo o observador estrito. Repetir validation_systemd após CI e merge; em outros ambientes o alvo pode não existir. Não inferir autorização para o broker, nem relaxar proteção de aliases. Revisão transversal de identidade, proteção de nomes canônicos e aliases, inventário e escapes permanece necessária antes do executor. Nenhum gate liberado.

## E1.3a — retorno real
Lenovo main c733d0b: system active/static, user active/disabled, safe_for_mutation false. Ensaio dos dois alvos canônicos aprovado no recorte; não valida inventário ou dependências.

## E1.4a — proteção preventiva do broker
Revisão de criticality.py e observed_protection.py: aliases válidos de UnitRelations já participam da classificação e das restrições; sem observação consistente, somente a identidade solicitada participa. FUNDAMENTAL não incluía dbus-broker.service. Acrescentar veto exato em ambos os escopos, usuário observado e sistema preventivo (não confirmado no Lenovo), preservando dbus.service e sockets. Testar todas as ações mesmo com evidência hipotética NONESSENTIAL. Não é autenticação de aliases nem cobertura completa; não altera observador ou executor. Próximo: revisar inventário e gramática de escapes sem relaxamento genérico. CI pendente; nenhum gate liberado.

## E1.4b — gramática de escapes para leitura
inventory.valid_unit já aceita barra invertida arbitrária, inclusive nas consultas de relações; core.Resource rejeita todas. Restringir somente a gramática de leitura a tokens literais \\xHH (hexadecimal), preservando grafia e limite de 255 caracteres, sem decodificação, normalização ou equivalência com hífen. Manter exceções de raiz e tipos existentes. Testar escape observado em nome sintético, distinção de nome sem escape, argumentos literais e rejeição de escapes incompletos. Não é validador completo de semântica systemd; Resource, registro e autorização permanecem inalterados. Próxima etapa: inventário real minimizado e revisão dos consumidores antes de ampliar Resource. CI pendente; nenhum gate liberado.

## E1.5 — inventário real minimizado
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_inventory` na raiz atualizada, sem sudo. Usa discover_units existente, quatro consultas de leitura, totais por escopo e disponibilidade separada das listas. Contagens de linhas observadas, não de processos; instalado sem linha carregada não prova parado, especialmente com lista indisponível. Estados não enumerados não são inferidos. Nomes, descrições e erros brutos omitidos. Descoberta independe de registro; registro expressa intenção explícita, nunca autorização. Tailscale, Ateliê Editorial e CES são exemplos informados pela mantenedora, integração concreta ainda não verificada; ambientes sem systemd exigem outros mecanismos. Nenhum gate liberado.

## E1.5 — retorno real
Lenovo main d1fead7: quatro listas disponíveis. Sistema: 819 unidades, 440 serviços, 54 ativos, 100 inativos, 22 enabled, 126 disabled, 286 instalados sem linha carregada, 88 unidades escapadas. Usuário: 304 unidades, 116 serviços, 37 ativos, 23 inativos, 3 enabled, 26 disabled, 53 instalados sem linha carregada, 85 escapadas. Ensaio agregado aprovado no recorte, sem prova de ausência, identidade de projetos ou autorização.

## E1.6 — relações reais minimizadas
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_relations` sem sudo. Reutiliza inventário e collect_relations para dois alvos canônicos já confirmados, apenas se listados; reporta contagens de aliases, arestas, propriedades ausentes e alvos fora do inventário, sem nomes. Exige correspondência de identidade e loaded; falha independente por escopo. Consultas separadas, não autenticadas, sem grafo completo nem prova de segurança. Não amplia Resource para escapes. Nenhum gate liberado.

## E1.6 — retorno real
Lenovo main c07e0d4: ambos alvos listados e observados; sistema 1 nome e 23 relações, usuário 2 nomes e 19 relações; zero propriedades ausentes e zero arestas para alvos fora do inventário em ambos. Quatro listas disponíveis. Aprovado no recorte, sem grafo integral ou autorização.

## E1.7a — procfs e cgroup do próprio processo
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_process` sem sudo. Usa os coletores process_identity e cgroup_context exclusivamente com os.getpid(), sem enumerar processos alheios. Reporta três booleanos: observação de processo, associação ao cgroup unificado e correspondência de identidade entre amostras. Não publica PID, ticks, caminho ou erros brutos. Amostras separadas, sem prova de namespace, propriedade de unidade, consumo ou autorização. Correlação com unidades e demais coletores permanece pendente. Nenhum gate liberado.

## E1.7a — retorno real
Lenovo main 84b541e: process_observed, membership_observed e identity_matches true. Aprovado para o próprio processo, sem prova de propriedade ou consumo.

## E1.7b — cgroups de unidades
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_unit_cgroups` sem sudo. Reutiliza inventário, relações, consolidação e coletor de cgroups para os dois alvos canônicos já observados. Exige identidade canônica no grafo, rejeita conflitos e verifica correspondência da observação. Reporta apenas booleanos por escopo, sem caminhos. Não correlaciona processos, não mede consumo, não autentica identidade nem autoriza mutação. Nenhum gate liberado.

## E1.7b — retorno real
Lenovo: ambos escopos listed, identity_observed e cgroup_observed true, listas disponíveis. Aprovado para os alvos fixos, sem prova de propriedade ou consumo.

## E1.7c — correlação contextual
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_correlation` sem sudo. Escolha fixa PID 1 e init.scope do sistema, sem enumerar processos nem iniciar unidades. Usa inventário, relações, grafo, coletores e correlate existentes; exige correspondência exata recente. Apenas booleanos, sem caminhos ou ticks. A associação esperada depende do namespace e da plataforma; indisponibilidade ou divergência não prova ausência. Sem propriedade autenticada, consumo ou autorização. Nenhum gate liberado.

## E1.7c — retorno real
Lenovo: listed, unit_observed, process_observed e exact_match true; listas disponíveis. Correspondência contextual PID 1/init.scope aprovada no recorte, sem prova de propriedade ou consumo.

## E1.8a — leitura TCP local
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_tcp` sem sudo. Usa tcp_endpoints.collect e tcp_correlation.inspect com o próprio PID, tabelas do namespace IPv4/IPv6 e leitura de descritores. Reporta disponibilidade por família, não endereços, portas, inodes ou PIDs. Não cria conexões. Scan disponível mesmo sem candidatos não prova associação positiva nem ausência de comunicação. Ensaio positivo de pares permanece pendente. Nenhum gate liberado.

## E1.8a — retorno real
Lenovo main 91c556e: table_observed e descriptor_scan_available true em IPv4 e IPv6. Disponibilidade passiva aprovada; sem prova positiva de pares.

## E1.8b — fixture TCP local
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_tcp_pair` sem sudo. Ensaio explícito cria listener IPv4 em 127.0.0.1 com porta efêmera e filho Python próprio, sem tráfego externo ou payload de aplicação. Usa inspect e review existentes e exige par recíproco dos PIDs e portas da fixture. Fecha sockets e encerra somente o filho criado, com timeouts. Não publica identificadores. Testes sintéticos de correspondência e rejeição; execução real pendente. Não autentica propriedade, mede consumo ou autoriza operações. Nenhum gate liberado.

## E1.8b — retorno real
Lenovo main ba2d0b0: connected, scan_available e pair_observed true. Par TCP IPv4 loopback reconhecido no recorte, sem propriedade autenticada ou consumo.

## E1.8c — descritores UNIX
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_unix` sem sudo. Cria socketpair UNIX anônimo no próprio processo, sem arquivo de socket ou tráfego. Usa unix_endpoints.collect e unix_correlation.inspect; compara descritores e inodes da fixture com candidatos observados, fecha ambos os sockets. Booleanos apenas. Não comprova relação de pares pelo coletor textual; UNIX_DIAG e pares entre processos permanecem pendentes. Nenhum gate liberado.

## E1.8c — retorno real
Lenovo main f1dd67f: socketpair_created, table_observed, descriptor_scan_available e both_candidates_observed true. Candidatos textuais UNIX observados; sem prova de pares.

## E1.8d — consulta UNIX_DIAG
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_unix_diag` sem sudo. Socketpair anônimo próprio; usa unix_diag_correlation.inspect com uma única consulta unix_diag_transport.collect limitada a 2s, 2 MiB, 256 datagramas e 8192 linhas. Exige dump completo e candidatos dos dois descritores/inodes da fixture. Sem caminhos, cookies, inodes ou PIDs na saída. Não troca namespace nem cria arquivos de socket. Revisão de pares entre processos permanece pendente. Nenhum gate liberado.

## E1.8d — retorno real
Lenovo main 14998f6: socketpair_created, dump_complete, descriptor_scan_available e both_candidates_observed true. Consulta estruturada e candidatos aprovados no recorte; sem prova de pares.

## E1.8e — par UNIX entre processos
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_unix_pair` sem sudo. Socketpair anônimo; passa somente um descritor ao filho Python próprio e fecha a cópia no pai. Usa unix_diag_correlation.inspect e unix_diag_peers.review; exige correspondência recíproca dos PIDs, descritores e inodes da fixture. Fecha sockets e encerra somente o filho criado, com timeouts. Sem arquivo de socket, payload ou identificadores na saída. Testes sintéticos; execução real pendente. Não autentica propriedade, consumo ou autorização. Nenhum gate liberado.

## E1.8e — retorno real
Lenovo main 9030166: socketpair_created, child_started, scan_available e pair_observed true. Par UNIX recíproco reconhecido no recorte; sem propriedade autenticada ou consumo.

## E1.8f — consolidação passiva
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_communication` sem sudo. Seleção exclusiva do próprio PID; TCP, UNIX_DIAG e membership reais, revisão conjunta e cobertura explícita. Exige fontes disponíveis e cobertura parcial, preserva D-Bus/unidades/aplicação não inspecionados e relações declaradas indisponíveis. Não exige pares positivos nem correlaciona unidades nesta etapa. Sem sockets de aplicação criados, sem identificadores na saída. Testes sintéticos de cobertura e falha. Nenhum gate liberado.

## E1.8f — retorno real
Lenovo main d9a170c: context_reviewed, coverage_preserved, membership_observed, tcp_available, unix_available e unselected_sources_preserved true. E1.8 concluída no recorte; atribuição conjunta a unidades não validada.

## E1.9a — D-Bus e processo
E1.2 validou consultas do driver, não o coletor de proprietário/PID. Após CI e merge, executar `python3 -m central_de_coisinhas.validation_dbus_process` sem sudo. Nome fixo org.freedesktop.systemd1 na sessão, consultas existentes sem auto-start, prazo total de 4s e amostras de identidade. Exige candidato recente para o nome selecionado; indisponibilidade não prova ausência. Apenas booleanos, sem identificadores. Correlação D-Bus/unidade e inspeção integrada CLI/GUI permanecem pendentes. Nenhum gate liberado.

## E1.9a — retorno real
Lenovo main 18c8a59: bus_observed e owner_process_observed true. Candidato de processo do barramento de sessão observado; sem propriedade autenticada.

## E1.9b — D-Bus e unidade
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_dbus_unit` sem sudo. Escolha fixa do barramento de sistema org.freedesktop.systemd1, PID 1 e init.scope (já observado em E1.7c). Não assume que o barramento de sessão corresponda ao PID 1. Consulta sem ativação, inventário/relações/cgroup e revisão dbus_units; exige correspondência exata recente. Não enumera PIDs nem amplia seleção a partir de resposta do barramento. Saída booleana sem identificadores. Divergência ou permissão insuficiente não prova ausência. Nenhum gate liberado.

## E1.9b — retorno real
Lenovo main 4b7a6db: bus_process_observed, exact_match, listed, membership_observed e unit_observed true. Correlação exata no recorte, sem propriedade autenticada.

## E1.9c — inspeção integrada
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_integrated` sem sudo. Reutiliza cli_inspection.query e summary com alvo fixo systemd-journald.service, STOP hipotético, seleção explícita PID 1, init.scope e nome org.freedesktop.systemd1 no barramento de sistema. Não lê registro local nem executa STOP. Verifica identidade, alvo, seleção, cobertura parcial e bloqueio. Saída apenas booleana; não exige pares positivos ou atribuição ao alvo. Falhas de acesso ou orçamento podem impedir aprovação. Paridade CLI/GUI ainda pendente. Nenhum gate liberado.

## E1.9c — diagnóstico e repetição
Lenovo main a7fd1ae: quatro verificações positivas; sources_partial false. TCP indisponível 2/2, UNIX indisponível 1/1, ambos sem registros positivos; D-Bus, membership e unidades parciais sem falhas. Consulta manual confirmou EACCES em /proc/1/fd e leitura dos cabeçalhos /proc/1/net/{tcp,tcp6,unix}. Tabelas do namespace não provam associação ao PID. Repetir o mesmo comando após CI e merge: dois recortes independentes, PID 1 e próprio PID. Somente PermissionError observado separadamente permite exigir indisponibilidade integral de TCP/UNIX no primeiro; segundo exige cobertura parcial sem falhas. Demais fontes e veto exigidos em ambos. sources_partial passa a indicar cobertura esperada nos dois recortes, não disponibilidade universal; campos system_coverage_preserved e own_coverage_available explicitam resultados. Sem sudo, sem mudança nos coletores, sem gate liberado.

## E1.9c — retorno real corrigido
Lenovo main b3daf14: sete verificações true, incluindo system_coverage_preserved e own_coverage_available. Inspeção integrada aprovada no recorte; restrições preservadas.

## E1.9d — paridade de apresentação
Após CI e merge, executar `python3 -m central_de_coisinhas.validation_interfaces` no ambiente Python com PySide6 da GUI, sem sudo. Consulta real única com seleção padrão da avaliação GUI (unidade alvo systemd-journald.service), STOP hipotético, summary compartilhado e describe_assessment real. Registro vazio em memória, sem leitura de políticas pessoais. Verifica identidade, alvo, estados de cobertura, diagnósticos, política e bloqueio. Não compara snapshots independentes nem testa interação de widgets; esta permanece como complemento de validação visual. Nenhum gate liberado.

## E1.9d — retorno real
Lenovo main 5bb6d95: coverage_preserved, diagnostics_preserved, identity_preserved, operation_blocked, policy_preserved e target_preserved true; safe_for_mutation false. Paridade de apresentação aprovada no recorte de consulta única, registro vazio e formatador real; não equivale à paridade integral START/STOP nem a teste de widgets.

## E1.9e — complemento visual antes do encerramento
Após CI e merge, abrir `python3 -m central_de_coisinhas.gui` no ambiente habitual, sem sudo. Em Recursos, selecionar Systemd, Sistema, systemd-journald.service; clicar somente Avaliar encerramento. Confirmar conclusão, identidade e alvo exibidos, cobertura e limitações visíveis, Encerrar serviço desabilitado antes e depois. Alterar identificador para systemd-logind.service sem avaliar novamente; confirmar limpeza da avaliação anterior e botão Encerrar serviço desabilitado. Fechar a janela. Não cadastrar, editar política ou tentar encerrar serviços. A GUI lê registro local normalmente; não compartilhar conteúdo de políticas, unidades privadas ou diagnósticos crus, apenas resultados booleanos relatados. Não exige identidade de snapshots independentes. Revisão de encerramento E1 após retorno; B01–B10 permanecem abertos, E2/E3 e 12G não iniciados.

## E1.9e — retorno visual real
Lenovo main 8da038b: mantenedora relatou avaliações concluídas de journald e, adicionalmente, logind, identidades canônicas consistentes, cobertura de unidades e relações declaradas parcial, demais fontes não investigadas. Proteções específicas system-journal e session-management e executor-not-available apresentados. Confirmou separadamente botão de encerramento desabilitado e invalidação automática ao trocar identificador. Não persistir saída bruta. Evidência visual relatada, não observação independente.

## Encerramento E1 — revisão do recorte
E1.1–E1.9e cumpridas no recorte local previsto, sujeito à revisão e CI deste PR. E1.3 e E1.9c exigiram diagnóstico e repetição; não apagar os resultados iniciais. E1.4 foram correções preventivas e testes de leitura, não autorização. E1.8 inclui fixtures TCP IPv4 e UNIX próprias, não tráfego de aplicações reais. Nenhuma evidência autentica propriedade, consumo, ausência de dependência ou autorização. Não generalizar para outras plataformas.

| Bloqueador | Evidência E1 | Pendência operacional |
|---|---|---|
| B01 | Plataforma e unidades de referência observadas | Revisão de fontes e contratos |
| B02 | Veto e proteções específicas exibidos | Evidência positiva autenticada por ação |
| B03 | Nenhuma autoridade provisionada | Decisões humanas, custódia, recuperação, tempo e rollback |
| B04 | Identidades e preflight locais | Origem autenticada e revalidação operacional |
| B05 | Processos e cgroups correlacionados | Domínio e atualidade autenticados na fronteira |
| B06 | Cobertura parcial e restrições de acesso preservadas | Limites por ação e evidência de consumo |
| B07 | Resumo e GUI STOP, invalidação visual | Paridade integral START/STOP e revisão de entradas |
| B08 | ABI e fixtures locais selecionadas | Corridas, jobs e ensaios descartáveis |
| B09 | Veto preservado, botão desabilitado | Auditoria de entradas e gates antes do executor |
| B10 | Evidências documentadas | Manutenção autenticada de contratos |

E1 encerrável como validação descritiva após merge, B01–B10 abertos. Próxima E2: revisar contratos candidatos e apresentar decisões de ANCHOR_PROVISIONING à mantenedora; não presumir aprovação, gerar chaves reais ou habilitar mutações. E3 e 12G continuam posteriores. Melhoria futura de UX: agrupar e traduzir diagnósticos com detalhes expansíveis e códigos técnicos preservados; não ocultar limitações ou proteções. Não alterar GUI nesta entrega.
