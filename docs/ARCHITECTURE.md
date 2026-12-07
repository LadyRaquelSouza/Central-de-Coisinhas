# Arquitetura e contratos iniciais

Status: proposta para revisão. Nenhum código operacional nesta etapa.

## Objetivo
Gerenciador local de serviços e inicialização de aplicativos Linux, leve, modular, sem daemon próprio, telemetria ou dependência de rede.

## Núcleo
Separar apresentação (CLI/GUI), planejamento de ações, política de segurança, adaptadores de plataforma e persistência local. A primeira plataforma-alvo é Linux com systemd e KDE Plasma; outras combinações deverão detectar capacidades e declarar limitações. A linguagem do núcleo será escolhida na etapa de estrutura e testes; a interface gráfica não deverá controlar serviços diretamente.

## Contratos
- Identidade de recurso: adaptador, escopo (usuário/sistema) e identificador validado.
- Estado de execução e política de inicialização são independentes. Consultar ambos; representar estados desconhecidos, falhas, indisponibilidade, unidades estáticas, mascaradas e ativação indireta sem confundi-los com desligado.
- Operações: consultar, iniciar, parar, reiniciar, habilitar, desabilitar; somente quando suportadas pelo adaptador. Alterar inicialização não implica alterar execução.
- Descoberta somente leitura; cadastrar explicitamente recursos antes de permitir mutações.
- Plano de ação com pré-condições, impactos, dependências e necessidade de autorização; dry-run sem mutação nem elevação. Revalidar estado antes de executar. Reportar falhas parciais e resultado real.
- Dependências compartilhadas não serão encerradas se ainda necessárias; em caso de incerteza, preservar. Detectar ciclos e distinguir dependências declaradas pelo sistema das configurações locais.
- Perfis descrevem estado desejado; snapshots registram estado observado localmente. Restaurar mediante plano revisável; não prometer reversão de efeitos externos ou operações irreversíveis.
- Diagnóstico consulta logs e memória quando disponíveis; métricas podem incluir memória compartilhada e não devem ser somadas indiscriminadamente.
- Adaptadores iniciais: systemd usuário/sistema, sockets e XDG Autostart; integrações específicas de aplicativos posteriormente. Ativação por socket, D-Bus, timer ou dependência deve ser tratada explicitamente.
- XDG: preservar entradas globais; sobrescritas locais reversíveis, respeitando precedência e opções existentes.
- Interface sob demanda; nenhum processo próprio após fechar. Instalador não inicia, habilita ou modifica serviços gerenciados.

## Persistência
Configurações em XDG_CONFIG_HOME (fallback ~/.config)/central-de-coisinhas; estado e snapshots em XDG_STATE_HOME (fallback ~/.local/state)/central-de-coisinhas. Dados privados fora da árvore Git. Formatos versionados, escrita atômica, permissões restritivas, validação de esquema. Nenhuma execução de código arbitrário a partir da configuração.

## Testes
Adaptadores injetáveis, executor simulado, diretórios temporários e fixtures sintéticas. CI não usa sudo nem toca serviços reais. Testes manuais em Linux real serão opt-in, inicialmente somente leitura. Documentar compatibilidade e limitações antes da primeira versão estável.
