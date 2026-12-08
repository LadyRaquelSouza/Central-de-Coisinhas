# 12A1: inventário systemd

Consulta explícita, somente leitura, de list-unit-files e list-units --all em ambos os escopos. União por identidade textual e escopo; estados de arquivo e execução separados. Tipos de contexto incluem targets, slices, scopes, timers, mounts, devices, paths, automounts e swaps. Templates e aliases permanecem visíveis, sem resolução nesta fase. Identidades escapadas do systemd são preservadas como dados, nunca convertidas automaticamente em Resource gerenciável.

Runner reutiliza limites de 256 KiB e 10 segundos por consulta. Falhas, linhas desconhecidas e duplicatas invalidam a respectiva listagem, com indicação explícita de lacuna; outras listagens são preservadas. Limites podem tornar inventários grandes indisponíveis. Nenhum armazenamento, elevação, registro automático ou transmissão. Listagens disponíveis não garantem cobertura de todos os recursos, consistência temporal ou segurança. safe_for_mutation é sempre falso. Consultas de relações, resolução canônica, ativação indireta e consumidores serão implementadas separadamente. Testes automatizados sintéticos; validação exploratória de coleta Garuda real concluída após correção das identidades reservadas.

## Auditoria real: correção de identidades reservadas
O parser anterior rejeitava indiscriminadamente nomes iniciados por hífen, incluindo as unidades legítimas de contexto `-.mount` e `-.slice`, documentadas em https://www.freedesktop.org/software/systemd/man/latest/systemd.special.html. Aceitar somente essas exceções; preservar o separador `--` em consultas por identidade. Não ampliar recursos gerenciáveis. A correção é hipótese fundamentada para lacunas de inventário, ainda exige nova execução real; outras causas (limites, formatos, retorno de comandos) não estão descartadas. Nenhum inventário particular publicado.

## Validação exploratória
Reexecução consentida após PR #29: as quatro listagens foram processadas sem falhas registradas, e o filtro de seleção positiva funcionou. Isso valida a coleta básica neste ensaio, não a completude universal, relações, identidade canônica ou autorização. Inventários, contagens particulares e estados não são publicados.
