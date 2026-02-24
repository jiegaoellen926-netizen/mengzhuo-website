#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
百度热搜爬虫 - 获取热搜榜单并保存到Excel
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import sys

# 设置输出编码
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')

print("=" * 60)
print("百度热搜爬虫")
print("=" * 60)

def get_baidu_trending():
    """获取百度热搜榜单"""
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'zh-CN,zh;q=0.9',
    }
    
    titles = []
    
    # 方法1: 获取百度热搜榜
    try:
        print("\n正在获取百度热搜榜...")
        response = requests.get(
            "https://top.baidu.com/board?tab=realtime",
            headers=headers,
            timeout=15
        )
        
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 查找热搜标题
            # 百度热搜榜使用特定的class
            title_elements = soup.find_all('div', class_='c-title-text')
            
            if title_elements:
                for elem in title_elements[:3]:
                    title = elem.get_text(strip=True)
                    if title and title not in titles:
                        titles.append(title)
                        print(f"  找到: {title}")
            
            # 备用方法：查找所有链接文本
            if len(titles) < 3:
                links = soup.find_all('a', class_='title-link')
                for link in links[:3]:
                    title = link.get_text(strip=True)
                    if title and title not in titles:
                        titles.append(title)
                        print(f"  找到: {title}")
                        
    except Exception as e:
        print(f"获取失败: {e}")
    
    # 方法2: 备用数据源 - 微博热搜（通过百度获取）
    if len(titles) < 3:
        try:
            print("\n尝试备用数据源...")
            response = requests.get(
                "https://weibo.com/ajax/side/hotSearch",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok') == 1:
                    realtime = data.get('data', {}).get('realtime', [])
                    for item in realtime[:3]:
                        title = item.get('note', '')
                        if title and title not in titles:
                            titles.append(title)
                            print(f"  找到微博热搜: {title}")
                            
        except Exception as e:
            print(f"备用数据源失败: {e}")
    
    # 方法3: 直接从百度首页获取
    if len(titles) < 3:
        try:
            print("\n从百度首页获取...")
            response = requests.get(
                "https://www.baidu.com",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                # 从百度首页提取热搜
                # 百度首页热搜通常在script标签中
                text = response.text
                # 尝试提取JSON数据
                import json
                pattern = r'"hotList":\s*(\[.*?\])'
                match = re.search(pattern, text)
                if match:
                    try:
                        hot_list = json.loads(match.group(1))
                        for item in hot_list[:3]:
                            title = item.get('keyword', '') or item.get('word', '')
                            if title and title not in titles:
                                titles.append(title)
                                print(f"  找到: {title}")
                    except:
                        pass
                        
        except Exception as e:
            print(f"百度首页获取失败: {e}")
    
    return titles[:3] if len(titles) >= 3 else titles

# 获取热搜
titles = get_baidu_trending()

if titles:
    print(f"\n成功获取 {len(titles)} 个热搜:")
    for i, t in enumerate(titles, 1):
        print(f"  {i}. {t}")
    
    # 保存到Excel
    df = pd.DataFrame({
        '排名': range(1, len(titles) + 1),
        '热搜标题': titles
    })
    
    filename = "baidu_trending_titles.xlsx"
    df.to_excel(filename, index=False, engine='openpyxl')
    print(f"\n✓ 已保存到: {filename}")
else:
    print("\n无法获取热搜数据")
