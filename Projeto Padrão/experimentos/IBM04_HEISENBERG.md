# IBM-04 — Teste do Limite de Heisenberg em Hardware IBM Quantum

**Status:** em execução (simulador PASS, hardware em fila)
**Data:** 20/10/2026
**Script:** `experimentos/ibm_04_heisenberg.py`
**Métricas:** `experimentos/ibm_04_heisenberg_metrics.json`

---

## Hipótese testada

Em metrologia quântica, a precisão na estimação de fase escala de duas formas distintas:

| Estado | Fase acumulada | Precisão δφ | Limite |
|---|---|---|---|
| Produto `|+⟩^N` | φ | 1/√N | Quântico Padrão (SQL) |
| GHZ `(|0…0⟩+|1…1⟩)/√2` | **N·φ** | **1/N** | **Heisenberg** |

A hipótese de Heisenberg afirma que o emaranhado permite atingir a escala 1/N — uma vantagem quadrática sobre o melhor estado não-emaranhado de mesma contagem de partículas.

## Por que este experimento é o teste certo

Diferente de QAOA/MaxCut (onde a vantagem quântica é contestada e depende de heurísticas de otimização), o limite de Heisenberg é uma **previsão teórica nítida e mensurável**: a franja de interferência do GHZ deve oscilar N vezes mais rápido que a do estado produto. Não há ambiguidade interpretativa — ou a frequência medida é N, ou não é.

## Desenho

1. **Preparação GHZ:** `H(q0)` + cadeia `CX(0→1→…→N-1)`
2. **Codificação de fase:** `RZ(φ)` em cada qubit → acumula N·φ no ramo `|1…1⟩`
3. **Análise:** `H` em todos os qubits
4. **Medida:** P(0…0)
5. **Varredura:** 32 pontos de φ em [0, 2π)
6. **Ajuste:** `P = A·cos(k·φ) + B`, multi-start de 46 chutes iniciais
7. **Verificação cruzada:** FFT com resolução inteira em k

### Predições teóricas

- GHZ: `P(0…0) = (2/2^N)·(1 + cos(N·φ))` → **k = N**
- Produto: `P(0…0) = cos^(2N)(φ/2)` → **k = 1** (com harmônicos)

A amplitude do sinal GHZ decai como `2/2^N` — em N=4 é apenas 0,125. Por isso o ajuste exige multi-start: um único chute inicial converge para mínimo local errado.

## Resultados do simulador (Aer ideal, 2000 shots)

| N | k GHZ | k esperado | Visibilidade | k produto | Veredito |
|---|---|---|---|---|---|
| 2 | 1,999 | 2 | 1,000 | 0,985 | ✅ PASS |
| 3 | 3,001 | 3 | 0,997 | 0,976 | ✅ PASS |
| 4 | 4,001 | 4 | 1,000 | 0,966 | ✅ PASS |

**Veredito do simulador: PASS** — erro < 0,1% em todos os casos.

## O que o hardware deve revelar

O GHZ é um estado extremamente frágil: qualquer erro de porta ou decoerência degrada a coerência coletiva de todos os N qubits simultaneamente. A visibilidade da franja deve cair rápido com N.

**Previsão quantitativa esperada:**
- N=2: visibilidade alta (>0,8) — 1 CNOT
- N=3: visibilidade intermediária — 2 CNOTs
- N=4: visibilidade baixa — 3 CNOTs + 4 qubits de decoerência

**A fronteira de certificação:** o valor de N a partir do qual `k` deixa de ser distinguível de 1. Esse é o resultado científico central — não "o limite de Heisenberg funciona", mas **até que tamanho ele sobrevive ao ruído de um QPU supercondutor de 156 qubits**.

## Conexão com a pergunta central do laboratório

Este experimento é um caso-modelo de certificação: uma previsão teórica nítida (k = N), um teste binário (k ≈ N ou não), e uma fronteira mensurável (N máximo). É o oposto de um resultado "interessante" sem critério de falsificação.

## Reprodutibilidade

```powershell
# 1. venv
D:\lab\projetos\qai-bridge-research\.venv-ibm\Scripts\python.exe

# 2. simulador
cmd /c '"D:\lab\projetos\qai-bridge-research\.venv-ibm\Scripts\python.exe" experimentos\ibm_04_heisenberg.py --tamanhos 2,3,4 --shots 2000'

# 3. hardware (requer IBM_QUANTUM_TOKEN)
$env:IBM_QUANTUM_TOKEN = [Environment]::GetEnvironmentVariable('IBM_QUANTUM_TOKEN','User')
cmd /c '"D:\lab\projetos\qai-bridge-research\.venv-ibm\Scripts\python.exe" experimentos\ibm_04_heisenberg.py --tamanhos 2,3,4 --shots 2000 --enviar'
```

## Notas de ambiente

- Backends IBM disponíveis: `ibm_fez`, `ibm_kingston`, `ibm_marrakesh` (156 qubits cada)
- `ibm_brisbane` não existe mais
- Plano IBM: open (gratuito) — fila compartilhada
- Paths com acento (`Projeto Padrão`) quebram o parser do PowerShell: usar `cmd /c` com aspas simples externas
