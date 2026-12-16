# 12F6-A: auditoria de bloqueadores e sequência de continuidade

Revisão estrutural da base após incorporação do PR #79. CI e GUI smoke desse PR aprovados; isso não é validação operacional. Esta auditoria não executa consultas na máquina da usuária nem promove contratos candidatos.

## Matriz de bloqueadores

| ID | Lacuna e evidência no código/documentação | Próxima entrega verificável |
|---|---|---|
| B01 | 12D: REFERENCE_REVIEW e GARUDA_RESEARCH registram cobertura parcial de perfil, Live/Mhwd, alternativas de login, manutenção e dependências | Pesquisa pública versionada adicional, revisão do recorte e promoção somente após critérios satisfeitos |
| B02 | 12E: criticality produz ESSENTIAL ou UNKNOWN, nunca NONESSENTIAL | Modelo de evidência positiva por recurso/ação e política explícita; não inferir segurança pela exclusão |
| B03 | context_review verifica estrutura, proveniência declarada e idade, mas não autenticidade; contract_store usa digest local e seleção de sessão | Antecipar infraestrutura 12J de confiança, revisão humana, seleção persistente e proteção contra rollback; sem promover candidatos |
| B04 | guarded_planning recebe relatórios descritivos do chamador, sem revalidar tempo ou origem; aliases exigem correspondência exata | Recolher e revisar fontes no mesmo fluxo explícito de consulta, separar identidade solicitada/canônica, preservar divergências e intervalos |
| B05 | cgroup_units.Correlation perde intervalos originais; target_communication só projeta na referência original | Preservar intervalos por correspondência e reavaliar sem renovar observações; manter limites e incertezas |
| B06 | communication_context mantém fontes ausentes e vazias distintas, mas cobertura permanece parcial; sockets e D-Bus não comprovam consumo | Modelo explícito de cobertura por fonte e seleção, sem estado de cobertura completa; integrar diagnósticos bloqueantes |
| B07 | CLI profile-plan/snapshot-plan não coleta contexto atual; GUI não executa planejamento operacional | Interface de consulta opt-in e apresentação local de motivos, sem persistir observações privadas ou oferecer override |
| B08 | Sem revalidação real de domínio, ABI Netlink, busctl, corridas de processo e semântica de jobs | Roteiro opt-in de leitura em Linux e fixtures controladas; mutações apenas em VM descartável após todos os gates aplicáveis |
| B09 | Não há executor; testes AST e regressões não são sandbox | Auditoria de pontos de entrada, política comum e revalidação antes de qualquer executor; manter barreira independente |
| B10 | Monitoramento upstream e manutenção de contratos pendentes | 12I/12J: fontes públicas, revisão humana, histórico e autenticação antes de confiança operacional |

## Decisão de continuidade

Não declarar 12F concluída operacionalmente. Não iniciar 12G enquanto os bloqueadores de segurança aplicáveis permanecerem. O fato de uma unidade não aparecer nas observações nunca é autorização. O recorte inicial continua Garuda/KDE; integrações 12H e Central Focus não são antecipadas por esta auditoria.

Sequência proposta, em incrementos revisáveis:

1. 12F6-B: conservar intervalos originais em correspondências cgroup, com testes de compatibilidade e sem alteração de semântica.
2. 12F6-C: cobertura descritiva explícita por fonte e seleção, sem inferir ausência de uso.
3. 12F6-D: orquestração local de consulta explícita e revisão temporal, sem executor.
4. 12F6-E: revisão de identidade canônica e integração de diagnósticos bloqueantes; consulta CLI/GUI somente leitura em incrementos separados.
5. Trilhas independentes de pesquisa 12D e confiança 12J antecipada quando necessário, sem alterar a numeração macro do roadmap.
6. Preparar roteiro de ensaio real consentido, sem exigir acesso imediato ao computador. Não registrar inventários, logs, caminhos ou dados privados no GitHub.

Cada entrega exige PR, testes aplicáveis e nova avaliação dos bloqueadores. Não converter esta matriz em checklist de autorização automática. A resolução de um item de infraestrutura não certifica segurança real.

