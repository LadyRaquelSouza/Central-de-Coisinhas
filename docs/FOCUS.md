# Central Focus — proposta futura

Estado: exploração suspensa; não implementada como componente da Central. Retomar após a infraestrutura de proteção e revisar escopo em 12H; não é requisito adicional da primeira versão estável sem decisão explícita.

## Objetivo
Perfis de concentração de recursos para estudo, programação, escrita e jogos, com diagnóstico antes/depois e restauração consentida. Não prometer desempenho nem tratar menor RSS como sucesso.

## Componentes propostos
- Probe: capacidades locais, sessão gráfica, memória disponível, PSS e SwapPss, PSI, atividade intervalar de swap, ZRAM (dados originais, comprimidos e alocação física), CPU/GPU, frequência e temperatura quando acessíveis. Métricas ausentes permanecem desconhecidas; PSS não inclui toda memória do kernel/GPU, e swap ocupada não prova paginação ativa.
- Focus Soft: fechamento consentido de aplicações, respeitando trabalho não salvo; sem encerramento indiscriminado de processos ou serviços.
- Focus Session: sessão gráfica alternativa leve, inicialmente X11/Openbox como hipótese de compatibilidade, entrada e retorno explícitos ao login, acesso de recuperação. Não substituir sessão padrão automaticamente.
- Launch: perfis legítimos de inicialização direta e interfaces reduzidas, preservando autenticação, licenças e dependências; sem contorno de autenticação.
- Monitor: coleta temporária opt-in, intervalo inicial experimental de cinco segundos, instância única, encerramento exclusivamente próprio, relatórios locais com nomes fixos e sobrescrita explícita; sem daemon permanente, escalonamento de privilégios ou telemetria.
- Restore: restauração revalidada de alterações autorizadas; não prometer recuperar documentos não salvos ou estados de aplicativos.

## Continuidade dos experimentos
Protótipos locais de menu Openbox, sondagem PSS/SwapPss e monitor temporário não constituem implementação integrada nem validação de produto. Investigar resolução interna e carga gráfica, CPU e GPU, pressão de memória e atividade de swap em comparações controladas. Comparar algoritmos ZRAM somente após planejamento seguro e evidência de necessidade; não alterar swap automaticamente. Separar efeito de sessão, launcher e resolução. Nenhum ganho de FPS garantido. Coleta de GPU pode não estar acessível sem privilégios; não inventar valores. Testes suspensos por decisão da usuária; não exigir novas medições para retomar desenvolvimento principal.

## Fronteiras
Não incluir dados de máquinas, inventários, caminhos pessoais, logs ou medições reais no repositório. Testes sintéticos e referências públicas. Não introduzir mutações de serviços, drivers, swap ou sessão sem as proteções e revalidação do roadmap. Qualquer futura mudança de escopo ou inclusão no lançamento exige revisão explícita.
