#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <math.h>

// ================= WIFI =================
const char* ssid = "pro";
const char* password = "12341234";

// ================= SERVER (PORT 5001) =================
const char* serverName = "http://10.73.146.111:5001/predict";

// ================= PINS =================
#define LM35_PIN 34
#define ACS712_PIN 35

#define MPU_ADDR 0x68

void setup() {
  Serial.begin(115200);

  analogReadResolution(12);   // Important for ESP32

  Wire.begin();

  // Wake up MPU6050
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B);
  Wire.write(0);
  Wire.endTransmission(true);

  // Connect WiFi
  WiFi.begin(ssid, password);
  Serial.print("Connecting");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi Connected!");
  Serial.println(WiFi.localIP());
}

void loop() {

  // -------- Temperature (LM35) --------
  int temp_adc = analogRead(LM35_PIN);
  float voltage = temp_adc * (3.3 / 4095.0);
  float temperature = voltage * 100.0;

  // -------- Current (ACS712) --------
  int current_adc = analogRead(ACS712_PIN);
  float current_voltage = current_adc * (3.3 / 4095.0);
  float current = current_voltage;

  // -------- Acceleration (MPU6050) --------
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  Wire.endTransmission(false);
  Wire.requestFrom(MPU_ADDR, 6, true);

  int16_t AcX = Wire.read() << 8 | Wire.read();
  int16_t AcY = Wire.read() << 8 | Wire.read();
  int16_t AcZ = Wire.read() << 8 | Wire.read();

  float acceleration = sqrt(AcX*AcX + AcY*AcY + AcZ*AcZ) / 16384.0;

  // -------- Send Data --------
  if (WiFi.status() == WL_CONNECTED) {

    HTTPClient http;
    http.begin(serverName);
    http.addHeader("Content-Type", "application/json");

    String json = "{";
    json += "\"temperature\":" + String(temperature, 2) + ",";
    json += "\"acceleration\":" + String(acceleration, 2) + ",";
    json += "\"current\":" + String(current, 2);
    json += "}";

    Serial.println("Sending: " + json);

    int httpResponseCode = http.POST(json);

    if (httpResponseCode > 0) {
      String response = http.getString();
      Serial.println("Server: " + response);
    } else {
      Serial.println("HTTP Error");
    }

    http.end();
  }

  delay(2000);
}

nextapp
from flask import Flask, request, jsonify, render_template
import joblib
import numpy as np
import os

app = Flask(__name__)

# Load AI model
if not os.path.exists("ai_model.pkl"):
    print("ERROR: ai_model.pkl not found!")
    exit()

model = joblib.load("ai_model.pkl")

# Store latest sensor values
latest_data = {
    "temperature": 0,
    "acceleration": 0,
    "current": 0,
    "result": 0
}

# Home page (Dashboard)
@app.route("/")
def dashboard():
    return render_template("dashboard.html")

# ESP32 sends data here
@app.route("/predict", methods=["POST"])
def predict():
    global latest_data

    data = request.json

    temperature = float(data["temperature"])
    acceleration = float(data["acceleration"])
    current = float(data["current"])

    features = np.array([[temperature, acceleration, current]])
    prediction = model.predict(features)

    latest_data = {
        "temperature": temperature,
        "acceleration": acceleration,
        "current": current,
        "result": int(prediction[0])
    }

    return jsonify({"status": "ok"})

# Dashboard reads data from here
@app.route("/data")
def data():
    return jsonify(latest_data)
 
# Run server on port 5001
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
    next trainmodel
    import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier

# Sample training data
X = [
    [25, 0.2, 0.5],
    [30, 0.3, 0.6],
    [45, 1.2, 2.0],
    [50, 1.5, 2.5]
]

# 0 = Normal, 1 = Fault
y = [0, 0, 1, 1]

model = RandomForestClassifier()
model.fit(X, y)

joblib.dump(model, "ai_model.pkl")

print("Model Created Successfully!")
import numpy as np
import joblib
from sklearn.ensemble import RandomForestClassifier

# Sample training data
X = [
    [25, 0.2, 0.5],
    [30, 0.3, 0.6],
    [45, 1.2, 2.0],
    [50, 1.5, 2.5]
]

# 0 = Normal, 1 = Fault
y = [0, 0, 1, 1]

model = RandomForestClassifier()
model.fit(X, y)

joblib.dump(model, "ai_model.pkl")

print("Model Created Successfully!")
new
# app.py
from flask import Flask, request, jsonify, render_template_string
import joblib
import numpy as np
from datetime import datetime

app = Flask(__name__)

