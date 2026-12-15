# Pesquisa pública Garuda: candidatos, não contrato validado

Pesquisa em 2026-12-07. Nenhum inventário particular integra este documento. O catálogo de PKGBUILDs exibiu revisão abreviada e09bd9e7; referência não certificada como HEAD atual nem hash completo. Diretórios de empacotamento não provam instalação padrão, origem autoral, nome de unidade ou criticidade.

## Fontes públicas consultadas
- https://gitlab.com/garuda-linux/pkgbuilds/-/tree/main (catálogo de pacotes, revisão exibida e09bd9e7)
- https://wiki.garudalinux.org/en/changelogs/ (Temeraire 260819; migrações)
- https://wiki.garudalinux.org/en/garuda-apps/toolbox/ (administração, serviços, operações pendentes)
- https://wiki.garudalinux.org/en/maintenance/garuda-update/ (configurações e migrações)
- https://gitlab.com/garuda-linux/themes-and-settings/settings/garuda-dr460nized (identidade do projeto de configurações)
- https://archlinux.org/packages/extra/x86_64/plasma-login-manager/files/
- https://archlinux.org/packages/extra/x86_64/plasma-workspace/files/
- https://archlinux.org/packages/extra/x86_64/plasma-desktop/files/
- https://wiki.archlinux.org/title/Display_manager

## Classificação inicial
Ferramentas e infraestrutura Garuda: garuda-common-settings, garuda-config-agent, garuda-update, garuda-health, garuda-hooks, garuda-migrations, garuda-hardware-tool, garuda-hardware-profiles, garuda-toolbox, garuda-system-maintenance, garuda-setup-assistant. A existência de diretório não implica recomendação de uso atual (especialmente ferramentas antigas).

Boot/recuperação: linux-garuda, grub-garuda, garuda-systemd-boot, garuda-dracut-support, garuda-secureboot, snapper-support, snapper-support-sdboot.

Integrações/configurações opcionais: pipewire-support, alsa-support, pulseaudio-support, bluetooth-support, networkmanager-support, printer-support, scanner-support, samba-support, performance-tweaks, powersave-tweaks, virt-manager-meta, virtualbox-meta. Não presumir que todas sejam instaladas juntas ou opcionais em todas as edições.

Edição: garuda-dr460nized, grub-theme-garuda-dr460nized. KDE/Arch: plasma-login-manager, plasma-workspace, plasma-desktop. Referências legadas/alternativas: linux-zen e sddm.

Temeraire mudou o padrão de kernel e login, substituiu ferramentas antigas e introduziu mudanças na gestão de configurações. Manter reconhecimento de alternativas; não inferir equivalência ou autorizar alteração.

## Identidades systemd públicas verificadas
- system:plasmalogin.service (ArchWiki, login)
- user:plasma-login-kwin_wayland.service (lista de arquivos plasma-login-manager)
- user:plasma-ksmserver.service (lista de arquivos plasma-workspace)
- user:plasma-kaccess.service (lista de arquivos plasma-desktop)

A lista positiva contracts/garuda-audit-selection.json contém apenas candidatos públicos; resultado observado não certifica pacote nativo, dependência ou segurança. Sem entradas XDG por falta de nomes confirmados. Não contém regras de proteção executáveis.

## Lacunas
Não foi possível extrair conteúdo integral dos perfis ISO atuais nem PKGBUILDs raw via consulta web. Antes do contrato oficial, verificar revisão completa, .SRCINFO (dados, não executar PKGBUILD), composição common/desktop/live, arquivos de pacotes e dependências reais. Auditar localmente com consentimento e publicar somente conhecimento generalizável revisado, nunca o relatório de presença por máquina. Verificar camadas obrigatórias e política de atualidade antes do executor. Toolbox pode alterar serviços/configurações externamente; revalidar evidências, não competir com gerenciador de pacotes. Não existe ainda contrato Garuda certificado.

