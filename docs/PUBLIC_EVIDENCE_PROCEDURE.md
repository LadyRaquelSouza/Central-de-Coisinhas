# E2.3b — obtenção e revisão reproduzível de evidências públicas

Base 23f48a8. Procedimento proposto para pesquisa inicial e manutenção B01/B10. Não executado nesta entrega. Não instalar pacotes, executar PKGBUILD, hooks, scripts install ou profile.conf, nem consultar inventário particular. Não usar sudo. Usar ambiente de análise isolado, sem credenciais pessoais, com limites de tamanho, tempo e espaço. Não extrair arquivos de origem desconhecida diretamente no sistema.

## 1. Identificação e aquisição

Registrar contrato, recurso, questão semântica, URL oficial, versão, revisão completa, tipo de objeto (blob, commit, arquivo de pacote), data declarada e método. Obter somente fontes públicas por HTTPS ou Git, sem checkout automático de submódulos, filtros externos ou scripts. Fixar revisão; conferir identidade do objeto e caminho na árvore. Um blob não identifica sozinho a árvore ou a autoria. Para arquivo de pacote, obter versão exata e assinatura correspondente por fonte oficial; se indisponível, registrar lacuna, não substituir silenciosamente por versão atual.

## 2. Integridade e autenticidade

Calcular SHA-256 dos bytes obtidos e comparar com valor esperado registrado em fonte revisada. Registrar algoritmo, valor esperado, calculado e resultado. Hash coincidente não autentica autoria. Verificar assinatura de pacote com ferramenta mantida e chaveiro oficial autenticado por canal independente, em ambiente isolado; não importar chaves desconhecidas ou aceitar assinatura apenas porque matematicamente válida. Registrar identidade do assinante, origem do chaveiro, validade e revogação, ferramenta e resultado. Sem cadeia de confiança verificável, classificar autenticidade como pendente. Não confundir assinatura upstream com assinatura editorial da Central.

## 3. Inspeção sem execução

Listar membros de arquivos compactados sob limites de recursos; rejeitar caminhos absolutos, travessia, links inesperados, duplicatas e tipos especiais antes de qualquer extração. Preferir leitura seletiva de arquivos regulares com parser mantido e limites de tamanho descompactado; não seguir links nem materializar permissões privilegiadas. Em árvores Git, ler blobs por caminho fixado e verificar modos. Tratar todo conteúdo como dados não confiáveis. Registrar condições, inclusões, aliases, escopos, ações de manutenção e dependências relevantes, distinguindo declaração, interpretação e observação real. Não inferir estado instalado de lista de pacote.

## 4. Fila inicial

| Lote | Insumos | Questão |
|---|---|---|
| G1 | common-settings 2.14.1-1, commit fe57834ca611505ac005647ff4da1bc5ff050ed5 | Tarball, checksum, duas unidades Pacman, script install e vínculo ao pacote |
| K1 | plasma-login-manager e plasma-workspace 6.8.4-1, sddm 0.21.0-7 | Arquivos de pacote, assinaturas, seis unidades e dois autostarts, alternativas |
| D1 | dr460nized 5.0.4-1, commit 03c6289f94d335655ece38eea410da4855fe6660 | Tarball, hook, script install e vínculo ao pacote |
| D2 | iso-profiles 760f824c1c8b1971112eeb6268762190eaa8e07c | Modos, inclusões, Live/Mhwd, marcadores e semântica do construtor |

Valores esperados e fontes já registrados em E2_CONTRACT_REVIEW e candidatos; conferir antes de usar. Não baixar arquivos grandes sem avaliar necessidade e limites. Nenhuma execução real neste PR.

## 5. Registro e revisão

Por artefato, registrar estados separados: obtido/não obtido; integridade verificada/divergente/pendente; autenticidade verificada/divergente/pendente; revisão semântica parcial/concluída no recorte/pendente. Registrar limitações, evidência específica e próximo passo. Não publicar chaves privadas, inventário local, credenciais, logs pessoais ou arquivos de terceiros integralmente sem avaliar licença. Divergência bloqueia promoção; indisponibilidade não equivale a confirmação. Revisor humano vincula decisão aos bytes e escopo exatos; autenticação do revisor ainda pendente.

Repetir revisão quando versão, origem, regras, validade ou escopo mudarem; preservar histórico e não renovar datas sem evidência nova. Nenhum estado deste registro autoriza mutação. E2.4 pode discutir autoridade e custódia antes de completar a fila; provisionamento e promoção continuam bloqueados. E3 revisará gates independentes. B01–B10 abertos.
