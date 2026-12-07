# Núcleo de planejamento (etapa 03)

Modelos imutáveis de recursos, observações, capacidades, política explícita e planos descritivos. Execução e inicialização são dimensões independentes. A política padrão bloqueia mutações. Recursos protegidos, capacidades ausentes e estados incertos não permitem ações. Estados estáticos ou indiretos não são tratados como habilitação direta.

A simulação descreve a operação sem executar processos, escrever arquivos ou solicitar privilégios. Um plano permitido não constitui autorização efetiva: adaptadores e futuro executor devem revalidar identidade, cadastro, política, estado e dependências antes de qualquer mudança. A proteção de serviços essenciais e a análise de dependências reais serão implementadas nas etapas próprias; até então não há executor.

Identificadores usam um subconjunto conservador de caracteres; adaptadores deverão aplicar validações específicas e declarar limitações (por exemplo, nomes systemd escapados ainda não suportados). O indicador administrativo é conservador para operações de sistema; não concede privilégios. O contrato Observer permite consultas injetáveis, sem implementação operacional nesta etapa.

Testes usam somente recursos fictícios. Nenhuma configuração pessoal é armazenada no projeto.
