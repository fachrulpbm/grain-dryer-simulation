"""Kirim data pengeringan berurutan ke aplikasi Grain Dryer dan catat nilai acuannya.

Contoh:
  py validasi_mqtt_grain_dryer.py Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx --baris 14160,14160,14230,14350,14400 --uji
      (hanya memeriksa data, tidak mengirim apa pun)
  py validasi_mqtt_grain_dryer.py Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx --baris 14160,14160,14230,14350,14400
      (mengirim sungguhan ke broker)

Setelah tiap titik terkirim, catat estimasi yang tampil di aplikasi pada kolom
'estimasi_aplikasi_menit' di berkas CSV, lalu bandingkan dengan 'acuan_menit'.
"""

import argparse
import csv
import json
import time

import pandas as pd
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

# Broker dan port harus sama dengan $host dan $port di app/Services/MQTTService.php.
BROKER_BAWAAN = "broker.hivemq.com"
PORT_BAWAAN = 1883
# Topik mengikuti SensorDeviceSeeder.php: <topik>/1 (Tombak 1) dan <topik>/5 (Pembakaran).
TOPIK_BAWAAN = "iot/mitra1/dryer1"

KOLOM = {
    "kadar air gabah (%)": "mc",
    "suhu gabah (°c)": "tg",
    "suhu ruangan (°c)": "tr",
    "suhu pembakaran (°c)": "tb",
}
HEADER_CSV = [
    "waktu_kirim", "baris", "kadar_air", "suhu_gabah", "suhu_ruangan",
    "suhu_pembakaran", "acuan_menit", "estimasi_aplikasi_menit",
]


def baca_excel(path: str) -> pd.DataFrame:
    """Baca berkas Excel dan kembalikan tabel dengan kolom mc, tg, tr, tb, dan acuan."""
    semua_sheet: dict[str, pd.DataFrame] = pd.read_excel(path, sheet_name=None)
    for df in semua_sheet.values():
        df = df.rename(columns={k: str(k).strip().lower() for k in df.columns})
        if set(KOLOM) <= set(df.columns):
            df = df.rename(columns=KOLOM)
            kolom_acuan = [str(k) for k in df.columns if str(k).startswith("estimasi")]
            if not kolom_acuan:
                raise SystemExit("Kolom sisa durasi (diawali 'Estimasi') tidak ada, jadi tidak ada nilai acuan.")
            return df.rename(columns={kolom_acuan[0]: "acuan"})
    raise SystemExit("Kolom sensor tidak ditemukan di berkas ini.")


def sambung(broker: str, port: int) -> mqtt.Client:
    """Sambungkan ke broker MQTT (paho-mqtt versi 2)."""
    klien = mqtt.Client(CallbackAPIVersion.VERSION2, protocol=mqtt.MQTTv5)
    klien.connect(broker, port)
    klien.loop_start()
    return klien


def pilih_baris(teks_baris: str | None, jumlah_titik: int, jumlah_data: int) -> list[int]:
    """Tentukan nomor baris yang akan dikirim."""
    if teks_baris:
        baris = [int(x) for x in teks_baris.split(",")]
        if not all(0 <= n < jumlah_data for n in baris):
            raise SystemExit(f"--baris harus antara 0 dan {jumlah_data - 1}")
        return baris
    if jumlah_titik < 2:
        raise SystemExit("--titik minimal 2")
    return [round(i * (jumlah_data - 1) / (jumlah_titik - 1)) for i in range(jumlah_titik)]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("excel", help="berkas Excel data latih")
    p.add_argument("--baris", help="nomor baris yang dikirim, dipisah koma")
    p.add_argument("--titik", type=int, default=21, help="jika --baris kosong: jumlah titik merata dari awal sampai akhir")
    p.add_argument("--jeda", type=float, default=30, help="detik antar kiriman")
    p.add_argument("--keluaran", default="hasil_validasi.csv", help="berkas CSV hasil")
    p.add_argument("--broker", default=BROKER_BAWAAN)
    p.add_argument("--port", type=int, default=PORT_BAWAAN)
    p.add_argument("--topik", default=TOPIK_BAWAAN)
    p.add_argument("--uji", action="store_true", help="hanya memeriksa data, tidak mengirim ke broker")
    args = p.parse_args()

    df = baca_excel(args.excel)
    daftar_baris = pilih_baris(args.baris, args.titik, len(df))
    klien = None if args.uji else sambung(args.broker, args.port)

    with open(args.keluaran, "w", newline="", encoding="utf-8") as f:
        penulis = csv.writer(f)
        penulis.writerow(HEADER_CSV)
        for n in daftar_baris:
            r = df.iloc[n]
            kadar_air = round(float(r["mc"]), 2)
            suhu_gabah = round(float(r["tg"]), 2)
            suhu_ruangan = round(float(r["tr"]), 2)
            suhu_pembakaran = round(float(r["tb"]), 2)
            acuan = round(float(r["acuan"]), 2)
            kini = int(time.time())

            data_gabah = {
                "panel_id": 1,
                "grain_temperature": suhu_gabah,
                "grain_moisture": kadar_air,
                "room_temperature": suhu_ruangan,
                "timestamp": kini,
            }
            data_pembakaran = {
                "panel_id": 5,
                "burning_temperature": suhu_pembakaran,
                "stirrer_status": False,
                "timestamp": kini,
            }

            if klien is not None:
                for topik, isi in ((f"{args.topik}/1", data_gabah), (f"{args.topik}/5", data_pembakaran)):
                    klien.publish(topik, json.dumps(isi), qos=1).wait_for_publish()

            penulis.writerow([time.strftime("%H:%M:%S"), n, kadar_air, suhu_gabah,suhu_ruangan, suhu_pembakaran, acuan, ""])
            f.flush()
            print(f"baris {n}: kadar air {kadar_air}%, suhu gabah {suhu_gabah} °C, acuan {acuan:.1f} menit")

            if klien is not None:
                time.sleep(args.jeda)

    if klien is not None:
        klien.loop_stop()
        klien.disconnect()
    print("Selesai. Catatan tersimpan di", args.keluaran)


if __name__ == "__main__":
    main()