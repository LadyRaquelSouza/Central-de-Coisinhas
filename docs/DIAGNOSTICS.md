# Diagnósticos 09B

Consultas explícitas por unidade service/socket usando systemctl show (MemoryCurrent) e journalctl no boot atual, com escopos separados. Memória indisponível não equivale a zero. MemoryCurrent é contabilidade de cgroup, pode incluir cache e não deve ser somada indiscriminadamente a outras métricas. Não é uma medida de RSS exclusiva.

Logs: padrão 50 linhas, máximo 200, limite de 256 KiB de saída e timeout de 10 segundos. Saída excessiva é recusada, não armazenada. Sem shell, sudo, paginação, acompanhamento contínuo, exportação ou persistência. Caracteres de controle são escapados. Um resultado vazio ou bem-sucedido não garante acesso ao journal completo: permissões e configuração local podem restringir visibilidade. Logs podem conter informações sensíveis e devem ficar locais; a interface futura não deve copiar ou transmitir automaticamente.

O runner limita leitura de stdout, descarta stderr e encerra o processo em falhas. Testes de comandos usam resultados simulados ou processos Python sintéticos, nunca systemctl/journalctl reais. Validação em Linux real e integração com perfis/CLI/GUI permanecem pendentes.
