let chartInstance = null;
let autoRefreshInterval = null;
let calculationsEnabled = true;
let lastOutlierState = { red: 0, yellow: 0 };
const eventLog = [];
const MAX_EVENTS = 20;

function setCalcButtonLabel() {
    const btn = document.getElementById("toggleCalc");
    btn.textContent = calculationsEnabled ? "Desativar Cálculos" : "Ativar Cálculos";
}

function formatProb(value) {
    if (value === null || value === undefined) return "-";
    return `${(value * 100).toFixed(4)}%`;
}

function addEvent(message, severity = "info") {
    const timestamp = new Date().toLocaleTimeString('pt-BR');
    eventLog.unshift({ message, severity, timestamp });
    if (eventLog.length > MAX_EVENTS) eventLog.pop();
    renderEventLog();
}

function renderEventLog() {
    const list = document.getElementById("eventLog");
    if (!list) return;
    list.innerHTML = "";
    eventLog.forEach(evt => {
        const li = document.createElement("li");
        li.textContent = `${evt.timestamp} – ${evt.message}`;
        li.className = `event-${evt.severity}`;
        list.appendChild(li);
    });
}

function updateAlerts(outliers) {
    const critical = document.getElementById("alert-critical");
    const warning = document.getElementById("alert-warning");
    const info = document.getElementById("alert-info");

    const totalRed = outliers?.total_fora_limite || 0;
    const totalYellow = outliers?.total_zona_amarela || 0;
    const consecutivos = outliers?.consecutivos_fora_limite || 0;

    if (totalRed > 0) {
        critical.textContent = `❗ ${totalRed} ponto(s) fora do controle (±3σ).`;
        critical.classList.add("active");
    } else {
        critical.textContent = "Nenhum alerta crítico.";
        critical.classList.remove("active");
    }

    if (totalYellow > 0) {
        warning.textContent = `⚠ ${totalYellow} ponto(s) na zona amarela (entre 2σ e 3σ).`;
        warning.classList.add("active");
    } else {
        warning.textContent = "Sem avisos de zona amarela.";
        warning.classList.remove("active");
    }

    const highSeverity = consecutivos >= 3;
    if (highSeverity) {
        info.textContent = "🔥 Alta severidade: vários pontos consecutivos fora do controle.";
        info.classList.add("active");
    } else {
        info.textContent = "Processo em monitoramento.";
        info.classList.remove("active");
    }

    // Eventos do histórico
    if (totalRed !== lastOutlierState.red) {
        if (totalRed > lastOutlierState.red) addEvent("Ponto(s) saiu(ram) dos limites de controle", "critical");
        else addEvent("Processo retornou ao controle (limites)", "info");
    }
    if (totalYellow !== lastOutlierState.yellow) {
        if (totalYellow > lastOutlierState.yellow) addEvent("Ponto(s) entrou(aram) na zona amarela", "warning");
        else addEvent("Saiu da zona amarela", "info");
    }
    lastOutlierState = { red: totalRed, yellow: totalYellow };
}

function updateProbabilities(prob) {
    document.getElementById("p-acima-lcs").textContent = formatProb(prob?.p_acima_lcs);
    document.getElementById("p-abaixo-lci").textContent = formatProb(prob?.p_abaixo_lci);
    document.getElementById("p-fora-2sigma").textContent = formatProb(prob?.p_fora_2sigma);
    document.getElementById("p-fora-3sigma").textContent = formatProb(prob?.p_fora_3sigma);
    document.getElementById("p-tend-subindo").textContent = formatProb(prob?.p_tendencia_subindo);
    document.getElementById("p-tend-descendo").textContent = formatProb(prob?.p_tendencia_descendo);
}

async function loadCEPData() {
    if (!calculationsEnabled) return;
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
            const cpEl = document.getElementById("cp");
            const cpkEl = document.getElementById("cpk");
            if (stats.cp_cpk.Cp !== null && stats.cp_cpk.Cpk !== null) {
                cpEl.textContent = stats.cp_cpk.Cp.toFixed(4);
                cpkEl.textContent = stats.cp_cpk.Cpk.toFixed(4);
            } else {
                cpEl.textContent = "Processo instável — Cp/Cpk indisponíveis";
                cpkEl.textContent = "Processo instável — Cp/Cpk indisponíveis";
            }
        }

        // Atualizar probabilidade
        updateProbabilities(stats.probabilidades);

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

        // Alertas e histórico
        updateAlerts(stats.outliers || {});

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

            chartInstance = renderCEPChart(ctx, timestamps, valores, media, LCS, LCI, stats.media_movel || [], stats.outliers || {});
        } else {
            // Sem dados
            const ctx = document.getElementById("cepChart").getContext("2d");
            if (chartInstance) {
                chartInstance.destroy();
            }
            chartInstance = renderCEPChart(ctx, [], [], 0, 0, 0, [], {});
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

function toggleCalculations() {
    calculationsEnabled = !calculationsEnabled;
    setCalcButtonLabel();
    if (calculationsEnabled) {
        loadCEPData();
    }
}

async function resetData() {
    const confirmReset = confirm("Tem certeza que deseja resetar todos os dados? Esta ação não pode ser desfeita.");
    if (!confirmReset) return;
    try {
        const resp = await fetch("/reset", { method: "POST" });
        if (!resp.ok) throw new Error(`Erro ao resetar: ${resp.status}`);
        addEvent("Dados resetados. Recomeçando medições.", "info");
        // Recarregar dados limpos
        await loadCEPData();
    } catch (err) {
        console.error(err);
        addEvent(`Falha ao resetar: ${err.message}`, "critical");
    }
}

// Event listeners
document.getElementById("refresh").addEventListener("click", loadCEPData);
document.getElementById("autoRefresh").addEventListener("change", toggleAutoRefresh);
document.getElementById("toggleCalc").addEventListener("click", toggleCalculations);
document.getElementById("resetData").addEventListener("click", resetData);

// Carregar dados iniciais
window.onload = function() {
    setCalcButtonLabel();
    loadCEPData();
    toggleAutoRefresh();
};
