# Cadastro local (etapa 06)

Identidades descobertas não são autorizações. O cadastro explícito cria uma entrada protegida sem ações permitidas. Recursos ausentes também recebem política de negação padrão. O esquema JSON versão 1 valida campos, enumerações, duplicatas e tamanho máximo de 1 MiB. Adaptadores conhecidos: systemd service/socket e XDG Autostart do usuário. Não há executor ou interface de alteração de permissões nesta etapa.

O caminho padrão é XDG_CONFIG_HOME/central-de-coisinhas/registry.json, com fallback ~/.config. Diretório privado 0700 e arquivo 0600, pertencentes ao usuário. Escrita usa arquivo temporário, fsync e substituição atômica; não sobrescreve configuração inválida nem corrige permissões silenciosamente. Leitura não cria arquivos. Symlinks no arquivo e diretório final, hardlinks no arquivo e arquivos especiais são recusados.

Limites: armazenamento Linux, escritor único, diretórios ancestrais confiáveis; concorrência, bloqueio, proteção contra troca de ancestrais e revalidação no executor serão auditados antes de habilitar mutações. A descoberta XDG e consulta systemd existentes permanecem somente leitura; cadastro não dispara descoberta nem ações automaticamente. Integração de seleção/cadastro na CLI/GUI ocorrerá nas etapas próprias. Testes somente com dados sintéticos em diretórios temporários.

## 12E2-D: edição explícita
policy_edit.revise/save substitui política de um recurso já cadastrado, sem transferência por aliases. Proteção local exige lista vazia; intenção de permitir exige ações explícitas. Identidades fundamentais exatas não podem ser desprotegidas pelo editor. Aliases e contratos continuam sujeitos à proteção independente na fronteira guarded, não são verificados pelo editor. Reutiliza armazenamento privado de escritor único; concorrência e confiança permanecem pendentes. Nenhuma operação de serviço.

## 12E2-E
Editor Qt reutiliza policy_edit e compara política carregada com a atual antes de salvar, sob hipótese de escritor único. Não é compare-and-swap atômico entre processos; concorrência permanece pendente. Sem autorização operacional.

## 12E2-F
Inspeção CLI/GUI lê registro local sob demanda e distingue intenção local, proteção, ausência de cadastro, ação não permitida e proteção de alias observado. Não confere autoridade; ausência de identidade consistente bloqueia intenção favorável. CLI encaminha registro também a planos de documentos, ainda sem observações atuais. Sem alterações de serviços.

## Auditoria pré-executor A
Bloqueios consultivos Linux flock, não bloqueantes, em arquivos privados estáveis por registro e seleção. CLI/GUI usam transações de leitura-modificação-publicação; comparação de política esperada ocorre dentro do bloqueio. Seleção revalida e publica sob bloqueio. Oito testes de contenção e falhas. Não remover arquivos de lock durante uso. Escritores cooperantes apenas; não protege contra mesmo usuário malicioso, troca de ancestrais, rollback local ou escritores antigos. API de substituição integral sem expected continua disponível para uso explícito. Perfis e demais armazenamentos ainda requerem auditoria. Após CI e merge, revisar identidade, atualidade e orçamento de observações, sem habilitar executor.

## Auditoria pré-executor A2
Perfis serializados por flock e comparação opcional de documento esperado; preflight de ancestrais em armazenamento privado, quatro testes adicionais. Ainda não é percurso por descritores resistente a corrida nem proteção contra mesmo UID. Substituição integral explícita CLI/GUI mantida. Roteiro ampliado em PRE_EXECUTOR_AUDIT.md; próxima revisão deve completar segurança de caminhos por descritores antes de B. Sem executor.

## Auditoria A3.1
Primitivas de armazenamento por descritor: percurso desde raiz com O_DIRECTORY/O_NOFOLLOW, validação de cada inode e criação relativa; leitura privada e substituição atômica relativa ao mesmo descritor do flock. Registro migrado integralmente; sete testes incluindo renomeação de diretório durante transação. Operação continua no inode original se renomeado, não garante que caminho nominal permaneça atual. Não é fronteira contra mesmo UID, root, alterações de montagem ou escritores não cooperantes. Outros stores ainda reabrem por caminho após validação; próximo A3.2 migrar seleção, bundles e documentos/contratos legados por incrementos. Sem executor.
