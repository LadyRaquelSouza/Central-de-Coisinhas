# CLI 10A

Entrada python -m central_de_coisinhas. Consultas explícitas status, memory, logs, metrics, autostart e registry. Saída JSON local; código 0 para sucesso, 1 para consulta indisponível ou dados inválidos, 2 para argumentos inválidos. Logs somente mediante solicitação, nunca transmitidos automaticamente. Métricas nesta fase incluem ocupação de memória e swap, não taxas intervalares. Cadastro, perfis, snapshots e planos serão integrados em 10B. Não há comandos de mutação de serviços, elevação ou executor. Testes simulam consultas.
