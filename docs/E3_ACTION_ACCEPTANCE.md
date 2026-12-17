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

## E3.3c — validação visual local em 2026-12-17

Após merge de E3.3b (c152fc18cd831c1066dca5aabf2cd24046e7cf47; CI e GUI smoke aprovados), a mantenedora confirmou no Lenovo os cinco critérios solicitados: quatro controles presentes; avaliação START produz relatório de inicialização bloqueada; avaliação STOP produz relatório de encerramento bloqueado; ambos os controles de execução permanecem desabilitados; alteração para systemd-logind.service limpa o relatório anterior. Sem observações adicionais. Evidência declarada pela mantenedora, não observação independente; SHA local e relatórios integrais não fornecidos. Não comprova equivalência integral de diagnósticos, efeitos de jobs ou autorização operacional. Nenhuma execução real solicitada.

Próximo E3.3d: estender validation_interfaces para START e STOP, preservando ação, identidade, cobertura, política e diagnósticos; testes sintéticos negativos e ensaio local específico antes de concluir paridade descritiva. B01–B10 permanecem abertos.
