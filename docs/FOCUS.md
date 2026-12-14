# Central Focus — geração de sessões especializadas (expansão futura)

Decisão de 2026-12-14: abandonar a proposta de gerenciador residente de desempenho. Preservar apenas a possibilidade de preparar ambientes especializados independentes da Central. Não é requisito da versão 1.0. Exploração suspensa até revisão explícita posterior ao lançamento.

## Arquitetura proposta
A Central configura previamente um perfil de sessão e seus componentes, podendo preparar a próxima entrada na sessão especializada. O sistema operacional executa a configuração sem depender de processo, daemon, GUI ou monitor da Central. Entrada e saída explícitas; preservar sessão convencional e caminho de recuperação. Não substituir automaticamente o ambiente padrão. Não exigir reinicialização integral quando uma sessão alternativa for suficiente.

Perfis possíveis: jogos, programação, escrita e objetivos personalizados. Iniciar somente os componentes necessários e selecionados, sem inferir que serviços do sistema podem ser desligados. Preservar rede, áudio, autenticação, dependências gráficas e licenças conforme o perfil. Steam/FFXIV é caso experimental, não promessa de compatibilidade ou desempenho.

Diagnóstico antes/depois opcional, sob demanda; nenhum monitor obrigatório. Não desenvolver Focus Soft como mecanismo residente. Nenhuma alteração automática de swap, drivers, serviços ou sessão padrão; qualquer futura configuração passa pelas proteções aplicáveis, consentimento e testes isolados.

## Histórico experimental
Protótipos locais de menu Openbox, sondagem PSS/SwapPss e monitor temporário não constituem implementação integrada nem validação de produto. Investigar resolução interna e carga gráfica, CPU e GPU, pressão de memória e atividade de swap em comparações controladas. Comparar algoritmos ZRAM somente após planejamento seguro e evidência de necessidade; não alterar swap automaticamente. Separar efeito de sessão, launcher e resolução. Nenhum ganho de FPS garantido. Coleta de GPU pode não estar acessível sem privilégios; não inventar valores. Testes suspensos por decisão da usuária; não exigir novas medições para retomar desenvolvimento principal.


## Fronteiras
Nenhuma coleta particular publicada; nenhuma telemetria. Nenhuma implementação Focus antecipada no caminho crítico de 1.0. Retomar somente após revisão de escopo, segurança e viabilidade.