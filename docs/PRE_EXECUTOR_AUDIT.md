# Auditoria pré-executor ampliada

A: transações de registro e seleção (PR 104).
A2: serialização de perfis e preflight de ancestrais. Bloqueio consultivo não bloqueante; snapshots continuam create-only. Comparação opcional de perfil esperado sob lock; CLI/GUI ainda permitem substituição integral explícita. Preflight rejeita caminhos relativos, componentes .., links simbólicos, proprietários não confiáveis e ancestrais graváveis por grupo/outros, salvo diretório sticky de root (como /tmp). Não é percurso resistente a corrida por descritores; não protege de adulteração pelo mesmo UID. Próximo refinamento deve usar dir_fd e O_NOFOLLOW em cada componente para operações sensíveis, antes de habilitar executor. Configurações XDG via symlink passam a ser recusadas deliberadamente; não migrar automaticamente.

B: identidade, atualidade e orçamento temporal das observações.
C1: procedência das chaves e modelo de ameaça.
C2: revogação, rotação e resistência a regressões do histórico. Não prometer proteção completa contra agente com mesmo UID sem fronteira independente; não introduzir daemon residente ou privilégios apenas para isso.
D: auditoria integrada das decisões e barreiras.
E: revisão dos bloqueadores e condições de habilitação.
Depois: executor restrito, integração GUI e validação real descartável. B01/B03 ainda abertos. Nenhuma mutação habilitada.

## Auditoria A3.1
Primitivas de armazenamento por descritor: percurso desde raiz com O_DIRECTORY/O_NOFOLLOW, validação de cada inode e criação relativa; leitura privada e substituição atômica relativa ao mesmo descritor do flock. Registro migrado integralmente; sete testes incluindo renomeação de diretório durante transação. Operação continua no inode original se renomeado, não garante que caminho nominal permaneça atual. Não é fronteira contra mesmo UID, root, alterações de montagem ou escritores não cooperantes. Outros stores ainda reabrem por caminho após validação; próximo A3.2 migrar seleção, bundles e documentos/contratos legados por incrementos. Sem executor.

