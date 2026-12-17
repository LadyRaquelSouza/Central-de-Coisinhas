# E3.4a — Assistente de revisão de contratos

Base: 4b81f84 (#167). Proposta de requisitos para revisão, não implementação nem nova decisão de autoridade. Fontes: [ANCHOR_PROVISIONING.md](ANCHOR_PROVISIONING.md), [E3_GATE_ASSESSMENT.md](E3_GATE_ASSESSMENT.md), [CONTRACT_TRUST.md](CONTRACT_TRUST.md). B01–B10 permanecem abertos.

## Fronteiras

O assistente é local, leve, offline por padrão, sem daemon, telemetria, LLM obrigatória ou privilégios adicionais. Não recebe chaves privadas, não assina, não provisiona âncoras, não instala contratos, não altera seleção ativa ou política operacional. O utilitário de assinatura offline é separado. Autoridade editorial da mantenedora não equivale a endosso upstream ou autorização START/STOP.

Entradas explicitamente selecionadas: bytes limitados do candidato, manifesto quando aplicável, referência anterior opcional, evidências públicas registradas e resultados de testes com proveniência declarada. Não pesquisar inventário pessoal automaticamente. Reutilizar validadores existentes; auditar seus limites antes de integrar. Tratar conteúdo de contratos e evidências como dados não confiáveis, nunca instruções executáveis. Não executar comandos extraídos dos documentos.

## Fluxo proposto

1. Capturar bytes exatos uma vez, com limites e SHA-256; rejeitar entradas ilegíveis, formatos inválidos e ambiguidades. Não normalizar bytes antes de calcular identidade.
2. Validar esquema, identidade, revisão, escopo, composição e manifesto aplicáveis. Distinguir candidato ainda não assinado de assinatura inválida. Verificação matemática, procedência de âncora e atualidade são dimensões independentes.
3. Comparar semanticamente com referência anterior quando disponível: inclusões, remoções, alterações de criticidade, escopo, aliases e proteções por recurso/ação. Ausência de baseline é explícita, não equivalência. Nunca inferir dispensabilidade por ausência de evidência.
4. Apresentar consequências potenciais, justificativas, riscos, fontes e testes, distinguindo evidência verificada de alegação fornecida. Lacunas, conflitos e impedimentos ficam visíveis; detalhes técnicos expansíveis em interface futura. Sem pontuação agregada que esconda veto.
5. Separar inspeção de decisão editorial explícita. Proposta de registro futuro: versão do esquema, identidade/revisão e digest dos bytes, digest do manifesto se presente, referência anterior se presente, vínculo ao relatório exato e evidências, decisão e identidade/data declaradas. Confirmação local não autentica pessoa ou relógio. Alteração de qualquer entrada vinculada invalida confirmação. Registro não é credencial operacional.
6. Eventual transferência ao assinador separado deve revalidar bytes e vínculo de revisão; não confiar apenas em nome de arquivo ou booleano de aprovação. Protocolo de transferência, armazenamento, autenticação e recuperação requerem especificação própria antes de implementação.

## Critérios de aceitação para incrementos futuros

| Caso | Resultado exigido |
|---|---|
| Candidato válido sem assinatura | Diagnóstico estrutural; não declarar autenticidade |
| Assinatura inválida ou âncora divergente | Impedimento explícito; nenhuma substituição automática |
| Referência ausente ou regressiva | Lacuna ou veto correspondente, sem promoção |
| Remoção de proteção ou ampliação de escopo | Diferença destacada; nenhuma aprovação automática |
| Evidência ausente, contraditória ou não autenticada | Estado explícito, sem inventar verificação |
| Bytes, manifesto ou relatório alterados após revisão | Invalidar vínculo de confirmação |
| Entrada malformada, excessiva ou com instruções embutidas | Rejeitar ou tratar como dados, sem execução |
| Cancelamento ou falha de leitura | Sem confirmação ou efeitos persistentes |
| Qualquer resultado, inclusive revisão editorial favorável | Nenhuma autorização operacional; safe_for_mutation permanece false |

Testes sintéticos deverão cobrir os casos negativos, limites, determinismo e ausência de efeitos laterais. Nenhum teste depende de chave real, rede ou inventário particular.

## Sequência proposta

E3.4b: inventariar APIs de validação existentes e implementar modelo puro de relatório descritivo com testes negativos, sem persistência ou confirmação. E3.4c: comparação semântica e evidências vinculadas. E3.4d: apresentação e revisão explícita, após especificar registro e invalidação. Assinador, cerimônia e confiança operacional permanecem trilhas separadas. Revisar sequência conforme achados; não antecipar 12G.

E3.4a é documental; CI e revisão do diff exigidos antes de incorporar. Não declara fechamento de B03 nem substitui pesquisa pública B01, entradas compostas B07/B09 ou ensaios descartáveis.

## E3.4b — relatório puro

Base 6f1bdad (#169), CI e GUI aprovados. APIs conferidas: contracts.decode_contract e contract_store.inspect (validação e digest), contract_trust.identify (esquemas 2/3), contract_manifest.decode (manifesto canônico), contract_signature.verify (assinatura relativa a âncoras fornecidas). Novo assess compõe essas APIs, distingue ausência de manifesto/assinatura de divergência e preserva diagnósticos. Entradas inválidas são recusadas; seis métodos de teste sintético. Sem persistência, confirmação, comparação semântica, autenticação de referência ou tempo, assinatura ou autorização. Não é registro de revisão vinculante: digest da assinatura/âncora e vínculo integral de relatório ficam para especificação posterior. CI pendente; após aprovação, E3.4c. B01–B10 abertos.

## E3.4c1 — comparação semântica pura

Base c2a57c2 (#170), CI e GUI aprovados. compare valida ambos os contratos, vincula digests exatos, exige identidade de contrato e distribuição iguais e descreve diferenças dos campos atuais. Coleções são comparadas como conjuntos ou mapas por identidade; ordem e formatação não constituem diferença semântica neste modelo, mas digest distinto na mesma revisão é sinalizado. Remoções de proteções/dependências, expansão de escopo, remoção de requisitos e regressões são destacadas. Não prova impacto real, autenticidade, compatibilidade ou segurança. Sete métodos de teste; CI pendente. E3.4c2 deverá integrar comparação ao relatório e vincular evidências declaradas, sem confundir baseline fornecido com autenticado. B01–B10 abertos.

## E3.4c2 — integração descritiva

Base e725364 (#171), CI e GUI aprovados. build_report integra assess e compare com vínculo ao mesmo Artifact, preservando diagnósticos e ausência explícita de baseline. Evidências fornecidas como tuplas (URL HTTPS, alegação declarada, bytes exatos), até 64 entradas de 64 KiB cada, com SHA-256 e vínculo ao candidato; duplicatas exatas rejeitadas. Não recupera URLs, não executa conteúdo, não autentica fontes nem verifica alegações ou resolve conflitos. A ausência de avaliação de conflitos permanece explícita. Sete métodos de teste. Sem persistência, confirmação, assinatura ou autorização. O vínculo ainda não é registro integral de revisão: referência temporal, assinatura, âncoras, evidências e serialização canônica do relatório exigem especificação E3.4d antes de confirmação. CI pendente. B01–B10 abertos.
