# E3.4d1 — Registro de revisão editorial

Base 3cf2e35 (#172), CI e GUI smoke aprovados. Especificação proposta, sem implementação, autorização ou alteração de autoridade. Complementa CONTRACT_REVIEW_ASSISTANT.md e ANCHOR_PROVISIONING.md.

## Objeto e fronteira

A revisão é local, explícita e relativa a um snapshot exato. O relatório integrado atual não é um registro vinculante: não contém todos os dados de assinatura, âncoras e tempo, e seu modelo Python não define uma serialização estável. Não serializar repr, pickle ou objetos arbitrários. Não aceitar relatório fornecido como prova de que o avaliador foi executado.

## Snapshot proposto (schema 1)

- Identidade e SHA-256 dos bytes do candidato; identidade e digest do baseline ou ausência explícita.
- Digest dos bytes do manifesto e assinatura ou ausência explícita.
- Conjunto de âncoras fornecidas: identidade, digest da chave pública e todos os campos que influenciam verificação (escopo, validade, revogação e demais metadados aplicáveis). Não incluir chave privada. Ausência explícita. Procedência não autenticada.
- Data de referência declarada, versão do esquema e versão identificável do avaliador.
- Evidências em ordem de apresentação, cada uma com URL, alegação e digest dos bytes; associação ao candidato. Sem inferência de autenticidade.
- Relatório integral: resultados de avaliação, comparação, mudanças antes/depois, diagnósticos e lacunas. Não omitir alertas por conveniência. Veto operacional constante.

A implementação deverá definir projeção explícita de todos os tipos aceitos, incluindo recursos, datas, tuplas, ausência e enumerações; JSON UTF-8 canônico com chaves ordenadas, separadores fixos, sem floats, sem chaves duplicadas e sem normalização Unicode implícita. Ordem de listas preservada. Hash SHA-256 com domínio e versão distintos para snapshot e registro. Limites de tamanho e profundidade definidos antes de decodificação. Esquemas desconhecidos rejeitados. Vetores de teste fixos exigidos. Não usar a serialização genérica de dataclasses como contrato de interoperabilidade.

## Decisão explícita

Registro proposto: schema, digest do snapshot, decisão (reject, defer, recommend-for-signing), identidade declarada da revisora, data declarada da decisão, justificativa não vazia e digest do registro. Nenhum valor padrão favorável. Cancelamento não gera registro. recommend-for-signing significa recomendação editorial, não assinatura, autenticação ou promoção. O digest não autentica autora, relógio ou armazenamento.

Recomendação favorável deve ser bloqueada para divergência de identidade, regressão de revisão/esquema, alteração de bytes na mesma revisão, manifesto divergente, emissão futura, assinatura fornecida sem verificação válida e entradas inválidas. Candidato ainda não assinado pode ser revisado para futura assinatura. Ausência de baseline ou evidência, procedência não verificada e conflitos não avaliados exigem tratamento explícito; até política de aceitação específica, não habilitar recomendação favorável nesses casos. Não criar exceções silenciosas. Rejeição ou adiamento podem documentar relatório válido com impedimentos. Entrada malformada não produz snapshot revisável.

## Invalidação e transferência

Qualquer mudança nos bytes, presença/ausência, ordem vinculada, metadados de âncoras, data de referência, versão do avaliador ou relatório invalida a correspondência anterior. Recalcular snapshot a partir das entradas originais, nunca confiar em digest ou booleano fornecido isoladamente. Mudança de decisão ou justificativa exige novo registro. Registro antigo permanece histórico, não é reutilizado. Não atualizar silenciosamente. Revalidação deve ocorrer no momento de confirmar e no futuro assinador separado; a transferência e a persistência exigem especificação própria. Sem autenticação, proteção contra rollback ou garantia de atomicidade nesta fase.

## Sequência e testes

1. E3.4d2: snapshot puro, projeção explícita, limites, vetores e testes de alteração de cada entrada; auditar tipos e APIs antes de implementar.
2. E3.4d3: decisão explícita e verificação de correspondência, testes negativos, sem persistência.
3. E3.4d4: apresentação local e confirmação/cancelamento; testar paridade e ausência de efeitos laterais. Se houver impedimentos de segurança, manter apenas revisão descritiva.

Testar ausência versus vazio, alteração de um byte, mudança de data, âncora com mesma chave e escopo diferente, evidência reordenada, diagnóstico alterado, relatório incompatível, versão desconhecida, cancelamento, decisão não reconhecida e tentativa de reutilização. Não usar chaves de produção, inventário pessoal ou rede. Todos os caminhos mantêm safe_for_mutation false.

B01–B10 permanecem abertos. CI e revisão documental exigidos antes de incorporar.

## E3.4d2a — snapshot de emissão

Base 766dfd3 (#173), CI e GUI aprovados. Projeção explícita dos modelos atuais, falha em deriva de campos, JSON UTF-8 ordenado, domínio SHA-256 versionado, limite de saída 8 MiB. Snapshot recompõe relatório a partir das entradas; assinatura e âncoras vinculadas por digest, escopo e ordem. Anchor atual só possui signer_id, public_key, contract_ids; validade/revogação não simuladas. Seis métodos de teste. Sem decodificador de snapshot, persistência ou decisão. E3.4d2b deverá conferir projeções de recursos e mudanças, vetores fixos independentes, limites e política de versão do avaliador antes de d3. CI pendente. B01–B10 abertos.

## E3.4d2b — auditoria de emissão

Base fd73706 (#174), CI e GUI aprovados. Conferidos campos de Resource, Scope, Protection e AdditionalDependency; projeção atual corresponde aos modelos. Vetor sintético schema 2 sem assinatura, baseline ou evidência: JSON esperado construído separadamente e SHA-256 calculado em Python fora do módulo, digest 624dc2e5d7d8fb02d24e3706efc779683b75ac1550d612f9308f9d318ee1f677. Testes fixam bytes e digest, projeções de proteção/dependência com Unicode, limite de saída por fronteira reduzida e alteração da versão. Não é ensaio de carga de 8 MiB nem vetor criptográfico de assinatura positiva. EVALUATOR deve mudar sempre que semântica, diagnósticos ou projeção do avaliador mudarem; revisão de diff e atualização explícita dos vetores exigidas, sem migração silenciosa. Identificador manual não autentica código instalado. Limite atual é de saída, não garantia de pico de memória; decodificação externa permanece fora do escopo. Próximo d3: recomputar snapshot a partir das entradas, permitir rejeição/adiamento explícitos; recomendação favorável continua bloqueada até política específica. CI pendente. B01–B10 abertos.

## E3.4d3 — decisão editorial em memória

Base 8b42647 (#175), CI e GUI aprovados. confirm exige snapshot exibido e recomputação integral das entradas, compara bytes e digest, aceita somente reject/defer explícitos. Registro schema 1 com domínio SHA-256 separado, identidade/data declaradas, justificativa e digest do snapshot. Limites iniciais: identidade 128 caracteres, justificativa 2048, texto imprimível não vazio. corresponds recalcula registro e snapshot; correspondência não autentica autoria, relógio ou integridade contra falsificação deliberada. Cancelamento não chama confirm; valor cancel é rejeitado. Recomendação favorável bloqueada incondicionalmente nesta fase. Sete métodos de teste. Sem persistência, transferência, autorização ou interface. E3.4d4 deverá apresentar relatório integral e confirmação/cancelamento explícitos; não ocultar lacunas. CI pendente. B01–B10 abertos.

## E3.4d4a — página de inspeção

Base 21b85db (#176), CI e GUI aprovados. Nova página Revisão, seleção explícita de candidato JSON, leitura limitada e relatório integral em texto simples com digest. Data declarada editável; mudança, cancelamento ou erro limpam snapshot anterior. Sem manifesto, baseline, assinatura, âncoras ou evidências nesta primeira interface; ausência visível no relatório. Três testes Qt opcionais. Leitura síncrona de arquivo selecionado ainda não protege contra arquivo especial ou bloqueio de I/O; endurecer seleção/leitura e integrar controlador de tarefas antes de uso real. E3.4d4b: entradas compostas e leitura segura; d4c: decisão explícita e cancelamento, paridade e validação visual. Sem persistência ou autorização. CI pendente. B01–B10 abertos.

Correção de #177: CI 50063624682 e GUI smoke 50063616499 falharam por expectativas antigas de cinco páginas. Atualizado contrato explícito de seis rótulos, navegação real Revisão/Diagnósticos e movidos os três testes de revisão para test_gui.py, executado pelo workflow GUI smoke com Qt obrigatório. Nova execução pendente; não avançar d4b antes de aprovação.

## E3.4d4b1 — captura limitada em worker

Base ad1f4f6 (#177), CI e GUI aprovados. Captura Linux com pré-verificação de arquivo regular, O_NOFOLLOW final, O_NONBLOCK, fstat, limite de bytes e comparação de identidade/metadados antes/depois da leitura. Fecha descritor em finally. Worker compartilhado para leitura; cancelamento ou alteração de data descarta entrega por geração, não interrompe I/O. Três testes de captura e um smoke de cancelamento. Não garante timeout de filesystem remoto, rejeição de links em diretórios ancestrais, ausência de corrida na abertura de dispositivo substituído ou snapshot atômico contra escritor adversarial. Avaliação e renderização ainda síncronas. Entradas compostas ficam em d4b2 após aprovação. Sem autorização. CI pendente. B01–B10 abertos.

## E3.4d4b2a — entradas complementares binárias

Base f6e3c5e (#178), CI e GUI aprovados. Seleção explícita de baseline, manifesto e assinatura binária de 64 bytes por worker existente, limites específicos, estado de presença e invalidação ao substituir/cancelar. Selecionar candidato após complementos recompõe snapshot; limpar revisão remove complementos. Três testes Qt de paridade, cancelamento e assinatura sem manifesto. Ainda sem âncoras ou evidências na GUI; assinatura sem âncora não estabelece confiança. Complementos permanecem em memória ao trocar data ou candidato, presença visível; sem persistência. Avaliação/renderização síncronas e limites de captura anteriores permanecem. Próximo b2b: âncoras/evidências explícitas, paridade e avaliação em worker. CI pendente. B01–B10 abertos.

## E3.4d4b2b1 — âncoras e evidências locais

Base 6e43d96 (#179), CI e GUI aprovados. Inclusão explícita de chave pública binária de 32 bytes, signatário e escopo; evidência com URL HTTPS declarada, alegação e arquivo local até 64 KiB. Até 64 entradas de cada tipo; validação em worker, descarte de entrega obsoleta, contagem visível. Sem consulta de URL, autenticação, chave privada ou provisionamento. Limpeza integral remove entradas; edição/remoção individual ainda não disponível. Dois testes Qt de captura, paridade de evidência e rejeição de âncora sem assinatura. Avaliação/renderização ainda síncronas; próximo b2b2 deve mover avaliação ao worker e testar paridade composta e invalidação antes de d4c. CI pendente. B01–B10 abertos.

## E3.4d4b2b2 — avaliação em worker

Base 9e212b1 (#180), CI e GUI aprovados. Seleção de candidato captura data e cópia das entradas, executa leitura, snapshot e formatação no mesmo worker; entrega por geração, sem consultar widgets no worker. Bytes e parâmetros revisados retidos em memória para futura confirmação; invalidação limpa ambos. Helper síncrono permanece para testes diretos. Um novo teste Qt de paridade composta e thread; teste anterior de cancelamento continua aplicável. Inserção de texto no widget ainda na thread gráfica; sem garantia de latência, timeout ou cancelamento de I/O. CI pendente. Antes de confirmação, revisar limites de profundidade/entrada do snapshot e correspondência estrita. B01–B10 abertos.

Indicador solicitado pela mantenedora: apresentar em cada avanço progresso global 1.0 separado do incremento E3.4. Referência inicial: 15/24 etapas principais do ROADMAP concluídas (62,5%, pesos iguais, infraestrutura 12E incluída); não mede esforço restante, segurança ou prazo. Atualizar quando estado das etapas mudar; não contar PRs como percentual global.
