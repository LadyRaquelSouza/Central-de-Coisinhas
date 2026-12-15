# 12D2-P: revisão de referência e transição condicionada

## Resultado
A infraestrutura de coleta privada, filtro positivo, identidade, contratos v1–v3, composição e verificação estrutural de camadas foi implementada e testada. A descoberta básica, XDG e consultas seletivas de relações tiveram validação exploratória consentida. Isso encerra a preparação do recorte de pesquisa, não certifica um contrato operacional.

Recorte inicial: Garuda rolling, KDE em sessão gráfica reconhecida e evidência positiva do pacote de configuração Dr460nized. Não identifica a ISO original. As três camadas candidatas estão na revisão 2 (v2, v3, v2). Contêm 12 identidades preventivas, sem relações adicionais presumidas. A evidência do perfil está separada das regras. Fontes GitLab de manutenção e perfil foram consultadas via colaboração; não houve autenticação independente. Listas de pacotes Arch são mutáveis e precisam de reconfirmação.

## Pendências e responsáveis
| Pendência | Etapa responsável | Condição |
|---|---|---|
| Revisar origem e cobertura das unidades KDE, alternativas de login, autostart de manutenção, listas Live/Mhwd, condições e dependências do perfil | 12D, trilha de pesquisa ainda aberta | Antes de promoção do contrato |
| Blindagem independente de cadastro, proteção por identidade e categorias, restrições declarativas aditivas | 12E | Antes de qualquer executor |
| Aliases, grafo, ativação, consumidores, efeitos indiretos e divergência local | 12F | Antes de qualquer executor |
| Política de atualidade e verificação de confiança, seleção obrigatória efetiva | 12E/12F e 12J | Antes de confiar em contrato para operação; sem atalhos |
| Monitoramento upstream público | 12I | Antes do lançamento |
| Atualizações autenticadas, histórico, revisão humana de importação e seleção persistente | 12J | Antes do lançamento |
| Testes reais controlados, inclusive mutações somente em ambiente descartável | 12G/14 | Antes do lançamento |

## Decisão de sequência
Permitir desenvolvimento independente da etapa 12E em paralelo com a pesquisa 12D. Não marcar 12D como concluída formalmente nem mover arquivos de candidates para distribuição oficial enquanto lacunas de promoção permanecerem. O executor 12G depende da resolução dos bloqueadores de segurança e do contrato aplicável. Nenhum resultado de cobertura estrutural, CI ou presença de pacote substitui essas verificações.

Primeiro incremento 12E: modelo puro de decisão de veto obrigatório, independente de permissões locais, com motivos explícitos, identidades exatas por adaptador/escopo e restrições aditivas; evidência ausente ou desconhecida permanece bloqueada. Testar sem operações reais. A ausência de veto conhecido nunca equivale a autorização. Integrar a política aos pontos de planejamento em incrementos posteriores, antes do executor.

## Retomada após Marco I
A revisão dos registros existentes confirma que Live/Mhwd, resolução de dependências e semântica do construtor ISO continuam não demonstradas. Não houve nova consulta upstream nesta entrega; não promover candidatos. Avançar independentemente no modelo de criticidade por ação e retomar pesquisa em revisão fixa quando os arquivos públicos estiverem acessíveis.

## 12D3-A
Documentação pública reconfirmada para distinguir notificações, manutenção transacional e ambiente Live/Mhwd. Conteúdo fixado das listas ainda indisponível. Manter contratos candidatos; avançar em matriz explícita de cobertura e confiança sem inventar manifesto ou exigir inventário privado.

## Atualização 12D3-B
Matriz documental em REFERENCE_COVERAGE.md e contracts/research/coverage-matrix.json: 12 identidades candidatas em três camadas, lacunas explícitas e seis categorias de requisitos de promoção. Nenhuma nova verificação upstream, promoção ou autorização. Após CI e merge, iniciar 12J antecipada (modelo de confiança e autenticação), mantendo B01 aberto e validação real pendente.
