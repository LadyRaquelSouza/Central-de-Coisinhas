# E3.2 — critérios funcionais START/STOP

Base 2da3863. Complementa E3_GATE_ASSESSMENT, PROTECTION e REGISTRY. Revisão da fronteira guarded_planning; todos os vetos existentes permanecem. Casos hipotéticos, não inventário do Ateliê nem autorização.

## Recorte inicial proposto

Priorizar serviços systemd de usuário explicitamente cadastrados, com identidade e configuração verificáveis, pertencentes a projetos conhecidos. Serviços de sistema continuam sujeitos a avaliação separada; não excluir definitivamente nem ampliar privilégios. Sockets, XDG, outros adaptadores e ENABLE/DISABLE não recebem suporte operacional por analogia. Não reduzir gates B01–B10.

## Casos de aceitação

| Caso | Resultado futuro exigido |
|---|---|
| START de serviço inativo elegível | Revalidar política, identidade, estado, efeitos e dependências; observar conclusão real do job e estado resultante |
| START de serviço já ativo | Não reiniciar; registrar estado anterior, não reivindicar propriedade |
| START com dependência compartilhada ativa | Preservar dependência, não atribuir exclusividade ao projeto |
| START com conflito ou ativação indireta incerta | Bloquear antes de agir |
| STOP de serviço próprio ativo | Evidência positiva específica de encerramento, consumidores e efeitos avaliados; observar job e estado final |
| STOP de serviço já inativo | Não emitir operação redundante; não interpretar como prova de segurança |
| STOP de recurso ativo antes da sessão | Preservar no encerramento do projeto; ação individual distinta exige avaliação própria |
| STOP com consumidor externo ou outro projeto ativo | Preservar recurso compartilhado; incerteza bloqueia |
| STOP de recurso reativável por socket/timer/D-Bus | Avaliar reativação e efeitos; não desabilitar ativadores automaticamente |
| Qualquer ação com identidade, configuração, política ou confiança alterada | Invalidar avaliação; nova investigação explícita |
| Qualquer ação com estado desconhecido, transição ou job concorrente | Bloquear ou interromper sequência; não presumir sucesso |
| Grupo com membro vetado | Não iniciar execução parcial por surpresa |
| Falha após ação anterior concluída | Interromper próximos passos, relatar estados observados e efeitos incertos; recuperação é novo plano, não inversão automática |
| Timeout, cancelamento ou perda de conexão | Resultado indeterminado até nova observação; não repetir automaticamente nem confundir cancelamento local com cancelamento do job |

## Evidência e interface

Registrar estado anterior, identidade canônica e ação exata; vincular avaliação à seleção, política, configuração e evidências atuais. Não usar cadastro, PID, cgroup, ausência de conexão ou marcador de sessão como prova de posse. Um registro de ações próprias não prova exclusividade nem impede mudanças externas. START/STOP têm igual prioridade; não usar RESTART, kill, mask, isolate, sudo automático ou ENABLE/DISABLE como substitutos.

CLI e GUI devem apresentar os mesmos motivos e limitações, distinguir avaliação de execução, invalidar seleção/ação alterada e manter botões operacionais desabilitados nesta fase. Plan hipotético não é credencial. Testes futuros: casos puros e negativos, paridade, fixtures descartáveis e validação consentida; nenhuma execução real nesta entrega.

## Próximo incremento

E3.3: inspecionar entradas CLI/GUI existentes e implementar paridade descritiva START/STOP em incrementos testáveis, reutilizando consulta compartilhada. Depois revisão assistida e fronteiras de evidência; pesquisa pública e ambiente descartável em trilhas separadas. A prioridade de serviços de usuário é proposta de sequência, não dispensa dos requisitos nem decisão de excluir serviços de sistema da versão final. B01–B10 abertos.

## E3.3a — backend descritivo compartilhado

