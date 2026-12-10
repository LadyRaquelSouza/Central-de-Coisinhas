# XDG Autostart: observação

Inventário somente leitura de entradas .desktop nos diretórios autostart definidos por XDG_CONFIG_HOME e XDG_CONFIG_DIRS, em ordem de precedência. A entrada de maior prioridade vence mesmo quando Hidden=true ou ilegível. Nunca modificar entradas globais nesta fase.

A elegibilidade é uma avaliação limitada, não o estado de execução de um aplicativo. Hidden, OnlyShowIn, NotShowIn e TryExec são interpretados conservadoramente; condições específicas de ambientes, ativação D-Bus e formatos não suportados são desconhecidos. Não executar Exec nem TryExec; apenas consultar disponibilidade do executável. Nomes fora do subconjunto aceito são omitidos e o inventário é marcado incompleto. Falhas de leitura de diretório interrompem a descoberta e sinalizam incompletude.

O futuro adaptador de mutações deverá preservar entradas locais existentes, criar sobrescritas reversíveis e distinguir alteração de política de execução imediata. Integração com modelos de recursos e autorização será feita após cadastro e política local. Nenhum arquivo real é modificado nos testes; fixtures temporárias e dados fictícios apenas.

## Limites de leitura (12D2-H)
Cada entrada é aberta sem seguir symlink final, com O_NONBLOCK e verificação de arquivo regular por fstat; leitura limitada a 128 KiB mais um byte de controle. FIFO, diretório, symlink, arquivo grande ou erro de interpretação tornam a entrada desconhecida e inventário incompleto, sem fallback para entrada global. Limites conservadores: 16 raízes e 4096 entradas por diretório (inclusive arquivos não desktop); excesso sinaliza incompletude. Diretório excessivo interrompe descoberta para evitar presumir ausência de override. Não há garantia de prazo global: ancestrais, montagens remotas, consultas de executável e operações de filesystem ainda podem bloquear. Symlinks legítimos ficam desconhecidos nesta fase; futura resolução segura requer revisão. Nenhuma alteração de arquivos reais. Testes sintéticos e auditoria real posterior.

## Validação exploratória 12D2-I
Após PR #31, ensaio consentido em Garuda real concluiu a descoberta XDG sem diagnóstico de incompletude e o filtro positivo funcionou. Isso não demonstra elegibilidade de todas as entradas nem valida mutações. Nenhuma identidade particular, contagem, caminho ou estado de máquina é publicado.
