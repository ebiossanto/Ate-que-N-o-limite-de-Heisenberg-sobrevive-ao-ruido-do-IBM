# Laboratório de Pesquisa e Desenvolvimento

Laboratório pessoal para experimentos, testes e validações/certificações.

## Ambiente instalado

| Ferramenta | Versão | Uso |
|---|---|---|
| Git | 2.55 | controle de versão |
| GitHub CLI (`gh`) | 2.102 | integração GitHub (autenticado como `ebiossanto`) |
| Python | 3.13.15 | scripts e experimentos |
| uv | 0.13.1 | gerenciador de pacotes/venvs Python (rápido) |
| Node.js | 24.20 (LTS) | scripts e MCP |
| npm | 11.19 | pacotes Node |
| PowerShell | 7.6.7 | automação |
| VS Code | 1.141 | edição |
| ripgrep (`rg`) | 15.2 | busca rápida em arquivos |
| 7-Zip portátil | — | compactação (em `D:\lab\ferramentas\7zip`) |

**MCP configurado:** Playwright (automação de navegador para testes web).

## Como este lab é organizado

- **Código e documentos** ficam aqui (`Documents\Projeto Padrão`) — sincronizados/versados com Git.
- **Dados pesados** ficam em `D:\lab` (datasets, artefatos, caches, ferramentas portáteis).

## Estrutura do repositório

```
Projeto Padrão/
├── experimentos/    # cada experimento tem sua pasta
├── infra/           # scripts de ambiente, Docker, configs
├── notebooks/       # análises exploratórias
├── docs/            # planejamento, registros, certificações
├── scripts/         # utilitários e automações
└── tests/           # testes e validações
```

## Convencções

- Cada experimento vira uma pasta em `experimentos/` com:
  - `README.md` — objetivo, hipótese, resultado
  - `run.*` — como reproduzir
  - `metrics.*` — métricas/validação
- Experimentos bem-sucedidos viram certificações em `docs/certificacoes/`.
