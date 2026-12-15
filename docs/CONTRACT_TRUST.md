# 12J-A: arquitetura de confiança

Modelo inicial puro, sem I/O: Artifact vincula ID, revisão, versão de esquema e SHA-256 dos bytes exatos. ReviewRecord vincula revisão declarada ao mesmo artefato e data. Comparação de digest não autentica fonte; correspondência de revisão não autentica revisor nem prova qualidade ou atualidade. Esquemas 2 e 3 apenas; esquema 1 permanece legado não elegível nesta trilha.

## Fronteiras
- Integridade: comparar bytes contra referência autenticada, ainda não disponível.
- Autenticidade: assinatura de manifesto com chave confiável provisionada independentemente do contrato. Não aceitar chave oferecida pelo próprio artefato como âncora.
- Revisão: confirmação explícita vinculada a bytes e identidade; ainda sem armazenamento ou autenticação.
- Seleção: conjunto obrigatório de camadas, compatibilidade, atualidade, histórico e rejeição de regressão; ainda pendentes.
- Operação: proteção fundamental, evidência positiva, política local e revalidação independentes.

## Sequência proposta
12J-B: formato estrito e versionado de manifesto assinado, domínio separado e vínculo de bytes, identidade e revisão.
12J-C: selecionar biblioteca criptográfica mantida, verificar assinatura e âncoras explícitas; sem implementação criptográfica própria.
12J-D: importação e revisão explícita vinculadas ao artefato.
12J-E: seleção persistente, histórico e proteção contra downgrade.
12J-F: integração diagnóstica e testes negativos, sem executor.

A escolha de algoritmo, biblioteca, provisionamento e rotação de chaves ainda requer revisão. Nenhuma chave real ou segredo criado. Nenhuma promoção dos candidatos Garuda; B01 permanece aberto. A infraestrutura não autoriza mutação.

## 12J-B: manifesto v1
JSON ASCII canônico, chaves ordenadas, separadores compactos, sem newline final, máximo 4096 bytes. Campos obrigatórios: manifest_version=1, purpose=distribution-contract, contract_id, revision, schema_version, sha256, signer_id, issued_on (data ISO). Rejeita duplicatas, campos desconhecidos, representações alternativas e esquemas legados. Payload futuro de assinatura: prefixo ASCII Central-de-Coisinhas/contract-manifest/v1 seguido de byte NUL e bytes exatos do manifesto. Assinatura será destacada; não há algoritmo ou chave no formato v1. A próxima etapa deve fixar algoritmo aceito por versão, obter âncora independente, verificar assinatura e política de validade (data declarada não é timestamp confiável). Signer_id é seletor não autenticado até verificação. Nenhuma assinatura ou autorização implementada. Doze testes sintéticos.

## 12J-C: verificação Ed25519
Manifesto v1 usa exclusivamente Ed25519, assinatura destacada de 64 bytes e chave pública raw de 32 bytes. Backend PyCA cryptography (requirements-crypto.txt); CI instala dependência, ausência em runtime produz diagnóstico sem aceitação. Referências: https://github.com/pyca/cryptography/blob/main/docs/hazmat/primitives/asymmetric/ed25519.rst e https://archlinux.org/packages/extra/x86_64/python-cryptography/. Âncoras explicitamente fornecidas, com signer_id único, chave única e escopo exato de contratos. Não confiar em âncoras provenientes do manifesto. Verificação matemática e correspondência de artefato são resultados separados; data futura é motivo de bloqueio independente, não invalida a assinatura matemática. Proveniência das âncoras, revogação, rotação, validade, revisão e seleção continuam pendentes. Nenhuma chave de produção criada; testes geram chaves efêmeras. Próximo: importação/revisão vinculadas a artefato e assinatura, provisionamento independente antes de qualquer confiança operacional. Dependência mínima declarada não é lockfile nem auditoria de vulnerabilidades.

