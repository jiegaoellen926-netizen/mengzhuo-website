#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YouTube热门视频爬虫 - 最终版
"""

import sys
import os

# 设置输出编码
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("YouTube热门视频爬虫")
print("=" * 60)

try:
    import yt_dlp
    print("✓ yt-dlp 已安装")
except ImportError:
    print("✗ yt-dlp 未安装")
    sys.exit(1)

try:
    import pandas as pd
    print("✓ pandas 已安装")
except ImportError:
    print("✗ pandas 未安装")
    sys.exit(1)

def get_trending():
    ydl_opts = {
        'quiet': True,
        'flat_playlist': True,
        'extract_flat': True,
    }
    
    print("\n正在获取YouTube热门视频...")
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(
                "https://www.youtube.com/feed/trending",
                download=False
            )
            
            if info and 'entries' in info:
                titles = []
                for entry in info['entries'][:3]:
                    title = entry.get('title', '')
                    if title:
                        titles.append(title)
                return titles
            return []
    except Exception as e:
        print(f"错误: {e}")
        return []

# 获取标题
titles = get_trending()

if titles:
    print(f"\n成功获取 {len(titles)} 个视频标题:")
    for i, t in enumerate(titles, 1):
        print(f"  {i}. {t}")
    
    # 保存到Excel
    df = pd.DataFrame({
        '排名': range(1, len(titles) + 1),
        '视频标题': titles
    })
    
    filename = "youtube_trending_titles.xlsx"
    df.to_excel(filename, index=False, engine='openpyxl')
    print(f"\n✓ 已保存到: {os.path.abspath(filename)}")
else:
    print("\n无法获取热门视频数据")
    print("提示: 可能需要代理或VPN才能访问YouTube")
