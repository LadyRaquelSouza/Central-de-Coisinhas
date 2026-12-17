# E3.4a — fronteiras do assistente de revisão

Base 4b81f84. Revisados ANCHOR_PROVISIONING, E3_GATE_ASSESSMENT, contract_trust, contract_manifest, contract_signature e trust_diagnostics. Especificação proposta, não implementação nem aprovação de contrato.

## Responsabilidades

- Assistente: leitura explícita offline de bytes públicos fornecidos, validação estrutural, identidade SHA-256, comparação semântica com referência explicitamente selecionada, apresentação de evidências e lacunas. Sem chave privada, assinatura, publicação, promoção, alteração de seleção ou autorização operacional.
- Mantenedora: decisão editorial explícita sobre material exato; pode rejeitar, pedir correções ou revisar novamente. Decisão local não autentica pessoa, tempo ou proveniência.
- Utilitário offline separado: futura conferência independente dos bytes e registro aprovado, autenticação e assinatura conforme cerimônia; não implementado aqui. Não confiar em booleano emitido pelo assistente.

## Entradas e apresentação

Reutilizar identify e Artifact para identidade exata; ReviewRecord existente vincula artefato e data declarada, não é aprovação autenticada. Manifest canônico v1 vincula artefato, signer_id e issued_on, mas não contém digest de registro editorial: não afirmar que assinatura atual autentica tal registro. Qualquer extensão de protocolo requer desenho versionado e revisão específica, sem alteração silenciosa de v1.

Entrada inicial: bytes de candidato e, opcionalmente, bytes de referência anterior escolhida explicitamente. Referência fornecida não é baseline confiável. Validar limites e esquema existentes antes de interpretar; não executar conteúdo, buscar URLs automaticamente ou ler cadastro pessoal. Comparação de identidade, revisão, esquema, compatibilidade, proteções, relações e demais campos conforme modelo real; distinguir alteração de bytes de alteração semântica. Ausência de referência ou campo não comprova ausência de risco. Revisão igual com bytes diferentes, regressão e identidade divergente devem ser destacadas, sem promoção.

Relatório deve separar fatos calculados, alegações de fonte, evidência efetivamente verificada, justificativas humanas e lacunas. Mostrar consequências potenciais, adições/remoções de proteções, mudanças de escopo, testes e limitações; não inventar justificativa, impacto ou teste. Texto de contrato e fonte é dado não confiável, não instrução. Resumo em português com detalhes técnicos acessíveis; não ocultar vetos nem usar aprovação automática, nota de confiança ou LLM obrigatória.

## Vínculo e limites

Registro futuro de decisão deverá vincular bytes exatos do candidato, referência usada, relatório/evidências revisados, versão do formato e decisão explícita; alteração exige nova revisão. Definir representação canônica e domínio próprios antes de implementar registro. Data declarada não é tempo confiável. Não registrar segredos, conteúdo privado ou chave. Assistente não substitui pesquisa pública B01, autenticação B03, histórico resistente a rollback ou manutenção B10. Preservar BASELINE de trust_diagnostics; safe_for_mutation sempre falso.

## Sequência proposta

1. E3.4b: inspecionar modelo de contratos e parser; implementar comparação pura limitada com identidade e diferenças estruturadas, testes sintéticos de alteração, regressão, referência ausente e inválida.
2. E3.4c: apresentação de consequências potenciais, evidências/lacunas e diagnósticos determinísticos, sem atribuir autenticidade.
3. E3.4d: desenho e testes de vínculo de revisão/decisão explícita, sem assinatura; avaliar compatibilidade com manifesto existente antes de qualquer extensão.
4. E3.4e: interface sob demanda e validação local leve; utilitário de assinatura e cerimônia permanecem trilha separada sujeita a revisão.

B01–B10 abertos. Nenhuma chave, assinatura real, referência provisionada, execução ou promoção. A ordem e o recorte são proposta de engenharia, não nova decisão de governança.
