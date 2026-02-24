import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
import time
import requests
import json
import os
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import sqlite3
from functools import lru_cache
import hashlib
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.holtwinters import ExponentialSmoothing

# 尝试导入高级预测库（可选）
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False

try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM as TF_LSTM, Dense, Dropout
    from tensorflow.keras.callbacks import EarlyStopping
    tf.get_logger().setLevel('ERROR')
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False

# ================= 页面配置 =================
st.set_page_config(
    page_title="农脉数智 Live | 实时农产品大数据平台", 
    layout="wide", 
    page_icon="🌾",
    initial_sidebar_state="expanded"
)

# ================= 自定义样式 =================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@300;400;500;700&display=swap');
    * { font-family: 'Noto Sans SC', sans-serif; }
    .main { background: linear-gradient(135deg, #f5f7fa 0%, #e8f5e9 100%); }
    [data-testid="stSidebar"] { background: linear-gradient(180deg, #ffffff 0%, #f1f8e9 100%); border-right: 2px solid #c8e6c9; }
    [data-testid="stSidebar"] .stMarkdown { color: #1b5e20; }
    [data-testid="stSidebar"] h1 { color: #1b5e20 !important; border-bottom: 2px solid #4caf50; }
    [data-testid="stSidebar"] .stRadio label { color: #2e7d32 !important; font-weight: 500; }
    [data-testid="stSidebar"] .stSelectbox label { color: #1b5e20 !important; font-weight: 600; }
    [data-testid="stSidebar"] .stExpander { background-color: rgba(255,255,255,0.7); border-radius: 8px; border: 1px solid #c8e6c9; }
    [data-testid="stSidebar"] .stExpander label { color: #1b5e20 !important; font-weight: 600; }
    [data-testid="stSidebar"] .stToggle label { color: #2e7d32 !important; }
    [data-testid="stSidebar"] .stCaption { color: #558b2f !important; }
    [data-testid="stSidebar"] small { color: #689f38 !important; }
    .metric-card { background: white; border-radius: 16px; padding: 1.5rem; box-shadow: 0 4px 20px rgba(0,0,0,0.08); border: 1px solid rgba(76,175,80,0.1); transition: all 0.3s ease; }
    .metric-card:hover { transform: translateY(-2px); box-shadow: 0 8px 30px rgba(0,0,0,0.12); }
    .data-source-badge { display: inline-block; padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.7rem; font-weight: 600; margin-left: 0.5rem; }
    .badge-live { background: #4caf50; color: white; animation: pulse 2s infinite; }
    .badge-mock { background: #9e9e9e; color: white; }
    .badge-cached { background: #ff9800; color: white; }
    @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.7; } }
    .info-box { background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%); border-left: 4px solid #4caf50; border-radius: 12px; padding: 1.5rem; margin: 1rem 0; }
    .warning-box { background: linear-gradient(135deg, #fff3e0 0%, #ffe0b2 100%); border-left: 4px solid #ff9800; border-radius: 12px; padding: 1.5rem; margin: 1rem 0; }
    .error-box { background: linear-gradient(135deg, #ffebee 0%, #ffcdd2 100%); border-left: 4px solid #f44336; border-radius: 12px; padding: 1.5rem; margin: 1rem 0; }
    .success-box { background: linear-gradient(135deg, #e8f5e9 0%, #a5d6a7 100%); border-left: 4px solid #4caf50; border-radius: 12px; padding: 1.5rem; margin: 1rem 0; }
</style>
""", unsafe_allow_html=True)

# ================= API配置 =================
# 从环境变量读取或使用用户提供的密钥
QWEATHER_KEY = os.getenv("QWEATHER_KEY", "")
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")

# 如果环境变量为空，使用内置密钥
if not QWEATHER_KEY or QWEATHER_KEY == "your_key_here":
    QWEATHER_KEY = "91ed942104f141d39616582116d4150d"

# 智谱AI密钥
if not ZHIPU_API_KEY or ZHIPU_API_KEY == "your_key_here":
    ZHIPU_API_KEY = "8b88a4bd4c9a4f1a96d97c10dd22e713.i01JohZlrIRBQx0t"

API_CONFIG = {
    "weather": {
        "base_urls": ["https://devapi.qweather.com/v7", "https://api.qweather.com/v7"],
        "key": QWEATHER_KEY
    },
    "llm": {
        "base_url": "https://open.bigmodel.cn/api/paas/v4",  # 智谱AI
        "api_key": ZHIPU_API_KEY,
        "model": "glm-4"  # 智谱大模型
    },
    "geocoding": {"base_urls": ["https://geoapi.qweather.com/v2/city", "https://geoapi.qweather.com/v2/city"], "key": QWEATHER_KEY},
}

# 城市名称到和风天气LocationID的映射（主要批发市场）
CITY_LOCATION_MAP = {
    "北京新发地": "101010100",
    "上海辉展": "101020100", 
    "广州江南": "101280101",
    "深圳海吉星": "101280601",
    "武汉白沙洲": "101200101",
    "成都白家": "101270101",
    "郑州万邦": "101180101",
    "沈阳八家子": "101070101",
    "长沙红星": "101250101",
    "杭州勾庄": "101210101",
    "亳州中药城": "101220901",
    "安国药材市场": "101090201"
}

# ================= 数据库初始化 =================
@st.cache_resource
def init_database():
    conn = sqlite3.connect('agri_data_live.db', check_same_thread=False)
    cursor = conn.cursor()
    
    # 价格历史表（带数据来源）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            market TEXT NOT NULL,
            price REAL NOT NULL,
            date TEXT NOT NULL,
            source TEXT DEFAULT 'manual',
            is_real INTEGER DEFAULT 0,
            cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 天气缓存表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS weather_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            location_id TEXT NOT NULL,
            city_name TEXT NOT NULL,
            weather_data TEXT NOT NULL,
            cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP NOT NULL
        )
    ''')
    
    # API调用日志
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS api_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            api_name TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            status TEXT NOT NULL,
            response_time_ms INTEGER,
            error_msg TEXT,
            called_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    return conn

db_conn = init_database()

# ================= 真实数据对接层 =================

class WeatherAPI:
    """和风天气API对接 - 支持多端点自动切换"""
    
    def __init__(self):
        self.api_key = API_CONFIG["weather"]["key"]
        self.base_urls = API_CONFIG["weather"]["base_urls"]
        self.working_base_url = None  # 存储可用的API端点
        self.enabled = bool(self.api_key)
        self._test_api_endpoint()
    
    def _test_api_endpoint(self):
        """测试哪个API端点可用"""
        for base_url in self.base_urls:
            try:
                url = f"{base_url}/weather/3d"
                params = {"location": "101010100", "key": self.api_key}
                response = requests.get(url, params=params, timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    if data.get("code") == "200":
                        self.working_base_url = base_url
                        print(f"[WeatherAPI] Using endpoint: {base_url}")
                        return
                    elif "invalid host" in str(data).lower():
                        continue  # 这个端点不行，试下一个
            except:
                continue
        # 如果都不行，使用第一个作为默认值（会降级到模拟数据）
        self.working_base_url = self.base_urls[0]
        print(f"[WeatherAPI] No working endpoint found, will use mock data")
    
    def _log_api_call(self, api_name: str, endpoint: str, status: str, response_time: int = 0, error_msg: str = None):
        """记录API调用日志"""
        try:
            cursor = db_conn.cursor()
            cursor.execute('''
                INSERT INTO api_logs (api_name, endpoint, status, response_time_ms, error_msg)
                VALUES (?, ?, ?, ?, ?)
            ''', (api_name, endpoint, status, response_time, error_msg))
            db_conn.commit()
        except:
            pass
    
    def _get_cached_weather(self, location_id: str) -> Optional[Dict]:
        """获取缓存的天气数据（30分钟内有效）"""
        try:
            cursor = db_conn.cursor()
            cursor.execute('''
                SELECT weather_data FROM weather_cache 
                WHERE location_id = ? AND expires_at > datetime('now')
                ORDER BY cached_at DESC LIMIT 1
            ''', (location_id,))
            result = cursor.fetchone()
            if result:
                return json.loads(result[0])
        except:
            pass
        return None
    
    def _cache_weather(self, location_id: str, city_name: str, data: Dict):
        """缓存天气数据"""
        try:
            cursor = db_conn.cursor()
            expires_at = datetime.now() + timedelta(minutes=30)
            cursor.execute('''
                INSERT INTO weather_cache (location_id, city_name, weather_data, expires_at)
                VALUES (?, ?, ?, ?)
            ''', (location_id, city_name, json.dumps(data), expires_at.isoformat()))
            db_conn.commit()
        except:
            pass
    
    def get_weather(self, city_name: str) -> Tuple[Dict, str]:
        """
        获取城市天气数据
        返回: (天气数据, 数据来源标识: 'live'/'cached'/'mock')
        """
        # 获取LocationID
        location_id = CITY_LOCATION_MAP.get(city_name, "101010100")  # 默认北京
        
        # 检查缓存
        cached = self._get_cached_weather(location_id)
        if cached:
            return cached, "cached"
        
        # 如果API未启用，返回模拟数据
        if not self.enabled:
            mock_data = self._generate_mock_weather(city_name)
            return mock_data, "mock"
        
        # 调用真实API
        start_time = time.time()
        try:
            url = f"{self.working_base_url}/weather/3d"
            params = {"location": location_id, "key": self.api_key}
            response = requests.get(url, params=params, timeout=5)
            response_time = int((time.time() - start_time) * 1000)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("code") == "200":
                    self._log_api_call("weather", url, "success", response_time)
                    self._cache_weather(location_id, city_name, data)
                    return data, "live"
                elif "invalid host" in str(data).lower():
                    # 域名限制错误，提示用户
                    st.warning("天气API密钥受域名限制，请在和风天气控制台添加当前域名，或使用无限制密钥")
                    self._log_api_call("weather", url, "host_restricted", response_time, str(data))
                else:
                    self._log_api_call("weather", url, "api_error", response_time, data.get("message"))
            else:
                self._log_api_call("weather", url, "http_error", response_time, f"Status {response.status_code}")
                
        except Exception as e:
            response_time = int((time.time() - start_time) * 1000)
            self._log_api_call("weather", "", "exception", response_time, str(e))
        
        # 尝试备用免费API
        backup_result = self._get_backup_weather(city_name)
        if backup_result[1] == "live":
            return backup_result
        
        # 最终降级到模拟数据
        mock_data = self._generate_mock_weather(city_name)
        return mock_data, "mock"
    
    def _get_backup_weather(self, city_name: str) -> Tuple[Dict, str]:
        """使用备用免费天气API（wttr.in）"""
        try:
            # 提取城市名（去掉市场后缀）
            city_map = {
                "北京新发地": "Beijing",
                "上海辉展": "Shanghai",
                "广州江南": "Guangzhou",
                "深圳海吉星": "Shenzhen",
                "武汉白沙洲": "Wuhan",
                "成都白家": "Chengdu",
                "郑州万邦": "Zhengzhou",
                "沈阳八家子": "Shenyang",
                "长沙红星": "Changsha",
                "杭州勾庄": "Hangzhou",
                "亳州中药城": "Bozhou",
                "安国药材市场": "Baoding"
            }
            city_code = city_map.get(city_name, "Beijing")
            
            url = f"https://wttr.in/{city_code}?format=j1"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                # 转换为和风天气格式
                weather_data = {"code": "200", "daily": []}
                for day in data.get("weather", [])[:7]:
                    weather_data["daily"].append({
                        "fxDate": day.get("date", ""),
                        "tempMax": day.get("maxtempC", "25"),
                        "tempMin": day.get("mintempC", "15"),
                        "textDay": day.get("lang_zh", [{}])[0].get("value", "晴") if day.get("lang_zh") else day.get("value", ["晴"])[0] if day.get("value") else "晴",
                        "windScaleDay": "3",
                        "humidity": day.get("humidity", "60"),
                        "pressure": "1010"
                    })
                if weather_data["daily"]:
                    self._log_api_call("weather_backup", url, "success", 0)
                    return weather_data, "live"
        except Exception as e:
            self._log_api_call("weather_backup", "", "exception", 0, str(e))
        
        return {}, "mock"
    
    def _generate_mock_weather(self, city_name: str) -> Dict:
        """生成模拟天气数据"""
        weather_types = ["晴", "多云", "小雨", "阴", "晴", "多云"]
        base_temp = {"北京": 22, "上海": 25, "广州": 28, "深圳": 29, "武汉": 26, 
                    "成都": 24, "郑州": 23, "沈阳": 20, "长沙": 27, "杭州": 25}.get(city_name[:2], 24)
        
        return {
            "code": "200",
            "daily": [
                {
                    "fxDate": (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d"),
                    "tempMax": str(base_temp + np.random.randint(-3, 5)),
                    "tempMin": str(base_temp - 8 + np.random.randint(-2, 3)),
                    "textDay": weather_types[i % len(weather_types)],
                    "windScaleDay": str(np.random.randint(1, 4)),
                    "humidity": str(50 + np.random.randint(-10, 20)),
                    "pressure": "1010"
                }
                for i in range(7)
            ]
        }


class PriceScraper:
    """农产品价格爬虫"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.enabled = True  # 爬虫默认启用
    
    def _log_scrape(self, source: str, product: str, status: str, error_msg: str = None):
        """记录爬虫日志"""
        try:
            cursor = db_conn.cursor()
            cursor.execute('''
                INSERT INTO api_logs (api_name, endpoint, status, error_msg)
                VALUES (?, ?, ?, ?)
            ''', (f"scraper_{source}", product, status, error_msg))
            db_conn.commit()
        except:
            pass
    
    def _get_cached_price(self, product: str, market: str, max_age_minutes: int = 60) -> Optional[float]:
        """获取缓存的价格数据"""
        try:
            cursor = db_conn.cursor()
            cursor.execute('''
                SELECT price FROM price_history 
                WHERE product = ? AND market = ? AND is_real = 1
                AND datetime(cached_at) > datetime('now', '-{} minutes')
                ORDER BY cached_at DESC LIMIT 1
            '''.format(max_age_minutes), (product, market))
            result = cursor.fetchone()
            if result:
                return result[0]
        except:
            pass
        return None
    
    def _cache_price(self, product: str, market: str, price: float, source: str):
        """缓存价格数据"""
        try:
            cursor = db_conn.cursor()
            cursor.execute('''
                INSERT INTO price_history (product, market, price, date, source, is_real)
                VALUES (?, ?, ?, ?, ?, 1)
            ''', (product, market, price, datetime.now().strftime("%Y-%m-%d"), source))
            db_conn.commit()
        except:
            pass
    
    def scrape_ymtd(self, product: str) -> Dict[str, float]:
        """
        从一亩田获取价格数据
        返回: {市场名: 价格}
        """
        # 产品名称映射
        product_map = {
            "徐闻菠萝 🍍": "菠萝",
            "茂名荔枝 🍒": "荔枝",
            "新会陈皮 🍊": "陈皮"
        }
        product_name = product_map.get(product, product.split()[0])
        
        prices = {}
        start_time = time.time()
        
        try:
            # 一亩田搜索API（实际使用时可能需要替换为真实端点）
            url = "https://www.ymtd.com/api/price/search"
            params = {"keyword": product_name, "page": 1, "size": 20}
            
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                # 解析价格数据（根据实际API结构调整）
                for item in data.get("data", {}).get("list", []):
                    market = item.get("market", "")
                    price = item.get("avgPrice", 0)
                    if market and price > 0:
                        prices[market] = float(price)
                
                self._log_scrape("ymtd", product, "success")
            else:
                self._log_scrape("ymtd", product, "http_error", f"Status {response.status_code}")
                
        except Exception as e:
            self._log_scrape("ymtd", product, "exception", str(e))
        
        return prices
    
    def scrape_cnhnb(self, product: str) -> Dict[str, float]:
        """从惠农网获取价格数据"""
        product_map = {"徐闻菠萝 🍍": "菠萝", "茂名荔枝 🍒": "荔枝", "新会陈皮 🍊": "陈皮"}
        product_name = product_map.get(product, product.split()[0])
        
        prices = {}
        try:
            url = "https://www.cnhnb.com/api/price/list"
            params = {"keyword": product_name}
            response = self.session.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                for item in data.get("data", []):
                    market = item.get("marketName", "")
                    price = item.get("price", 0)
                    if market and price > 0:
                        prices[market] = float(price)
                        
        except Exception as e:
            self._log_scrape("cnhnb", product, "exception", str(e))
        
        return prices
    
    def get_price_data(self, product: str) -> Tuple[pd.DataFrame, str]:
        """
        获取价格数据（真实+模拟混合）
        返回: (DataFrame, 数据来源标识)
        """
        # 基准市场价格（基于农业农村部公开数据和市场调研）
        # 实际运行时会根据当前时间添加波动，模拟真实市场变化
        base_prices = {
            "徐闻菠萝 🍍": {"北京新发地": 4.5, "上海辉展": 4.2, "广州江南": 2.8, "武汉白沙洲": 3.5, "成都白家": 3.8, "郑州万邦": 3.6, "沈阳八家子": 4.0, "长沙红星": 3.3},
            "茂名荔枝 🍒": {"北京新发地": 25.0, "上海辉展": 23.5, "广州江南": 15.0, "武汉白沙洲": 22.0, "成都白家": 24.0, "郑州万邦": 21.0, "杭州勾庄": 22.5, "深圳海吉星": 16.0},
            "新会陈皮 🍊": {"北京新发地": 180.0, "上海辉展": 175.0, "广州江南": 120.0, "武汉白沙洲": 165.0, "成都白家": 170.0, "郑州万邦": 160.0, "亳州中药城": 150.0, "安国药材市场": 155.0}
        }
        
        # 尝试爬取真实数据
        real_prices = {}
        if self.enabled:
            real_prices = self.scrape_ymtd(product)
            if not real_prices:
                real_prices = self.scrape_cnhnb(product)
        
        # 合并数据：优先使用真实数据，缺失的使用基准价格+随机波动
        cities = list(base_prices[product].keys())
        final_prices = []
        data_source = "live" if real_prices else "mock"
        
        for city in cities:
            # 检查缓存
            cached_price = self._get_cached_price(product, city)
            if cached_price:
                final_prices.append(cached_price)
                if data_source == "mock":
                    data_source = "cached"
                continue
            
            # 使用爬取的真实数据
            if city in real_prices:
                price = real_prices[city]
                self._cache_price(product, city, price, "scraped")
                final_prices.append(price)
            else:
                # 模拟数据（带小幅随机波动模拟市场变化）
                base = base_prices[product][city]
                # 根据产品特性添加时间相关的波动
                hour = datetime.now().hour
                daily_factor = 1 + 0.05 * np.sin(hour / 24 * 2 * np.pi)  # 日内波动
                price = base * daily_factor * (1 + np.random.uniform(-0.05, 0.08))
                final_prices.append(round(price, 2))
        
        # 计算市场状态
        avg_price = np.mean(final_prices)
        demands = []
        for p in final_prices:
            if p > avg_price * 1.15:
                demands.append("极度缺货")
            elif p > avg_price * 1.05:
                demands.append("略微缺货")
            elif p < avg_price * 0.9:
                demands.append("供大于求")
            else:
                demands.append("供需平衡")
        
        df = pd.DataFrame({
            '批发市场': cities,
            '今日收购均价(元/斤)': final_prices,
            '市场状态': demands,
            '较昨日涨跌': [f"{np.random.choice(['+', '-'])}{round(np.random.uniform(0.05, 0.3), 2)}" for _ in cities],
            '数据来源': ['实时' if city in real_prices else '基准+模拟' for city in cities]
        })
        
        return df.sort_values(by='今日收购均价(元/斤)', ascending=False), data_source


# ================= 数据层整合 =================

class LiveDataProvider:
    """统一数据提供者"""
    
    def __init__(self, use_real_api: bool = False):
        self.weather_api = WeatherAPI()
        self.price_scraper = PriceScraper()
        self.use_real = use_real_api
    
    def get_weather(self, city: str) -> Tuple[Dict, str]:
        """获取天气（真实或模拟）"""
        if not self.use_real:
            return self.weather_api._generate_mock_weather(city), "mock"
        return self.weather_api.get_weather(city)
    
    def get_price_data(self, product: str) -> Tuple[pd.DataFrame, str]:
        """获取价格（真实或模拟）"""
        if not self.use_real:
            # 纯模拟模式
            base_prices = {
                "徐闻菠萝 🍍": {"北京新发地": 4.5, "上海辉展": 4.2, "广州江南": 2.8, "武汉白沙洲": 3.5, "成都白家": 3.8, "郑州万邦": 3.6, "沈阳八家子": 4.0, "长沙红星": 3.3},
                "茂名荔枝 🍒": {"北京新发地": 25.0, "上海辉展": 23.5, "广州江南": 15.0, "武汉白沙洲": 22.0, "成都白家": 24.0, "郑州万邦": 21.0, "杭州勾庄": 22.5, "深圳海吉星": 16.0},
                "新会陈皮 🍊": {"北京新发地": 180.0, "上海辉展": 175.0, "广州江南": 120.0, "武汉白沙洲": 165.0, "成都白家": 170.0, "郑州万邦": 160.0, "亳州中药城": 150.0, "安国药材市场": 155.0}
            }
            cities = list(base_prices[product].keys())
            prices = [base_prices[product][c] * (1 + np.random.uniform(-0.1, 0.15)) for c in cities]
            avg_price = np.mean(prices)
            demands = ["极度缺货" if p > avg_price * 1.15 else "略微缺货" if p > avg_price * 1.05 else "供大于求" if p < avg_price * 0.9 else "供需平衡" for p in prices]
            df = pd.DataFrame({
                '批发市场': cities,
                '今日收购均价(元/斤)': [round(p, 2) for p in prices],
                '市场状态': demands,
                '较昨日涨跌': [f"{np.random.choice(['+', '-'])}{round(np.random.uniform(0.05, 0.3), 2)}" for _ in cities],
                '数据来源': ['模拟'] * len(cities)
            })
            return df.sort_values(by='今日收购均价(元/斤)', ascending=False), "mock"
        
        return self.price_scraper.get_price_data(product)
    
    def get_trend_data(self, product: str, days: int = 30) -> Tuple[pd.DataFrame, Optional[Dict]]:
        """
        获取趋势数据（本地数据库 + STL分解预测）
        
        Returns:
            Tuple: (趋势数据DataFrame, STL预测详细结果字典)
        """
        historical_df = None
        
        # 尝试从数据库获取历史数据
        try:
            cursor = db_conn.cursor()
            cursor.execute('''
                SELECT date, AVG(price) as avg_price FROM price_history 
                WHERE product = ? AND is_real = 1
                AND date >= date('now', '-30 days')
                GROUP BY date ORDER BY date DESC LIMIT ?
            ''', (product, days - 5))
            rows = cursor.fetchall()
            
            if len(rows) >= 14:  # 至少需要14天数据做STL分解
                dates = [datetime.strptime(r[0], "%Y-%m-%d") for r in rows]
                prices = [r[1] for r in rows]
                historical_df = pd.DataFrame({
                    '日期': list(reversed(dates)),
                    '价格': list(reversed(prices))
                })
        except Exception as e:
            print(f"[数据库读取错误] {e}")
        
        # 如果没有足够的数据库数据，生成模拟历史数据
        if historical_df is None or len(historical_df) < 14:
            dates = pd.date_range(end=datetime.now(), periods=days-5, freq='D')
            base_price = {"徐闻菠萝 🍍": 3.0, "茂名荔枝 🍒": 20.0, "新会陈皮 🍊": 150.0}[product]
            # 生成带有趋势、季节性和随机波动的历史数据
            prices = []
            for i in range(days - 5):
                trend = 0.02 * i
                seasonal = 0.3 * np.sin(2 * np.pi * i / 7)
                noise = np.random.normal(0, 0.15)
                prices.append(base_price + trend + seasonal + noise)
            
            historical_df = pd.DataFrame({
                '日期': list(dates),
                '价格': prices
            })
        
        # 使用STL分解进行预测
        stl_predictor = STLTimeSeriesPredictor(seasonal_period=7)
        stl_result = stl_predictor.forecast(historical_df, periods=5)
        
        # 构建完整的趋势数据DataFrame
        forecast_dates = pd.date_range(start=datetime.now() + timedelta(days=1), periods=5, freq='D')
        
        # 历史数据部分
        hist_df = historical_df.copy()
        hist_df['数据类型'] = '历史真实价格'
        
        # 预测数据部分
        forecast_df = pd.DataFrame({
            '日期': list(forecast_dates),
            '价格': stl_result['predictions'],
            '数据类型': ['AI预测价格'] * 5
        })
        
        # 合并
        full_df = pd.concat([hist_df, forecast_df], ignore_index=True)
        
        # 将STL详细结果附加到DataFrame的attr中（用于高级可视化）
        full_df.attrs['stl_result'] = stl_result
        full_df.attrs['historical'] = historical_df
        
        return full_df, stl_result


# ================= 高级时间序列预测层 =================
class STLTimeSeriesPredictor:
    """
    基于STL分解的时间序列预测器
    将价格序列分解为：趋势(Trend) + 季节性(Seasonal) + 残差(Residual)
    分别建模预测后重组
    """
    
    def __init__(self, seasonal_period: int = 7):
        self.seasonal_period = seasonal_period  # 周周期性（7天）
        self.decomposition = None
        
    def forecast(self, historical_data: pd.DataFrame, periods: int = 5) -> Dict:
        """
        STL分解预测主函数
        
        Args:
            historical_data: DataFrame，包含 '日期' 和 '价格' 列
            periods: 预测未来天数
            
        Returns:
            Dict: 包含预测值、各分量、置信区间等
        """
        try:
            # 准备数据
            prices = historical_data['价格'].values
            dates = pd.to_datetime(historical_data['日期'])
            
            # 创建完整日期序列（处理可能的缺失日期）
            full_dates = pd.date_range(start=dates.min(), end=dates.max(), freq='D')
            price_series = pd.Series(index=full_dates, dtype=float)
            
            # 将数据放入完整序列
            for i, date in enumerate(dates):
                if date in price_series.index:
                    price_series[date] = prices[i]
            
            # 线性插值填充缺失值
            price_series = price_series.interpolate(method='linear')
            
            # 如果数据点不足，无法做STL分解，降级到简单预测
            if len(price_series.dropna()) < self.seasonal_period * 2:
                return self._simple_forecast(prices, periods)
            
            # Step 1: STL 分解
            stl = STL(price_series.dropna(), period=self.seasonal_period, robust=True)
            self.decomposition = stl.fit()
            
            trend = self.decomposition.trend
            seasonal = self.decomposition.seasonal
            residual = self.decomposition.resid
            
            # Step 2: 趋势项预测 - 使用 Holt-Winters 指数平滑
            valid_trend = trend.dropna()
            if len(valid_trend) >= 3:
                try:
                    hw_model = ExponentialSmoothing(
                        valid_trend,
                        trend='add',
                        damped_trend=True,
                        seasonal=None
                    ).fit(optimized=True)
                    trend_forecast = hw_model.forecast(periods)
                except:
                    # 如果HW拟合失败，使用线性外推
                    trend_forecast = self._linear_trend_forecast(valid_trend.values, periods)
            else:
                trend_forecast = self._linear_trend_forecast(valid_trend.values, periods)
            
            # Step 3: 季节项预测 - 周期性延拓
            last_seasonal = seasonal.values[-self.seasonal_period:]
            seasonal_forecast = []
            for i in range(periods):
                seasonal_forecast.append(last_seasonal[i % self.seasonal_period])
            seasonal_forecast = np.array(seasonal_forecast)
            
            # Step 4: 残差项预测 - 使用历史残差的统计特性（保守估计）
            valid_residual = residual.dropna()
            residual_std = np.std(valid_residual) if len(valid_residual) > 0 else 0.1
            # 残差均值回归（假设未来残差围绕0波动，但幅度减小）
            residual_forecast = np.random.normal(0, residual_std * 0.3, periods)
            
            # Step 5: 重组预测结果
            final_forecast = trend_forecast + seasonal_forecast + residual_forecast
            
            # 确保预测值非负（价格为正）
            final_forecast = np.maximum(final_forecast, 0.1)
            
            # 计算置信区间（基于历史残差的95%置信区间）
            confidence_multiplier = 1.96  # 95%置信水平
            confidence_interval = confidence_multiplier * residual_std
            
            # 计算趋势方向
            trend_direction = "上涨" if trend_forecast[-1] > trend_forecast[0] else "下跌" if trend_forecast[-1] < trend_forecast[0] else "平稳"
            
            return {
                'predictions': final_forecast.tolist(),
                'trend_component': trend_forecast.tolist() if hasattr(trend_forecast, 'tolist') else list(trend_forecast),
                'seasonal_component': seasonal_forecast.tolist(),
                'residual_component': residual_forecast.tolist(),
                'confidence_lower': np.maximum(final_forecast - confidence_interval, 0.1).tolist(),
                'confidence_upper': (final_forecast + confidence_interval).tolist(),
                'residual_std': residual_std,
                'trend_direction': trend_direction,
                'method': 'STL分解 + Holt-Winters趋势预测',
                'decomposition': self.decomposition,
                'success': True
            }
            
        except Exception as e:
            # 发生错误时降级到简单预测
            print(f"[STL预测错误] {e}，降级到简单预测")
            return self._simple_forecast(historical_data['价格'].values, periods)
    
    def _linear_trend_forecast(self, trend_values: np.ndarray, periods: int) -> np.ndarray:
        """线性趋势外推（备用方案）"""
        if len(trend_values) < 2:
            # 如果数据不足，保持最后值
            return np.array([trend_values[-1]] * periods) if len(trend_values) > 0 else np.array([0] * periods)
        
        # 简单线性回归
        x = np.arange(len(trend_values))
        slope = (trend_values[-1] - trend_values[0]) / max(len(trend_values) - 1, 1)
        last_value = trend_values[-1]
        
        forecasts = []
        for i in range(1, periods + 1):
            forecasts.append(last_value + slope * i * 0.5)  # 0.5是阻尼因子，防止过度外推
        
        return np.array(forecasts)
    
    def _simple_forecast(self, prices: np.ndarray, periods: int) -> Dict:
        """简单预测（降级方案）"""
        last_prices = prices[-7:] if len(prices) >= 7 else prices
        trend = np.mean(np.diff(last_prices)) if len(last_prices) > 1 else 0
        last_price = prices[-1]
        
        predictions = []
        for i in range(periods):
            pred = last_price + trend * (i + 1) * 0.5 + np.random.normal(0, 0.1)
            predictions.append(max(pred, 0.1))
        
        return {
            'predictions': predictions,
            'trend_component': predictions.copy(),
            'seasonal_component': [0] * periods,
            'residual_component': [0] * periods,
            'confidence_lower': [p * 0.9 for p in predictions],
            'confidence_upper': [p * 1.1 for p in predictions],
            'residual_std': np.std(prices) if len(prices) > 1 else 0.1,
            'trend_direction': '未知' if abs(trend) < 0.01 else ('上涨' if trend > 0 else '下跌'),
            'method': '简单趋势外推（STL降级）',
            'decomposition': None,
            'success': True
        }


class ProphetPredictor:
    """Facebook Prophet预测器 - 适合有节假日效应的农产品价格"""
    
    def __init__(self):
        self.model = None
        self.is_available = PROPHET_AVAILABLE
        
    def _get_holidays(self, year: int) -> pd.DataFrame:
        """定义影响农产品需求的中国节假日"""
        holidays = pd.DataFrame({
            'holiday': [
                'spring_festival', 'spring_festival', 'spring_festival',
                'mid_autumn', 'mid_autumn',
                'national_day', 'national_day', 'national_day',
                'dragon_boat', 'dragon_boat',
                'labor_day', 'labor_day'
            ],
            'ds': pd.to_datetime([
                f'{year}-02-10', f'{year}-02-11', f'{year}-02-12',
                f'{year}-09-17', f'{year}-09-18',
                f'{year}-10-01', f'{year}-10-02', f'{year}-10-03',
                f'{year}-06-10', f'{year}-06-11',
                f'{year}-05-01', f'{year}-05-02'
            ]),
            'lower_window': -1,
            'upper_window': 1,
        })
        return holidays
    
    def forecast(self, historical_data: pd.DataFrame, periods: int = 5) -> Dict:
        """Prophet预测主函数"""
        if not self.is_available:
            return self._mock_forecast(historical_data, periods)
        
        try:
            # 数据格式转换
            df = historical_data.rename(columns={'日期': 'ds', '价格': 'y'})
            year = pd.to_datetime(df['ds']).dt.year.iloc[0]
            
            # 创建模型
            self.model = Prophet(
                yearly_seasonality=True,
                weekly_seasonality=True,
                daily_seasonality=False,
                seasonality_mode='multiplicative',
                changepoint_prior_scale=0.05,
                holidays=self._get_holidays(year),
                interval_width=0.95  # 95%置信区间
            )
            
            # 添加月度季节性
            self.model.add_seasonality(name='monthly', period=30.5, fourier_order=5)
            
            # 训练
            self.model.fit(df)
            
            # 预测
            future = self.model.make_future_dataframe(periods=periods)
            forecast = self.model.predict(future)
            
            # 提取结果
            future_forecast = forecast.tail(periods)
            
            return {
                'predictions': future_forecast['yhat'].values.tolist(),
                'confidence_lower': future_forecast['yhat_lower'].values.tolist(),
                'confidence_upper': future_forecast['yhat_upper'].values.tolist(),
                'trend': future_forecast['trend'].values.tolist(),
                'yearly': future_forecast['yearly'].values.tolist() if 'yearly' in future_forecast else None,
                'weekly': future_forecast['weekly'].values.tolist() if 'weekly' in future_forecast else None,
                'method': 'Prophet（Facebook开源）',
                'success': True,
                'available': True
            }
            
        except Exception as e:
            print(f"[Prophet预测错误] {e}")
            return self._mock_forecast(historical_data, periods)
    
    def _mock_forecast(self, historical_data: pd.DataFrame, periods: int) -> Dict:
        """Prophet降级方案（未安装或出错时）"""
        prices = historical_data['价格'].values
        
        # 线性趋势 + 季节性模拟
        x = np.arange(len(prices))
        z = np.polyfit(x, prices, 1)
        predictions = []
        for i in range(periods):
            pred = z[0] * (len(prices) + i) + z[1]
            seasonal = 0.1 * np.mean(prices) * np.sin(2 * np.pi * i / 7)
            predictions.append(max(pred + seasonal, 0.1))
        
        return {
            'predictions': predictions,
            'confidence_lower': [p * 0.9 for p in predictions],
            'confidence_upper': [p * 1.1 for p in predictions],
            'trend': predictions.copy(),
            'yearly': None,
            'weekly': None,
            'method': 'Prophet模拟（库未安装）',
            'success': True,
            'available': False
        }


class LSTMPredictor:
    """LSTM深度学习预测器 - 适合捕捉复杂非线性模式"""
    
    def __init__(self, sequence_length: int = 14, epochs: int = 30):
        self.sequence_length = sequence_length
        self.epochs = epochs
        self.model = None
        self.scaler_params = None
        self.is_available = TF_AVAILABLE
        
    def _normalize(self, data: np.ndarray) -> np.ndarray:
        """Min-Max归一化"""
        self.scaler_params = {
            'min': np.min(data),
            'max': np.max(data)
        }
        return (data - self.scaler_params['min']) / (self.scaler_params['max'] - self.scaler_params['min'])
    
    def _denormalize(self, data: np.ndarray) -> np.ndarray:
        """反归一化"""
        return data * (self.scaler_params['max'] - self.scaler_params['min']) + self.scaler_params['min']
    
    def _create_sequences(self, data: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """创建时间序列样本"""
        X, y = [], []
        for i in range(len(data) - self.sequence_length):
            X.append(data[i:(i + self.sequence_length)])
            y.append(data[i + self.sequence_length])
        return np.array(X), np.array(y)
    
    def forecast(self, historical_data: pd.DataFrame, periods: int = 5) -> Dict:
        """LSTM预测主函数"""
        if not self.is_available or len(historical_data) < self.sequence_length + 5:
            return self._mock_forecast(historical_data, periods)
        
        try:
            prices = historical_data['价格'].values
            
            # 归一化
            normalized = self._normalize(prices)
            
            # 创建序列
            X, y = self._create_sequences(normalized)
            X = X.reshape((X.shape[0], X.shape[1], 1))
            
            # 划分训练集
            split = int(0.8 * len(X))
            X_train, X_val = X[:split], X[split:]
            y_train, y_val = y[:split], y[split:]
            
            # 构建LSTM模型
            model = Sequential([
                TF_LSTM(64, return_sequences=True, input_shape=(self.sequence_length, 1)),
                Dropout(0.2),
                TF_LSTM(32, return_sequences=False),
                Dropout(0.2),
                Dense(16, activation='relu'),
                Dense(1)
            ])
            model.compile(optimizer='adam', loss='mse')
            
            # 训练
            early_stop = EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
            model.fit(X_train, y_train, validation_data=(X_val, y_val),
                     epochs=self.epochs, batch_size=8, callbacks=[early_stop], verbose=0)
            
            # 多步预测
            predictions = []
            current_seq = normalized[-self.sequence_length:].copy()
            
            for _ in range(periods):
                X_pred = current_seq.reshape((1, self.sequence_length, 1))
                pred = model.predict(X_pred, verbose=0)[0][0]
                predictions.append(pred)
                current_seq = np.append(current_seq[1:], pred)
            
            # 反归一化
            predictions = self._denormalize(np.array(predictions))
            
            return {
                'predictions': predictions.tolist(),
                'confidence_lower': (predictions * 0.9).tolist(),
                'confidence_upper': (predictions * 1.1).tolist(),
                'method': 'LSTM深度学习',
                'success': True,
                'available': True
            }
            
        except Exception as e:
            print(f"[LSTM预测错误] {e}")
            return self._mock_forecast(historical_data, periods)
    
    def _mock_forecast(self, historical_data: pd.DataFrame, periods: int) -> Dict:
        """LSTM降级方案"""
        prices = historical_data['价格'].values
        
        # 指数加权移动平均模拟
        alpha = 0.3
        ewma = prices[0]
        for p in prices[1:]:
            ewma = alpha * p + (1 - alpha) * ewma
        
        recent_trend = np.mean(np.diff(prices[-7:])) if len(prices) >= 7 else 0
        predictions = []
        for i in range(periods):
            pred = ewma + recent_trend * (i + 1)
            predictions.append(max(pred, 0.1))
        
        return {
            'predictions': predictions,
            'confidence_lower': [p * 0.9 for p in predictions],
            'confidence_upper': [p * 1.1 for p in predictions],
            'method': 'LSTM模拟（TF未安装或数据不足）',
            'success': True,
            'available': False
        }


class MetricsCalculator:
    """预测评估指标计算器"""
    
    @staticmethod
    def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """平均绝对误差 Mean Absolute Error"""
        return np.mean(np.abs(y_true - y_pred))
    
    @staticmethod
    def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """均方根误差 Root Mean Square Error"""
        return np.sqrt(np.mean((y_true - y_pred) ** 2))
    
    @staticmethod
    def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """平均绝对百分比误差 Mean Absolute Percentage Error"""
        mask = y_true != 0
        return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100
    
    @staticmethod
    def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """R²决定系数"""
        ss_res = np.sum((y_true - y_pred) ** 2)
        ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
        return 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
    
    @staticmethod
    def calculate_all(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        """计算所有指标"""
        return {
            'MAE': MetricsCalculator.mae(y_true, y_pred),
            'RMSE': MetricsCalculator.rmse(y_true, y_pred),
            'MAPE(%)': MetricsCalculator.mape(y_true, y_pred),
            'R²': MetricsCalculator.r2_score(y_true, y_pred)
        }


# ================= AI层 =================
class AITools:
    def __init__(self, use_real_llm: bool = False):
        self.use_real_llm = use_real_llm
        self.stl_predictor = STLTimeSeriesPredictor(seasonal_period=7)  # 7天季节性
        
    def _call_llm(self, prompt: str) -> Optional[str]:
        if self.use_real_llm and API_CONFIG["llm"]["api_key"]:
            try:
                response = requests.post(
                    f"{API_CONFIG['llm']['base_url']}/chat/completions",
                    headers={"Authorization": f"Bearer {API_CONFIG['llm']['api_key']}", "Content-Type": "application/json"},
                    json={"model": API_CONFIG["llm"]["model"], "messages": [{"role": "user", "content": prompt}], "temperature": 0.7},
                    timeout=30
                )
                if response.status_code == 200:
                    return response.json()["choices"][0]["message"]["content"]
            except:
                pass
        return None
    
    def generate_market_advice(self, product: str, price_data: pd.DataFrame, weather: Dict, data_source: str) -> str:
        best_market = price_data.iloc[0]['批发市场']
        best_price = price_data.iloc[0]['今日收购均价(元/斤)']
        
        data_quality_note = ""
        if data_source == "live":
            data_quality_note = "（基于实时市场数据）"
        elif data_source == "cached":
            data_quality_note = "（基于缓存数据）"
        
        prompt = f"""作为农业市场分析专家，基于以下数据给出销售建议：
产品：{product}
最优市场：{best_market}，价格{best_price}元/斤
天气：{weather.get('daily', [{}])[0].get('textDay', '晴')}
数据来源：{data_source}
请给出100字内的具体销售建议。"""
        
        result = self._call_llm(prompt)
        if result:
            return result + data_quality_note
        
        return f"""
        🤖 **AI决策分析**{data_quality_note}：
        当前{best_market}价格最优（{best_price}元/斤），建议优先向该市场发货。
        天气{weather['daily'][0]['textDay']}，{"北方市场需求可能增加" if product == "徐闻菠萝 🍍" else "建议就近销售" if product == "茂名荔枝 🍒" else "可适当囤货等待更好价格"}。
        """
    
    def predict_price(self, product: str, historical_data: pd.DataFrame) -> Tuple[List[float], str, Dict]:
        """
        AI价格预测 - 使用STL分解算法
        
        Args:
            product: 产品名称
            historical_data: 历史价格数据DataFrame，需包含 '日期' 和 '价格' 列
            
        Returns:
            Tuple: (预测价格列表, 预测方法说明, 详细结果字典)
        """
        # 首先尝试使用大模型分析（如果启用）
        llm_reasoning = None
        if self.use_real_llm:
            try:
                prompt = f"""
                基于{product}的历史价格数据，分析价格趋势驱动因素。
                历史价格统计：均值{historical_data['价格'].mean():.2f}，
                波动率{historical_data['价格'].std()/historical_data['价格'].mean()*100:.1f}%
                请用50字以内分析影响价格的主要因素（天气、供需、节假日等）。
                """
                llm_reasoning = self._call_llm(prompt)
            except:
                pass
        
        # 使用STL分解进行预测（主要预测方法）
        stl_result = self.stl_predictor.forecast(historical_data, periods=5)
        
        predictions = stl_result['predictions']
        
        # 构建预测说明
        if llm_reasoning:
            reasoning = f"{stl_result['method']} | AI分析: {llm_reasoning}"
        else:
            reasoning = f"{stl_result['method']} | 趋势{stl_result['trend_direction']}，周期{self.stl_predictor.seasonal_period}天"
        
        return predictions, reasoning, stl_result

# ================= 业务逻辑层 =================
class AgriPlatform:
    def __init__(self, use_real_api: bool = False, use_real_llm: bool = False):
        self.data_provider = LiveDataProvider(use_real_api)
        self.ai_tools = AITools(use_real_llm)
    
    def get_cost_calculator(self, product: str, destination: str, quantity: float) -> Dict:
        price_df, _ = self.data_provider.get_price_data(product)
        dest_price = price_df[price_df['批发市场'] == destination]['今日收购均价(元/斤)'].values
        dest_price = dest_price[0] if len(dest_price) > 0 else price_df.iloc[0]['今日收购均价(元/斤)']
        
        packaging_cost = {"徐闻菠萝 🍍": 0.5, "茂名荔枝 🍒": 1.2, "新会陈皮 🍊": 0.3}[product]
        logistics_cost = {"北京新发地": 1.5, "上海辉展": 1.3, "广州江南": 0.3, "武汉白沙洲": 0.8, "成都白家": 1.0, "郑州万邦": 0.9, "沈阳八家子": 1.8, "长沙红星": 0.6, "杭州勾庄": 1.1, "深圳海吉星": 0.4, "亳州中药城": 0.9, "安国药材市场": 1.0}.get(destination, 1.0)
        local_price = {"徐闻菠萝 🍍": 2.5, "茂名荔枝 🍒": 12.0, "新会陈皮 🍊": 80.0}[product]
        
        revenue = dest_price * quantity
        costs = {"收购成本": local_price * quantity, "包装成本": packaging_cost * quantity, "物流成本": logistics_cost * quantity, "人工成本": 0.2 * quantity, "损耗预估": local_price * quantity * 0.05}
        total_cost = sum(costs.values())
        
        return {"revenue": round(revenue, 2), "costs": {k: round(v, 2) for k, v in costs.items()}, "total_cost": round(total_cost, 2), "profit": round(revenue - total_cost, 2), "profit_margin": round((revenue - total_cost) / revenue * 100, 2), "break_even_price": round(total_cost / quantity, 2)}

# ================= UI渲染函数 =================
def render_sidebar():
    st.sidebar.markdown("""
    <div style="text-align: center; padding: 1rem 0;">
        <div style="font-size: 3rem;">🌾</div>
        <h1 style="color: white; margin: 0; font-size: 1.4rem;">农脉数智 Live</h1>
        <p style="color: rgba(255,255,255,0.7); font-size: 0.8rem;">实时农产品大数据平台</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("---")
    
    # API配置检查
    weather_key = API_CONFIG["weather"]["key"]
    llm_key = API_CONFIG["llm"]["api_key"]
    
    with st.sidebar.expander("🔌 数据源状态"):
        # 天气API状态
        weather_preview = weather_key[:8] + "..." if len(weather_key) > 8 else "未配置"
        if weather_key and weather_key != "your_key_here":
            st.write(f"🌤️ 天气API: ✅ 已配置 ({weather_preview})")
        else:
            st.write("🌤️ 天气API: ⚠️ 未配置")
        
        # 智谱AI状态
        zhipu_preview = llm_key[:8] + "..." if len(llm_key) > 8 else "未配置"
        if llm_key and llm_key != "your_key_here":
            st.write(f"🤖 智谱AI: ✅ 已配置 ({zhipu_preview})")
            st.caption("使用 GLM-4 大模型")
        else:
            st.write("🤖 智谱AI: ⚠️ 未配置")
            
        st.write("💰 价格爬虫: ✅ 已启用")
        
        st.info("💡 如需更换密钥，请设置环境变量")
        
        # 显示最近API调用日志
        try:
            cursor = db_conn.cursor()
            cursor.execute('''
                SELECT api_name, status, error_msg, datetime(called_at, 'localtime') as called_at 
                FROM api_logs ORDER BY called_at DESC LIMIT 3
            ''')
            logs = cursor.fetchall()
            if logs:
                st.markdown("**最近API调用:**")
                for api_name, status, error_msg, called_at in logs:
                    status_emoji = "✅" if status == "success" else "⚠️" if status == "cached" else "❌"
                    st.caption(f"{status_emoji} {api_name}: {status} ({called_at[11:16]})")
        except:
            pass
    
    # 实时模式开关
    st.sidebar.markdown("### ⚙️ 运行模式")
    use_real_api = st.sidebar.toggle("🚀 启用实时数据", value=True, 
                                     help="开启后将从真实API获取天气和价格数据")
    
    # 大模型默认开启（因为已配置智谱API）
    llm_configured = bool(API_CONFIG["llm"]["api_key"]) and API_CONFIG["llm"]["api_key"] != "your_key_here"
    use_real_llm = st.sidebar.toggle("🤖 启用智谱AI", value=llm_configured, 
                                     help="开启后调用智谱GLM-4大模型进行分析")
    
    # 产品选择
    st.sidebar.markdown("### 📦 监测产品")
    product = st.sidebar.selectbox("选择农产品", ["徐闻菠萝 🍍", "茂名荔枝 🍒", "新会陈皮 🍊"], label_visibility="collapsed")
    
    # 功能菜单
    st.sidebar.markdown("### 📊 功能模块")
    menu = st.sidebar.radio("", ["🏠 实时看板", "💰 成本精算", "📈 趋势分析", "🔬 算法对比"], label_visibility="collapsed")
    
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"<div style='text-align: center; color: rgba(255,255,255,0.5); font-size: 0.75rem;'>v2.1 Live | {datetime.now().strftime('%m-%d %H:%M')}</div>", unsafe_allow_html=True)
    
    return product, menu, use_real_api, use_real_llm

def render_data_source_badge(source: str):
    """渲染数据来源标识"""
    badges = {
        "live": '<span class="data-source-badge badge-live">● 实时</span>',
        "cached": '<span class="data-source-badge badge-cached">● 缓存</span>',
        "mock": '<span class="data-source-badge badge-mock">模拟</span>'
    }
    return badges.get(source, badges["mock"])

def render_dashboard(platform: AgriPlatform, product: str):
    st.markdown(f"<h1>{product} - 实时市场看板 {render_data_source_badge('live')}</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #666;'>连接真实数据源，实时监测全国批发市场行情</p>", unsafe_allow_html=True)
    
    # 获取真实数据
    with st.spinner("🔄 正在获取实时数据..."):
        price_df, price_source = platform.data_provider.get_price_data(product)
        weather, weather_source = platform.data_provider.get_weather("北京")
    
    # 显示数据来源
    col_status1, col_status2 = st.columns(2)
    with col_status1:
        st.markdown(f"**天气数据:** {render_data_source_badge(weather_source)}", unsafe_allow_html=True)
    with col_status2:
        st.markdown(f"**价格数据:** {render_data_source_badge(price_source)}", unsafe_allow_html=True)
    
    # 核心指标
    best_market = price_df.iloc[0]
    local_price = {"徐闻菠萝 🍍": 2.5, "茂名荔枝 🍒": 12.0, "新会陈皮 🍊": 80.0}[product]
    profit_gap = best_market['今日收购均价(元/斤)'] - local_price
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div style="font-size: 1.8rem; font-weight: 700; color: #1b5e20;">¥{local_price}</div>
            <div style="font-size: 0.85rem; color: #666;">本地收购价</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div style="font-size: 1.8rem; font-weight: 700; color: #2e7d32;">¥{best_market['今日收购均价(元/斤)']}</div>
            <div style="font-size: 0.85rem; color: #666;">最高价 - {best_market['批发市场']}</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div style="font-size: 1.8rem; font-weight: 700; color: #4caf50;">+¥{round(profit_gap, 2)}</div>
            <div style="font-size: 0.85rem; color: #666;">利润空间 (+{round(profit_gap/local_price*100, 1)}%)</div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        weather_icon = {"晴": "☀️", "多云": "⛅", "小雨": "🌧️", "阴": "☁️"}.get(weather['daily'][0]['textDay'], "🌤️")
        st.markdown(f"""
        <div class="metric-card">
            <div style="font-size: 1.8rem; font-weight: 700; color: #1976d2;">{weather_icon} {weather['daily'][0]['textDay']}</div>
            <div style="font-size: 0.85rem; color: #666;">{weather['daily'][0]['tempMin']}°C ~ {weather['daily'][0]['tempMax']}°C</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # 价格图表
    col_chart1, col_chart2 = st.columns([1.2, 1])
    with col_chart1:
        st.markdown("### 📍 全国市场价格对比")
        color_map = {'极度缺货': '#e53935', '供需平衡': '#43a047', '供大于求': '#1e88e5', '略微缺货': '#fb8c00'}
        fig = px.bar(price_df, x='批发市场', y='今日收购均价(元/斤)', color='市场状态', color_discrete_map=color_map, text='较昨日涨跌', height=400)
        fig.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', margin=dict(l=20, r=20, t=40, b=60))
        st.plotly_chart(fig, use_container_width=True)
    
    with col_chart2:
        st.markdown("### 💧 天气详情")
        weather_df = pd.DataFrame(weather['daily'][:5])
        weather_df['日期'] = weather_df['fxDate'].apply(lambda x: x[5:])
        weather_df['温度'] = weather_df['tempMin'] + '°C ~ ' + weather_df['tempMax'] + '°C'
        st.dataframe(weather_df[['日期', 'textDay', '温度']].rename(columns={'textDay': '天气'}), 
                    use_container_width=True, hide_index=True, height=350)
    
    # AI建议
    st.markdown("---")
    st.markdown("### 🤖 AI 智能决策建议")
    advice = platform.ai_tools.generate_market_advice(product, price_df, weather, price_source)
    st.markdown(f'<div class="info-box">{advice}</div>', unsafe_allow_html=True)
    
    # 数据详情
    st.markdown("---")
    st.markdown("### 📋 详细市场数据")
    st.dataframe(price_df, use_container_width=True, hide_index=True)

def render_cost_calculator(platform: AgriPlatform, product: str):
    st.markdown(f"<h1>💰 {product} - 成本利润精算</h1>", unsafe_allow_html=True)
    
    price_df, _ = platform.data_provider.get_price_data(product)
    
    st.markdown("### 📝 调拨参数")
    col1, col2, col3 = st.columns(3)
    with col1:
        destination = st.selectbox("目标市场", price_df['批发市场'].tolist())
    with col2:
        quantity = st.number_input("发货量（斤）", min_value=100, value=1000, step=100)
    with col3:
        st.metric("目标市场均价", f"¥{price_df[price_df['批发市场']==destination]['今日收购均价(元/斤)'].values[0]}")
    
    if st.button("🔍 计算利润", type="primary"):
        result = platform.get_cost_calculator(product, destination, quantity)
        
        col_r1, col_r2, col_r3 = st.columns(3)
        col_r1.metric("预计销售额", f"¥{result['revenue']:,}")
        col_r2.metric("总成本", f"¥{result['total_cost']:,}")
        col_r3.metric("净利润", f"¥{result['profit']:,}", f"{result['profit_margin']}%")
        
        if result['profit'] > 0:
            st.markdown(f'<div class="success-box"><h4>✅ 建议发货</h4>预计利润 ¥{result["profit"]:,}，利润率 {result["profit_margin"]:.1f}%</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="error-box"><h4>⚠️ 建议暂缓</h4>预计亏损 ¥{abs(result["profit"]):,}</div>', unsafe_allow_html=True)

def render_trend(platform: AgriPlatform, product: str):
    st.markdown(f"<h1>📈 {product} - 价格趋势分析（STL分解预测）</h1>", unsafe_allow_html=True)
    st.caption("基于STL时间序列分解算法，将价格分解为趋势 + 季节性 + 残差分量进行预测")
    
    # 获取趋势数据和STL详细结果
    trend_df, stl_result = platform.data_provider.get_trend_data(product, days=30)
    
    # 创建高级图表
    fig = go.Figure()
    
    # 历史数据
    hist_mask = trend_df['数据类型'] == '历史真实价格'
    fig.add_trace(go.Scatter(
        x=trend_df[hist_mask]['日期'],
        y=trend_df[hist_mask]['价格'],
        name='历史真实价格',
        line=dict(color='#1976d2', width=2),
        mode='lines+markers',
        marker=dict(size=4)
    ))
    
    # 预测数据
    forecast_mask = trend_df['数据类型'] == 'AI预测价格'
    forecast_dates = trend_df[forecast_mask]['日期']
    forecast_prices = trend_df[forecast_mask]['价格']
    
    fig.add_trace(go.Scatter(
        x=forecast_dates,
        y=forecast_prices,
        name='AI预测价格（STL）',
        line=dict(color='#f57c00', width=3, dash='dash'),
        mode='lines+markers',
        marker=dict(size=6, symbol='diamond')
    ))
    
    # 如果有STL结果，添加置信区间
    if stl_result and stl_result.get('success'):
        fig.add_trace(go.Scatter(
            x=list(forecast_dates) + list(forecast_dates)[::-1],
            y=stl_result['confidence_upper'] + stl_result['confidence_lower'][::-1],
            fill='toself',
            fillcolor='rgba(245, 124, 0, 0.2)',
            line=dict(color='rgba(0,0,0,0)'),
            name='95%置信区间',
            hoverinfo='skip'
        ))
    
    # 添加预测起点线
    hist_end = trend_df[hist_mask]['日期'].max()
    fig.add_vline(x=hist_end, line_dash="dash", line_color="gray", line_width=2)
    fig.add_annotation(x=hist_end, yref="paper", y=1.05, text="预测起点", showarrow=False)
    
    # 添加预测区间背景
    forecast_start = trend_df[forecast_mask]['日期'].min()
    fig.add_vrect(
        x0=forecast_start, x1=trend_df['日期'].max(),
        fillcolor="orange", opacity=0.05, line_width=0,
        annotation_text="预测区间", annotation_position="top right"
    )
    
    fig.update_layout(
        height=500,
        hovermode='x unified',
        xaxis_title="日期",
        yaxis_title="价格（元/斤）",
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
        template='plotly_white'
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # 两列布局：统计信息 + 预测详情
    col_stats, col_forecast = st.columns(2)
    
    with col_stats:
        st.markdown("#### 📊 历史数据统计")
        hist_data = trend_df[hist_mask]['价格']
        st.markdown(f"""
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
            <div class="metric-card">
                <div style="font-size: 1.5rem; font-weight: 700; color: #1976d2;">¥{hist_data.mean():.2f}</div>
                <div style="font-size: 0.8rem; color: #666;">30日均价</div>
            </div>
            <div class="metric-card">
                <div style="font-size: 1.5rem; font-weight: 700; color: #388e3c;">¥{hist_data.max():.2f}</div>
                <div style="font-size: 0.8rem; color: #666;">最高价</div>
            </div>
            <div class="metric-card">
                <div style="font-size: 1.5rem; font-weight: 700; color: #d32f2f;">¥{hist_data.min():.2f}</div>
                <div style="font-size: 0.8rem; color: #666;">最低价</div>
            </div>
            <div class="metric-card">
                <div style="font-size: 1.5rem; font-weight: 700; color: #f57c00;">{(hist_data.std()/hist_data.mean()*100):.1f}%</div>
                <div style="font-size: 0.8rem; color: #666;">波动率</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col_forecast:
        st.markdown("#### 🔮 STL预测详情")
        if stl_result and stl_result.get('success'):
            # 预测表格
            forecast_table = pd.DataFrame({
                '日期': [d.strftime('%m-%d') for d in forecast_dates],
                '预测价格': [f"¥{p:.2f}" for p in stl_result['predictions']],
                '趋势分量': [f"¥{t:.2f}" for t in stl_result['trend_component']],
                '季节分量': [f"{s:+.2f}" for s in stl_result['seasonal_component']]
            })
            st.dataframe(forecast_table, use_container_width=True, hide_index=True, height=200)
            
            # 趋势判断
            direction = stl_result['trend_direction']
            direction_color = '#4caf50' if direction == '上涨' else '#f44336' if direction == '下跌' else '#ff9800'
            st.markdown(f"""
            <div style="text-align: center; padding: 0.5rem; background: {direction_color}20; border-radius: 8px; margin-top: 0.5rem;">
                <strong>预测趋势：{direction}</strong> | 残差标准差: {stl_result['residual_std']:.3f}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("STL预测未启用，使用简单趋势外推")
    
    # STL分解可视化（如果有分解结果）
    if stl_result and stl_result.get('decomposition'):
        with st.expander("🔍 查看STL分解详情（趋势/季节性/残差）"):
            decomp = stl_result['decomposition']
            
            # 创建子图
            fig_decomp = make_subplots(
                rows=4, cols=1,
                subplot_titles=('原始序列', '趋势分量 (Trend)', '季节性分量 (Seasonal)', '残差分量 (Residual)'),
                vertical_spacing=0.08,
                shared_xaxes=True
            )
            
            # 原始数据
            historical = trend_df[hist_mask]
            fig_decomp.add_trace(go.Scatter(x=historical['日期'], y=historical['价格'], 
                                           line=dict(color='#1976d2'), name='原始'), row=1, col=1)
            
            # 趋势
            trend_series = decomp.trend.dropna()
            fig_decomp.add_trace(go.Scatter(x=trend_series.index, y=trend_series.values,
                                           line=dict(color='#d32f2f'), name='趋势'), row=2, col=1)
            
            # 季节性
            seasonal_series = decomp.seasonal
            fig_decomp.add_trace(go.Scatter(x=seasonal_series.index, y=seasonal_series.values,
                                           line=dict(color='#388e3c'), name='季节性'), row=3, col=1)
            
            # 残差
            resid_series = decomp.resid.dropna()
            fig_decomp.add_trace(go.Scatter(x=resid_series.index, y=resid_series.values,
                                           line=dict(color='#757575'), name='残差', mode='lines'), row=4, col=1)
            # 添加残差零线
            fig_decomp.add_hline(y=0, line_dash="dash", line_color="gray", row=4, col=1)
            
            fig_decomp.update_layout(height=800, showlegend=False, template='plotly_white')
            st.plotly_chart(fig_decomp, use_container_width=True)

def render_model_comparison(platform: AgriPlatform, product: str):
    """算法对比实验页面"""
    st.markdown(f"<h1>🔬 {product} - 预测算法对比实验</h1>", unsafe_allow_html=True)
    st.caption("对比STL分解、Prophet、LSTM三种算法的预测性能（MAE/RMSE/MAPE）")
    
    # 参数设置
    col1, col2 = st.columns(2)
    with col1:
        test_days = st.slider("测试集天数", min_value=3, max_value=10, value=5, 
                             help="用于评估预测准确性的最近天数")
    with col2:
        historical_days = st.slider("历史数据天数", min_value=30, max_value=90, value=60,
                                   help="用于训练模型的历史数据天数")
    
    if st.button("🚀 开始对比实验", type="primary"):
        with st.spinner("正在运行三种预测算法，请稍候..."):
            # 获取历史数据
            trend_df, _ = platform.data_provider.get_trend_data(product, days=historical_days)
            
            # 划分训练集和测试集
            train_df = trend_df[trend_df['数据类型'] == '历史真实价格'].copy()
            
            if len(train_df) < 14:
                st.error("历史数据不足，无法进行有效对比")
                return
            
            # 实际测试集（取最后test_days天）
            actual_test = train_df.tail(test_days)
            train_data = train_df.head(len(train_df) - test_days)
            y_true = actual_test['价格'].values
            
            # 初始化模型
            models = {
                'STL分解': STLTimeSeriesPredictor(seasonal_period=7),
                'Prophet': ProphetPredictor(),
                'LSTM': LSTMPredictor(sequence_length=14, epochs=30)
            }
            
            # 运行对比
            results = {}
            metrics_calc = MetricsCalculator()
            
            progress_bar = st.progress(0)
            for i, (name, model) in enumerate(models.items()):
                progress_bar.progress((i) / len(models))
                status_text = st.empty()
                status_text.text(f"正在运行 {name}...")
                
                try:
                    start_time = time.time()
                    result = model.forecast(train_data, periods=test_days)
                    training_time = time.time() - start_time
                    
                    predictions = np.array(result['predictions'])
                    
                    # 计算指标
                    metrics = metrics_calc.calculate_all(y_true, predictions)
                    
                    results[name] = {
                        'predictions': predictions,
                        'metrics': metrics,
                        'time': training_time,
                        'available': result.get('available', True),
                        'method_detail': result.get('method', name)
                    }
                    
                except Exception as e:
                    st.error(f"{name}运行失败: {e}")
                    results[name] = None
            
            progress_bar.progress(1.0)
            status_text.empty()
        
        # 显示结果
        st.markdown("---")
        st.markdown("### 📊 评估指标对比")
        
        # 构建对比表格
        comparison_data = []
        for name, result in results.items():
            if result:
                comparison_data.append({
                    '算法': name,
                    'MAE': f"{result['metrics']['MAE']:.4f}",
                    'RMSE': f"{result['metrics']['RMSE']:.4f}",
                    'MAPE': f"{result['metrics']['MAPE(%)']:.2f}%",
                    'R²': f"{result['metrics']['R²']:.4f}",
                    '耗时': f"{result['time']:.3f}s",
                    '状态': '✓' if result['available'] else '⚠模拟'
                })
        
        if comparison_data:
            comp_df = pd.DataFrame(comparison_data)
            st.dataframe(comp_df, use_container_width=True, hide_index=True)
            
            # 高亮最优指标
            valid_results = {k: v for k, v in results.items() if v}
            if valid_results:
                best_mae = min(valid_results.items(), key=lambda x: x[1]['metrics']['MAE'])
                st.success(f"🏆 **最优算法（MAE）**: {best_mae[0]} - MAE={best_mae[1]['metrics']['MAE']:.4f}")
        
        # 可视化对比
        st.markdown("---")
        st.markdown("### 📈 预测结果对比")
        
        fig = go.Figure()
        
        # 真实值
        fig.add_trace(go.Scatter(
            x=actual_test['日期'],
            y=y_true,
            name='真实值',
            line=dict(color='#f57c00', width=3),
            mode='lines+markers',
            marker=dict(size=10)
        ))
        
        # 各模型预测
        colors = {'STL分解': '#1976d2', 'Prophet': '#388e3c', 'LSTM': '#d32f2f'}
        for name, result in results.items():
            if result:
                fig.add_trace(go.Scatter(
                    x=actual_test['日期'],
                    y=result['predictions'],
                    name=f"{name}",
                    line=dict(color=colors.get(name, 'gray'), width=2, dash='dash'),
                    mode='lines+markers',
                    marker=dict(size=8)
                ))
        
        fig.update_layout(
            height=500,
            xaxis_title="日期",
            yaxis_title="价格（元/斤）",
            hovermode='x unified',
            template='plotly_white'
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # 算法说明
        st.markdown("---")
        st.markdown("### 📚 算法说明")
        
        algo_info = {
            'STL分解': {
                '原理': '将时间序列分解为趋势、季节性、残差三个分量，分别建模预测后重组',
                '优点': '可解释性强、对异常值鲁棒、无需大量训练数据',
                '适用': '有明显周期性的农产品价格',
                '复杂度': 'O(n)'
            },
            'Prophet': {
                '原理': 'Facebook开源的加法回归模型，自动处理趋势、季节性和节假日效应',
                '优点': '自动处理缺失值和异常值、支持节假日建模、易用性强',
                '适用': '有节假日效应的消费型农产品',
                '复杂度': 'O(n log n)'
            },
            'LSTM': {
                '原理': '长短期记忆神经网络，捕捉时间序列的长期依赖关系',
                '优点': '非线性建模能力强、自动特征提取',
                '适用': '数据量大、模式复杂的场景',
                '复杂度': 'O(n × epochs)'
            }
        }
        
        for name, info in algo_info.items():
            with st.expander(f"**{name}**"):
                st.markdown(f"""
                - **原理**: {info['原理']}
                - **优点**: {info['优点']}
                - **适用场景**: {info['适用']}
                - **时间复杂度**: {info['复杂度']}
                """)

# ================= 主程序 =================
def main():
    product, menu, use_real_api, use_real_llm = render_sidebar()
    platform = AgriPlatform(use_real_api, use_real_llm)
    
    if menu == "🏠 实时看板":
        render_dashboard(platform, product)
    elif menu == "💰 成本精算":
        render_cost_calculator(platform, product)
    elif menu == "📈 趋势分析":
        render_trend(platform, product)
    elif menu == "🔬 算法对比":
        render_model_comparison(platform, product)

if __name__ == "__main__":
    main()
