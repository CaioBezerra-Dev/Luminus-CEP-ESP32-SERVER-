import numpy as np
import pandas as pd
from scipy.stats import linregress, norm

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


# Detecção de outliers e zona de alerta
def detectar_outliers(df):
    """
    Retorna índices de pontos fora do limite (>|3σ|) e na zona de alerta (entre 2σ e 3σ).
    """
    if df.empty:
        return {
            "fora_limite_indices": [],
            "zona_amarela_indices": [],
            "total_fora_limite": 0,
            "total_zona_amarela": 0,
            "consecutivos_fora_limite": 0,
            "processo_estavel": True
        }

    valores = df["valor"].astype(float).to_numpy()
    media = valores.mean()
    sigma = valores.std(ddof=1)

    if sigma == 0:
        return {
            "fora_limite_indices": [],
            "zona_amarela_indices": [],
            "total_fora_limite": 0,
            "total_zona_amarela": 0,
            "consecutivos_fora_limite": 0,
            "processo_estavel": True
        }

    z_scores = (valores - media) / sigma
    fora_limite = np.where((z_scores > 3) | (z_scores < -3))[0].tolist()
    zona_amarela = np.where(((z_scores > 2) & (z_scores <= 3)) | ((z_scores < -2) & (z_scores >= -3)))[0].tolist()

    # Contar máximo de consecutivos fora do limite
    consecutivos = 0
    max_consecutivos = 0
    for i in range(len(valores)):
        if i in fora_limite:
            consecutivos += 1
            max_consecutivos = max(max_consecutivos, consecutivos)
        else:
            consecutivos = 0

    processo_estavel = len(fora_limite) == 0

    return {
        "fora_limite_indices": fora_limite,
        "zona_amarela_indices": zona_amarela,
        "total_fora_limite": len(fora_limite),
        "total_zona_amarela": len(zona_amarela),
        "consecutivos_fora_limite": max_consecutivos,
        "processo_estavel": processo_estavel
    }


# Probabilidades (assumindo normalidade)
def calcular_probabilidades(media, sigma):
    if media is None or sigma is None or sigma == 0:
        return {
            "p_acima_lcs": None,
            "p_abaixo_lci": None,
            "p_fora_2sigma": None,
            "p_fora_3sigma": None,
            "p_tendencia_subindo": None,
            "p_tendencia_descendo": None
        }

    dist = norm(loc=media, scale=sigma)
    lcs = media + 3 * sigma
    lci = media - 3 * sigma
    p_acima_lcs = 1 - dist.cdf(lcs)
    p_abaixo_lci = dist.cdf(lci)
    p_fora_3sigma = p_acima_lcs + p_abaixo_lci
    # |X - mu| > 2 sigma
    p_fora_2sigma = 2 * (1 - dist.cdf(media + 2 * sigma))

    return {
        "p_acima_lcs": round(float(p_acima_lcs), 6),
        "p_abaixo_lci": round(float(p_abaixo_lci), 6),
        "p_fora_2sigma": round(float(p_fora_2sigma), 6),
        "p_fora_3sigma": round(float(p_fora_3sigma), 6),
        # Probabilidades de tendência são preenchidas no app com base no slope
        "p_tendencia_subindo": None,
        "p_tendencia_descendo": None
    }


# Cp e Cpk
def calcular_cp_cpk(df, spec_lower=None, spec_upper=None, tendencia_info=None, outlier_info=None):
    """
    Calcula Cp/Cpk apenas se:
    - houver LSL/USL fornecidos (spec_lower/spec_upper)
    - o processo estiver estável: nenhum ponto fora de controle e tendência estável
    """
    if df.empty:
        return {"Cp": None, "Cpk": None}

    valores = df["valor"].astype(float).to_numpy()
    sigma = valores.std(ddof=1)
    media = valores.mean()

    if sigma == 0:
        return {"Cp": None, "Cpk": None}

    # Exigir LSL/USL reais
    if spec_lower is None or spec_upper is None:
        return {"Cp": None, "Cpk": None}

    # Critério de estabilidade 1: todos os pontos dentro dos limites de controle (±3σ)
    lim_sup = media + 3 * sigma
    lim_inf = media - 3 * sigma
    fora_controle = (valores > lim_sup) | (valores < lim_inf)

    # Usar info de outliers se disponível
    if outlier_info and outlier_info.get("fora_limite_indices"):
        fora_controle = True

    # Critério de estabilidade 2: tendência estável
    tendencia_estavel = (
        tendencia_info
        and tendencia_info.get("tendencia") == "estável"
    )

    if (hasattr(fora_controle, "any") and fora_controle.any()) or (isinstance(fora_controle, bool) and fora_controle) or not tendencia_estavel:
        return {"Cp": None, "Cpk": None}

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
