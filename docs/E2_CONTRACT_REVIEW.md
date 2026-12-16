# E2.1 — revisão inicial de candidatos e decisões pendentes

Base b478ce1, E1 encerrada como validação descritiva. Revisão dos três JSON candidatos, README de candidatos, GARUDA_RESEARCH, REFERENCE_COVERAGE e ANCHOR_PROVISIONING. Não houve nova consulta upstream nesta entrega.

| Camada | Esquema/revisão | Proteções | Lacuna prioritária |
|---|---|---|---|
| garuda | 2/2 | 2 systemd sistema | Confirmar empacotamento, condições e semântica de manutenção |
| garuda-kde | 3/2 | 6 systemd, 2 XDG | Alternativas de login, arquivos versionados e aplicação efetiva XDG |
| garuda-dr460nized | 2/2 | 2 systemd sistema | Perfil e condições, Live/Mhwd e dependências |

Todas as camadas têm additional_dependencies vazio, não prova de ausência. Todas usam rolling com versões e variantes null; não é curinga. Nenhuma observação E1 autentica a seleção Dr460nized ou a origem de pacote. As proteções fundamentais journald/logind verificadas em E1 são independentes destes candidatos.

## Proveniência a revisar

- Garuda comum: URL PKGBUILD mutável com ID de blob, duas definições Pacman em commit fixo, leitura mediada registrada. Distinguir hash de blob e commit; verificar conteúdo e vínculo ao pacote sem executar PKGBUILD.
- KDE: três listas Arch com versões registradas e URLs mutáveis. Obter evidência de arquivos e versão correspondente; não assumir que conteúdo atual coincide com versão registrada.
- Dr460nized: PKGBUILD com ID de blob e seis arquivos de perfil em commit fixo. Revisar modos, inclusões e condições; Live/Mhwd ainda não lidos. Não inferir dependências systemd de listas de pacotes.

## Ordem de continuidade

E2.2: revisão pública de proveniência por camada, começando Garuda comum. Registrar fontes indisponíveis sem inventar conteúdo. E2.3: consolidar cobertura e lacunas de promoção; não promover candidatos automaticamente. E2.4: apresentar decisões humanas de ANCHOR_PROVISIONING, separando autoridade editorial, distribuição independente, custódia, autenticação de revisão e recuperação. A numeração é proposta de trabalho, não compromisso de número de PRs.

Autoridade editorial da mantenedora continua proposta, não aprovada. Não confundir assinatura da Central com endosso upstream. Nenhuma chave real, serviço remoto, privilégio adicional ou custo autorizado. Não aceitar TOFU ou fingerprint vindo somente do bundle. Tempo confiável e resistência a rollback continuam pendentes. E3 avaliará evidências e gates; B01–B10 permanecem abertos.

Nenhuma alteração nos contratos, código, proteção ou executor.

## E2.2a — Garuda comum: revisão da receita histórica

Em 2026-12-16, consulta direta ao objeto [Git blob e3ae46c5972cd0c8b0ef94c813bf6ee1f73c35eb](https://api.github.com/repos/garuda-linux/pkgbuilds/git/blobs/e3ae46c5972cd0c8b0ef94c813bf6ee1f73c35eb) retornou texto do PKGBUILD garuda-common-settings 2.14.1-1, arch any, _commit fe57834ca611505ac005647ff4da1bc5ff050ed5. Receita lida como dados, não executada. SHA-256 declarado do tar.gz: 44484a76c3f78c86bbf65a1041350201a2e991105a5ba3c929b8b8658ecc240d. Não baixamos nem verificamos o arquivo; checksum declarado não autentica autoria.

A função package declara cópia recursiva de etc e usr do arquivo-fonte ao diretório de empacotamento. Isso corrobora o caminho de instalação esperado das duas unidades se presentes no arquivo, não confirma conteúdo do pacote distribuído. As seis dependências garuda-config-agent, garuda-hardware-tool, garuda-health, garuda-hooks, garuda-migrations e garuda-update constam de depends; garuda-common-settings é o próprio pacote. O subconjunto native_packages é coerente com a receita, mas não exaustivo. Dependências de pacote não são relações de execução systemd. A receita também declara script install; seu conteúdo não foi revisado.

Nova tentativa de leitura raw das duas unidades no GitLab, no commit fixo acima, indisponível. Preservar evidência mediada de 12D2-N, sem atribuir nova verificação independente. Permanecem pendentes conteúdo do arquivo-fonte, checksum calculado, script install, condições e semântica das unidades e vínculo ao pacote efetivamente distribuído. Não alterar candidatos nem promover confiança. Próximo incremento: KDE, mantendo lacunas da camada comum explicitamente abertas; retornar a elas por fonte pública acessível antes de promoção. Nenhuma chave ou operação real.
