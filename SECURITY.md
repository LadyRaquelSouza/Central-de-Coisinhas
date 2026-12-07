# Segurança e privacidade

Projeto público. Use somente dados fictícios em código, documentação, exemplos, issues, PRs, fixtures e logs de CI.

Nunca publicar inventários reais de serviços, caminhos pessoais, nomes de máquinas, endereços privados, credenciais, tokens, configurações de terceiros, perfis de navegador, backups, snapshots ou logs não revisados. Não coletar telemetria nem enviar dados automaticamente. Relatórios locais não são automaticamente seguros para compartilhar; exigir revisão e sanitização antes de exportar.

Configuração e estado locais ficam fora do repositório. .gitignore é proteção auxiliar, não garantia. Revisar arquivos e diffs antes de qualquer envio, inclusive branches e commits que não serão mesclados.

## Operações
- Descoberta somente leitura; mutações apenas em recursos explicitamente cadastrados e autorizados.
- Proteger serviços essenciais e dependências críticas; negar ações desconhecidas ou ambíguas por padrão.
- Validar identificadores e caminhos; não interpolar comandos em shell nem executar scripts arbitrários de configuração.
- Elevação somente para operação administrativa específica, por mecanismo de autenticação do sistema; nunca executar toda a GUI como root, armazenar senhas ou configurar sudo sem senha.
- Não modificar perfis de navegador diretamente sem contrato seguro e explícito.
- Testes automatizados usam simuladores e dados sintéticos, não serviços reais.
- Workflows de CI com permissões mínimas; não executar contribuições não confiáveis com segredos ou privilégios de escrita.

## Relato de vulnerabilidade
Prefira o canal privado de reporte de vulnerabilidades do GitHub, se habilitado. Não publique credenciais, dumps ou dados pessoais em issues públicas. Caso não exista canal privado disponível, solicite um canal seguro sem divulgar detalhes sensíveis.
