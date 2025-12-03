let chartInstance = null;
let autoRefreshInterval = null;

async function loadCEPData() {
    try {
        // Carregar dados das leituras
        const dataResponse = await fetch("/data");
        if (!dataResponse.ok) {
            throw new Error(`Erro ao carregar dados: ${dataResponse.status}`);
        }
        const data = await dataResponse.json();

        // Carregar estatísticas
        const statsResponse = await fetch("/stats");
        if (!statsResponse.ok) {
            throw new Error(`Erro ao carregar estatísticas: ${statsResponse.status}`);
        }
        const stats = await statsResponse.json();

        // Atualizar estatísticas básicas
        if (stats.base) {
            document.getElementById("media").textContent = 
                stats.base.media !== null ? stats.base.media.toFixed(4) : "-";
            document.getElementById("sigma").textContent = 
                stats.base.sigma !== null ? stats.base.sigma.toFixed(4) : "-";
            document.getElementById("limite-sup").textContent = 
                stats.base.limite_sup !== null ? stats.base.limite_sup.toFixed(4) : "-";
            document.getElementById("limite-inf").textContent = 
                stats.base.limite_inf !== null ? stats.base.limite_inf.toFixed(4) : "-";
        }

        // Atualizar Cp e Cpk
        if (stats.cp_cpk) {
            document.getElementById("cp").textContent = 
                stats.cp_cpk.Cp !== null ? stats.cp_cpk.Cp.toFixed(4) : "N/A";
            document.getElementById("cpk").textContent = 
                stats.cp_cpk.Cpk !== null ? stats.cp_cpk.Cpk.toFixed(4) : "N/A";
        }

        // Atualizar tendência
        if (stats.tendencia) {
            const tendenciaText = {
                "subindo": "↗ Subindo",
                "descendo": "↘ Descendo",
                "estável": "→ Estável"
            };
            document.getElementById("tendencia").textContent = 
                stats.tendencia.tendencia ? tendenciaText[stats.tendencia.tendencia] || stats.tendencia.tendencia : "-";
            document.getElementById("slope").textContent = 
                stats.tendencia.slope !== null ? stats.tendencia.slope.toFixed(5) : "-";
        }

        // Atualizar gráfico Chart.js
        if (data.timestamps && data.valores && data.valores.length > 0) {
            const timestamps = data.timestamps.map(ts => {
                const date = new Date(ts);
                return date.toLocaleString('pt-BR');
            });
            const valores = data.valores;

            // Calcular limites se disponíveis
            const media = stats.base?.media || valores.reduce((a, b) => a + b, 0) / valores.length;
            const sigma = stats.base?.sigma || calcularDesvioPadrao(valores);
            const LCS = media + 3 * sigma;
            const LCI = media - 3 * sigma;

            const ctx = document.getElementById("cepChart").getContext("2d");

            if (chartInstance) {
                chartInstance.destroy();
            }

            chartInstance = renderCEPChart(ctx, timestamps, valores, media, LCS, LCI, stats.media_movel || []);
        } else {
            // Sem dados
            const ctx = document.getElementById("cepChart").getContext("2d");
            if (chartInstance) {
                chartInstance.destroy();
            }
            chartInstance = renderCEPChart(ctx, [], [], 0, 0, 0, []);
        }

        // Atualizar imagem do backend (adicionar timestamp para forçar reload)
        const backendChart = document.getElementById("backendChart");
        backendChart.src = `/plot/control_chart.png?t=${Date.now()}`;

    } catch (error) {
        console.error("Erro ao carregar dados:", error);
        // Mostrar erro na interface
        const errorMsg = document.createElement("div");
        errorMsg.style.cssText = "position: fixed; top: 20px; right: 20px; background: #f44336; color: white; padding: 15px; border-radius: 5px; z-index: 1000;";
        errorMsg.textContent = `Erro: ${error.message}`;
        document.body.appendChild(errorMsg);
        setTimeout(() => errorMsg.remove(), 5000);
    }
}

function calcularDesvioPadrao(valores) {
    if (valores.length === 0) return 0;
    const media = valores.reduce((a, b) => a + b, 0) / valores.length;
    const variancia = valores.reduce((sum, val) => sum + Math.pow(val - media, 2), 0) / (valores.length - 1);
    return Math.sqrt(variancia);
}

function toggleAutoRefresh() {
    const checkbox = document.getElementById("autoRefresh");
    if (checkbox.checked) {
        autoRefreshInterval = setInterval(loadCEPData, 5000);
    } else {
        if (autoRefreshInterval) {
            clearInterval(autoRefreshInterval);
            autoRefreshInterval = null;
        }
    }
}

// Event listeners
document.getElementById("refresh").addEventListener("click", loadCEPData);
document.getElementById("autoRefresh").addEventListener("change", toggleAutoRefresh);

// Carregar dados iniciais
window.onload = function() {
    loadCEPData();
    toggleAutoRefresh();
};
