# Sistema de Monitoramento de Luminosidade (CEP + ESP32)

Aplicação completa de Controle Estatístico de Processo para luminosidade: o ESP32 lê um sensor LDR, envia dados para um backend Flask, que armazena em SQLite e expõe um dashboard web com gráficos (Chart.js e Matplotlib) e indicadores como média, desvio-padrão, Cp/Cpk e tendência.

![Dashboard](docs/screenshot.png "Exemplo do dashboard") <!-- opcional: remova a linha se não houver imagem -->

## ✨ Destaques

- Monitoramento contínuo a cada 5 s com timestamps sincronizados via NTP.
- Persistência local em SQLite, pronta para exportação/análise.
- Estatísticas de CEP calculadas no backend (média, σ, limites ±3σ, média móvel, Cp, Cpk, regressão linear).
- Dois gráficos complementares:
  - **Chart.js** interativo com atualização automática.
  - **PNG** gerado pelo servidor para relatórios e auditoria.
- Scripts de túnel (ngrok/cloudflared) para expor o sistema fora da LAN.

## 🧱 Arquitetura

```
ESP32 (sensor LDR) → POST /add_data → Flask + SQLite → APIs → Frontend (Chart.js) + PNG
```

| Camada        | Função                                                                 |
| ------------- | ---------------------------------------------------------------------- |
| `esp32/`      | Código Arduino que lê o LDR, sincroniza hora e envia JSON ao backend.  |
| `server/`     | Flask, CORS, cálculos CEP em `calculations.py` e persistência em SQLite |
| `web/`        | Dashboard em HTML/CSS/JS com Chart.js e auto-refresh de 5 s            |
| `tunnel/`     | Scripts para abrir túnel (ngrok / Cloudflare)                          |

## 🛠️ Requisitos

- **Hardware**: ESP32 + LDR (ou sensor analógico equivalente) + resistor divisor.
- **Software**:
  - Python 3.10+ com `pip`
  - Arduino IDE com suporte ao ESP32
  - (Opcional) ngrok ou cloudflared instalados

## ⚙️ Como executar

### 1. Backend Flask

```bash
cd server
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
python app.py
```

O servidor inicia em `http://0.0.0.0:5000`, criando `data/leituras.db` automaticamente.

### 2. ESP32

1. Abra `esp32/sensor_luz.ino` na Arduino IDE.
2. Configure:
   - `const char* ssid` e `password`.
   - `serverURL` apontando para `http://IP_DO_SERVIDOR:5000/add_data` ou URL do túnel.
3. Faça upload e monitore o Serial Monitor para conferir Wi-Fi/NTP e códigos HTTP.

### 3. Dashboard

Com o Flask em execução, abra no navegador:

```
http://localhost:5000
```

Ative/desative a atualização automática no próprio dashboard ou force manualmente com o botão “Atualizar Dados”.

### 4. Exposição via túnel (opcional)

```
cd tunnel
start_ngrok.bat        # ou start_cloudflare.bat
```

Use a URL pública retornada para:
- Acessar o dashboard fora da LAN;
- Configurar `serverURL` do ESP32 quando ele não estiver na mesma rede.

## 📡 Endpoints

| Método | Rota                     | Descrição                                     |
| ------ | ------------------------ | --------------------------------------------- |
| POST   | `/add_data`              | Recebe `{ "valor": <float>, "timestamp": ms }` |
| GET    | `/data?start&end`        | Lista timestamps/valores filtrados            |
| GET    | `/stats?start&end&window&spec_*` | Retorna métricas CEP e média móvel          |
| GET    | `/plot/control_chart.png`| PNG do gráfico de controle                    |
| GET    | `/`                      | Dashboard (`web/index.html`)                  |

Exemplo de resposta de `/stats`:

```json
{
  "base": {
    "media": 512.3,
    "sigma": 45.1,
    "limite_sup": 647.6,
    "limite_inf": 376.9
  },
  "media_movel": [505.1, 510.4, ...],
  "cp_cpk": {
    "Cp": 1.22,
    "Cpk": 1.05
  },
  "tendencia": {
    "tendencia": "subindo",
    "slope": 0.03251
  }
}
```

## 📂 Estrutura

```
projeto-sensor-luz/
├── esp32/
│   └── sensor_luz.ino
├── server/
│   ├── app.py
│   ├── calculations.py
│   ├── storage.py
│   ├── requirements.txt
│   └── data/
│       └── leituras.db
├── web/
│   ├── index.html
│   ├── script.js
│   ├── chart.js
│   └── style.css
└── tunnel/
    ├── start_ngrok.bat
    └── start_cloudflare.bat
```

## 🧮 Banco de dados

SQLite simples, criado em `server/data/leituras.db`:

```sql
CREATE TABLE IF NOT EXISTS leituras (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    valor REAL NOT NULL,
    timestamp INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

Use `sqlite3` ou um viewer para inspecionar/exportar os dados.

## ✅ Testes recomendados

- **ESP32 → Flask**: conferir respostas HTTP 200/201 e se os dados aparecem no banco.
- **Frontend**: abrir console do navegador (F12) e verificar erros de rede/CORS.
- **Validações**: enviar POST sem `valor` ou com tipos inválidos para confirmar erros 400.
- **PNG**: acessar `/plot/control_chart.png` diretamente e validar o gráfico.

## 🧭 Roadmap / Ideias futuras

- Persistir configurações de limites de especificação via interface.
- Exportação CSV/Excel direto do dashboard.
- Alertas (e-mail/Telegram) quando valores ultrapassarem limites.
- Deploy em Raspberry Pi com serviço systemd.

## 📄 Licença

Defina aqui a licença do projeto (MIT, GPL, etc.). Se ainda não escolheu, adicione um arquivo `LICENSE`.

---

Sinta-se à vontade para abrir issues ou enviar PRs com melhorias. Bons experimentos com CEP! 🚀

