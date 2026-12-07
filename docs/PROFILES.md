# Perfis e snapshots (etapa 08)

Perfis descrevem estado desejado por recurso; runtime e inicialização podem ser especificados independentemente. Snapshots preservam observações com timestamp e capacidades observadas, nunca permissões. A restauração usa cadastro, políticas, dependências e observações atuais, não a autorização antiga. Estados desconhecidos, estáticos, mascarados ou não representáveis impedem conversão integral em perfil de restauração. Não prometemos desfazer efeitos externos.

O formato JSON v1 distingue perfil e snapshot e valida campos, duplicatas e tamanho. Este PR implementa serialização em memória, não armazenamento em disco: a próxima integração deverá reutilizar armazenamento privado atômico, com perfis em XDG_CONFIG_HOME e snapshots em XDG_STATE_HOME. Nenhuma captura automática ou inventário pessoal é produzido.

Planos de perfil atualmente aceitam uma única categoria de mutação por vez, com ordenação e proteção do planejador de grupos. Planos mistos são bloqueados até simulação de fases e impactos indiretos. XDG ainda não tem integração operacional com o planejador. Nenhum executor, coleta real de dependências ou alteração de serviços nesta etapa. Testes sintéticos somente.
