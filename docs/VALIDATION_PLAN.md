# E — Consolidação pré-executor e validação local

Base: D2 (#125), CI e GUI smoke aprovados. Auditoria de implementação encerrada no recorte A–D; não é certificação operacional.

## Matriz de saída

| Bloqueador | Infraestrutura existente | Evidência ainda exigida |
|---|---|---|
| B01 | Contratos candidatos e cobertura parcial | Fontes versionadas, revisão técnica e confronto com Garuda real |
| B02 | Critérios por ação e intenção local | Evidência positiva autenticada e revalidação por recurso/ação |
| B03 | Assinaturas, referências, seleção e histórico descritivos | Autoridade aprovada, canal independente, custódia, recuperação, tempo e proteção contra regressão |
| B04 | Identidade e janelas temporais | Ensaios reais, proveniência e revalidação na fronteira operacional |
| B05 | Intervalos preservados | Ensaios reais de processos e cgroups |
| B06 | Cobertura parcial explícita | Limites aceitos por ação, nunca ausência como prova |
| B07 | CLI/GUI descritivas | Revisão de pontos de entrada e paridade START/STOP |
| B08 | Coletores e testes sintéticos | Leitura real e ensaios descartáveis de ABI, jobs e corridas |
| B09 | Veto independente | Executor restrito somente após gates aplicáveis; revisão de call sites |
| B10 | Pesquisa e revisão documentadas | Processo de manutenção e atualização autenticada |

## Prioridade funcional

Lenovo/Garuda KDE como referência, não depender da recuperação do Vivobook. Centralizar inicializadores e serviços próprios, organizar projetos, iniciar e encerrar sob demanda, preservar dependências compartilhadas e estados anteriores. Não confundir START/STOP com ENABLE/DISABLE. Sem monitor residente obrigatório. Ateliê é exemplo, não inventário confirmado. Não assumir que qualquer aplicativo arbitrário já seja suportado.

## Sequência

1. E1: kit de leitura local, sem sudo, sem rede, sem escrita de configuração, saída minimizada e revisada pela mantenedora antes de compartilhar. Primeiro preflight de plataforma; depois ensaios dos coletores.
2. E2: revisão de contratos e decisões humanas de ANCHOR_PROVISIONING; nenhuma chave privada em chat, CI ou GitHub.
3. E3: consolidar evidência real e decidir gates aplicáveis; não iniciar 12G operacional enquanto pendentes. Fixtures puras e preparação documental podem prosseguir pelo celular.
4. 12G: executor restrito, ensaios em ambiente descartável, depois GUI e computador principal com consentimento explícito.

## Preflight manual opcional

Executar como usuário comum, sem sudo:

```sh
grep -E '^(ID|VERSION_ID)=' /etc/os-release
uname -m
systemctl --version | head -n 1
python3 --version
printf 'Desktop: %s; sessão: %s\n' "${XDG_CURRENT_DESKTOP:-unknown}" "${XDG_SESSION_TYPE:-unknown}"
systemctl --user is-system-running
systemctl is-system-running
free -h
```

Comandos apenas de leitura, não testam coletores da Central, não autenticam o ambiente e não certificam segurança. Estado degraded não implica por si só falha da Central. Não enviar logs, nomes de serviços privados, chaves ou identificadores de máquina. Nenhuma execução realizada por esta entrega.

A autoridade editorial da mantenedora é proposta, não decisão aprovada. Nenhum provisionamento real. Todos os bloqueadores operacionais permanecem abertos.
