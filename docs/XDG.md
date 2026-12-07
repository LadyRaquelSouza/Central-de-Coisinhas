# XDG Autostart: observação

Inventário somente leitura de entradas .desktop nos diretórios autostart definidos por XDG_CONFIG_HOME e XDG_CONFIG_DIRS, em ordem de precedência. A entrada de maior prioridade vence mesmo quando Hidden=true ou ilegível. Nunca modificar entradas globais nesta fase.

A elegibilidade é uma avaliação limitada, não o estado de execução de um aplicativo. Hidden, OnlyShowIn, NotShowIn e TryExec são interpretados conservadoramente; condições específicas de ambientes, ativação D-Bus e formatos não suportados são desconhecidos. Não executar Exec nem TryExec; apenas consultar disponibilidade do executável. Nomes fora do subconjunto aceito são omitidos e o inventário é marcado incompleto. Falhas de leitura de diretório interrompem a descoberta e sinalizam incompletude.

O futuro adaptador de mutações deverá preservar entradas locais existentes, criar sobrescritas reversíveis e distinguir alteração de política de execução imediata. Integração com modelos de recursos e autorização será feita após cadastro e política local. Nenhum arquivo real é modificado nos testes; fixtures temporárias e dados fictícios apenas.
