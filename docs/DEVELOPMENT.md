# Fundação tecnológica

Python 3.11+ e biblioteca padrão no núcleo; unittest para testes; JSON versionado para configuração local (a implementar). O código será modular e a CLI não dependerá da GUI.

## Interface gráfica
Qt Widgets via PySide6 é candidato, não dependência obrigatória. Avaliar memória e instalação antes da adoção definitiva. Preferir controles convencionais, tema e ícones do sistema quando disponíveis, sem copiar tema específico. Evitar Electron, navegador embutido, animações e polling intensivo. Interface opcional, logs sob demanda e nenhum daemon próprio. Medir consumo antes do lançamento.

## Testes
Na raiz do checkout:
    python -m unittest discover -s tests -v
    python -m central_de_coisinhas --version

A etapa 02 fornece apenas entrada de diagnóstico de versão e ajuda. Não há instalação ou gerenciamento real de serviços. Testes devem utilizar dados sintéticos, sem sudo, sem serviços reais e sem informações de computadores pessoais. CI usa permissões de leitura.
