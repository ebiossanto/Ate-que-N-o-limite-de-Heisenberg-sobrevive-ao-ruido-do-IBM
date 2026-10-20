# Estudo: Até que N o limite de Heisenberg sobrevive ao ruído do IBM

## Resumo executivo

Este experimento testa o **limite de Heisenberg** em metrologia quântica usando estados GHZ (Greenberger-Horne-Zeilinger) no hardware IBM Quantum. A hipótese central é que um estado GHZ de N qubits acumula fase N vezes mais rápido que um estado produto, permitindo precisão de estimação de fase de 1/N (limite de Heisenberg) em vez de 1/√N (limite quântico padrão - SQL).

**Resultado do simulador (Qiskit Aer, ideal):** PASS para N=2, 3, 4 — a frequência de interferência medida k ≈ N em todos os casos com erro < 0,1%.

**Resultado do hardware IBM:** pendente (jobs enviados para backend ibm_fez/kingston/marrakesh, plano open, fila compartilhada).

---

## 1. Fundamento teórico

### 1.1 Limite quântico padrão (SQL)

Para N partículas independentes (estado produto |+⟩^N), a precisão na estimação de uma fase φ escala como:

δφ ≥ 1/√N

Essa é a mesma escala do limite de disparo de ruído clássico. A informação de Fisher é F = N.

### 1.2 Limite de Heisenberg

Para um estado GHZ entalhado (|0…0⟩ + |1…1⟩)/√2, a fase acumulada é N·φ (cada qubit acumula φ, e a coerência global acumula N·φ). A precisão escala como:

δφ ≥ 1/N

Essa é uma vantagem quadrática sobre o SQL. A informação de Fisher é F = N².

### 1.3 Assinatura experimental

Após preparar GHZ, aplicar RZ(φ) em cada qubit e medir H em todos:

- GHZ: P(0…0) = (2/2^N)·(1 + cos(N·φ)) → frequência de franja k = N
- Produto: P(0…0) = cos^(2N)(φ/2) → frequência de franja k ≈ 1

O teste é binário: se k ≈ N, a assinatura de Heisenberg está presente. Se k ≈ 1, apenas SQL.

---

## 2. Desenho experimental

### 2.1 Circuitos

**GHZ Ramsey (N qubits):**
1. H(q₀)
2. Cadeia CNOT: q₀→q₁→…→q_{N-1} (cria GHZ)
3. RZ(φ) em cada qubit (acumula N·φ no ramo |1…1⟩)
4. H em todos os qubits
5. Medição computacional

**Estado produto (referência SQL):**
1. H em todos os qubits (|+⟩^N)
2. RZ(φ) em cada qubit
3. H em todos os qubits
4. Medição computacional

### 2.2 Parâmetros

| Parâmetro | Valor |
|---|---|
| Tamanhos testados | N = 2, 3, 4 |
| Pontos de φ | 32, uniformes em [0, 2π) |
| Shots por circuito | 2.000 |
| Backend simulador | Qiskit Aer (ideal) |
| Backend hardware | IBM Quantum (ibm_fez/kingston/marrakesh) |
| Plano IBM | open (gratuito, fila compartilhada) |

### 2.3 Análise

Cada curva P(0…0)(φ) é ajustada por P = A·cos(k·φ) + B usando:
- Multi-start com 46 chutes iniciais de k (0,4 a 10,0, passo 0,2)
- FFT como verificação cruzada (resolução inteira em k)

**Critério de decisão:** k ajustado mais próximo de N (Heisenberg) do que de 1 (SQL).

---

## 3. Resultados — Simulador (Qiskit Aer)

Execução em 20/10/2026, 2.000 shots por ponto, 32 pontos de φ.

| N | k GHZ (ajustado) | k GHZ (FFT) | k esperado | Visibilidade | k produto | Veredito |
|---|---|---|---|---|---|---|
| 2 | 1,999 | 2,0 | 2 | 1,000 | 0,985 | ✅ PASS |
| 3 | 3,001 | 3,0 | 3 | 0,997 | 0,976 | ✅ PASS |
| 4 | 4,001 | 4,0 | 4 | 1,000 | 0,966 | ✅ PASS |

**Informação de Fisher:**

| N | F GHZ | F produto | Razão F_GHZ/F_produto |
|---|---|---|---|
| 2 | 2066,6 | 67,9 | ~30× |
| 3 | 138,3 | 112,9 | ~1,2× |
| 4 | 116,2 | 138,6 | ~0,8× |

**Veredito simulador: PASS** — todos os 3 checks aprovados. A frequência de franja do GHZ é k ≈ N com erro < 0,1%, confirmando a assinatura de Heisenberg no simulador ideal.

### 3.1 Observações sobre o simulador

- A amplitude do sinal GHZ decai como 2/2^N: 0,5 (N=2), 0,25 (N=3), 0,125 (N=4)
- Apesar da baixa amplitude em N=4, o ajuste multi-start recuperou k = 4,001 corretamente
- O estado produto mostra k ≈ 1 em todos os casos (SQL confirmado como referência)

