# Candidatos Garuda: somente revisão

Estes três documentos v2/v3 são rascunhos declarativos, não contratos oficiais, instaláveis automaticamente ou certificados. Não ativar como conjunto obrigatório nem usar para autorizar operações. O núcleo continua sem executor. A compatibilidade sintática não é confiança. A identidade garuda/rolling com VERSION_ID e VARIANT_ID ausentes é um caso público documentado no fórum, não um curinga nem prova de edição.

- garuda: subconjunto de pacotes próprios referenciados pelo PKGBUILD garuda-common-settings 2.14.1-1.
- garuda-kde: restrições preventivas para serviços de login e sessão identificados nas listas oficiais Arch plasma-login-manager e plasma-workspace 6.8.4-1. Nenhuma presunção de que todos estão ativos ou instalados por padrão. As listas Arch têm URL mutável; o identificador de versão documenta a edição consultada, não autentica bytes históricos.
- garuda-dr460nized: identidade do pacote de configuração, ver PKGBUILD 5.0.4-1. Presença do pacote não comprova edição original; seleção obrigatória de camadas pendente.

Proveniência dos PKGBUILDs: identificadores Git de blob obtidos no espelho público garuda-linux/pkgbuilds (não hashes de commit do repositório). Os próprios PKGBUILDs indicam os commits de origem fe57834ca611505ac005647ff4da1bc5ff050ed5 (common-settings) e 03c6289f94d335655ece38eea410da4855fe6660 (dr460nized). Consultados como texto, não executados. Dependências de pacotes não são relações systemd, portanto additional_dependencies permanece vazio. native_packages não é inventário padrão nem lista completa.

Lacunas bloqueadoras de promoção: perfis ISO completos em revisão fixa, alternativas de login, cobertura KDE e edição, cobertura e aplicação efetiva de proteção XDG, evidência de seleção de camada, validação de cobertura e política de atualidade. Não interpretar campos vazios como ausência de restrições. Proteção fundamental e análise dinâmica independentes obrigatórias. Nenhuma informação de presença, estado ou configuração de máquina particular foi publicada.

Esquema v3 disponível para futuras revisões com proteção XDG declarativa; a camada KDE migrou para v3 revisão 2; as demais permanecem v2. A aplicação da proteção e integração XDG continuam bloqueadoras.

A API de cobertura inicial exige os três IDs no recorte KDE Dr460nized, mas não ativa nem certifica os candidatos. A ausência de evidência de configuração impede cobertura; não dispensa a camada. Outras edições precisam de regras próprias. A seleção efetiva e confiança continuam pendentes.

## Revisão KDE 2 (2026-12-10)
Listas oficiais Arch plasma-login-manager e plasma-workspace 6.8.4-1 e sddm 0.21.0-7 verificadas novamente. Adicionadas restrições preventivas para login alternativo SDDM, plasma-login.service e duas entradas XDG da interface/restauração de sessão. São identidades públicas empacotadas, não prova de ativação, instalação padrão, criticidade universal ou dependência. A restrição de restauração é decisão conservadora provisória. Não classificar todos os autostarts KDE como vitais. Nenhuma dependência nova inferida. Fontes mutáveis não equivalem a artefato autenticado. Perfis ISO permanecem lacuna de promoção; definições Pacman verificadas na revisão posterior.

## Revisão Garuda comum 2 (2026-12-11)
Consulta assistida pelo colaborador a clone público, via git show no commit fe57834ca611505ac005647ff4da1bc5ff050ed5, forneceu as definições de garuda-pacman-lock.service e garuda-pacman-snapshot-reject.service. Ambas são oneshot, WantedBy=multi-user.target. A primeira remove o lock do Pacman; a segunda ajusta o hook de rejeição de transações de acordo com boot por snapshot. Restrições preventivas de manutenção, não afirmação de consumo contínuo ou autorização de execução. Não derivar relações entre serviços de WantedBy. Proveniência identifica arquivos e commit; leitura mediada pelo colaborador, não verificação criptográfica independente pelo assistente. Perfis ISO localizados no commit 760f824c1c8b1971112eeb6268762190eaa8e07c, conteúdo ainda pendente. Nenhuma observação particular publicada.