## 12J-D: revisão e importação de bundles
BundleReview vincula artefato, digest de manifesto, assinatura, chave pública, assinante e data de revisão. prepare exige assinatura válida, correspondência exata e data de emissão não futura; confirm recalcula e exige confirmação explícita no mesmo dia. BundleStore guarda os três componentes e metadados em arquivo único privado, create-only por ID/revisão, separado dos contratos legados. Releitura verifica novamente assinatura e âncoras fornecidas. Não há autenticação de revisor, proteção contra adulteração por mesmo usuário, âncoras de produção, revogação, seleção persistente ou proteção contra downgrade. Armazenamento assume ancestrais confiáveis e escritor único; confirmação é API interna, sem GUI/CLI. Onze testes com chaves efêmeras. Próximo: histórico e seleção protegida, sem ativação operacional.

## 12J-E: histórico de seleção descritiva
Seleção exige três camadas Garuda em ordem fixa e revalidação dos bundles armazenados mediante âncoras fornecidas. Histórico JSON privado, limitado a 512 eventos e 2 MiB, substituição atômica sob hipótese de escritor único. Revisão menor e mudança de qualquer vínculo na mesma revisão são recusadas; seleção idêntica é idempotente. Histórico ausente não permite leitura de seleção atual. Não é proteção contra restauração/exclusão maliciosa do próprio histórico, concorrência entre processos ou adulteração por mesmo usuário. Compatibilidade, atualidade, proveniência de âncoras e integração operacional permanecem independentes e pendentes. Sem CLI/GUI ou autorização. Doze testes, incluindo persistência sintética. Próximo: 12J-F, integração diagnóstica e testes negativos, preservando bloqueios.

## Atualização 12J-F
Diagnóstico consolidado de seleção, bundles verificados, composição e atualidade; fronteira guarded recebe motivos adicionais sem dispensar bloqueios independentes. Sete testes, incluindo fluxo real com chave efêmera e três camadas. Sem interface CLI/GUI de provisionamento, âncoras de produção, autenticação de revisor, resistência a rollback local ou tempo confiável. B01/B03 permanecem abertos. Após CI e merge, iniciar auditoria pré-executor, priorizando lacunas de confiança e armazenamento; nenhuma mutação habilitada.

## Auditoria pré-executor A
Bloqueios consultivos Linux flock, não bloqueantes, em arquivos privados estáveis por registro e seleção. CLI/GUI usam transações de leitura-modificação-publicação; comparação de política esperada ocorre dentro do bloqueio. Seleção revalida e publica sob bloqueio. Oito testes de contenção e falhas. Não remover arquivos de lock durante uso. Escritores cooperantes apenas; não protege contra mesmo usuário malicioso, troca de ancestrais, rollback local ou escritores antigos. API de substituição integral sem expected continua disponível para uso explícito. Perfis e demais armazenamentos ainda requerem auditoria. Após CI e merge, revisar identidade, atualidade e orçamento de observações, sem habilitar executor.

## Auditoria C1.1 — procedência de âncoras e modelo de ameaça
B3.4 (#117) integrada após CI e GUI aprovados. Referência independente de âncora compara SHA-256 da chave pública Ed25519 raw, signer_id, conjunto exato de contratos e data declarada de revisão. Recusa duplicatas, referências futuras, substituição, expansão de escopo e conjuntos divergentes. Referência fornecida e divergente bloqueia diagnóstico de seleção; ausência mantém verificação matemática legada descritiva, explicitamente sem referência. Nove testes novos, incluindo bundles com chave efêmera. Nenhuma chave real, fonte autenticada, provisionamento ou liberação de confiança. Ameaças: artefato autoassinado, substituição de chave/referência, expansão de escopo, restauração local, revisor ou relógio falsificado. Comparação não protege se atacante controla simultaneamente chave e referência; mesmo UID/root, ambiente comprometido e rollback exigem fronteira independente. Não aceitar fingerprint distribuído apenas junto ao bundle, não usar TOFU silencioso, não guardar segredo privado na Central. Próxima C1.2: definir canal independente e cerimônia de provisionamento, autenticação de revisão e limites; depois C2 revogação/rotação/histórico. CI pendente. START e STOP continuam bloqueados.