CLI inspect já aceita START/STOP e summary inclui ação. Backend GUI compartilha consulta e formatação para ambas, rejeita ação não suportada antes de I/O e relatório com ação divergente. Formatação exige ação explícita e mantém bloqueio mesmo com campo permissivo fabricado. Testes sintéticos de encaminhamento e rejeição; CI pendente. Widgets permanecem STOP apenas; próximo E3.3b adicionar avaliação START e invalidação, depois ensaio local específico. Sem executor ou gates liberados.

## E3.3b — controles gráficos

Avaliar inicialização e encerramento em linhas separadas, ambos somente leitura; Iniciar/Encerrar serviço permanentemente desabilitados. Seleção alterada ou avaliação posterior invalida callback anterior por geração, inclusive retorno à seleção original. Teste Qt sintético de encaminhamento, descarte e XDG; CI pendente. Após merge, validar visualmente START/STOP no Lenovo sem executar operações. B01–B10 abertos.


## E3.3c — validação visual local relatada em 2026-12-17

Após merge de #163 (c152fc18), mantenedora confirmou no Lenovo os cinco critérios: quatro botões presentes, START e STOP com respectivos relatórios bloqueados, ambos os controles de execução desabilitados e troca para systemd-logind.service limpa relatório anterior. Revisão efetivamente executada não aferida por comando de versão independente.

Relatórios fornecidos para system:systemd-journald.service: identidade consistente, recurso não cadastrado, units/declared parciais; tcp/unix/dbus/membership/application não investigados. START: seis impactos potenciais, incluindo -.mount, soft-reboot.target, system.slice e três sockets journald (audit, dev-log e principal). STOP: seis impactos potenciais, incluindo initrd-switch-root.target, sysinit.target, systemd-journal-flush.service e os mesmos três sockets. Ambos preservam fundamental:system-journal, executor-not-available e limitações de identidade, atualidade, cobertura, consumidores e transações. Diferença descritiva por ação, não comprovação de dependência efetiva ou efeito de job.

Validação visual aprovada no recorte relatado. Não houve execução real, comparação independente simultânea CLI/GUI, teste real de callbacks atrasados ou autenticação de evidências. B01–B10 abertos. Próximo E3.3d: ampliar probe de paridade descritiva para START e STOP, com testes de rótulo de ação divergente, mantendo limitações explícitas. Não repetir E1 integralmente.

## E3.3d — probe descritivo de ambas as ações

validation_interfaces consulta START e STOP sequencialmente, com registro vazio em memória. Schema 2: actions por ação e checks agregados por conjunção; action_preserved exige exatamente o cabeçalho correspondente, sem cabeçalho conflitante. Divergência entre ação solicitada e resumo mantém checks falsos. Testes sintéticos de rótulos; CI pendente. Após merge executar python3 -m central_de_coisinhas.validation_interfaces no Lenovo, esperar sete checks verdadeiros por ação e agregados, safe_for_mutation false. Não são snapshots independentes, testes de widgets ou prova de autorização. B01–B10 abertos.


## E3.3e — consolidação da paridade descritiva

Em 2026-12-17, após merge de #166 (29dd880), mantenedora forneceu resultado local schema 2 de validation_interfaces: START e STOP com os sete checks action_preserved, coverage_preserved, diagnostics_preserved, identity_preserved, operation_blocked, policy_preserved e target_preserved verdadeiros; os sete agregados também verdadeiros; safe_for_mutation false. Revisão instalada não aferida independentemente. CI e GUI smoke de #166 aprovados.

Limitações retornadas: duas consultas reais sequenciais com resumo e formatador compartilhados, registro vazio em memória sem leitura da política pessoal, sem interação com widgets ou comparação independente de snapshots, sem autorização. Complementa a validação visual E3.3c; não demonstra execução, completude de investigação, equivalência de snapshots independentes nem segurança operacional.

E3.3 concluída no recorte descritivo. B01–B10 permanecem abertos, inclusive B07 quanto à integração operacional e entradas compostas. Próximo incremento: revisar requisitos e fronteiras do assistente de revisão de contratos conforme ANCHOR_PROVISIONING e E3_GATE_ASSESSMENT, antes de implementar. Não gerar chaves, assinar contratos de produção ou promover confiança nesta etapa.
