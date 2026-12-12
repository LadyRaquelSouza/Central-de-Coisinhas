# Blindagem de recursos e aplicações em uso

Requisito obrigatório antes de disponibilizar qualquer executor real. Descoberta ampla é somente leitura e nunca concede autorização. Não existe classificação universal de unidades essenciais nem prova geral de ausência de consumidores.

## Camadas
- Política de proteção obrigatória, independente do cadastro e impossível de remover pela CLI, GUI, perfil ou configuração local. Lista conservadora de identidades canônicas e categorias essenciais (boot, sessão, autenticação, armazenamento, dispositivos, rede, barramento, segurança, energia); regras específicas de distribuição quando verificadas. Não confiar apenas no nome, pacote ou descrição.
- Recursos desconhecidos ou com evidências insuficientes permanecem bloqueados; ausência de dependência registrada não demonstra segurança. Permitir somente operações explicitamente suportadas em recursos cadastrados e avaliados. Considerar também start/enable, conflitos e efeitos indiretos, não só stop/disable.
- Inventariar unidades instaladas e carregadas em ambos os escopos; incluir targets, slices, scopes, timers, mounts e outros tipos como contexto de análise, não como alvos de mutação. Resolver aliases/instâncias, relações diretas e reversas, ativação por socket/D-Bus/timer, Requires, Wants, BindsTo, PartOf, Conflicts e propagação; distinguir ordenação de requisito. Não marcar inventário completo apenas por list-dependencies.
- Proteção dinâmica de sessão e aplicações em uso: evidências locais de processos/cgroups, consumidores e relações conhecidas de aplicações. Conexões, processos e dependências observados não provam ausência de uso; quando inconclusivo, bloquear. Não encerrar aplicações, matar processos ou interromper trabalhos automaticamente. Desativar inicialização não deve parar execução.
- Planejador e executor compartilham a mesma política obrigatória; revalidar identidade, estado, dependências, consumidores e proteção imediatamente antes de cada ação. Mudanças ou dados insuficientes invalidam o plano. Não prometer eliminar corridas externas; limitar operações suportadas, interromper sequência em falha e relatar resultado real.
- Interface informa motivos de bloqueio e mantém recursos essenciais visíveis somente para consulta; sem botão de ignorar blindagem. Confirmação e autenticação não substituem proteção. Não usar sudo automático, mask, isolate, kill ou remoção de unidades como atalhos.

## Validação
Testes sintéticos de proteção não contornável por permissões, perfis ou snapshots; dependências transitivas, aliases, consumidores externos, sessão ativa, efeitos indiretos, dados ausentes e mudanças entre planejamento e execução. Testes reais apenas opt-in, primeiro leitura e depois unidades descartáveis em VM isolada. Não testar interrupção de serviços essenciais no computador cotidiano. Dados locais nunca enviados ou incluídos no repositório.

Referências técnicas: https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html e https://www.freedesktop.org/software/systemd/man/latest/systemctl.html.

Esta é uma especificação, não uma blindagem já implementada. A implementação e auditoria são bloqueadores de lançamento e precedem qualquer executor real.

## Sequência 12E
A revisão [REFERENCE_REVIEW.md](REFERENCE_REVIEW.md) permite iniciar a implementação pura da blindagem enquanto a pesquisa de referência permanece aberta. Primeiro incremento: veto obrigatório independente de permissões, identidades por adaptador/escopo, restrições aditivas, incerteza bloqueante e razões explícitas. Ausência de veto conhecido não autoriza ação. Integração aos planejadores e validação dos bloqueadores antecedem executor.

## 12E1: modelo puro inicial
protection.evaluate retorna motivos de veto obrigatórios, independentes de Policy. Baseline mínimo de identidades exatas de barramento, sessão, dispositivos, journal e autorização; não é lista completa nem resolve aliases. Proteções declarativas adicionais são união de motivos, inclusive XDG. Evidência ausente, divergente, desconhecida ou recurso/ação não suportado bloqueia. Evidence é modelo de entrada para futuro classificador confiável, não credencial nem prova produzida pelo coletor atual. Veto.safe_for_mutation sempre falso, mesmo sem motivos. Sem leitura, execução ou integração aos planejadores nesta entrega. Próximos incrementos: classificação fundamentada de categorias e identidades, ligação com contratos e confiança, integração uniforme aos planejadores, aliases e consumidores. Nenhuma alegação de proteção não contornável na aplicação até integração e testes de todos os caminhos.
