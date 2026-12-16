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


## E2.2b — KDE: reconferência de identidades empacotadas

Consulta pública em 2026-12-16 às listas oficiais Arch x86_64; versões exibidas coincidem com a proveniência do candidato revisão 2.

| Pacote e versão | Identidades do candidato confirmadas na lista |
|---|---|
| [plasma-login-manager 6.8.4-1](https://archlinux.org/packages/extra/x86_64/plasma-login-manager/files/) | system:plasmalogin.service; user:plasma-login-kwin_wayland.service; user:plasma-login.service |
| [plasma-workspace 6.8.4-1](https://archlinux.org/packages/extra/x86_64/plasma-workspace/files/) | user:plasma-ksmserver.service; user:plasma-plasmashell.service; XDG org.kde.plasmashell.desktop e org.kde.plasma-fallback-session-restore.desktop |
| [sddm 0.21.0-7](https://archlinux.org/packages/extra/x86_64/sddm/files/) | system:sddm.service |

Oito de oito identidades candidatas localizadas nas listas, não medida de cobertura KDE. Caminhos systemd distinguem /usr/lib/systemd/system e /usr/lib/systemd/user; os dois XDG estão em /etc/xdg/autostart, não apenas no catálogo de aplicativos. A lista workspace também mostra plasma-restoresession.service, plasma-core.target e plasma-workspace-wayland.target; login-manager mostra plasma-login-wayland.target. Registrar como pontos de investigação sem acrescentar proteção ou inferir relações. A coexistência de pacotes de login nas listas não demonstra ativação simultânea.

URLs mutáveis, versão exibida não autentica bytes históricos. Não obtivemos arquivos de pacote, assinaturas verificadas, conteúdo das unidades ou condições XDG; não concluímos equivalência de alternativas nem criticidade universal. Aplicação efetiva da proteção XDG permanece pendente. Próximo incremento: Dr460nized, com lacunas comuns e KDE abertas para consolidação E2.3. Nenhum contrato alterado ou promovido.


## E2.2c — Dr460nized: receita histórica e perfil registrado

Em 2026-12-16, consulta direta ao [blob 15106e61b8e266349b519cd1b7c9614c63057630](https://api.github.com/repos/garuda-linux/pkgbuilds/git/blobs/15106e61b8e266349b519cd1b7c9614c63057630) retornou PKGBUILD garuda-dr460nized 5.0.4-1, arch any, commit de origem 03c6289f94d335655ece38eea410da4855fe6660. Dois insumos declarados: tar.gz (SHA-256 f142061b8138bc9ee07001c346b299b82e059cc7bc838701f28a7c2b15a3b0a2) e dr460nized-patch.hook (SHA-256 4121188ba1198f415f151a293a808c507c53128daa4165eb628e4b0e794a0c5f). Nenhum insumo baixado ou checksum calculado. Receita lida, não executada.

A receita copia etc e usr e instala o hook em /usr/share/libalpm/hooks/80-dr460nized-patch.hook; declara script install, provides garuda-desktop-settings e dependências incluindo garuda-common-settings e plasma-login-manager. Hook e script não lidos: não inferir gatilhos ou efeitos. Vínculo de pacote não comprova edição original, dependência systemd ou criticidade.

Revisão do registro local contracts/research/dr460nized-profile.json, derivado de leitura mediada em 760f824c1c8b1971112eeb6268762190eaa8e07c: NetworkManager e systemd-oomd constam dos sete nomes enable_systemd; disable_systemd vazio; plasmalogin declarado. Isso sustenta a origem documental das duas restrições preventivas existentes, não prova estado real ou necessidade universal. KERNEL, KERNEL-headers, condição extra e referências relativas continuam sem resolução integral. Não houve nova leitura upstream do perfil; modos, Live/Mhwd e semântica do construtor permanecem pendentes.

Próxima E2.3: consolidar as lacunas das três camadas e priorizar evidência faltante antes de promoção. Nenhuma alteração de contrato, chave ou proteção; B01–B10 abertos.


## E2.3a — matriz de lacunas e recorte de promoção

Consolidação de E2.2a–c e REFERENCE_COVERAGE, sem nova consulta upstream. Prioridades propostas para revisão humana, não dispensa de critérios anteriores. Separar promoção de contrato, suporte de plataforma e autorização de recurso/ação: nenhuma implica automaticamente a seguinte.

| Lacuna | Evidência disponível | Evidência exigida antes de promoção no recorte |
|---|---|---|
| Garuda comum | Receita histórica, unidades em leitura mediada | Insumos correspondentes, integridade, definições, script install, condições e vínculo ao pacote |
| KDE | Listas de arquivos e versões registradas | Artefatos versionados autenticados, conteúdo e condições systemd/XDG, alternativas e aplicação de proteção |
| Dr460nized | Receita histórica e perfil parcial mediado | Insumos, hook e script, modos, inclusões, condições e semântica do perfil |
| Seleção de camada | Identidades declaradas e observações E1 | Evidência positiva de configuração compatível, sem inferir ISO original |
| Dependências e cobertura | Relações declaradas vazias, investigação parcial | Limites por recurso/ação, relações relevantes e veto diante de incerteza |
| Confiança | Infraestrutura sintética A–D | Autoridade, referência independente, revisão autenticada, validade, recuperação e resistência a rollback |

Live/Mhwd e dependências transitivas continuam lacunas explícitas. Investigar se afetam o ambiente instalado e as ações pretendidas antes de propor exclusão; não declarar irrelevância por nome ou ausência observada. Outras edições, distros e desktops, suporte genérico a qualquer aplicativo e monitor residente obrigatório não integram o objetivo inicial. Não exigir catálogo exaustivo de todos os pacotes como substituto de evidência específica; não dispensar análise das dependências relevantes. Nenhum critério de promoção de REFERENCE_COVERAGE é revogado.

## Próximos incrementos propostos

E2.3b: definir procedimento reproduzível de obtenção e revisão de artefatos públicos fixados, sem executar receitas, instalar pacotes ou compartilhar inventário particular. Distinguir checksum, assinatura de pacote, autoria upstream e revisão editorial. Se fonte inacessível, registrar impedimento e alternativa; não fabricar confirmação. E2.4: decisões humanas de ANCHOR_PROVISIONING podem ser discutidas independentemente da obtenção dos artefatos, mas não provisionar confiança enquanto requisitos pendentes.

E3 deverá avaliar separadamente operações de leitura, inicialização e encerramento, inclusive projetos próprios e recursos compartilhados. Nenhuma redução de gates, promoção de contrato, geração de chave ou executor. B01–B10 abertos.