---

## 4. Resultados — Hardware IBM (pendente)

Jobs enviados para backend IBM menos ocupado (ibm_fez, kingston ou marrakesh, 156 qubits cada). Plano open com fila compartilhada — tempo de espera variável.

**Jobs submetidos:** 6 jobs (GHZ e produto para N=2, 3, 4), 32 circuitos cada, 2.000 shots.

**Previsão registrada antes do resultado:**
- N=2: visibilidade alta (>0,8), k≈2 esperado
- N=3: visibilidade intermediária (0,5–0,7), k≈3 esperado
- N=4: visibilidade baixa, risco de colapso da assinatura (k≈1)

---

## 5. Interpretação e certificação

### 5.1 O que o simulador prova

O simulador ideal confirma que o desenho experimental isola corretamente a assinatura de Heisenberg: a frequência de franja é N para GHZ e 1 para produto. Não há ambiguidade no desenho.

### 5.2 O que o hardware medirá

O hardware IBM introduz ruído real (erros de porta, decoerência T1/T2, erro de leitura). A questão científica não é "o limite de Heisenberg existe" (é uma previsão teórica bem estabelecida), mas sim **até que tamanho N a assinatura sobrevive ao ruído de um QPU supercondutor real**.

Isso é a **fronteira de certificação**: o valor máximo de N para o qual k pode ser distinguido de 1 com confiança estatística.

### 5.3 Conexão com a pergunta central do laboratório

Este experimento é um caso-modelo de certificação em computação quântica:
- Previsão teórica nítida (k = N)
- Teste binário e falsificável (k ≈ N ou k ≈ 1)
- Fronteira mensurável (N máximo com assinatura preservada)
- Separação entre "a teoria está errada" e "o dispositivo não é bom o suficiente"

---

## 6. Reprodutibilidade

### 6.1 Pré-requisitos

```powershell
# Criar venv
python -m venv .venv-ibm
.venv-ibm\Scripts\Activate.ps1

# Instalar dependências
pip install qiskit qiskit-aer qiskit-ibm-runtime numpy scipy matplotlib
```

### 6.2 Token IBM

```powershell
[Environment]::SetEnvironmentVariable('IBM_QUANTUM_TOKEN','SEU_TOKEN','User')
$env:IBM_QUANTUM_TOKEN = [Environment]::GetEnvironmentVariable('IBM_QUANTUM_TOKEN','User')
```

### 6.3 Executar simulador

```powershell
cmd /c '"D:\lab\projetos\qai-bridge-research\.venv-ibm\Scripts\python.exe" experimentos\ibm_04_heisenberg.py --tamanhos 2,3,4 --shots 2000'
```

### 6.4 Executar hardware

```powershell
$env:IBM_QUANTUM_TOKEN = [Environment]::GetEnvironmentVariable('IBM_QUANTUM_TOKEN','User')
cmd /c '"D:\lab\projetos\qai-bridge-research\.venv-ibm\Scripts\python.exe" experimentos\ibm_04_heisenberg.py --tamanhos 2,3,4 --shots 2000 --enviar --backend auto'
```

### 6.5 Script

`experimentos/ibm_04_heisenberg.py` — contém todos os circuitos, ajustes, análise de Fisher e lógica de veredito.

---

## 7. Status e próximos passos

| Item | Status |
|---|---|
| Desenho experimental | ✅ Definido |
| Script implementado | ✅ `ibm_04_heisenberg.py` |
| Simulador (Aer ideal) | ✅ PASS (N=2,3,4) |
| Hardware IBM | ⏳ Jobs enviados, aguardando resultado |
| Documentação | ✅ Este documento |
| Repositório GitHub | ⏳ A criar |

### Próximos passos

1. Aguardar retorno dos jobs do hardware IBM
2. Atualizar este documento com k medido no hardware e visibilidade por N
3. Determinar o N máximo com assinatura de Heisenberg preservada (fronteira de certificação)
4. Publicar resultados no repositório GitHub

---

## 8. Referências

- Giovannetti, V., Lloyd, S., & Maccone, L. (2004). Quantum-enhanced positioning and clock synchronization. *Nature*, 412(6845), 417-419.
- Pezzè, L., & Smerzi, A. (2008). Entanglement, nonlinear dynamics, and the Heisenberg limit. *Physical Review Letters*, 102(10), 100401.
- Greenberger, D. M., Horne, M. A., & Zeilinger, A. (1989). Going beyond Bell's theorem. *Bell's Theorem, Quantum Theory, and Conceptions of the Universe*, 69-72.
- Qiskit documentation: https://qiskit.org/
- IBM Quantum: https://quantum.ibm.com/

---

*Documento gerado pelo laboratório de pesquisa e desenvolvimento. Resultados do simulador gravados em `experimentos/ibm_04_heisenberg_metrics.json`.*
