import paho.mqtt.client as mqtt
import time
import json
import random
import numpy as np

# === Konfigurasi MQTT ===
broker = "broker.hivemq.com"  # sesuai di service
port = 1883
client_id = f"python-client-{random.randint(0, 1000)}"

# === Daftar device sesuai DB & Laravel ===
devices = [
    {"device_id": 1, "device_name": "Tombak 1", "address": "iot/mitra1/dryer2/1", "type": "gabah"},
    # {"device_id": 2, "device_name": "Tombak 2", "address": "iot/mitra1/dryer2/2", "type": "gabah"},
    # {"device_id": 3, "device_name": "Tombak 3", "address": "iot/mitra1/dryer2/3", "type": "gabah"},
    # {"device_id": 4, "device_name": "Tombak 4", "address": "iot/mitra1/dryer2/4", "type": "gabah"},
    {"device_id": 5, "device_name": "Pembakaran & Pengaduk", "address": "iot/mitra1/dryer2/5", "type": "pembakaran"},
]

# Fungsi variasi data
def jitter(val, spread=0.4):
    return round(float(val) + random.uniform(-spread, spread), 2)

# Fungsi untuk menghasilkan data simulasi acak
def generate_random_data():
    kadar_air = np.random.uniform(14.0, 28.0)
    suhu_gabah = np.random.uniform(26.0, 40.0)
    suhu_ruangan = np.random.uniform(26.0, 30.0)
    suhu_pembakaran = np.random.uniform(288.0, 312.0)
    return {
        "grain_moisture": kadar_air,
        "grain_temperature": suhu_gabah,
        "room_temperature": suhu_ruangan,
        "burning_temperature": suhu_pembakaran,
    }

# === Inisialisasi MQTT client ===
client = mqtt.Client(client_id=client_id, protocol=mqtt.MQTTv5)
client.connect(broker, port)
print("Connected to MQTT broker")

# === Variabel untuk kontrol pengaduk ===
stirrer_on = False
toggle_interval = 10  # detik sekali ganti status
last_toggle_time = time.time()

# === Loop Kirim Data Simulasi ===
try:
    while True:
        ts = int(time.time())

        # Cek apakah sudah waktunya toggle pengaduk
        if time.time() - last_toggle_time >= toggle_interval:
            stirrer_on = not stirrer_on
            last_toggle_time = time.time()
            print(f"[INFO] Stirrer status changed to {stirrer_on}")

        # Hasilkan data simulasi acak
        row = generate_random_data()

        for device in devices:
            if device["type"] == "gabah":
                payload = {
                    "device_id": device["device_id"],  # penting biar bisa match di DB
                    "grain_moisture": jitter(row["grain_moisture"], 0.3),
                    "grain_temperature": jitter(row["grain_temperature"], 0.5),
                    "room_temperature": jitter(row["room_temperature"], 0.4),
                    "timestamp": ts,
                }
            elif device["type"] == "pembakaran":
                payload = {
                    "device_id": device["device_id"],
                    "burning_temperature": round(float(row["burning_temperature"]), 2),
                    "stirrer_status": stirrer_on,
                    "timestamp": ts,
                }
            else:
                continue

            client.publish(device["address"], json.dumps(payload))
            print(f"[{device['device_name']}] Published to {device['address']}: {payload}")

        time.sleep(5)  # jeda antar batch kirim semua device

except KeyboardInterrupt:
    print("Stopping MQTT publisher")
finally:
    client.disconnect()
    print("Disconnected from MQTT broker")