## Critério atual

A única conclusão operacional suportada é manter todas as mutações bloqueadas. Nenhuma ação administrativa, alteração de serviços ou coleta real foi realizada nesta auditoria.

## Atualização 12F6-B
B05: implementação submetida a revisão; intervalos preservados e validados na projeção. Ainda não há autenticação de relógio/domínio, nem validação real. B05 não constitui certificação operacional.

## Atualização 12F6-C
B06: modelo de cobertura parcial por fonte e seleção submetido a revisão. Contagens brutas, ausência de resultados e seleção não autenticada não certificam completude. Orquestração e validação real pendentes.

## Atualização 12F6-D
B04/B06: fluxo explícito local submetido a revisão, sem expansão automática, com referência temporal comum e orçamento cooperativo. Autenticação, revalidação operacional, identidade canônica e ensaios reais continuam pendentes.

## Atualização 12F6-E1
B04: vínculo estrutural entre identidade solicitada e canônica submetido a revisão. Observação fornecida pelo chamador, sem autenticação ou atualidade comprovada; integração bloqueante e coleta real ainda pendentes.

## Atualização 12F6-E2
B04/B07: diagnósticos de inspeção integrados aos caminhos guarded, sem autenticação, revalidação operacional ou liberação. Próximo: interface explícita somente leitura. Validação real pendente.

## Atualização 12F6-E3
B07: comando CLI inspect submetido a revisão; relatório local resumido, seleção explícita e sem autorização. GUI e ensaios reais pendentes.

## Atualização 12F6-E4
B07: avaliação explícita de STOP na GUI submetida a revisão. Botão de encerramento sem executor, sempre desabilitado. Avaliação parcial e validação real pendente.

## Atualização 12F6-F
B07: implementação inicial CLI/GUI revisada, motivos fundamentais positivos compartilhados e descarte de avaliação divergente. Dois testes de regressão adicionais. B04/B08/B09 permanecem bloqueadores; não há certificação operacional. Retomar B01/B02, depois infraestrutura B03.

## Atualização 12E2-A
B02: modelo de alegações por ação, apenas candidato descritivo; NONESSENTIAL ainda não produzido. B01: revisão documental das lacunas existentes, sem nova verificação upstream. B03 e validação real pendentes.

## Atualização 12E2-B
B02: critérios estruturais independentes de cadastro, política, capacidade, estados, identidade e alegação específica. Autenticação e revalidação permanecem explicitamente insatisfeitas. Integração guarded, edição de política e validação real pendentes.

## Atualização 12E2-C
B02: critérios integrados como diagnósticos aditivos nos planos individuais e compostos; nenhuma autorização ou revalidação operacional. Edição de políticas e leitura efetiva ainda pendentes.

## Atualização 12E2-D
B02: editor local exato e CLI, sem autorização operacional. Limites de escritor único e proteção por alias/contrato na fronteira permanecem. GUI e leitura efetiva pendentes.

## Atualização 12E2-E
B02: editor Qt com confirmação, política exata e detecção de rascunho divergente sob escritor único. Leitura efetiva nos caminhos de avaliação e planejamento, concorrência e validação real pendentes.

## Atualização 12E2-F
B02: intenção local exibida separadamente da autorização; registro encaminhado a planejamento CLI de documentos, que continua sem observação atual. Três testes adicionais. B01/B03, revalidação, concorrência e validação real pendentes.

## Atualização 12D3-A
B01: documentação de manutenção reconfirmada; listas fixadas Live/Mhwd inacessíveis, não inferir conteúdo. B03 continua bloqueador. Nenhuma alteração de proteção operacional.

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

