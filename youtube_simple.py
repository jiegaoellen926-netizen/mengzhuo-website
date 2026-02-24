#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YouTube热门视频爬虫（简单版）- 获取前3个热门视频标题并保存到Excel
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import json

def get_youtube_trending_titles():
    """获取YouTube热门视频的前3个标题"""
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    }
    
    try:
        print("正在请求YouTube热门页面...")
        response = requests.get(
            "https://www.youtube.com/feed/trending",
            headers=headers,
            timeout=30
        )
        
        print(f"响应状态码: {response.status_code}")
        print(f"页面长度: {len(response.text)} 字符")
        
        if response.status_code != 200:
            print(f"请求失败，状态码: {response.status_code}")
            return []
        
        # 解析HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        
        titles = []
        
        # 方法1: 查找带有title属性的链接
        print("\n方法1: 查找带有title属性的链接...")
        links = soup.find_all('a', title=True)
        for link in links[:20]:
            title = link.get('title', '').strip()
            # 过滤掉太短或包含特殊字符的标题
            if title and len(title) > 10 and not title.startswith('http'):
                if title not in titles:
                    titles.append(title)
                    print(f"  找到: {title[:50]}...")
                    if len(titles) >= 3:
                        break
        
        # 方法2: 查找script标签中的JSON数据
        if len(titles) < 3:
            print("\n方法2: 查找script标签中的JSON数据...")
            scripts = soup.find_all('script')
            for script in scripts:
                if script.string and 'videoRenderer' in script.string:
                    try:
                        # 尝试提取title文本
                        text = script.string
                        title_matches = re.findall(r'"title":\s*\{[^}]*"simpleText":\s*"([^"]+)"', text)
                        for match in title_matches[:3]:
                            if match and len(match) > 5 and match not in titles:
                                titles.append(match)
                                print(f"  从JSON找到: {match[:50]}...")
                                if len(titles) >= 3:
                                    break
                    except Exception as e:
                        pass
        
        # 方法3: 查找所有title文本
        if len(titles) < 3:
            print("\n方法3: 查找所有包含title的元素...")
            all_elements = soup.find_all(attrs={'title': True})
            for elem in all_elements:
                title = elem.get('title', '').strip()
                if title and len(title) > 10 and not title.startswith('http'):
                    if title not in titles:
                        titles.append(title)
                        print(f"  找到: {title[:50]}...")
                        if len(titles) >= 3:
                            break
        
        print(f"\n总共找到 {len(titles)} 个标题")
        return titles[:3] if len(titles) >= 3 else titles
        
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
    print(f"✓ 已保存到 {filename}")
    return True

def main():
    print("=" * 60)
    print("YouTube热门视频爬虫（简单版）")
    print("=" * 60)
    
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
        print("\n未能获取到视频标题，尝试使用备用数据...")

if __name__ == "__main__":
    main()
