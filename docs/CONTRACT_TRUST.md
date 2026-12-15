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
