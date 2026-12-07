# Dependências e ações agrupadas (etapa 07)

Planejamento puro sobre observações e grafo explícito de dependências obrigatórias. Arestas distinguem origem local e sistema; ainda não há coletor real de relações systemd. A completude deve ser fornecida explicitamente pelo futuro coletor e validada pelo executor, nunca presumida a partir do cadastro. Inclui relações reversas e recursos não cadastrados.

Ações são limitadas à seleção explícita. Início ordena dependências antes dos dependentes; parada inverte a ordem e bloqueia dependentes externos ativos ou incertos, inclusive transitivos. Não desliga automaticamente dependências compartilhadas. Ciclos, observações ausentes, políticas individuais negadas e grafo incompleto bloqueiam o plano inteiro. Não há execução parcial de plano negado. Reinício agrupado e mudanças de inicialização com relações presentes são bloqueados até análise específica de impactos.

Limitações: grafo representa requisitos, não toda a semântica de systemd (Wants, ordering, socket activation, PartOf etc.). Coleta e validação real dessas relações, revalidação de estados, proteção crítica, efeitos indiretos, autorização e recuperação de falhas permanecem condições para disponibilizar executor. Nenhum comando real é executado. Fixtures sintéticas apenas.
