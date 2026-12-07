# Adaptador systemd: primeira fase

Consulta somente leitura de unidades service e socket, no escopo usuário ou sistema, através de systemctl show. Não exige elevação e não implementa start, stop, enable ou qualquer outra mutação. O runner é injetável e todos os testes simulam resultados, inclusive a chamada subprocess.

A identidade retornada deve coincidir com a solicitada; aliases e unidades não carregadas são tratados conservadoramente. Estados runtime-only, generated, transient e outros não mapeados permanecem desconhecidos, não equivalentes a desabilitado. Capacidades são indícios técnicos, não autorização. A análise de dependências, cadastro explícito, proteção de unidades críticas e executor ainda são pendentes. Nomes escapados e outros tipos de unidades não são suportados nesta primeira fase.

Falhas, timeout e ausência do executável produzem observação indisponível. Não há coleta de logs ou inventário real no CI. A validação em um Linux real será feita posteriormente, sob demanda.
