function renderCEPChart(ctx, labels, values, LC, LCS, LCI, mediaMovel = [], outliersInfo = {}) {
    if (values.length === 0) {
        return new Chart(ctx, {
            type: 'line',
            data: { labels: [], datasets: [] },
            options: {
                responsive: true,
                plugins: {
                    legend: { position: "top" },
                    tooltip: { enabled: true }
                }
            }
        });
    }

    const redSet = new Set(outliersInfo.fora_limite_indices || []);
    const yellowSet = new Set(outliersInfo.zona_amarela_indices || []);

    const pointColors = values.map((_, idx) => {
        if (redSet.has(idx)) return "rgb(220, 53, 69)"; // vermelho
        if (yellowSet.has(idx)) return "rgb(241, 196, 15)"; // amarelo
        return "rgb(54, 162, 235)";
    });

    const pointRadius = values.map((_, idx) => {
        if (redSet.has(idx)) return 6;
        if (yellowSet.has(idx)) return 5;
        return 3;
    });

    const datasets = [
        {
            label: "Medições",
            data: values,
            borderWidth: 2,
            pointRadius,
            pointHoverRadius: 6,
            pointBackgroundColor: pointColors,
            borderColor: "rgb(54, 162, 235)",
            backgroundColor: "rgba(54, 162, 235, 0.1)",
            fill: false
        }
    ];

    // Adicionar média móvel se disponível
    if (mediaMovel && mediaMovel.length === values.length) {
        datasets.push({
            label: "Média Móvel",
            data: mediaMovel,
            borderWidth: 2,
            pointRadius: 2,
            borderColor: "rgb(255, 159, 64)",
            backgroundColor: "rgba(255, 159, 64, 0.1)",
            borderDash: [5, 5],
            fill: false
        });
    }

    // Adicionar limites de controle
    datasets.push(
        {
            label: "LCS (Limite Superior = LC + 3σ)",
            data: Array(values.length).fill(LCS),
            borderColor: "rgb(255, 99, 132)",
            borderWidth: 2,
            borderDash: [10, 5],
            pointRadius: 0,
            fill: false
        },
        {
            label: "LC (Média)",
            data: Array(values.length).fill(LC),
            borderColor: "rgb(75, 192, 192)",
            borderWidth: 2,
            borderDash: [5, 5],
            pointRadius: 0,
            fill: false
        },
        {
            label: "LCI (Limite Inferior = LC - 3σ)",
            data: Array(values.length).fill(LCI),
            borderColor: "rgb(255, 99, 132)",
            borderWidth: 2,
            borderDash: [10, 5],
            pointRadius: 0,
            fill: false
        }
    );

    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: datasets
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: { 
                    position: "top",
                    labels: {
                        usePointStyle: true,
                        padding: 15
                    }
                },
                tooltip: { 
                    enabled: true,
                    mode: 'index',
                    intersect: false
                },
                title: {
                    display: true,
                    text: 'Gráfico de Controle CEP - Monitoramento de Luminosidade'
                }
            },
            scales: {
                x: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Tempo'
                    },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                },
                y: {
                    display: true,
                    title: {
                        display: true,
                        text: 'Valor Medido'
                    },
                    beginAtZero: false
                }
            }
        }
    });
}
