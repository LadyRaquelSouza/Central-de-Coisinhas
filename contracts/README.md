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

Não execute código de contratos. Não inclua scripts, caminhos pessoais, nomes privados de serviços, logs, credenciais ou dados de máquinas. Referências não são prova automática de veracidade. Contratos externos não podem autorizar ações, remover blindagem, declarar consumidores ausentes ou substituir inspeção local. Importação privada e seleção por compatibilidade serão implementadas na etapa 12C2; ainda não há ativação nem executor. O contrato Garuda real será produzido após auditoria e revisão de dados públicos na etapa 12D.
