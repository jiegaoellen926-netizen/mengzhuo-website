#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YouTube热门视频爬虫 - 获取前3个热门视频标题并保存到Excel
"""

import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

def setup_driver():
    """设置Chrome浏览器驱动"""
    chrome_options = Options()
    chrome_options.add_argument('--headless')  # 无头模式
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--window-size=1920,1080')
    chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    chrome_options.add_argument('--accept-lang=zh-CN,zh')
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver

def get_youtube_trending_titles():
    """获取YouTube热门视频的前3个标题"""
    driver = None
    
    try:
        print("正在启动浏览器...")
        driver = setup_driver()
        
        # 访问YouTube热门页面
        print("正在访问YouTube热门页面...")
        driver.get("https://www.youtube.com/feed/trending")
        
        # 等待页面加载
        print("等待页面加载...")
        time.sleep(5)
        
        # 尝试等待视频元素加载
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.ID, "video-title"))
            )
        except TimeoutException:
            print("等待超时，继续尝试...")
            time.sleep(5)
        
        # 获取视频标题
        print("正在提取视频标题...")
        
        # 尝试多种选择器
        selectors = [
            "a#video-title",
            "a[id='video-title']", 
            "ytd-video-renderer a#video-title",
            "#video-title",
            "ytd-rich-item-renderer a#video-title"
        ]
        
        titles = []
        
        for selector in selectors:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    for elem in elements[:3]:
                        title = elem.get_attribute('title')
                        if title and title.strip():
                            titles.append(title.strip())
                    if len(titles) >= 3:
                        break
            except Exception as e:
                print(f"选择器 {selector} 失败: {e}")
                continue
        
        # 如果上面的方法失败，尝试更通用的方法
        if len(titles) < 3:
            print("尝试备用方法...")
            try:
                # 查找所有标题元素
                all_titles = driver.find_elements(By.CSS_SELECTOR, "a")
                for elem in all_titles:
                    try:
                        title = elem.get_attribute('title')
                        if title and len(title.strip()) > 5:
                            if title.strip() not in titles:
                                titles.append(title.strip())
                                if len(titles) >= 3:
                                    break
                    except:
                        continue
            except Exception as e:
                print(f"备用方法失败: {e}")
        
        print(f"成功获取 {len(titles)} 个视频标题")
        return titles[:3] if len(titles) >= 3 else titles
        
    except WebDriverException as e:
        print(f"WebDriver错误: {e}")
        return []
    except Exception as e:
        print(f"发生错误: {e}")
        return []
    finally:
        if driver:
            driver.quit()
            print("浏览器已关闭")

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
    print(f"已保存到 {filename}")
    return True

def main():
    print("=" * 50)
    print("YouTube热门视频爬虫")
    print("=" * 50)
    
    # 获取热门视频标题
    titles = get_youtube_trending_titles()
    
    if titles:
        print("\n获取到的热门视频标题:")
        for i, title in enumerate(titles, 1):
            print(f"  {i}. {title}")
        
        # 保存到Excel
        save_to_excel(titles)
    else:
        print("未能获取到视频标题")

if __name__ == "__main__":
    main()
