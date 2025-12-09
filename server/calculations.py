import numpy as np
import pandas as pd
from scipy.stats import linregress

# Estatísticas básicas (CEP)
def calcular_estatisticas_base(df):
    if df.empty:
        return {
            "media": None, "sigma": None,
            "limite_sup": None, "limite_inf": None
        }

    valores = df["valor"].astype(float).to_numpy()
    media = valores.mean()
    sigma = valores.std(ddof=1)

    return {
        "media": round(float(media), 4),
        "sigma": round(float(sigma), 4),
        "limite_sup": round(float(media + 3 * sigma), 4),
        "limite_inf": round(float(media - 3 * sigma), 4)
    }

# Média móvel
def calcular_media_movel(df, window=5):
    if df.empty:
        return []
    mm = df["valor"].rolling(window=window).mean().bfill().ffill()
    return mm.round(4).tolist()


# Cp e Cpk
def calcular_cp_cpk(df, spec_lower=None, spec_upper=None):
    if df.empty:
        return {"Cp": None, "Cpk": None}

    valores = df["valor"].astype(float).to_numpy()
    sigma = valores.std(ddof=1)
    media = valores.mean()

    if sigma == 0:
        return {"Cp": None, "Cpk": None}

    # Se não houver limites de especificação fornecidos, usar os limites de controle
    if spec_lower is None or spec_upper is None:
        # Usar limites de controle (±3σ) como limites de especificação
        spec_lower = media - 3 * sigma
        spec_upper = media + 3 * sigma

    Cp = (spec_upper - spec_lower) / (6 * sigma)
    Cpk = min(
        (spec_upper - media) / (3 * sigma),
        (media - spec_lower) / (3 * sigma)
    )

    return {
        "Cp": round(float(Cp), 4),
        "Cpk": round(float(Cpk), 4)
    }


# Detecção de tendência via regressão linear
def detectar_tendencia(df, window=5):
    if df.empty or len(df) < 5:
        return {"tendencia": None, "slope": None}

    try:
        y = df["valor"].astype(float).tail(window).to_numpy()
        x = np.arange(len(y))
        slope, intercept, r, p, stderr = linregress(x, y)

        tendencia = "subindo" if slope > 0 else "descendo" if slope < 0 else "estável"

        return {
            "tendencia": tendencia,
            "slope": round(float(slope), 5)
        }
    except:
        return {"tendencia": None, "slope": None}


# Prepara df para JSON do frontend
def preparar_series_para_front(df):
    if df.empty:
        return {"timestamps": [], "valores": []}

    return {
        "timestamps": df["timestamp"].tolist(),
        "valores": df["valor"].astype(float).round(4).tolist()
    }
