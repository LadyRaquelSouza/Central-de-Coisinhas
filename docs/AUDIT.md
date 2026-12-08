# 12D1: coletor privado

Ferramenta experimental somente leitura, sem Qt, sudo, rede ou publicação. Executar apenas após CI aprovado e consentimento explícito. A partir da raiz do repositório, com Python 3.11+:

    python -m central_de_coisinhas.audit --private-dir "$HOME/.local/state/central-audit" --confirm-private --packages --units --xdg

O comando cria audit.json em diretório 0700 e arquivo 0600, sem sobrescrita. Use diretório novo, fora do repositório. Sem flags de seção, coleta apenas identidade/capacidades. Relações são opcionais, com --relation user:example.service (identidade fictícia), exigem --units e máximo de 32 unidades explicitamente escolhidas. Consultas sequenciais com limites herdados; XDG reutiliza leitor existente, sem limite global de tempo; relatório máximo 4 MiB. Pacman -Qq lista nomes instalados, não demonstra origem nativa, e não executa instalação. XDG omite caminhos, nomes e comandos; inventário de unidades/pacotes ainda pode revelar aplicativos particulares e identidades locais. Nunca publicar ou colar arquivo bruto sem revisão. Não inclui hostname, boot ID, logs, variáveis de ambiente completas ou conteúdo de arquivos de configuração. O relatório não é contrato nem autorização. Escrita create-only; interrupção abrupta pode deixar arquivo parcial, ancestrais devem ser confiáveis. Auditoria real e cruzamento com fontes públicas, seleção positiva e revisão humana do candidato Garuda ficam em 12D2. Testes sintéticos somente.

## 12D2-A: seleção positiva
O filtro recebe audit.json e uma lista explícita de identidades públicas previamente verificadas, no formato contracts/audit-selection-example.json. Execute, somente após aprovação do CI:

    python -m central_de_coisinhas.audit_filter --audit "$HOME/.local/state/central-audit/audit.json" --selection contracts/audit-selection-example.json --private-dir "$HOME/.local/state/central-audit-review" --confirm-review

O exemplo é fictício; não é uma lista Garuda. O resultado review.json contém somente a interseção das identidades selecionadas com as observadas, opcionalmente o ID da distribuição; entradas XDG com override do usuário não são exportadas. Ausência no resultado não prova ausência no sistema. Não exporta estados, relações, versão, variante, diagnósticos ou metadados arbitrários. A seleção deve conter exclusivamente nomes públicos confirmados; o filtro não verifica proveniência nem anonimiza identidades selecionadas incorretamente. Revisão humana obrigatória antes de compartilhar; não é contrato nem evidência de origem nativa. Arquivo local 0600, diretório 0700, sem sobrescrita ou transmissão; interrupção pode deixar arquivo parcial. Testes sintéticos. Próximo passo: lista positiva fundamentada em fontes públicas Garuda, coleta consentida e revisão do candidato.
