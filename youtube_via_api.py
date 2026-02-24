#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YouTube热门视频爬虫 - 通过第三方网站获取数据
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re

def get_youtube_trending_titles():
    """从第三方网站获取YouTube热门视频标题"""
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }
    
    # 尝试多个数据源
    sources = [
        # VidIQ Trending
        ("https://vidiq.com/trending/", "vidiq"),
        # Social Blade
        ("https://socialblade.com/youtube/trending", "socialblade"),
        # YouTube Trends
        ("https://www.youtube.com/@YouTubeTrends/videos", "youtubetrends"),
    ]
    
    titles = []
    
    for url, name in sources:
        try:
            print(f"尝试从 {name} 获取数据...")
            response = requests.get(url, headers=headers, timeout=15)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # 查找视频标题
                for a_tag in soup.find_all('a', href=True):
                    href = a_tag.get('href', '')
                    title = a_tag.get_text(strip=True)
                    
                    # 检查是否是YouTube视频链接
                    if 'youtube.com/watch' in href or 'youtu.be' in href:
                        if title and len(title) > 10 and title not in titles:
                            titles.append(title)
                            print(f"  找到视频: {title[:50]}...")
                            if len(titles) >= 3:
                                break
                
                if len(titles) >= 3:
                    break
                    
        except Exception as e:
            print(f"  {name} 失败: {e}")
            continue
    
    return titles[:3] if len(titles) >= 3 else titles

def save_to_excel(titles, filename="youtube_trending_titles.xlsx"):
    """将标题保存到Excel文件"""
    if not titles:
        print("没有标题可保存")
        return False
    
    # 创建DataFrame
    df = pd.DataFrame({
        '排名': range(1, len(titles) + 1),
        '视频标题': titles
    })
    
    # 保存到Excel
    df.to_excel(filename, index=False, engine='openpyxl')
    print(f"\n✓ 已保存到 {filename}")
    return True

def main():
    print("=" * 60)
    print("YouTube热门视频爬虫")
    print("=" * 60 + "\n")
    
    # 获取热门视频标题
    titles = get_youtube_trending_titles()
    
    if titles:
        print("\n" + "=" * 60)
        print("获取到的热门视频标题:")
        print("=" * 60)
        for i, title in enumerate(titles, 1):
            print(f"  {i}. {title}")
        
        # 保存到Excel
        save_to_excel(titles)
    else:
        print("\n无法从第三方网站获取数据")

if __name__ == "__main__":
    main()
