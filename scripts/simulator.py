"""
设备数据模拟器
用于开发和演示，模拟 IoT 设备上报遥测数据
支持：温度、湿度、压力、振动频率等常见工业传感器指标

用法：
    python scripts/simulator.py --device-id 1 --interval 3
    python scripts/simulator.py --create-device  # 先创建模拟设备
"""

import argparse
import asyncio
import random
import time
from datetime import datetime, timezone

import httpx


API_BASE = "http://localhost:8000/api/v1"

# 模拟设备模板
DEVICE_TEMPLATES = [
    {
        "name": "温度传感器-A01",
        "device_type": "sensor",
        "location": "3号车间北侧",
        "metrics": [
            {"name": "temperature", "unit": "°C", "min": 20, "max": 95, "normal_range": (30, 60)},
            {"name": "humidity", "unit": "%", "min": 10, "max": 99, "normal_range": (40, 70)},
        ],
    },
    {
        "name": "压力传感器-B02",
        "device_type": "sensor",
        "location": "1号管道接口",
        "metrics": [
            {"name": "pressure", "unit": "kPa", "min": 50, "max": 500, "normal_range": (100, 300)},
            {"name": "flow_rate", "unit": "L/min", "min": 0, "max": 100, "normal_range": (20, 60)},
        ],
    },
    {
        "name": "电机控制器-C03",
        "device_type": "controller",
        "location": "动力车间",
        "metrics": [
            {"name": "rpm", "unit": "rpm", "min": 0, "max": 5000, "normal_range": (1000, 3000)},
            {"name": "vibration", "unit": "mm/s", "min": 0, "max": 20, "normal_range": (0.5, 5)},
            {"name": "current", "unit": "A", "min": 0, "max": 50, "normal_range": (10, 30)},
        ],
    },
]


async def create_devices() -> list[int]:
    """创建模拟设备并返回设备ID列表"""
    device_ids = []
    async with httpx.AsyncClient() as client:
        for template in DEVICE_TEMPLATES:
            resp = await client.post(f"{API_BASE}/devices/", json={
                "name": template["name"],
                "device_type": template["device_type"],
                "location": template["location"],
                "metadata_json": {"simulator": True, "metrics": [m["name"] for m in template["metrics"]]},
            })
            if resp.status_code == 201:
                device = resp.json()
                device_ids.append(device["id"])
                print(f"[+] 设备已创建: {device['name']} (ID={device['id']})")
            else:
                print(f"[!] 创建设备失败: {resp.text}")
    return device_ids


def generate_value(metric: dict, anomaly_chance: float = 0.05) -> float:
    """生成模拟指标数值（5% 概率产生异常值）"""
    if random.random() < anomaly_chance:
        # 异常值：超出正常范围
        return round(random.uniform(metric["min"], metric["max"]), 2)
    # 正常值：在正常范围内波动
    low, high = metric["normal_range"]
    center = (low + high) / 2
    spread = (high - low) / 2
    return round(random.gauss(center, spread / 3), 2)


async def simulate(device_id: int, interval: float, template_idx: int):
    """持续模拟设备数据上报"""
    template = DEVICE_TEMPLATES[template_idx % len(DEVICE_TEMPLATES)]
    print(f"[*] 开始模拟设备 '{template['name']}' (ID={device_id})，间隔 {interval}s")

    async with httpx.AsyncClient(timeout=10) as client:
        while True:
            for metric in template["metrics"]:
                value = generate_value(metric)
                payload = {
                    "device_id": device_id,
                    "metric_name": metric["name"],
                    "value": value,
                    "unit": metric["unit"],
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                try:
                    resp = await client.post(f"{API_BASE}/telemetry/", json=payload)
                    status = "OK" if resp.status_code == 201 else f"ERR({resp.status_code})"
                    print(f"  [{status}] {metric['name']} = {value} {metric['unit']}")
                except Exception as e:
                    print(f"  [ERR] 请求失败: {e}")

            await asyncio.sleep(interval)


async def main():
    parser = argparse.ArgumentParser(description="数字孪生设备数据模拟器")
    parser.add_argument("--device-id", type=int, help="目标设备ID")
    parser.add_argument("--template", type=int, default=0, help="设备模板索引 (0-2)")
    parser.add_argument("--interval", type=float, default=3.0, help="上报间隔（秒）")
    parser.add_argument("--create-device", action="store_true", help="创建所有模拟设备")
    args = parser.parse_args()

    if args.create_device:
        ids = await create_devices()
        print(f"\n已创建设备 ID: {ids}")
        print("使用以下命令开始模拟：")
        for i, did in enumerate(ids):
            print(f"  python scripts/simulator.py --device-id {did} --template {i} --interval 3")
        return

    if not args.device_id:
        print("请指定 --device-id 或使用 --create-device 先创建设备")
        return

    await simulate(args.device_id, args.interval, args.template)


if __name__ == "__main__":
    asyncio.run(main())
