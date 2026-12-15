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