## Candidatos adicionais e validação exploratória
Identidades publicamente mencionadas: garuda-pacman-lock.service (https://forum.garudalinux.org/t/how-to-remove-time-stamp-from-terminal/33120/7) e garuda-pacman-snapshot-reject.service (https://forum.garudalinux.org/t/boot-time-issues-questions/31571). São referências comunitárias, não definições oficiais versionadas; candidatos conservadores à investigação de proteção de manutenção de pacotes. O repositório público https://github.com/garuda-linux/garuda-system-maintenance contém garuda-system-maintenance.desktop; a presença do arquivo no código-fonte não prova seu destino de instalação XDG. Adicionar identidades à seleção positiva exploratória, sem presumir instalação ou criticidade. Confirmar definições, revisão de origem e empacotamento antes do contrato oficial. A coleta básica e a filtragem foram validadas em ensaio consentido após PR #29, sem publicar resultados por máquina. Não confundir ausência de erros com cobertura completa. XDG e consultas seletivas de relações validados exploratoriamente após PR #31, sem publicar inventário ou relações por máquina. Ainda faltam definições oficiais versionadas, cobertura de perfis e validação de segurança; não promover candidatos a regras definitivas apenas pela presença local.

## Revisão de fontes 2026-12-10
PKGBUILDs common-settings e dr460nized consultados como texto no espelho GitHub, com IDs de blob e commits de origem registrados em [candidatos](../contracts/candidates/README.md). Listas Arch plasma-login-manager e plasma-workspace 6.8.4-1 conferidas. Perfis ISO integrais fixados e definições dos serviços Pacman ainda não acessíveis. Candidatos não certificados, cobertura parcial, sem relações inventadas.

## 12D2-M: revisão adicional de cobertura
Listas oficiais Arch consultadas em 2026-12-10: plasma-workspace 6.8.4-1 (https://archlinux.org/packages/extra/x86_64/plasma-workspace/files/), plasma-login-manager 6.8.4-1 (https://archlinux.org/packages/extra/x86_64/plasma-login-manager/files/) e sddm 0.21.0-7 (https://archlinux.org/packages/extra/x86_64/sddm/files/). Identidades de login e autostart de interface/restauração acrescentadas à camada KDE candidata, não ao inventário particular. A documentação pública Garuda Update e Snapper Tools (https://wiki.garudalinux.org/en/garuda-apps/snapper-tools/) explica proteção de transações em snapshots, mas não confirma o conteúdo das unidades específicas. Tentativas de acesso aos blobs/raw no commit fe57834ca611505ac005647ff4da1bc5ff050ed5 falharam. Perfis públicos https://gitlab.com/garuda-linux/tools/iso-profiles/-/blob/master/shared/Packages-Root, https://gitlab.com/garuda-linux/tools/iso-profiles/-/blob/master/shared/Packages-Desktop-Common e https://gitlab.com/garuda-linux/tools/iso-profiles/-/blob/master/garuda/dr460nized/Packages-Desktop retornaram somente carregamento, sem conteúdo integral. Não inferir composição atual a partir de trechos indexados ou perfis históricos. Próxima via: obter cópia pública em revisão fixa via Git, ler dados somente, sem executar PKGBUILDs nem scripts de instalação; se necessário, solicitar arquivos públicos específicos ao colaborador. Não solicitar inventário privado. Candidatos continuam não certificados.

## 12D2-N: fontes públicas obtidas por Git
Consulta mediada pelo colaborador a clone público, sem executar scripts: https://gitlab.com/garuda-linux/themes-and-settings/settings/garuda-common-settings/-/blob/fe57834ca611505ac005647ff4da1bc5ff050ed5/usr/lib/systemd/system/garuda-pacman-lock.service e https://gitlab.com/garuda-linux/themes-and-settings/settings/garuda-common-settings/-/blob/fe57834ca611505ac005647ff4da1bc5ff050ed5/usr/lib/systemd/system/garuda-pacman-snapshot-reject.service. Definições no commit indicado confirmam tarefas oneshot de manutenção do lock e de ajuste da proteção de transações em snapshots. Adicionadas proteções preventivas na camada comum revisão 2, sem inferir dependências. Clone público de https://gitlab.com/garuda-linux/tools/iso-profiles no commit 760f824c1c8b1971112eeb6268762190eaa8e07c confirma existência de shared/Packages-Root, shared/Packages-Desktop-Common e perfis garuda/dr460nized, garuda/dr460nized-gaming e garuda/kde-lite, cada qual com listas e profile.conf. Conteúdo das listas ainda não lido; não presumir composição ou interpretar links como listas independentes. Próxima consulta: git show em revisão fixa dos arquivos shared e do perfil dr460nized, verificar modos e referências de inclusão; separar live, root, desktop e condições. Sem dados particulares.

## 12D2-O: perfil Dr460nized em revisão fixa
As seis consultas git show em 760f824c1c8b1971112eeb6268762190eaa8e07c forneceram as listas compartilhadas, referências relativas e configuração principal. Registro estruturado [dr460nized-profile.json](../contracts/research/dr460nized-profile.json), com origem por arquivo e limites explícitos. KERNEL/KERNEL-headers são marcadores, >extra é condição não resolvida; não executar profile.conf. Perfil declara plasmalogin, grub EFI e sete nomes em enable_systemd, sem disable_systemd. Não confundir configuração de instalação com estado real, origem de pacote ou criticidade. Camada Dr460nized revisão 2 acrescenta proteção preventiva para rede e pressão de memória. Live/Mhwd, modos de arquivos, semântica do construtor, dependências transitivas e demais edições permanecem fora do recorte verificado. Para finalizar 12D, revisar cobertura explícita do recorte inicial e separar lacunas de promoção de tarefas de segurança 12E/12F/12I/12J, sem autorizar operações.

## 12D3-A: revisão pública de manutenção (2026-12-14)
Registro: contracts/research/maintenance-reference-2026-12-14.json. README público dos perfis distingue listas Live (ambiente de instalação) e Mhwd (repositório de drivers), sem provar composição do sistema instalado. Wiki System Maintenance (atualizada em 2026-11-01) descreve avisos na sessão e atualização iniciada pelo usuário; Snapper Tools descreve proteção por snapshots e restrições durante boot de snapshot. Não confundir notificações com mecanismos de transação/recuperação. Lista Arch plasma-login-manager 6.8.4-1 reconfirmada. Tentativas raw de shared/Packages-Live e shared/Packages-Mhwd em 760f824c1c8b1971112eeb6268762190eaa8e07c não retornaram conteúdo. Referências mutáveis não autenticadas; nenhuma identidade, dependência ou regra nova promovida. Próxima: matriz de cobertura e critérios de promoção, depois confiança 12J.