## Auditoria A3.2a — histórico de seleção
A3.1 (#106) entrou na main após CI Python 3.11–3.14 e GUI smoke no combinado exato. A seleção agora lê, compara e publica o histórico pelo descritor retornado pelo lock; leitura isolada também usa percurso por descritores. Permanecem a confirmação explícita, revalidação dos bundles, formato e limites de histórico, recusa de regressões e `safe_for_mutation = False`. Dois testes adicionais: vínculo da transação com o descritor do lock e recusa de histórico sem permissão privada. Suíte local: 837 testes coletados, 836 aprovados e um omitido; CI da entrega ainda obrigatório.

Isto não protege contra adulteração ou restauração pelo mesmo UID, nem migra a leitura/armazenamento dos bundles ou de contratos legados. Próxima etapa após CI e merge: A3.2b, migrar armazenamento de bundles preservando publicação create-only e revalidação, sem alterar confiança operacional.

## Auditoria A3.2b — bundles revisados
A3.2a (#108) integrada após [CI](https://github.com/LadyRaquelSouza/Central-de-Coisinhas/actions/runs/49445796151) e [GUI](https://github.com/LadyRaquelSouza/Central-de-Coisinhas/actions/runs/49445796200) no combinado exato. Bundles revisados agora leem e publicam pelo descritor do diretório; pai e filho devem ser privados mesmo em leitura. A publicação continua create-only: vincula arquivo temporário completo, sem sobrescrever revisão existente. Formato, limites, confirmação e verificação de assinatura/âncoras permanecem. Testes verificam que nenhuma revisão é substituída ou temporário retido após colisão, e que pai não privado é recusado em leitura e criação. Suíte local: 839 coletados, 838 aprovados, um omitido; CI e GUI pendentes para esta etapa.

Isto não autentica revisor ou relógio, não protege contra alterações pelo mesmo UID e não libera executor. Próxima etapa após aprovação: A3.2c, migrar perfis/snapshots preservando a política de substituição explícita e a criação exclusiva de snapshots; deixar os contratos legados isolados para etapa própria.

## Auditoria A3.2c — perfis e snapshots
A3.2b (#109) integrada após [CI](https://github.com/LadyRaquelSouza/Central-de-Coisinhas/actions/runs/49454108653) e [GUI](https://github.com/LadyRaquelSouza/Central-de-Coisinhas/actions/runs/49454108597) no combinado exato. Perfis comparam e publicam pelo mesmo descritor do lock; snapshots continuam apenas criáveis. Listagem valida pelo descritor visitado e propaga falhas de documentos. Pai e diretório final permanecem privados. Sem alteração de formato, integração operacional ou garantia contra restauração local. Três testes adicionais; 842 coletados localmente, 841 aprovados, um omitido; CI/GUI exigidos antes de incorporar.

Depois do piloto: concluir A3.2 para contratos legados em etapa isolada, mantendo rejeição por padrão. Em seguida, auditoria B somente descritiva. Nenhuma autorização de executor.

## Auditoria A3.2d — contratos legados
A3.2c (#110) integrada após [CI](https://github.com/LadyRaquelSouza/Central-de-Coisinhas/actions/runs/49462122301) e [GUI](https://github.com/LadyRaquelSouza/Central-de-Coisinhas/actions/runs/49462122308) no combinado exato. O armazenamento legado agora lista, valida e publica contratos pelo descritor do diretório, exigindo pai e diretório final privados. A importação continua exclusiva, exige inspeção e confirmação, não substitui um contrato e não o declara confiável. Listagem não confunde entrada ausente ou inválida com diretório inexistente. Três verificações adicionais; 845 testes locais (844 aprovados e um omitido), CI e GUI pendentes.

Com esta etapa aprovada e integrada, a próxima é B (identidade, atualidade e orçamento de observações, em modo descritivo). A mudança não libera mutações nem conclui a validação para 1.0. O roteiro continua exigindo evidência de confiança, validação em Linux/Garuda real e ambiente descartável antes de habilitar um executor. Não se presume aprovação de uma versão reduzida nem de publicação.

## Auditoria B1 — orçamento temporal aderente
A3.2d (#111) integrada após CI e GUI aprovados. Retomada pela mantenedora via ChatGPT, após extensão expressamente autorizada da sessão Pythin. B1 torna esgotamento de orçamento e regressão de relógio aderentes: exceção de orçamento não deriva mais de ValueError, e falhas de I/O também verificam o prazo. Lote no limite de 30 s descarta fontes dinâmicas, preservando diagnóstico descritivo e bloqueios. Cinco regressões sintéticas; CI pendente. Orçamento continua cooperativo, não timeout rígido de subprocessos ou procfs; identidade, relógio de boot/suspensão, revalidação e latência de consultas anteriores/posteriores permanecem pendentes. Próximo B2: auditar identidade e atualidade das observações em fronteiras de planejamento. Sem executor.

## Auditoria B2 — referência temporal no planejamento
B1 (#112) integrada após CI e GUI aprovados. Planejamento protegido compara intervalo de inspeção com relógio monotônico local como diagnóstico negativo, rejeita referência booleana, aliases duplicados e sinaliza lote no teto, observação futura ou antiga (idade desde início >=30s). Mantém alertas positivos de impacto mesmo quando antigos, sem autorizar nenhuma ação. Cinco testes adicionais, incluindo grupo/perfil/restauração. Não autentica origem ou domínio do relógio, não cobre suspensão/reboot nem datação do inventário e grafo prévios. Próxima B3: auditar fronteiras de coleta e transporte, identidade e relógio de boot/suspensão, sem autorizar executor. CI pendente.

## Auditoria B3.1 — transporte D-Bus
B2 (#113) integrada com CI e GUI aprovados. Corrigida opção busctl para --auto-start=no, conforme manual systemd (https://www.freedesktop.org/software/systemd/man/262/busctl.html). Transporte restringe argumentos aos cinco métodos descritivos do driver, preserva ausência de autorização interativa, acrescenta timeout de resposta em microssegundos arredondados para baixo, rejeita orçamento inferior a 1us e verifica prazo após espera do processo. Três testes novos e correção das expectativas nos três coletores. Não garante procedência do executável/endpoint, domínio de PID, continuidade do barramento, tempo de cleanup ou ausência de efeitos indiretos de conexão. Sem execução em Garuda real ou autorização operacional. Próxima B3.2: relógio de boot/suspensão e abrangência temporal da coleta. CI pendente.
