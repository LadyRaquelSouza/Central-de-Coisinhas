# C1.2 — Provisionamento independente de referências

## Autoridade editorial aprovada; provisionamento ainda pendente

Separar a autoridade editorial dos contratos da distribuição Linux: uma assinatura de contrato da Central não implica endosso do Garuda. Não atribuir chaves a terceiros sem evidência. Nenhuma chave de produção será gerada nesta etapa.

## Cerimônia proposta

1. Identificar a autoridade responsável e documentar a delegação por contrato, antes de obter o bundle.
2. Obter a chave pública e seu fingerprint SHA-256 dos 32 bytes raw Ed25519 por canal autenticado independente do bundle. Registrar a origem e a evidência da autenticação. Dois endereços no mesmo domínio não constituem necessariamente canais independentes.
3. Conferir integralmente os 64 caracteres hexadecimais, identidade e escopo exato; não aceitar TOFU, fingerprint abreviado ou chave oferecida apenas pelo bundle.
4. Revisar a referência em sessão controlada, com confirmação explícita vinculada aos dados exatos. Registrar quem revisou, método, data declarada e evidência; uma confirmação local não autentica a identidade humana.
5. Antes de provisionar, exigir política de validade, revogação, rotação e resistência a regressão (C2). Não aceitar uma chave nova automaticamente por falha da anterior.
6. Manter a chave privada fora da Central, sem envio a CI, logs ou repositório. A distribuição de referências públicas deverá ter autenticidade independente e mecanismo de atualização revisado.

## Limites e critérios de aceitação

- Sem canal independente comprovado: referência indisponível, sem confiança operacional.
- Divergência de fingerprint, identidade ou escopo: rejeitar; não substituir automaticamente.
- Fonte ou revisor não autenticado: somente diagnóstico descritivo.
- Data local não constitui tempo confiável; histórico local não resiste a rollback por mesmo UID.
- Não criar daemon, elevar privilégios ou impor serviço remoto para resolver essas lacunas sem decisão explícita.
- Comprometimento da autoridade, canal, máquina ou ambos os conjuntos de dados permanece ameaça residual.
- START e STOP, assim como demais mutações, continuam bloqueados independentemente da correspondência criptográfica.

## Evidência necessária antes de implementação operacional

A mantenedora deverá aprovar a autoridade, canal de distribuição, custódia, método de autenticação de revisão e política de recuperação. C2 pode desenvolver modelos e testes sintéticos sem essas decisões, mas não provisionar chaves reais. D deverá testar rejeição de referências ausentes, divergentes, revogadas e regressivas, inclusive em grupos e perfis. E deverá verificar evidências reais antes de qualquer habilitação.

Esta etapa é deliberadamente documental: não existe ainda fonte independente autenticada, e inventar um indicador booleano de confiança não resolveria essa ausência.


## E2.4a — decisão editorial de 2026-12-16

A mantenedora Raquel aprovou explicitamente, em conversa de desenvolvimento, o modelo em que ela detém a autoridade editorial inicial dos contratos da Central, com possibilidade de delegação futura explícita e delimitada. Colaboradores e agentes de IA podem pesquisar, elaborar e revisar propostas, mas não recebem autoridade autônoma para assinar contratos de produção. Aprovação editorial não equivale a autorização de operação cotidiana nem a endosso upstream.

Este registro documenta a decisão humana de governança; não constitui autenticação criptográfica da identidade, delegação efetiva, referência provisionada ou aprovação de qualquer contrato específico. Permanecem pendentes canal independente de distribuição, custódia, autenticação da revisão, recuperação, validade e resistência a rollback. Nenhuma chave gerada. Próxima decisão: distribuição independente de referências públicas. B01–B10 permanecem abertos.


## E2.4b–c — distribuição e custódia aprovadas em 2026-12-16

A mantenedora aprovou distribuição inicial offline: fingerprint integral em papel, cópia digital da chave pública em mídia externa e distribuição de contratos e assinaturas pelo GitHub. A referência física deve nascer de cerimônia autenticada, não do bundle recebido. Canal digital independente para distribuição pública futura permanece decisão posterior.

A mantenedora aprovou custódia privada offline criptografada, sob seu controle exclusivo: mídia externa preferencialmente desconectada, cópia de recuperação criptografada separada, assinatura explícita fora da execução cotidiana. Não disponibilizar chave privada a GitHub, Codex, ChatGPT, CI ou outros agentes. Eventual integração Cryptotheca é possibilidade futura, não dependência aprovada. Não exigir compra de hardware especializado nesta fase.

Estas aprovações são políticas, não evidência de implementação. Nenhuma mídia preparada, chave gerada, cerimônia realizada ou recuperação testada. Permanecem pendentes autenticação da revisão, política de recuperação/revogação, tempo confiável e resistência a rollback. B01–B10 abertos.


## E2.4d–e — revisão assistida e recuperação aprovadas em 2026-12-16

A mantenedora aprovou revisão assistida e separação entre assistente de revisão sem acesso a chaves privadas e utilitário de assinatura offline separado. Apresentar resumo de consequências, justificativas, riscos, evidências, testes e detalhes técnicos consultáveis; não exigir leitura manual de cada linha. Verificações objetivas determinísticas, funcionamento leve offline, LLM não obrigatória. Impedimentos não podem ser ocultados. Aprovação explícita vinculada aos bytes exatos do contrato e registro de revisão; assinatura comprova uso da chave autorizada, não identidade física de quem a utilizou. Alteração posterior exige nova revisão. Ferramentas ainda não implementadas.

A mantenedora aprovou recuperação por cópia criptografada separada se não houver suspeita de comprometimento; suspensão de confiança e investigação em caso de suspeita; revogação e nova referência independente em caso de comprometimento confirmado; nova cerimônia independente se todas as cópias forem perdidas; rotação planejada antes da expiração; rejeição de regressões incompatíveis com histórico confiável. Não depender exclusivamente da chave comprometida para autenticar sua substituição. Durante incidentes, preservar consultas e investigações descritivas, bloquear mutações dependentes da confiança afetada.

As cinco decisões de governança estão aprovadas, mas não implementadas nem validadas. Não gerar chaves, provisionar referências ou promover contratos nesta entrega. Tempo confiável, resistência a rollback, autenticação efetiva, procedimentos concretos e testes de recuperação continuam pendentes. E3 deve avaliar B01–B10 separadamente; nenhuma autorização operacional decorre destas aprovações.
