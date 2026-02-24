#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YouTube热门视频爬虫 - 使用yt-dlp获取数据
"""

import yt_dlp
import pandas as pd
import sys

def get_youtube_trending_titles():
    """使用yt-dlp获取YouTube热门视频标题"""
    
    ydl_opts = {
        'quiet': False,
        'flat_playlist': True,
        'extract_flat': True,
        'no_warnings': True,
    }
    
    try:
        print("正在使用yt-dlp获取YouTube热门视频...")
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # 获取热门视频信息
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
                        print(f"  找到: {title}")
                return titles
            else:
                print("未能获取到视频信息")
                print(f"返回的信息: {info}")
                return []
                
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()
        return []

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
    print("YouTube热门视频爬虫（yt-dlp版）")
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
        print("\n无法获取YouTube热门视频数据")

if __name__ == "__main__":
    main()
