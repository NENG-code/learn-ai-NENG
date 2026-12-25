
import csv
import requests

url = "https://archive-api.open-meteo.com/v1/archive"

params = {
    "latitude": 26.05942,
    "longitude": 119.198,
    "start_date": "2024-01-01",
    "end_date": "2024-12-31",
    "hourly": "temperature_2m,relative_humidity_2m,apparent_temperature,"
              "precipitation,weather_code,cloud_cover,wind_speed_10m,"
              "wind_direction_10m,shortwave_radiation_instant,is_day",
    "daily": "temperature_2m_mean,temperature_2m_max,temperature_2m_min,"
             "precipitation_sum,sunshine_duration",
    "timezone": "Asia/Shanghai",
}

# 只请求这一次，逐小时和逐日数据一起拿到
response = requests.get(url, params=params, timeout=60)
response.raise_for_status()
data = response.json()

# 逐小时数据
hourly = data["hourly"]
hourly_names = [
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "precipitation",
    "weather_code",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
    "shortwave_radiation_instant",
    "is_day",
]

hourly_header = [
    "time",
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "precipitation",
    "weather_code",
    "cloud_cover_total",
    "wind_speed_10m",
    "wind_direction_10m",
    "shortwave_radiation_instant",
    "is_day",
]

with open("fuzhou_qishan_2024_hourly.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(hourly_header)
    for i in range(len(hourly["time"])):
        row = [hourly["time"][i]]
        for name in hourly_names:
            row.append(hourly[name][i])
        writer.writerow(row)

# 逐日数据
daily = data["daily"]
daily_names = [
    "temperature_2m_mean",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "sunshine_duration",
]

with open("fuzhou_qishan_2024_daily.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["time"] + daily_names)
    for i in range(len(daily["time"])):
        row = [daily["time"][i]]
        for name in daily_names:
            row.append(daily[name][i])
        writer.writerow(row)

print("下载完成，已保存两个 CSV 文件。")
