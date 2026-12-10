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
