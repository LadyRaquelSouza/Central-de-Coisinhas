# Cadastro local (etapa 06)

Identidades descobertas não são autorizações. O cadastro explícito cria uma entrada protegida sem ações permitidas. Recursos ausentes também recebem política de negação padrão. O esquema JSON versão 1 valida campos, enumerações, duplicatas e tamanho máximo de 1 MiB. Adaptadores conhecidos: systemd service/socket e XDG Autostart do usuário. Não há executor ou interface de alteração de permissões nesta etapa.

O caminho padrão é XDG_CONFIG_HOME/central-de-coisinhas/registry.json, com fallback ~/.config. Diretório privado 0700 e arquivo 0600, pertencentes ao usuário. Escrita usa arquivo temporário, fsync e substituição atômica; não sobrescreve configuração inválida nem corrige permissões silenciosamente. Leitura não cria arquivos. Symlinks no arquivo e diretório final, hardlinks no arquivo e arquivos especiais são recusados.

Limites: armazenamento Linux, escritor único, diretórios ancestrais confiáveis; concorrência, bloqueio, proteção contra troca de ancestrais e revalidação no executor serão auditados antes de habilitar mutações. A descoberta XDG e consulta systemd existentes permanecem somente leitura; cadastro não dispara descoberta nem ações automaticamente. Integração de seleção/cadastro na CLI/GUI ocorrerá nas etapas próprias. Testes somente com dados sintéticos em diretórios temporários.
