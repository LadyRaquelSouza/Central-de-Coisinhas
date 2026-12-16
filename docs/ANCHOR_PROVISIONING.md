# C1.2 — Provisionamento independente de referências

## Decisão proposta, sujeita à aprovação da mantenedora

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
