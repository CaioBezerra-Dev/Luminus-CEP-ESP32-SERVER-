from flask import Flask, request, jsonify, send_from_directory, make_response
from flask_cors import CORS
from storage import (
    salvar_leitura, ler_todas_leituras_df,
    filtrar_por_periodo, ler_todas_leituras, resetar_leituras
)
from calculations import (
    calcular_estatisticas_base, calcular_media_movel,
    calcular_cp_cpk, detectar_tendencia, preparar_series_para_front,
    detectar_outliers, calcular_probabilidades
)
import os
import io
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from datetime import datetime

app = Flask(__name__, static_folder="../web", static_url_path="/")
CORS(app)  # Permite requisições do ESP32 e outros clientes

def _get_periodo_args():
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        start = int(start) if start else None
        end = int(end) if end else None
    except:
        start, end = None, None
    return start, end

@app.route("/add_data", methods=["POST", "OPTIONS"])
def add_data():
    # Handle preflight request
    if request.method == "OPTIONS":
        response = make_response()
        response.headers.add("Access-Control-Allow-Origin", "*")
        response.headers.add("Access-Control-Allow-Headers", "Content-Type")
        response.headers.add("Access-Control-Allow-Methods", "POST")
        return response
    
    try:
        # Validar se há dados JSON
        if not request.is_json:
            return jsonify({"erro": "Content-Type deve ser application/json"}), 400
        
        dados = request.json
        if dados is None:
            return jsonify({"erro": "JSON inválido ou vazio"}), 400
        
        # Validar campo 'valor'
        if "valor" not in dados:
            return jsonify({"erro": "Campo 'valor' é obrigatório"}), 400
        
        try:
            valor = float(dados["valor"])
        except (ValueError, TypeError):
            return jsonify({"erro": "Campo 'valor' deve ser numérico"}), 400
        
        # Processar timestamp
        timestamp = dados.get("timestamp")
        if timestamp is None:
            timestamp = int(datetime.utcnow().timestamp() * 1000)
        else:
            try:
                timestamp = int(timestamp)
            except (ValueError, TypeError):
                return jsonify({"erro": "Campo 'timestamp' deve ser um número inteiro"}), 400

        salvar_leitura(valor, timestamp)
        response = jsonify({"status": "OK", "mensagem": "Leitura salva"})
        response.headers.add("Access-Control-Allow-Origin", "*")
        return response

    except Exception as e:
        return jsonify({"erro": str(e)}), 400

@app.route("/data", methods=["GET"])
def data():
    df = ler_todas_leituras_df()
    start, end = _get_periodo_args()
    df = filtrar_por_periodo(df, start, end)
    return jsonify(preparar_series_para_front(df))

@app.route("/stats", methods=["GET"])
def stats():
    df = ler_todas_leituras_df()
    start, end = _get_periodo_args()
    df = filtrar_por_periodo(df, start, end)

    window = int(request.args.get("window", 5))
    spec_lower = request.args.get("spec_lower")
    spec_upper = request.args.get("spec_upper")

    try:
        spec_lower = float(spec_lower) if spec_lower else None
        spec_upper = float(spec_upper) if spec_upper else None
    except:
        spec_lower = spec_upper = None

    base = calcular_estatisticas_base(df)
    media_movel = calcular_media_movel(df, window)
    tendencia = detectar_tendencia(df, window)
    outliers_info = detectar_outliers(df)
    probabilidades = calcular_probabilidades(base.get("media"), base.get("sigma"))

    # Ajustar probabilidade de tendência com base no slope
    if tendencia.get("tendencia") == "subindo":
        probabilidades["p_tendencia_subindo"] = 0.7
        probabilidades["p_tendencia_descendo"] = 0.3
    elif tendencia.get("tendencia") == "descendo":
        probabilidades["p_tendencia_subindo"] = 0.3
        probabilidades["p_tendencia_descendo"] = 0.7
    else:
        probabilidades["p_tendencia_subindo"] = 0.5
        probabilidades["p_tendencia_descendo"] = 0.5

    cp_info = calcular_cp_cpk(df, spec_lower, spec_upper, tendencia, outliers_info)

    return jsonify({
        "base": base,
        "media_movel": media_movel,
        "cp_cpk": cp_info,
        "tendencia": tendencia,
        "outliers": outliers_info,
        "probabilidades": probabilidades
    })


@app.route("/reset", methods=["POST", "OPTIONS"])
def reset():
    # Handle preflight request
    if request.method == "OPTIONS":
        response = make_response()
        response.headers.add("Access-Control-Allow-Origin", "*")
        response.headers.add("Access-Control-Allow-Headers", "Content-Type")
        response.headers.add("Access-Control-Allow-Methods", "POST")
        return response

    try:
        resetar_leituras()
        response = jsonify({"status": "OK", "mensagem": "Leituras resetadas"})
        response.headers.add("Access-Control-Allow-Origin", "*")
        return response
    except Exception as e:
        return jsonify({"erro": str(e)}), 400

@app.route("/plot/control_chart.png", methods=["GET"])
def plot_control_chart():
    df = ler_todas_leituras_df()
    start, end = _get_periodo_args()
    df = filtrar_por_periodo(df, start, end)

    fig, ax = plt.subplots(figsize=(10,4))

    if df.empty:
        ax.text(0.5, 0.5, "Sem dados para plotar",
                ha='center', va='center', fontsize=14)
        ax.axis('off')
    else:
        valores = df["valor"].astype(float).to_numpy()
        timestamps = pd.to_datetime(df["timestamp"], unit="ms", utc=True)

        media = valores.mean()
        sigma = valores.std(ddof=1)
        lim_sup = media + 3 * sigma
        lim_inf = media - 3 * sigma

        ax.plot(timestamps, valores, marker="o", label="Valor")
        ax.axhline(media, color="black", linestyle="--", label="Média")
        ax.axhline(lim_sup, color="red", linestyle="--", label="+3σ")
        ax.axhline(lim_inf, color="red", linestyle="--", label="-3σ")

        mask_fora = (valores > lim_sup) | (valores < lim_inf)
        if mask_fora.any():
            ax.scatter(timestamps[mask_fora], valores[mask_fora], s=80, color="red")

        ax.set_title("Gráfico de Controle")
        ax.set_ylabel("Valor medido")
        ax.set_xlabel("Tempo")
        ax.legend()
        fig.autofmt_xdate()

    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    buf.seek(0)
    plt.close(fig)

    response = make_response(buf.getvalue())
    response.headers["Content-Type"] = "image/png"
    return response

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(app.static_folder, path)

if __name__ == "__main__":
    os.makedirs("data", exist_ok=True)
    app.run(host="0.0.0.0", port=5000, debug=True)
