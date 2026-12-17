# E3.1 — avaliação de evidências pré-executor

Base 18f0439. Revisão documental de OPERATIONAL_BLOCKERS, VALIDATION_PLAN, PRE_EXECUTOR_AUDIT, E2_CONTRACT_REVIEW e RELEASE_PATH; decisões E2.4 incorporadas. Não é nova auditoria integral de código, consulta upstream ou ensaio local.

| Gate | Evidência aproveitável | Pendência concreta |
|---|---|---|
| B01 | Receitas históricas, listas registradas, perfil mediado, inventário E1 | Executar lotes G1/K1/D1/D2 de PUBLIC_EVIDENCE_PROCEDURE; revisão semântica e seleção compatível |
| B02 | Alegações específicas, política local, veto integrado | Evidência positiva autenticada por recurso/ação, revalidação; nunca inferir dispensabilidade |
| B03 | Ed25519, histórico sintético, armazenamento privado, cinco políticas aprovadas | Assistente de revisão, assinatura separada, cerimônia, autenticação, recuperação, tempo e baseline independente |
| B04 | Identidade canônica, janela de boot, preflight e consulta real | Proveniência e revalidação na fronteira; corridas e orçamento efetivo |
| B05 | Intervalos e correlação real PID/cgroup no recorte E1 | Domínio, identidade e atualidade na fronteira operacional; testes de corrida |
| B06 | Cobertura parcial explícita e restrições reais preservadas | Limites e evidência positiva específicos da ação; não exigir falsa completude |
| B07 | CLI e GUI STOP descritivos, invalidação visual | Paridade START/STOP, entradas compostas e revisão de call sites |
| B08 | ABI local e fixtures TCP/UNIX/D-Bus E1 | Corridas, semântica de jobs e ambiente descartável adequado |
| B09 | Veto independente em ações/grupos/perfis/restauração | Auditoria integral de entradas e desenho de fronteira restrita antes de 12G |
| B10 | Pesquisa e procedimento de revisão documentados | Processo efetivo de manutenção, atualização autenticada e histórico |

Todos os gates permanecem abertos operacionalmente. E1 não precisa ser repetida integralmente sem mudança relevante, regressão ou requisito novo. Aprovação de política não comprova implementação.

## Recortes de uso

- Leitura: disponível no recorte E1, com limitações explícitas; não certifica ausência de impacto.
- START de recurso próprio cadastrado: exige identidade, política e evidência positiva da ação, dependências, estado anterior e falhas; cadastro não prova posse.
- STOP: mesmos requisitos, mais análise de consumidores, compartilhamento e preservação de recursos previamente ativos; não inferir exclusividade.
- Projetos/perfis: preservar vetos individuais, não executar parcialmente por surpresa, tratar falhas e recuperação; ENABLE/DISABLE distintos.
- Recursos essenciais ou desconhecidos: veto preservado. Nenhum recorte novo autorizado.

## Proveniência documental

E2.2a: leitura direta do blob PKGBUILD registrada; nova tentativa raw não demonstrada no registro disponível, tratar indisponibilidade como histórica. E2.2b: reconferência pública de 16/12 não corroborada por evidência de aquisição disponível; tratar listas e versões como registros anteriores a verificar, inclusive quatro targets adicionais. Não apagar histórico nem atribuir confirmação independente. E2.2c: blob da receita lido, perfil mediado; insumos não verificados.

## Continuidade proposta

E3.2: especificar casos START/STOP de recursos próprios e compartilhados e critérios de aceitação por ação, sem inventário privado ou executor. Depois separar trilhas de implementação (paridade, assistente, fronteiras), evidência pública e ensaios controlados. Avaliar ambiente descartável compatível com Lenovo antes de solicitar ensaios; não exigir VM pesada sem avaliação. Reavaliar caminho crítico após delimitar essas entregas, sem prometer prazo. Nenhuma chave, instalação, mutação ou redução de gate nesta etapa.