# ================= LOAD MODEL =================
# Expecting a scikit-learn style model with .predict()
model = joblib.load("ai_model.pkl")

latest_data = {
    "temperature": 0.0,
    "acceleration": 0.0,
    "current": 0.0,
    "status": "Waiting",
    "updated_at": ""
}
fault_count = 0

# ----------------- helpers -----------------
def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def classify_severity(temp, acc, cur):
    """
    Simple UI-only severity score to color the dashboard.
    (Your ML model still decides OK/Fault; this is just for visuals.)
    """
    score = 0
    if temp >= 80: score += 1
    if temp >= 95: score += 1
    if acc >= 2.5: score += 1
    if acc >= 4.0: score += 1
    if cur >= 4.0: score += 1
    if cur >= 6.0: score += 1

    if score >= 4:
        return "critical"
    if score >= 2:
        return "warning"
    return "normal"

def smart_chat_reply(msg: str):
    """
    Lightweight, efficient chat logic (server-side).
    Works even if browser JS is minimal.
    """
    m = (msg or "").strip().lower()
    if not m:
        return "Type a question like: health, temperature, vibration, current, faults, help."

    # quick intents
    if any(w in m for w in ["help", "what can you do", "commands", "menu"]):
        return (
            "You can ask:\n"
            "- health / status\n"
            "- temperature\n"
            "- vibration / acceleration\n"
            "- current\n"
            "- faults today\n"
            "- recommendation / action"
        )

    if any(w in m for w in ["hi", "hello", "hey"]):
        return "Hello 👋 Monitoring is active. Ask: health, temperature, vibration, current, faults."

    status = str(latest_data.get("status", "Waiting"))
    temp = float(latest_data.get("temperature", 0))
    acc = float(latest_data.get("acceleration", 0))
    cur = float(latest_data.get("current", 0))
    sev = classify_severity(temp, acc, cur)

    if any(w in m for w in ["health", "status", "condition"]):
        return f"Motor status: {status} (severity: {sev}). Last update: {latest_data.get('updated_at','-')}"

    if any(w in m for w in ["temp", "temperature", "heat"]):
        return f"Temperature is {temp:.2f} °C. Severity: {sev}."

    if any(w in m for w in ["vibration", "vib", "acceleration", "shake"]):
        return f"Vibration/Acceleration is {acc:.2f} g. Severity: {sev}."

    if any(w in m for w in ["current", "amp", "amps", "load"]):
        return f"Current is {cur:.2f} A. Severity: {sev}."

    if any(w in m for w in ["fault", "faults", "error", "errors"]):
        return f"Faults detected today: {fault_count}. Current status: {status}."

    if any(w in m for w in ["recommend", "action", "what to do", "solution", "fix"]):
        if status.lower() == "fault" or sev == "critical":
            tips = []
            if temp >= 90: tips.append("Overheating: check cooling fan/airflow, bearing friction, overload.")
            if acc >= 3.0: tips.append("High vibration: check bearings, alignment, mounting, looseness.")
            if cur >= 5.0: tips.append("Overcurrent: check mechanical load, jam, supply issues, winding faults.")
            if not tips:
                tips.append("Inspect motor mechanically and electrically; confirm sensor wiring/calibration.")
            return "Immediate action recommended:\n- " + "\n- ".join(tips)
        elif sev == "warning":
            return (
                "Warning level detected. Recommend:\n"
                "- Inspect bearings/alignment\n"
                "- Verify load/current trend\n"
                "- Check temperature rise and cooling\n"
                "- Plan maintenance if values keep increasing"
            )
        else:
            return "System looks normal. Keep monitoring trends and log data for baseline."

    return "Try: health, temperature, vibration, current, faults, recommendation, help."

# ================= ESP32 DATA =================
@app.route("/predict", methods=["POST"])
def predict():
    global latest_data, fault_count

    data = request.json or {}

    try:
        temperature = float(data.get("temperature", 0))
        acceleration = float(data.get("acceleration", 0))
        current = float(data.get("current", 0))
    except Exception:
        return jsonify({"status": "error", "message": "Invalid sensor values"}), 400

    features = np.array([[acceleration, temperature, current]], dtype=float)
    prediction = model.predict(features)[0]

    if str(prediction) == "Fault":
        fault_count += 1

    latest_data = {
        "temperature": temperature,
        "acceleration": acceleration,
        "current": current,
        "status": str(prediction),
        "updated_at": now_str()
    }

    return jsonify({"status": "ok", "prediction": str(prediction)})

