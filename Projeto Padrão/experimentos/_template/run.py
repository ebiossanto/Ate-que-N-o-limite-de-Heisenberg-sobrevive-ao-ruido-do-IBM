"""
Template de experimento do laboratório.
Copie esta pasta, renomeie e ajuste. Rode com:  python run.py
"""
import json
import sys
import platform
from datetime import datetime, timezone
from pathlib import Path


def ambiente() -> dict:
    """Registra o ambiente para reprodutibilidade (certificação)."""
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    # --- 1. Hipótese / método (preencha) -------------------------------
    resultado = {
        "experimento": Path(__file__).parent.name,
        "hipotese": "descreva aqui",
        "metrica_principal": None,
        "valor": None,
    }

    # --- 2. Execução ---------------------------------------------------
    # Substitua pelo seu código real de experimento.
    resultado["valor"] = 0.0

    # --- 3. Validação --------------------------------------------------
    aprovado = resultado["valor"] is not None
    resultado["veredito"] = "PASS" if aprovado else "FAIL"

    # --- 4. Persiste artefato -----------------------------------------
    saida = Path(__file__).parent / "metrics.json"
    payload = {"ambiente": ambiente(), "resultado": resultado}
    saida.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Veredito: {resultado['veredito']}")
    print(f"Salvo em: {saida}")


if __name__ == "__main__":
    main()
