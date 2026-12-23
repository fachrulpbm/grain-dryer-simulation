import paho.mqtt.client as mqtt
import time
import json
import random
import pandas as pd

# === Load Data dari Excel ===
df = pd.read_excel("Data_Sintetis_Pengeringan_Gabah_FDM_Variabel_v2.xlsx")

# Ambil hanya kolom yang diperlukan (samakan persis dengan header di file)
df_filtered = df[[
    'Kadar Air Gabah (%)',
    'Suhu Gabah (°C)',
    'Suhu Ruangan (°C)',
    'Suhu Pembakaran (°C)'
]]

# === Konfigurasi MQTT ===
broker = "localhost"
port = 1883
username = "graindryer"
password = "polindra"
client_id = f"python-client-{random.randint(0, 1000)}"

# === Daftar device ===
devices = [
    {"device_id": 1, "topic": "iot/sensor/datagabah/1", "type": "gabah", "label": "Tombak 1"},
    {"device_id": 2, "topic": "iot/sensor/datagabah/2", "type": "gabah", "label": "Tombak 2"},
    {"device_id": 3, "topic": "iot/sensor/datagabah/3", "type": "gabah", "label": "Tombak 3"},
    {"device_id": 4, "topic": "iot/sensor/datagabah/4", "type": "gabah", "label": "Tombak 4"},
    {"device_id": 5, "topic": "iot/sensor/pembakaran/5", "type": "pembakaran", "label": "Pembakaran & Pengaduk"},
]

# Fungsi variasi data
def jitter(val, spread=0.4):
    return round(float(val) + random.uniform(-spread, spread), 2)

# === Inisialisasi MQTT client ===
client = mqtt.Client(client_id=client_id, protocol=mqtt.MQTTv5)
# client.username_pw_set(username, password)
client.connect(broker, port)
print("Connected to MQTT broker")

# === Variabel untuk kontrol pengaduk ===
stirrer_on = False
toggle_interval = 10  # detik sekali ganti status
last_toggle_time = time.time()

# === Loop Kirim Data dari File ===
try:
    for index, row in df_filtered.iterrows():
        ts = int(time.time())

        # Cek apakah sudah waktunya toggle pengaduk
        if time.time() - last_toggle_time >= toggle_interval:
            stirrer_on = not stirrer_on
            last_toggle_time = time.time()
            print(f"[INFO] Stirrer status changed to {stirrer_on}")

        for device in devices:
            if device["type"] == "gabah":
                payload = {
                    "panel_id": device["device_id"],
                    "grain_temperature": jitter(row['Suhu Gabah (°C)'], 0.5),
                    "grain_moisture": jitter(row['Kadar Air Gabah (%)'], 0.3),
                    "room_temperature": jitter(row['Suhu Ruangan (°C)'], 0.4),
                    "timestamp": ts
                }
            elif device["type"] == "pembakaran":
                payload = {
                    "panel_id": device["device_id"],
                    "burning_temperature": round(float(row['Suhu Pembakaran (°C)']), 2),
                    "stirrer_status": stirrer_on,
                    "timestamp": ts
                }
            else:
                continue

            client.publish(device["topic"], json.dumps(payload))
            print(f"[{device['label']}] Published to {device['topic']}: {payload}")

        time.sleep(5)  # jeda antar batch kirim semua device

except KeyboardInterrupt:
    print("Stopping MQTT publisher")
finally:
    client.disconnect()
