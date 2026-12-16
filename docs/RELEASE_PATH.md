# Caminho crítico para 1.0

Revisão de 2026-12-14, após PR #82 aprovado e incorporado. Estimativas de entregas (PRs substanciais, não commits nem horas) são heurísticas de planejamento, não prazos ou certificação. Falhas, mudanças upstream e resultados de ensaios podem ampliar o trabalho.

## Escopo proposto
Central local para ecossistemas personalizados, Garuda/KDE como recorte inicial, sem daemon ou telemetria. Cadastro, organização por projeto, dependências, perfis, snapshots, diagnóstico, consulta e operações explicitamente suportadas e revalidadas. Componentes desconhecidos e essenciais permanecem bloqueados. GUI e CLI utilizáveis; instalação e remoção não alteram serviços por surpresa. Focus residente abandonada; geração de sessões independentes fica fora de 1.0. Outras distribuições e integrações especializadas extensas não são requisitos do primeiro recorte.

## Entregas restantes (faixa indicativa)
| Bloco | PRs estimados | Critério de saída |
|---|---:|---|
| 12F6-D/E: orquestração, identidade e consulta | 4–7 | Fluxo local explícito, referência temporal, cobertura e diagnósticos na CLI/GUI |
| 12D/E: referência Garuda e criticidade | 4–8 | Recorte positivo revisado, classificação por recurso/ação e política explícita; nenhuma promoção por ausência de evidência |
| 12J antecipada: confiança e seleção de contratos | 4–8 | Autenticidade, revisão, seleção persistente, histórico, recuperação e testes negativos |
| Validação pré-executor | 3–6 | Ensaios de leitura consentidos e critérios de segurança satisfeitos |
| 12G: executor restrito | 5–9 | Revalidação por ação, falhas e interrupção, testes descartáveis, integração CLI/GUI |
| 12H: fluxo de projetos e acabamento funcional | 4–7 | Agrupamento, políticas, perfis multirrecurso, XDG e diagnóstico; integrações mínimas úteis |
| 12I/J: manutenção e revisão upstream | 2–4 | Revisão pública periódica e atualizações autenticadas revisáveis, sem auto-merge |
| 13: instalação/remoção | 2–4 | Instalação reproduzível e remoção segura, documentação |
| 14/15: validação e lançamento | 3–6 | Regressão, ensaios em Linux, privacidade, documentação, release |
| Total indicativo | 31–59 | Não equivale a percentual de conclusão ou prazo |

A ordem pode intercalar trilhas independentes; não iniciar executor enquanto bloqueadores aplicáveis persistirem. Não usar número de PRs anteriores como denominador de conclusão. O acesso a Linux real e ambiente descartável é requisito de validação, não substituível por CI. Se a segurança do escopo pretendido não puder ser demonstrada, restringir operações ou adiar lançamento; não liberar por calendário.

## Próxima ação
Após revisão deste PR documental, retomar 12F6-D: orquestração local de consultas somente leitura. Manter matriz OPERATIONAL_BLOCKERS como fonte de critérios de segurança; atualizar estimativas após cada bloco, não a cada commit.

## Revisão Marco I (12F6-F)
CLI e GUI compartilham investigação explícita, resumo descritivo e restrições fundamentais positivas; GUI invalida resultado de seleção divergente. Encerramento continua desabilitado. O bloco de implementação está submetido a revisão final automatizada, não certificado em Linux real. Próxima trilha: 12D/E, revisão de fontes Garuda e modelo positivo de criticidade por recurso/ação, antes de confiança 12J e validação pré-executor. Estimativa restante por blocos da tabela, excluindo o primeiro: 27–52 PRs (referência intermediária ~40), sujeita a revisão. Não inferir percentual real por número de PRs.

## Critério funcional reafirmado em 2026-12-15
1.0 deve atender tanto economia de recursos quanto ativação sob demanda de ambientes cadastrados (ex.: Ateliê Editorial). Validar START e STOP com igual prioridade em CLI/GUI e fluxo de projetos: ação explícita, políticas por ação, dependências, recursos previamente ativos, falhas parciais, compartilhamento e recuperação sem inferir posse. ENABLE/DISABLE não se confundem com START/STOP. Não liberar operações por calendário nem substituir ensaios descartáveis e reais. Esta reafirmação não antecipa Focus ou executor nem garante integração específica sem conhecer os serviços reais.

## Auditoria E — consolidação
D2 (#125) integrada após CI e GUI aprovados. [VALIDATION_PLAN.md](VALIDATION_PLAN.md) consolida B01–B10, prioridade funcional e sequência E1–E3. Lenovo como referência; inicializadores e serviços próprios, START/STOP equivalentes, sem monitor residente obrigatório. Preflight manual opcional somente leitura. Próxima E1: kit de validação local; E2 decisões de confiança; E3 avaliação de evidências. Nenhum bloqueador operacional encerrado, nenhuma chave real ou executor. Entrega documental, CI pendente.