## Auditoria B1 — orçamento temporal aderente
A3.2d (#111) integrada após CI e GUI aprovados. Retomada pela mantenedora via ChatGPT, após extensão expressamente autorizada da sessão Pythin. B1 torna esgotamento de orçamento e regressão de relógio aderentes: exceção de orçamento não deriva mais de ValueError, e falhas de I/O também verificam o prazo. Lote no limite de 30 s descarta fontes dinâmicas, preservando diagnóstico descritivo e bloqueios. Cinco regressões sintéticas; CI pendente. Orçamento continua cooperativo, não timeout rígido de subprocessos ou procfs; identidade, relógio de boot/suspensão, revalidação e latência de consultas anteriores/posteriores permanecem pendentes. Próximo B2: auditar identidade e atualidade das observações em fronteiras de planejamento. Sem executor.

## Auditoria B2 — referência temporal no planejamento
B1 (#112) integrada após CI e GUI aprovados. Planejamento protegido compara intervalo de inspeção com relógio monotônico local como diagnóstico negativo, rejeita referência booleana, aliases duplicados e sinaliza lote no teto, observação futura ou antiga (idade desde início >=30s). Mantém alertas positivos de impacto mesmo quando antigos, sem autorizar nenhuma ação. Cinco testes adicionais, incluindo grupo/perfil/restauração. Não autentica origem ou domínio do relógio, não cobre suspensão/reboot nem datação do inventário e grafo prévios. Próxima B3: auditar fronteiras de coleta e transporte, identidade e relógio de boot/suspensão, sem autorizar executor. CI pendente.

## Auditoria B3.1 — transporte D-Bus
B2 (#113) integrada com CI e GUI aprovados. Corrigida opção busctl para --auto-start=no, conforme manual systemd (https://www.freedesktop.org/software/systemd/man/262/busctl.html). Transporte restringe argumentos aos cinco métodos descritivos do driver, preserva ausência de autorização interativa, acrescenta timeout de resposta em microssegundos arredondados para baixo, rejeita orçamento inferior a 1us e verifica prazo após espera do processo. Três testes novos e correção das expectativas nos três coletores. Não garante procedência do executável/endpoint, domínio de PID, continuidade do barramento, tempo de cleanup ou ausência de efeitos indiretos de conexão. Sem execução em Garuda real ou autorização operacional. Próxima B3.2: relógio de boot/suspensão e abrangência temporal da coleta. CI pendente.

## Auditoria B3.2 — suspensão e identidade de boot
B3.1 (#114) integrada com CI e GUI aprovados. Amostras locais de CLOCK_BOOTTIME (inclui suspensão) e boot_id delimitam coleta dinâmica e diagnóstico no planejamento. Identificador permanece em memória, omitido do repr e da saída CLI/GUI; não persistir ou transmitir. Mudança de boot, regressão, indisponibilidade ou idade >=30s descartam fontes dinâmicas na coleta ou sinalizam diagnóstico negativo no planejamento, preservando alertas de risco. Relógio monotônico existente mantido para compatibilidade de intervalos; nenhum domínio ou procedência autenticados. Ver https://man7.org/linux/man-pages/man3/clock_gettime.3.html e https://man7.org/linux/man-pages/man7/time_namespaces.7.html. Seis testes novos. Verificação de boot ocorre nos extremos da coleta, não interrompe consulta em curso nem garante detecção de suspensão curta; inventário/grafo prévios ainda fora do intervalo. Próxima B3.3: abranger coleta anterior e revisar identidade dos transportes, sem executor. CI pendente.

## B3.3 — janela integral de consulta
Consulta compartilhada CLI/GUI verifica janela de boot desde antes do inventário até após inspeção dinâmica, com diagnóstico de aninhamento no planejamento. Continua descritiva, sem hard timeout integral ou autenticação de domínio. Ausência de amostra aborta consulta. Validação real pendente.

## Auditoria B3.4 — origem dos comandos locais
B3.3 (#116) integrada após CI e GUI aprovados. Os três runners de systemctl, journalctl e busctl usam caminhos fixos /usr/bin, componentes verificados via lstat (root, sem escrita de grupo/outros, sem symlink; executável regular e sem setuid/setgid), ambiente mínimo e cwd /. XDG_RUNTIME_DIR convencional derivado do UID; não herdar PATH, LD_PRELOAD, endereços D-Bus ou overrides do systemd. Quatro novos testes de origem e atualização de teste de transporte. Não é autenticação de pacote, não fixa inode até exec, não garante integridade de bibliotecas, namespace ou endpoint, não protege contra root ou ambiente já comprometido. Pode recusar layouts não convencionais; validar Garuda real e sessão de usuário. Não ampliar privilégios ou recorrer a PATH em falha. B3.4 conclui recorte implementacional B atualmente planejado, sujeito a revisão integrada D e validação real. Próxima C1: procedência das chaves e modelo de ameaça. START e STOP preservados como prioridades equivalentes; nenhum executor. CI pendente.

## Auditoria C1.1 — procedência de âncoras e modelo de ameaça
B3.4 (#117) integrada após CI e GUI aprovados. Referência independente de âncora compara SHA-256 da chave pública Ed25519 raw, signer_id, conjunto exato de contratos e data declarada de revisão. Recusa duplicatas, referências futuras, substituição, expansão de escopo e conjuntos divergentes. Referência fornecida e divergente bloqueia diagnóstico de seleção; ausência mantém verificação matemática legada descritiva, explicitamente sem referência. Nove testes novos, incluindo bundles com chave efêmera. Nenhuma chave real, fonte autenticada, provisionamento ou liberação de confiança. Ameaças: artefato autoassinado, substituição de chave/referência, expansão de escopo, restauração local, revisor ou relógio falsificado. Comparação não protege se atacante controla simultaneamente chave e referência; mesmo UID/root, ambiente comprometido e rollback exigem fronteira independente. Não aceitar fingerprint distribuído apenas junto ao bundle, não usar TOFU silencioso, não guardar segredo privado na Central. Próxima C1.2: definir canal independente e cerimônia de provisionamento, autenticação de revisão e limites; depois C2 revogação/rotação/histórico. CI pendente. START e STOP continuam bloqueados.

## Auditoria D1 — matriz de decisões protegidas
C2.4 (#123) integrada após CI e GUI aprovados. Revisão de guarded_planning: ações individuais retornam veto independente; grupos não produzem passos, perfis/restauração não produzem grupos. Três testes integrados com subcasos de todos os Action e Scope, estados ativo/inativo, diagnóstico fabricado, perfil misto START/STOP e ENABLE/DISABLE, restauração e membro ausente. Sem mudança de código produtivo. Não prova autorização futura, cobertura real de dependências ou segurança de executor. D2 deverá revisar fronteiras de identidade, tempo e transporte B, inclusive diferenças entre APIs hipotéticas e protegidas; depois revisão E. CI pendente.

## Auditoria D2 — fronteira de coleta e planejamento
D1 (#124) integrada após CI e GUI aprovados. Revisados cli_inspection, local_inspection, boot_clock, command_origin, core e guarded_planning. Achado: janela externa comparava amostras apenas ao início, permitindo regressão intermediária acima do início. Correção compara também à última amostra; dois testes START/STOP antes de relações e após inspeção. Identidade/aliases continuam diagnósticos, relógios não autenticados, orçamento não é timeout rígido, origem de comando não autentica pacote/endpoint. core.plan_action pode retornar permitted hipotético; guarded_planning mantém veto independente e summary expõe safe_for_mutation=False. Executor futuro não pode consumir Plan hipotético como credencial. Revisão limitada a esses módulos, não auditoria integral de todos os call sites. Próxima E: consolidar evidências, kit de validação e decisões humanas, Lenovo/Garuda como referência, inicializadores e START/STOP equivalentes, sem monitor residente obrigatório. CI pendente; sem execução real.

## Auditoria E — consolidação
D2 (#125) integrada após CI e GUI aprovados. [VALIDATION_PLAN.md](VALIDATION_PLAN.md) consolida B01–B10, prioridade funcional e sequência E1–E3. Lenovo como referência; inicializadores e serviços próprios, START/STOP equivalentes, sem monitor residente obrigatório. Preflight manual opcional somente leitura. Próxima E1: kit de validação local; E2 decisões de confiança; E3 avaliação de evidências. Nenhum bloqueador operacional encerrado, nenhuma chave real ou executor. Entrega documental, CI pendente.