# ================= DATA API =================
@app.route("/data")
def data():
    sev = classify_severity(
        float(latest_data["temperature"]),
        float(latest_data["acceleration"]),
        float(latest_data["current"]),
    )
    return jsonify({
        **latest_data,
        "fault_count": fault_count,
        "severity": sev
    })

# ================= AI CHAT API =================
@app.route("/chat", methods=["POST"])
def chat():
    payload = request.json or {}
    message = payload.get("message", "")
    return jsonify({"reply": smart_chat_reply(message)})

# ================= DASHBOARD =================
@app.route("/")
def dashboard():
    return render_template_string(r"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Industrial Motor Health Console</title>
  <style>
    :root{
      --bg0:#080b12;
      --bg1:#0a0f1b;
      --grid:rgba(255,255,255,.06);

      --text:#e9edf6;
      --muted:rgba(233,237,246,.65);

      --ok:#33ff7a;
      --warn:#ffd54a;
      --crit:#ff3b3b;

      --panel:rgba(255,255,255,.06);
      --panel2:rgba(255,255,255,.08);

      --border:rgba(255,255,255,.14);

      --shadow:0 18px 60px rgba(0,0,0,.55);
      --radius:18px;

      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono","Courier New", monospace;
      --sans: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Arial, "Noto Sans", "Liberation Sans", sans-serif;
    }

    *{box-sizing:border-box}
    html,body{height:100%}
    body{
      margin:0;
      font-family:var(--sans);
      color:var(--text);
      background:
        radial-gradient(1000px 600px at 70% 40%, rgba(255,0,80,.14), transparent 55%),
        radial-gradient(900px 520px at 20% 10%, rgba(0,220,255,.10), transparent 55%),
        linear-gradient(180deg, var(--bg0), var(--bg1));
      overflow-x:hidden;
    }

    /* animated grid overlay */
    .grid{
      position:fixed; inset:0;
      background:
        linear-gradient(var(--grid) 1px, transparent 1px),
        linear-gradient(90deg, var(--grid) 1px, transparent 1px);
      background-size: 36px 36px;
      mask-image: radial-gradient(ellipse at center, rgba(0,0,0,.85) 40%, transparent 72%);
      opacity:.55;
      pointer-events:none;
      animation: drift 14s linear infinite;
    }
    @keyframes drift { from{transform:translateY(0)} to{transform:translateY(36px)} }

    .wrap{
      display:grid;
      grid-template-columns: 290px 1fr;
      gap:18px;
      padding:18px;
      max-width: 1400px;
      margin: 0 auto;
      position:relative;
    }

    .sidebar{
      background: linear-gradient(180deg, rgba(255,255,255,.06), rgba(255,255,255,.03));
      border:1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow:hidden;
      min-height: calc(100vh - 36px);
    }
    .sbTop{
      padding:18px 16px;
      border-bottom:1px solid rgba(255,255,255,.10);
      display:flex;
      gap:12px;
      align-items:center;
    }
    .logo{
      width:42px; height:42px;
      border-radius:14px;
      background: radial-gradient(circle at 30% 30%, rgba(255,255,255,.35), rgba(255,255,255,.06));
      border:1px solid rgba(255,255,255,.16);
      display:grid; place-items:center;
      font-weight:800;
      letter-spacing:.5px;
    }
    .sbTitle{
      line-height:1.1;
    }
    .sbTitle .h{
      font-weight:800;
      letter-spacing:.6px;
      font-size:14px;
      text-transform:uppercase;
    }
    .sbTitle .s{
      font-size:12px;
      color:var(--muted);
      font-family:var(--mono);
      margin-top:4px;
    }

    .nav{
      padding:12px;
    }
    .nav a{
      display:flex;
      align-items:center;
      justify-content:space-between;
      padding:10px 10px;
      border-radius:12px;
      color:rgba(233,237,246,.88);
      text-decoration:none;
      font-size:13px;
      margin:6px 0;
      background: rgba(255,255,255,.03);
      border:1px solid rgba(255,255,255,.06);
    }
    .nav a.active{
      background: rgba(255,60,60,.10);
      border-color: rgba(255,60,60,.30);
    }
    .pill{
      font-family:var(--mono);
      font-size:11px;
      padding:2px 8px;
      border-radius:999px;
      border:1px solid rgba(255,255,255,.12);
      color:rgba(233,237,246,.75);
    }
    .pill.ok{border-color:rgba(51,255,122,.35); color:rgba(51,255,122,.9)}
    .pill.warn{border-color:rgba(255,213,74,.40); color:rgba(255,213,74,.95)}
    .pill.crit{border-color:rgba(255,59,59,.42); color:rgba(255,59,59,.95)}

    .main{
      display:flex;
      flex-direction:column;
      gap:18px;
      min-height: calc(100vh - 36px);
    }

    .hero{
      position:relative;
      background: linear-gradient(180deg, rgba(255,59,59,.15), rgba(255,255,255,.04));
      border:1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding:20px 18px 16px;
      overflow:hidden;
    }
    .heroRow{
      display:flex;
      align-items:flex-start;
      justify-content:space-between;
      gap:14px;
      flex-wrap:wrap;
    }
    .hero h1{
      margin:0;
      font-size:38px;
      letter-spacing:2px;
      text-transform:uppercase;
      font-weight:900;
    }
    .sub{
      margin-top:8px;
      font-family:var(--mono);
      color:rgba(233,237,246,.78);
      letter-spacing:1px;
    }
    .beacon{
      width:54px; height:54px;
      border-radius:16px;
      border:1px solid rgba(255,255,255,.18);
      background:
        radial-gradient(circle at 40% 40%, rgba(255,255,255,.26), rgba(255,255,255,.02));
      display:grid; place-items:center;
      position:relative;
      overflow:hidden;
    }
    .beacon::after{
      content:"";
      position:absolute; inset:-30px;
      background: conic-gradient(from 90deg, transparent, rgba(255,255,255,.18), transparent);
      animation: spin 2.6s linear infinite;
      opacity:.6;
    }
    @keyframes spin { to{transform:rotate(360deg)} }
    .beacon span{
      position:relative;
      font-size:26px;
      filter: drop-shadow(0 6px 14px rgba(0,0,0,.55));
    }

    .alertLine{
      margin-top:14px;
      display:flex;
      gap:10px;
      align-items:center;
      flex-wrap:wrap;
      font-family:var(--mono);
      color:rgba(233,237,246,.72);
      font-size:12px;
    }
    .dot{
      width:8px;height:8px;border-radius:50%;
      background:var(--ok);
      box-shadow:0 0 18px rgba(51,255,122,.55);
    }
    .dot.warn{ background:var(--warn); box-shadow:0 0 18px rgba(255,213,74,.45); }
    .dot.crit{ background:var(--crit); box-shadow:0 0 18px rgba(255,59,59,.55); }

    .cards{
      display:grid;
      grid-template-columns: repeat(3, minmax(220px, 1fr));
      gap:14px;
    }
    .card{
      background: linear-gradient(180deg, rgba(255,255,255,.07), rgba(255,255,255,.04));
      border:1px solid rgba(255,255,255,.12);
      border-radius: 18px;
      padding:14px 14px 12px;
      box-shadow: 0 18px 40px rgba(0,0,0,.35);
      position:relative;
      overflow:hidden;
      min-height: 132px;
    }
    .card::before{
      content:"";
      position:absolute; inset:-2px;
      background: radial-gradient(400px 180px at 20% 10%, rgba(255,255,255,.10), transparent 60%);
      pointer-events:none;
    }
    .cTop{
      display:flex;
      align-items:flex-start;
      justify-content:space-between;
      gap:10px;
      position:relative;
    }
    .cTitle{
      font-size:13px;
      letter-spacing:2px;
      text-transform:uppercase;
      color:rgba(233,237,246,.75);
      font-weight:800;
    }
    .icon{
      font-size:18px;
      opacity:.9;
      filter: drop-shadow(0 8px 16px rgba(0,0,0,.6));
    }
    .value{
      margin-top:10px;
      font-size:48px;
      font-weight:900;
      letter-spacing:1px;
      position:relative;
      text-shadow: 0 10px 30px rgba(0,0,0,.55);
    }
    .meta{
      margin-top:6px;
      font-family:var(--mono);
      font-size:12px;
      color:rgba(233,237,246,.62);
      letter-spacing:1px;
      position:relative;
    }

    .card.crit{ border-color: rgba(255,59,59,.38); background: linear-gradient(180deg, rgba(255,59,59,.18), rgba(255,255,255,.04)); }
    .card.warn{ border-color: rgba(255,213,74,.35); background: linear-gradient(180deg, rgba(255,213,74,.14), rgba(255,255,255,.04)); }
    .card.ok{ border-color: rgba(51,255,122,.30); background: linear-gradient(180deg, rgba(51,255,122,.10), rgba(255,255,255,.04)); }

    .lower{
      display:grid;
      grid-template-columns: 1.1fr .9fr;
      gap:14px;
    }
    .panel{
      background: rgba(255,255,255,.05);
      border:1px solid rgba(255,255,255,.12);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow:hidden;
    }
    .panelHead{
      padding:12px 14px;
      border-bottom:1px solid rgba(255,255,255,.10);
      display:flex;
      justify-content:space-between;
      align-items:center;
      gap:12px;
    }
    .panelHead .t{
      font-weight:900;
      letter-spacing:1.2px;
      text-transform:uppercase;
      font-size:12px;
      color:rgba(233,237,246,.78);
    }
    .panelHead .r{
      font-family:var(--mono);
      font-size:12px;
      color:rgba(233,237,246,.65);
    }

    .panelBody{
      padding:14px;
    }
    .kv{
      display:grid;
      grid-template-columns: 1fr auto;
      gap:10px;
      padding:10px 10px;
      border-radius:14px;
      background: rgba(255,255,255,.03);
      border:1px solid rgba(255,255,255,.08);
      margin-bottom:10px;
      font-family:var(--mono);
      font-size:12px;
      color:rgba(233,237,246,.72);
    }
    .kv b{ color:rgba(233,237,246,.92) }

    /* chat */
    .chatBox{
      display:flex;
      gap:10px;
      margin-top:10px;
    }
    .chatBox input{
      flex:1;
      padding:12px 12px;
      border-radius: 14px;
      background: rgba(0,0,0,.22);
      border:1px solid rgba(255,255,255,.14);
      color:var(--text);
      outline:none;
      font-size:13px;
    }
    .chatBox button{
      padding:12px 14px;
      border-radius: 14px;
      border:1px solid rgba(255,255,255,.14);
      background: rgba(255,255,255,.10);
      color:var(--text);
      font-weight:900;
      letter-spacing:1px;
      cursor:pointer;
    }
    .chatBox button:hover{ background: rgba(255,255,255,.14); }
    .chatReply{
      margin-top:10px;
      padding:12px 12px;
      border-radius: 14px;
      background: rgba(0,0,0,.22);
      border:1px solid rgba(255,255,255,.12);
      font-family:var(--mono);
      white-space:pre-wrap;
      color:rgba(233,237,246,.86);
      min-height: 80px;
    }

    /* FAULT overlay */
    .faultOverlay{
      position:fixed; inset:0;
      background: radial-gradient(900px 500px at 50% 30%, rgba(255,59,59,.30), rgba(0,0,0,.70));
      display:none;
      place-items:center;
      z-index:50;
      backdrop-filter: blur(6px);
    }
    .faultOverlay.show{ display:grid; }
    .faultCard{
      width:min(900px, calc(100% - 30px));
      background: linear-gradient(180deg, rgba(255,59,59,.22), rgba(255,255,255,.06));
      border:1px solid rgba(255,59,59,.35);
      border-radius: 26px;
      box-shadow: 0 30px 90px rgba(0,0,0,.65);
      padding:18px;
      overflow:hidden;
      position:relative;
    }
    .faultCard h2{
      margin:0;
      font-size:48px;
      letter-spacing:3px;
      text-transform:uppercase;
      font-weight:1000;
    }
    .faultCard p{
      margin:8px 0 0;
      font-family:var(--mono);
      color:rgba(233,237,246,.78);
      letter-spacing:1px;
    }
    .closeRow{
      margin-top:16px;
      display:flex;
      justify-content:flex-end;
    }
    .closeBtn{
      padding:10px 12px;
      border-radius: 14px;
      border:1px solid rgba(255,255,255,.18);
      background: rgba(0,0,0,.18);
      color:var(--text);
      cursor:pointer;
      font-weight:900;
      letter-spacing:1px;
    }
    .closeBtn:hover{ background: rgba(0,0,0,.28); }

    @media (max-width: 980px){
      .wrap{ grid-template-columns: 1fr; }
      .sidebar{ min-height:auto; }
      .cards{ grid-template-columns: 1fr; }
      .lower{ grid-template-columns: 1fr; }
      .hero h1{ font-size:32px; }
      .value{ font-size:44px; }
    }
  </style>
</head>

<body>
  <div class="grid"></div>

  <!-- Fault overlay -->
  <div class="faultOverlay" id="faultOverlay">
    <div class="faultCard">
      <div style="display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap;">
        <div style="display:flex; align-items:center; gap:12px;">
          <div class="beacon" style="width:64px;height:64px;border-radius:18px;">
            <span>🚨</span>
          </div>
          <div>
            <h2 id="faultTitle">FAULT DETECTED!</h2>
            <p id="faultSub">CRITICAL SYSTEM FAILURE • IMMEDIATE ACTION REQUIRED</p>
          </div>
        </div>
        <div class="closeRow" style="margin-top:0;">
          <button class="closeBtn" onclick="toggleOverlay(false)">ACKNOWLEDGE</button>
        </div>
      </div>

      <div class="cards" style="margin-top:14px;">
        <div class="card crit">
          <div class="cTop"><div class="cTitle">VIBRATION</div><div class="icon">📈</div></div>
          <div class="value"><span id="ovAcc">0.00</span><span style="font-size:18px;opacity:.8"> g</span></div>
          <div class="meta" id="ovAccMeta">CRITICAL LEVEL</div>
        </div>
        <div class="card warn">
          <div class="cTop"><div class="cTitle">TEMPERATURE</div><div class="icon">🔥</div></div>
          <div class="value"><span id="ovTemp">0.00</span><span style="font-size:18px;opacity:.8"> °C</span></div>
          <div class="meta" id="ovTempMeta">OVERHEATING</div>
        </div>
        <div class="card warn">
          <div class="cTop"><div class="cTitle">CURRENT</div><div class="icon">⚡</div></div>
          <div class="value"><span id="ovCur">0.00</span><span style="font-size:18px;opacity:.8"> A</span></div>
          <div class="meta" id="ovCurMeta">OVERLOAD</div>
        </div>
      </div>

      <p style="margin-top:14px" id="ovTips"></p>
    </div>
  </div>

  <div class="wrap">
    <!-- Sidebar -->
    <aside class="sidebar">
      <div class="sbTop">
        <div class="logo">AI</div>
        <div class="sbTitle">
          <div class="h">Motor Console</div>
          <div class="s">EDGE • REALTIME • PREDICTIVE</div>
        </div>
      </div>

      <div class="nav">
        <a class="active" href="javascript:void(0)">
          <span>Factory Start</span><span class="pill ok" id="pillRun">LIVE</span>
        </a>
        <a href="javascript:void(0)">
          <span>Normal Operation</span><span class="pill ok" id="pillMode">OK</span>
        </a>
        <a href="javascript:void(0)">
          <span>Vibration Warning</span><span class="pill warn" id="pillVib">--</span>
        </a>
        <a href="javascript:void(0)">
          <span>Fault Detected</span><span class="pill crit" id="pillFault">--</span>
        </a>
        <a href="javascript:void(0)">
          <span>Supervisor Alert</span><span class="pill" id="pillAlert">--</span>
        </a>
      </div>

      <div style="padding:12px;">
        <div class="kv">
          <span><b>Last Update</b></span>
          <span id="lastUpdate">-</span>
        </div>
        <div class="kv">
          <span><b>Faults Today</b></span>
          <span id="faultsToday">0</span>
        </div>
        <div class="kv">
          <span><b>Severity</b></span>
          <span id="severityTxt">-</span>
        </div>
      </div>
    </aside>

    <!-- Main -->
    <main class="main">
      <section class="hero">
        <div class="heroRow">
          <div>
            <h1 id="heroTitle">SYSTEM MONITORING</h1>
            <div class="sub" id="heroSub">READY • WAITING FOR SENSOR DATA</div>
            <div class="alertLine">
              <span class="dot" id="sevDot"></span>
              <span id="lineStatus">STATUS: WAITING</span>
              <span>•</span>
              <span id="lineAdvice">Standby</span>
            </div>
          </div>
          <div class="beacon" title="Status Beacon">
            <span id="beaconIcon">🟢</span>
          </div>
        </div>
      </section>

      <section class="cards">
        <div class="card" id="cardAcc">
          <div class="cTop">
            <div class="cTitle">VIBRATION</div>
            <div class="icon">📉</div>
          </div>
          <div class="value"><span id="acc">0.00</span><span style="font-size:18px;opacity:.8"> g</span></div>
          <div class="meta" id="accMeta">NOMINAL</div>
        </div>

        <div class="card" id="cardTemp">
          <div class="cTop">
            <div class="cTitle">TEMPERATURE</div>
            <div class="icon">🌡️</div>
          </div>
          <div class="value"><span id="temp">0.00</span><span style="font-size:18px;opacity:.8"> °C</span></div>
          <div class="meta" id="tempMeta">NORMAL RANGE</div>
        </div>

        <div class="card" id="cardCur">
          <div class="cTop">
            <div class="cTitle">CURRENT</div>
            <div class="icon">⚡</div>
          </div>
          <div class="value"><span id="cur">0.00</span><span style="font-size:18px;opacity:.8"> A</span></div>
          <div class="meta" id="curMeta">STABLE LOAD</div>
        </div>
      </section>

      <section class="lower">
        <div class="panel">
          <div class="panelHead">
            <div class="t">System Telemetry</div>
            <div class="r" id="telemetryHint">Live stream • 1s refresh</div>
          </div>
          <div class="panelBody">
            <div class="kv"><span><b>Model Output</b></span><span id="modelOut">Waiting</span></div>
            <div class="kv"><span><b>Acceleration</b></span><span id="acc2">0.00 g</span></div>
            <div class="kv"><span><b>Temperature</b></span><span id="temp2">0.00 °C</span></div>
            <div class="kv"><span><b>Current</b></span><span id="cur2">0.00 A</span></div>
            <div class="kv"><span><b>Operator Note</b></span><span id="opNote">—</span></div>
          </div>
        </div>

        <div class="panel">
          <div class="panelHead">
            <div class="t">AI Assistant</div>
            <div class="r">Server-side NLP</div>
          </div>
          <div class="panelBody">
            <div style="font-family:var(--mono); color:rgba(233,237,246,.72); font-size:12px;">
              Ask: <b>health</b>, <b>temperature</b>, <b>vibration</b>, <b>current</b>, <b>faults</b>, <b>recommendation</b>, <b>help</b>
            </div>

            <div class="chatBox">
              <input id="question" placeholder="Type your question..." autocomplete="off" />
              <button onclick="sendChat()">ASK</button>
            </div>
            <div class="chatReply" id="chatReply">Assistant ready.</div>
          </div>
        </div>
      </section>
    </main>
  </div>

<script>
  let overlayAutoShown = false;

  function toggleOverlay(show){
    const el = document.getElementById("faultOverlay");
    if(show) el.classList.add("show");
    else el.classList.remove("show");
  }

  function setCardState(cardEl, state){
    cardEl.classList.remove("ok","warn","crit");
    if(state==="normal") cardEl.classList.add("ok");
    else if(state==="warning") cardEl.classList.add("warn");
    else if(state==="critical") cardEl.classList.add("crit");
  }

  function metaFor(temp, acc, cur){
    // UI text labels
    const t = (temp>=90) ? "OVERHEATING" : (temp>=75 ? "WARM" : "NORMAL RANGE");
    const a = (acc>=4.0) ? "CRITICAL LEVEL" : (acc>=2.5 ? "WARNING LEVEL" : "NOMINAL");
    const c = (cur>=6.0) ? "SEVERE OVERLOAD" : (cur>=4.0 ? "OVERLOAD" : "STABLE LOAD");
    return {t,a,c};
  }

  function adviceFor(status, sev){
    if(status==="Fault" || sev==="critical") return "Immediate action required";
    if(sev==="warning") return "Inspect soon • rising risk";
    return "Stable • continue monitoring";
  }

  function updateUI(d){
    // numbers
    const temp = Number(d.temperature || 0);
    const acc  = Number(d.acceleration || 0);
    const cur  = Number(d.current || 0);
    const status = String(d.status || "Waiting");
    const sev = String(d.severity || "normal");

    document.getElementById("temp").textContent = temp.toFixed(2);
    document.getElementById("acc").textContent  = acc.toFixed(2);
    document.getElementById("cur").textContent  = cur.toFixed(2);

    document.getElementById("temp2").textContent = temp.toFixed(2) + " °C";
    document.getElementById("acc2").textContent  = acc.toFixed(2) + " g";
    document.getElementById("cur2").textContent  = cur.toFixed(2) + " A";

    document.getElementById("modelOut").textContent = status;
    document.getElementById("faultsToday").textContent = d.fault_count ?? 0;
    document.getElementById("lastUpdate").textContent = d.updated_at || "-";
    document.getElementById("severityTxt").textContent = sev.toUpperCase();

    // pills
    document.getElementById("pillMode").className = "pill " + (sev==="critical" ? "crit" : (sev==="warning" ? "warn":"ok"));
    document.getElementById("pillMode").textContent = (status==="Fault") ? "FAULT" : (sev==="warning" ? "WARN" : "OK");

    document.getElementById("pillVib").className = "pill " + (acc>=2.5 ? "warn":"ok");
    document.getElementById("pillVib").textContent = (acc>=4.0) ? "CRIT" : (acc>=2.5 ? "WARN" : "OK");

    document.getElementById("pillFault").className = "pill " + ((status==="Fault") ? "crit":"ok");
    document.getElementById("pillFault").textContent = (status==="Fault") ? "YES" : "NO";

    document.getElementById("pillAlert").textContent = (status==="Fault" || sev==="critical") ? "ON" : "OFF";
    document.getElementById("pillAlert").className = "pill " + ((status==="Fault" || sev==="critical") ? "crit" : "ok");

    // hero
    const heroTitle = document.getElementById("heroTitle");
    const heroSub = document.getElementById("heroSub");
    const lineStatus = document.getElementById("lineStatus");
    const lineAdvice = document.getElementById("lineAdvice");
    const sevDot = document.getElementById("sevDot");
    const beaconIcon = document.getElementById("beaconIcon");

    lineStatus.textContent = "STATUS: " + status.toUpperCase();
    lineAdvice.textContent = adviceFor(status, sev);

    sevDot.className = "dot " + (sev==="critical" ? "crit" : (sev==="warning" ? "warn":""));
    if(status==="Fault" || sev==="critical"){
      heroTitle.textContent = "FAULT DETECTED!";
      heroSub.textContent = "CRITICAL SYSTEM FAILURE • IMMEDIATE ACTION REQUIRED";
      beaconIcon.textContent = "🔴";
    } else if(sev==="warning"){
      heroTitle.textContent = "WARNING";
      heroSub.textContent = "ANOMALY DETECTED • INVESTIGATE SOON";
      beaconIcon.textContent = "🟠";
    } else {
      heroTitle.textContent = "SYSTEM MONITORING";
      heroSub.textContent = "NORMAL OPERATION • LIVE TELEMETRY";
      beaconIcon.textContent = "🟢";
    }

    // card states + meta text
    const m = metaFor(temp, acc, cur);
    document.getElementById("tempMeta").textContent = m.t;
    document.getElementById("accMeta").textContent  = m.a;
    document.getElementById("curMeta").textContent  = m.c;

    setCardState(document.getElementById("cardTemp"), sev);
    setCardState(document.getElementById("cardAcc"),  sev);
    setCardState(document.getElementById("cardCur"),  sev);

    // operator note
    const opNote = document.getElementById("opNote");
    if(status==="Fault" || sev==="critical"){
      opNote.textContent = "Stop/Isolate motor • Inspect bearings/load • Check cooling";
    } else if(sev==="warning"){
      opNote.textContent = "Schedule inspection • Verify sensor mounting • Watch trend";
    } else {
      opNote.textContent = "Baseline stable";
    }

    // overlay (auto-show once when fault appears)
    if((status==="Fault" || sev==="critical") && !overlayAutoShown){
      overlayAutoShown = true;
      document.getElementById("ovTemp").textContent = temp.toFixed(2);
      document.getElementById("ovAcc").textContent  = acc.toFixed(2);
      document.getElementById("ovCur").textContent  = cur.toFixed(2);
      document.getElementById("ovTempMeta").textContent = m.t;
      document.getElementById("ovAccMeta").textContent  = m.a;
      document.getElementById("ovCurMeta").textContent  = m.c;

      // quick tips
      let tips = [];
      if(temp>=90) tips.push("Overheating: check fan/airflow, bearing friction, overload.");
      if(acc>=3.0) tips.push("High vibration: check bearings, alignment, looseness, mounting.");
      if(cur>=5.0) tips.push("Overcurrent: check mechanical load/jam, supply, winding faults.");
      if(tips.length===0) tips.push("Inspect motor mechanically and electrically; confirm sensor calibration.");
      document.getElementById("ovTips").textContent = "Suggested actions: " + tips.join(" ");

      toggleOverlay(true);
    }

    // allow overlay to show again if system returns to normal then faults again
    if(status!=="Fault" && sev!=="critical"){
      overlayAutoShown = false;
    }
  }

  async function updateData(){
    try{
      const res = await fetch("/data", {cache:"no-store"});
      const d = await res.json();
      updateUI(d);
    }catch(e){
      // ignore transient errors
    }
  }

  async function sendChat(){
    const inp = document.getElementById("question");
    const msg = (inp.value || "").trim();
    if(!msg) return;
    inp.value = "";

    const box = document.getElementById("chatReply");
    box.textContent = "Thinking...";

    try{
      const res = await fetch("/chat", {
        method:"POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({message: msg})
      });
      const d = await res.json();
      box.textContent = d.reply || "No reply";
    }catch(e){
      box.textContent = "Chat error. Check server connection.";
    }
  }

  // Enter key to chat
  document.getElementById("question").addEventListener("keydown", (e)=>{
    if(e.key==="Enter") sendChat();
  });

  setInterval(updateData, 1000);
  updateData();
</script>
</body>
</html>
    """)

# ================= RUN =================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)

