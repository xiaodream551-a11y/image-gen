#!/usr/bin/env python3
"""调用火山引擎 doubao-seedream-5-0-260128 API 生成图片"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

API_URL = "https://ark.cn-beijing.volces.com/api/v3/images/generations"
MODEL = "doubao-seedream-5-0-260128"


def generate_image(prompt: str, size: str = "2048x2048", output_format: str = "png",
                   image_type: str = "image", name: str = "output",
                   count: int = 1, watermark: bool = False) -> list[str]:
    """生成图片并保存到 output/ 目录，返回文件路径列表"""
    api_key = os.getenv("ARK_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        print("错误：请在 .env 文件中设置有效的 ARK_API_KEY", file=sys.stderr)
        sys.exit(1)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_files = []

    for i in range(count):
        body = {
            "model": MODEL,
            "prompt": prompt if count == 1 else f"({i + 1}/{count}) {prompt}",
            "size": size,
            "output_format": output_format,
            "response_format": "url",
            "watermark": watermark,
        }

        print(f"正在生成第 {i + 1}/{count} 张图片...")
        resp = requests.post(API_URL, headers=headers, json=body, timeout=120)

        if resp.status_code != 200:
            print(f"API 请求失败 (HTTP {resp.status_code}): {resp.text}", file=sys.stderr)
            sys.exit(1)

        data = resp.json()

        if "data" not in data or len(data["data"]) == 0:
            print(f"API 返回无图片数据: {data}", file=sys.stderr)
            sys.exit(1)

        item = data["data"][0]

        if "error" in item:
            print(f"图片生成失败: {item['error']}", file=sys.stderr)
            sys.exit(1)

        image_url = item.get("url")
        if not image_url:
            print("API 返回中无图片 URL", file=sys.stderr)
            sys.exit(1)

        # 下载图片
        img_resp = requests.get(image_url, timeout=60)
        if img_resp.status_code != 200:
            print(f"图片下载失败 (HTTP {img_resp.status_code})", file=sys.stderr)
            sys.exit(1)

        # 命名：{type}_{timestamp}_{name}[_{序号}].{format}
        if count > 1:
            filename = f"{image_type}_{timestamp}_{name}_{i + 1:02d}.{output_format}"
        else:
            filename = f"{image_type}_{timestamp}_{name}.{output_format}"

        filepath = output_dir / filename
        filepath.write_bytes(img_resp.content)
        saved_files.append(str(filepath))
        print(f"已保存: {filepath}")

    return saved_files


def main():
    parser = argparse.ArgumentParser(description="doubao-seedream 图片生成")
    parser.add_argument("--prompt", required=True, help="图片提示词")
    parser.add_argument("--size", default="2048x2048", help="图片尺寸，如 2048x2048 或 2K")
    parser.add_argument("--type", default="image", help="图片类型标签")
    parser.add_argument("--name", default="output", help="图片名称标签")
    parser.add_argument("--count", type=int, default=1, help="生成张数")
    parser.add_argument("--format", default="png", choices=["png", "jpeg"], help="输出格式")
    parser.add_argument("--watermark", action="store_true", help="添加水印")
    args = parser.parse_args()

    files = generate_image(
        prompt=args.prompt,
        size=args.size,
        output_format=args.format,
        image_type=args.type,
        name=args.name,
        count=args.count,
        watermark=args.watermark,
    )

    print(f"\n完成！共生成 {len(files)} 张图片")
    for f in files:
        print(f"  {f}")


if __name__ == "__main__":
    main()
