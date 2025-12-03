#include <WiFi.h>
#include <HTTPClient.h>
#include <time.h>

// CONFIGURAÇÕES DE REDE
const char* ssid     = "SEU_WIFI";
const char* password = "SUA_SENHA";

// Endereço do servidor
String serverURL = "http://SEU_PC:5000/add_data";

// SENSOR DE LUZ (LDR)
const int sensorPin = 34;       // Entrada analógica (A0 no ESP32)
unsigned long intervalo = 5000; // Envia leitura a cada 5 segundos

unsigned long lastSend = 0;

// SETUP
void setup() {
  Serial.begin(115200);
  delay(1000);

  // Inicia WiFi
  Serial.println("\nConectando ao WiFi...");
  WiFi.begin(ssid, password);

  int tentativas = 0;
  while (WiFi.status() != WL_CONNECTED && tentativas < 20) {
    delay(500);
    Serial.print(".");
    tentativas++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Conectado!");
    Serial.print("IP do ESP32: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\nERRO: Não conectou ao WiFi.");
  }

  // CONFIGURAÇÃO DO NTP
  configTime(-3 * 3600, 0, "pool.ntp.org", "time.nist.gov");

  Serial.println("Sincronizando hora NTP...");
  delay(2000);

  time_t agora = time(nullptr);
  if (agora < 100000) {
    Serial.println("Aguardando sincronização NTP...");
    int count = 0;
    while (agora < 100000 && count < 20) {
      delay(500);
      agora = time(nullptr);
      count++;
    }
  }

  if (agora > 100000) {
    Serial.print("Hora sincronizada: ");
    Serial.println(ctime(&agora));
  } else {
    Serial.println("Falha ao sincronizar NTP (continuando com timestamps relativos)");
  }
}

// FUNÇÃO PARA OBTER TIMESTAMP REAL EM MS
unsigned long long getTimestampMs() {
  time_t t = time(nullptr);       // segundos
  if (t < 100000) {
    // fallback caso NTP falhe
    return millis();
  }
  return (unsigned long long)t * 1000ULL;
}

// FUNÇÃO PARA ENVIAR DADOS
void enviarLeitura(int valor) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi desconectado. Tentando reconectar...");
    WiFi.disconnect();
    WiFi.begin(ssid, password);

    int tentativas = 0;
    while (WiFi.status() != WL_CONNECTED && tentativas < 10) {
      delay(500);
      tentativas++;
    }
    
    if (WiFi.status() != WL_CONNECTED) {
      Serial.println("Falha ao reconectar WiFi");
      return;
    }
  }

  HTTPClient http;
  
  Serial.print("Enviando leitura ao servidor: ");
  Serial.println(valor);
  
  http.begin(serverURL);
  http.addHeader("Content-Type", "application/json");
  http.setTimeout(5000);  // Timeout de 5 segundos

  // Timestamp real
  unsigned long long ts = getTimestampMs();

  // Gera JSON
  String json = "{\"valor\": " + String(valor) + ", \"timestamp\": " + String(ts) + "}";

  int codigo = http.POST(json);
  String resposta = http.getString();

  Serial.print("Código HTTP: ");
  Serial.println(codigo);

  if (codigo == 200 || codigo == 201) {
    Serial.print("Sucesso! Resposta: ");
    Serial.println(resposta);
  } else if (codigo > 0) {
    Serial.print("Erro HTTP: ");
    Serial.print(codigo);
    Serial.print(" - Resposta: ");
    Serial.println(resposta);
  } else {
    Serial.print("Erro de conexão: ");
    Serial.println(codigo);
  }

  http.end();
}

// LOOP PRINCIPAL
void loop() {
  unsigned long agora = millis();

  int leitura = analogRead(sensorPin);

  Serial.print("Luminosidade: ");
  Serial.println(leitura);

  if (agora - lastSend >= intervalo) {
    enviarLeitura(leitura);
    lastSend = agora;
  }

  delay(100);
}
