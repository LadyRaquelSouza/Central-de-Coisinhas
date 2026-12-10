# Contratos de distribuição

Formato declarativo v1, destinado a descrever conhecimento conservador sobre distribuições Linux. Garuda é a plataforma prioritária; example.json é inteiramente fictício, não representa suporte real.

## Campos
- schema_version: inteiro 1.
- contract_id: identificador estável em minúsculas.
- distribution: id exato de os-release, versions e variants são listas explícitas de valores aceitos. null representa exclusivamente metadado ausente, não curinga.
- capabilities: requisitos observáveis (systemd-user, systemd-system, pacman, kde); não concede permissões.
- protected_resources: identidades systemd concretas (service/socket), escopo user/system e razão textual.
- additional_dependencies: relações conservadoras direcionadas de dependent para required, inclusive entre escopos quando documentadas. Não implicam ausência de outras relações.
- native_packages: nomes públicos de pacotes nativos confirmados; informativos, não instalação automática.
- references: referências HTTPS textuais, não acessadas pelo interpretador.

## Validação
schema.json descreve estrutura JSON; o validador Python também verifica unicidade semântica, identidade, templates, tamanho máximo de 512 KiB, caracteres de controle, duplicatas de chaves, relações reflexivas e tipos estritos. O validador é autoridade final, podendo ser mais restritivo que JSON Schema. Para testar um arquivo local na raiz do projeto:

    python -c 'from pathlib import Path; from central_de_coisinhas.contracts import decode_contract; print(decode_contract(Path("contracts/example.json").read_bytes()).contract_id)'

Não execute código de contratos. Não inclua scripts, caminhos pessoais, nomes privados de serviços, logs, credenciais ou dados de máquinas. Referências não são prova automática de veracidade. Contratos externos não podem autorizar ações, remover blindagem, declarar consumidores ausentes ou substituir inspeção local. Importação privada e seleção por compatibilidade estão disponíveis na API Python; ainda não há interface de importação, ativação persistente nem executor. O contrato Garuda real será produzido após auditoria e revisão de dados públicos na etapa 12D.

## Importação privada (12C2)
`inspect(raw)` valida bytes e retorna contrato e SHA-256 para revisão. `ContractStore.import_confirmed(raw, reviewed, confirmed=True)` exige os mesmos bytes revisados, salva em XDG_CONFIG_HOME/central-de-coisinhas/contracts (ou ~/.config), diretórios 0700 e arquivos 0600, criação atômica sem sobrescrita. `load` revalida identidade, permissões e conteúdo; `select` exige confirmação, digest revisado e correspondência exata de distribuição, versão, variante e capacidades observadas, sem lacunas no ambiente. Seleção retorna dados somente para a sessão, não confiança nem autorização. SHA-256 verifica identidade do conteúdo, não autenticidade do autor. Contratos incompatíveis podem ser arquivados, mas não selecionados. Sem integração CLI/GUI, atualização, remoção ou contratos oficiais nesta etapa. Revisão humana do conteúdo/diferenças deverá ser implementada na interface antes de disponibilizar importação ao usuário. Persistência pressupõe ancestrais confiáveis, como os demais armazenamentos; interrupção entre link e unlink pode requerer recuperação manual. Nenhum acesso à rede.

## Esquema v2: revisão independente
schema.json e example.json permanecem como v1 legados; schema-v2.json e example-v2.json introduzem revisão inteira positiva (monotônica por contract_id, a ser aplicada pelo futuro gerenciador), reviewed_on (data ISO), provenance (URL HTTPS e identificador de revisão de origem) e distribution.builds (lista exata de BUILD_ID, null representa ausência). Nenhum campo comprova autenticidade, atualidade ou revisão humana real. v1 permanece legível, sem revisão/data/proveniência estruturada; não é certificado para execução. v2 exige correspondência de build além dos campos existentes. Armazenamento segue create-only; histórico, verificação criptográfica, política de atualidade, atualização e camadas ainda pendentes. Exemplos exclusivamente fictícios.

## Composição de camadas
A API `contract_layers.compose` recebe base e complementos explícitos, preservando revisões e unindo restrições sem sobrescrita. Ver [CONTRACT_LAYERS.md](../docs/CONTRACT_LAYERS.md). A escolha das camadas obrigatórias, autenticação e integração ao executor permanecem pendentes; não constitui autorização.

## Candidatos Garuda (não oficiais)
Ver [candidates/README.md](candidates/README.md). Rascunhos v2 para revisão, sem ativação automática ou alegação de suporte certificado.

## Esquema v3: proteção XDG
V3 mantém metadados v2 e exige adapter explícito em cada identidade de recurso. Proteções aceitam systemd (service/socket) e xdg (scope user, identificador .desktop, subconjunto comum dos validadores Resource e valid_id). Proteção XDG abrange identidade lógica do autostart, inclusive override local; não representa caminho nem permite escrita. Relações adicionais continuam exclusivamente systemd; v1/v2 mantêm formato estrito anterior. Exemplo v3 fictício. A composição aceita v2/v3, sem conferir autorização. Nenhum candidato promovido; aplicação efetiva da blindagem, cobertura de identidades fora do subconjunto e integração XDG permanecem pendentes.
