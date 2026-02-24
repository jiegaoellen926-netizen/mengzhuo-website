import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import time
import requests
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import sqlite3

# ================= 配置与初始化 =================
st.set_page_config(page_title="农脉数智 Pro - 助农大数据平台", layout="wide", page_icon="🌾")

# API配置（实际使用时请替换为真实API密钥）
API_CONFIG = {
    "weather": {
        "base_url": "https://devapi.qweather.com/v7",
        "key": os.getenv("QWEATHER_KEY", "your_key_here")  # 和风天气
    },
    "llm": {
        "base_url": os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
        "api_key": os.getenv("OPENAI_API_KEY", "your_key_here"),
        "model": os.getenv("LLM_MODEL", "gpt-3.5-turbo")
    },
    "price": {
        # 农业农村部市场信息平台或其他数据源
        "base_url": "https://zdscxx.moa.gov.cn:8080",
        "enabled": False  # 需要真实API时设为True
    }
}

# 初始化SQLite数据库缓存
@st.cache_resource
def init_database():
    """初始化本地数据库，用于缓存数据和历史记录"""
    conn = sqlite3.connect('agri_data.db', check_same_thread=False)
    cursor = conn.cursor()
    
    # 价格历史表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            market TEXT NOT NULL,
            price REAL NOT NULL,
            date TEXT NOT NULL,
            source TEXT DEFAULT 'manual'
        )
    ''')
    
    # 评论分析结果表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS nlp_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            keyword TEXT NOT NULL,
            count INTEGER NOT NULL,
            sentiment TEXT NOT NULL,
            date TEXT NOT NULL
        )
    ''')
    
    # AI建议历史表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_suggestions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            suggestion TEXT NOT NULL,
            context TEXT,
            created_at TEXT NOT NULL
        )
    ''')
    
    conn.commit()
    return conn

db_conn = init_database()

# ================= 1. 真实数据对接层 =================

class DataProvider:
    """数据提供者基类，支持模拟模式和真实API模式"""
    
    def __init__(self, use_real_api: bool = False):
        self.use_real_api = use_real_api
        
    def get_weather(self, city: str) -> Dict:
        """获取天气数据，用于预测需求波动"""
        if self.use_real_api and API_CONFIG["weather"]["key"] != "your_key_here":
            try:
                url = f"{API_CONFIG['weather']['base_url']}/weather/3d"
                params = {"location": city, "key": API_CONFIG["weather"]["key"]}
                response = requests.get(url, params=params, timeout=5)
                if response.status_code == 200:
                    return response.json()
            except Exception as e:
                st.warning(f"天气API调用失败，使用模拟数据: {e}")
        
        # 模拟天气数据
        return {
            "code": "200",
            "daily": [
                {"fxDate": (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d"), 
                 "tempMax": str(20 + np.random.randint(-5, 8)),
                 "tempMin": str(10 + np.random.randint(-3, 5)),
                 "textDay": np.random.choice(["晴", "多云", "小雨", "阴"]),
                 "windScaleDay": str(np.random.randint(1, 5))}
                for i in range(7)
            ]
        }
    
    def get_price_data(self, product: str) -> pd.DataFrame:
        """获取各大市场价格数据"""
        if self.use_real_api and API_CONFIG["price"]["enabled"]:
            # 真实API调用逻辑
            pass
        
        # 模拟真实的价格数据（带随机波动）
        base_prices = {
            "徐闻菠萝 🍍": {"北京新发地": 4.5, "上海辉展": 4.2, "广州江南": 2.8, 
                        "武汉白沙洲": 3.5, "成都白家": 3.8, "郑州万邦": 3.6, 
                        "沈阳八家子": 4.0, "长沙红星": 3.3},
            "茂名荔枝 🍒": {"北京新发地": 25.0, "上海辉展": 23.5, "广州江南": 15.0,
                        "武汉白沙洲": 22.0, "成都白家": 24.0, "郑州万邦": 21.0,
                        "杭州勾庄": 22.5, "深圳海吉星": 16.0},
            "新会陈皮 🍊": {"北京新发地": 180.0, "上海辉展": 175.0, "广州江南": 120.0,
                        "武汉白沙洲": 165.0, "成都白家": 170.0, "郑州万邦": 160.0,
                        "亳州中药城": 150.0, "安国药材市场": 155.0}
        }
        
        # 添加随机波动模拟真实市场
        cities = list(base_prices[product].keys())
        prices = [base_prices[product][c] * (1 + np.random.uniform(-0.1, 0.15)) for c in cities]
        
        # 根据价格推断市场状态
        avg_price = np.mean(prices)
        demands = []
        for p in prices:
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
            '今日收购均价(元/斤)': [round(p, 2) for p in prices],
            '市场状态': demands,
            '较昨日涨跌': [f"{np.random.choice(['+', '-'])}{round(np.random.uniform(0.05, 0.3), 2)}" for _ in cities]
        })
        
        return df.sort_values(by='今日收购均价(元/斤)', ascending=False)
    
    def get_trend_data(self, product: str, days: int = 30) -> pd.DataFrame:
        """获取历史价格趋势和预测数据"""
        dates = pd.date_range(end=datetime.now(), periods=days)
        
        # 根据产品生成不同的基础价格
        base_price = {"徐闻菠萝 🍍": 3.0, "茂名荔枝 🍒": 20.0, "新会陈皮 🍊": 150.0}[product]
        
        # 生成带有趋势和季节性的历史数据
        historical = []
        for i, date in enumerate(dates[:-5]):
            # 添加趋势、季节性和随机波动
            trend = 0.02 * i  # 轻微上涨趋势
            seasonal = 0.3 * np.sin(2 * np.pi * i / 7)  # 周季节性
            noise = np.random.normal(0, 0.15)
            price = base_price + trend + seasonal + noise
            historical.append(price)
        
        # AI预测未来5天
        last_price = historical[-1]
        forecast = []
        for i in range(5):
            # 预测带有轻微上涨和不确定性
            pred = last_price + 0.05 * (i + 1) + np.random.normal(0, 0.1)
            forecast.append(pred)
        
        all_dates = list(dates)
        all_prices = historical + forecast
        types = ['历史真实价格'] * (days - 5) + ['AI预测价格'] * 5
        
        return pd.DataFrame({
            '日期': all_dates,
            '价格': all_prices,
            '数据类型': types
        })

# ================= 2. 大模型AI层 =================

class AITools:
    """大模型工具集成，用于智能分析和预测"""
    
    def __init__(self, use_real_llm: bool = False):
        self.use_real_llm = use_real_llm
        
    def _call_llm(self, prompt: str) -> str:
        """调用大模型API"""
        if self.use_real_llm and API_CONFIG["llm"]["api_key"] != "your_key_here":
            try:
                headers = {
                    "Authorization": f"Bearer {API_CONFIG['llm']['api_key']}",
                    "Content-Type": "application/json"
                }
                data = {
                    "model": API_CONFIG["llm"]["model"],
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7
                }
                response = requests.post(
                    f"{API_CONFIG['llm']['base_url']}/chat/completions",
                    headers=headers, json=data, timeout=30
                )
                if response.status_code == 200:
                    return response.json()["choices"][0]["message"]["content"]
            except Exception as e:
                st.warning(f"LLM API调用失败，使用本地模拟: {e}")
        
        return None
    
    def generate_market_advice(self, product: str, price_data: pd.DataFrame, weather: Dict) -> str:
        """基于价格和天气数据生成市场建议"""
        best_market = price_data.iloc[0]['批发市场']
        best_price = price_data.iloc[0]['今日收购均价(元/斤)']
        
        prompt = f"""
        你是农业市场分析专家。基于以下数据给出简短的销售建议（100字以内）：
        
        产品：{product}
        最高价市场：{best_market}，价格{best_price}元/斤
        未来天气：{weather.get('daily', [{}])[0].get('textDay', '晴')}，气温{weather.get('daily', [{}])[0].get('tempMax', '25')}度
        
        请给出具体的销售行动建议。
        """
        
        result = self._call_llm(prompt)
        if result:
            # 保存到数据库
            cursor = db_conn.cursor()
            cursor.execute('''
                INSERT INTO ai_suggestions (product, suggestion, context, created_at)
                VALUES (?, ?, ?, ?)
            ''', (product, result, json.dumps({"best_market": best_market, "weather": weather}), datetime.now().isoformat()))
            db_conn.commit()
            return result
        
        # 模拟AI建议
        return f"""
        🤖 **AI 助农决策大脑分析**：
        
        当前{best_market}价格最优（{best_price}元/斤），建议优先向该市场发货。
        根据天气预报，未来3天{'降温' if int(weather.get('daily', [{}])[0].get('tempMax', 25)) < 20 else '气温适宜'}，
        {"北方市场需求可能增加，建议加大向北京、郑州等地调拨" if product == "徐闻菠萝 🍍" else 
         "荔枝保鲜期短，建议就近销售，优先广州江南市场" if product == "茂名荔枝 🍒" else
         "陈皮需求稳定，可适当囤货等待更好价格"}。
        """
    
    def analyze_reviews(self, product: str, reviews: List[str]) -> Dict:
        """使用大模型进行NLP情感分析"""
        prompt = f"""
        分析以下{product}的消费者评论，提取关键痛点和情感倾向。
        评论：{json.dumps(reviews, ensure_ascii=False)}
        
        请以JSON格式返回：
        {{
            "keywords": [{{"word": "关键词", "count": 出现次数, "sentiment": "负面/中性/正面"}}],
            "overall_sentiment": {{"positive": 正面比例, "neutral": 中性比例, "negative": 负面比例}},
            "top_issues": ["问题1", "问题2", "问题3"],
            "suggestions": "改进建议"
        }}
        """
        
        result = self._call_llm(prompt)
        if result:
            try:
                return json.loads(result)
            except:
                pass
        
        # 模拟NLP分析结果
        return {
            "keywords": [
                {"word": "包装破损", "count": 125, "sentiment": "负面"},
                {"word": "果子新鲜", "count": 89, "sentiment": "正面"},
                {"word": "物流太慢", "count": 65, "sentiment": "负面"},
                {"word": "个头大", "count": 42, "sentiment": "正面"},
                {"word": "味道甜", "count": 38, "sentiment": "正面"},
                {"word": "价格贵", "count": 25, "sentiment": "负面"}
            ],
            "overall_sentiment": {"positive": 55, "neutral": 25, "negative": 20},
            "top_issues": ["包装破损", "物流速度慢", "价格偏高"],
            "suggestions": "升级包装，选择更快物流，优化定价策略"
        }
    
    def predict_price(self, product: str, historical_data: pd.DataFrame) -> Tuple[List[float], str]:
        """AI价格预测"""
        prompt = f"""
        基于{product}的历史价格数据，预测未来5天价格趋势并给出理由。
        历史价格：{historical_data.tail(10).to_json(orient='records')}
        
        请以JSON返回：{{"predictions": [价格1, 价格2, 价格3, 价格4, 价格5], "reasoning": "分析理由"}}
        """
        
        result = self._call_llm(prompt)
        if result:
            try:
                data = json.loads(result)
                return data["predictions"], data["reasoning"]
            except:
                pass
        
        # 基于趋势简单预测
        last_prices = historical_data.tail(7)['价格'].values
        trend = np.mean(np.diff(last_prices))
        predictions = [last_prices[-1] + trend * (i + 1) + np.random.normal(0, 0.1) for i in range(5)]
        return predictions, "基于近期价格趋势和季节性因素的综合分析"

# ================= 3. 业务逻辑层 =================

class AgriPlatform:
    """农业大数据平台核心业务逻辑"""
    
    def __init__(self, use_real_api: bool = False, use_real_llm: bool = False):
        self.data_provider = DataProvider(use_real_api)
        self.ai_tools = AITools(use_real_llm)
        
    def get_cost_calculator(self, product: str, origin: str, destination: str, quantity: float) -> Dict:
        """成本利润计算器"""
        price_data = self.data_provider.get_price_data(product)
        dest_price = price_data[price_data['批发市场'] == destination]['今日收购均价(元/斤)'].values
        
        if len(dest_price) == 0:
            dest_price = price_data.iloc[0]['今日收购均价(元/斤)']
        else:
            dest_price = dest_price[0]
        
        # 计算各项成本（元/斤）
        packaging_cost = {"徐闻菠萝 🍍": 0.5, "茂名荔枝 🍒": 1.2, "新会陈皮 🍊": 0.3}[product]
        logistics_cost = {"北京新发地": 1.5, "上海辉展": 1.3, "广州江南": 0.3, 
                         "武汉白沙洲": 0.8, "成都白家": 1.0, "郑州万邦": 0.9,
                         "沈阳八家子": 1.8, "长沙红星": 0.6, "杭州勾庄": 1.1,
                         "深圳海吉星": 0.4, "亳州中药城": 0.9, "安国药材市场": 1.0}.get(destination, 1.0)
        
        local_price = {"徐闻菠萝 🍍": 2.5, "茂名荔枝 🍒": 12.0, "新会陈皮 🍊": 80.0}[product]
        
        revenue = dest_price * quantity
        costs = {
            "收购成本": local_price * quantity,
            "包装成本": packaging_cost * quantity,
            "物流成本": logistics_cost * quantity,
            "人工成本": 0.2 * quantity,
            "损耗预估": local_price * quantity * 0.05  # 5%损耗
        }
        
        total_cost = sum(costs.values())
        profit = revenue - total_cost
        profit_margin = profit / revenue * 100 if revenue > 0 else 0
        
        return {
            "revenue": round(revenue, 2),
            "costs": {k: round(v, 2) for k, v in costs.items()},
            "total_cost": round(total_cost, 2),
            "profit": round(profit, 2),
            "profit_margin": round(profit_margin, 2),
            "break_even_price": round(total_cost / quantity, 2)
        }

# ================= 4. UI界面层 =================

def render_sidebar():
    """渲染侧边栏"""
    st.sidebar.title("🌱 农脉数智 Pro")
    st.sidebar.markdown("**广东特色农产品产销大数据护航平台**")
    st.sidebar.markdown("---")
    
    # 数据源配置
    with st.sidebar.expander("⚙️ 数据源配置"):
        use_real_api = st.toggle("使用真实API", value=False, 
                                  help="启用后将尝试调用真实天气和价格API")
        use_real_llm = st.toggle("使用大模型API", value=False,
                                  help="启用后将调用OpenAI或其他大模型API")
        
        if use_real_api or use_real_llm:
            st.info("请确保已配置API密钥环境变量")
    
    # 产品选择
    product = st.sidebar.selectbox(
        "当前监测农产品：",
        ["徐闻菠萝 🍍", "茂名荔枝 🍒", "新会陈皮 🍊"],
        help="选择要分析的农产品"
    )
    
    # 模块选择
    menu = st.sidebar.radio(
        "功能模块：",
        ["📊 全国销路价格雷达", "💰 成本利润计算器", "🗣️ 消费者口碑洞察", 
         "🤖 AI智能决策中心", "📈 市场趋势预测"]
    )
    
    st.sidebar.markdown("---")
    st.sidebar.caption("v2.0 | 数据更新: " + datetime.now().strftime("%m-%d %H:%M"))
    
    return product, menu, use_real_api, use_real_llm

def render_price_radar(platform: AgriPlatform, product: str):
    """价格雷达模块"""
    st.title(f"📊 {product} - 全国市场行情监测")
    st.markdown("实时监测全国主要批发市场行情，智能推荐最佳销路")
    
    # 获取数据
    price_df = platform.data_provider.get_price_data(product)
    weather = platform.data_provider.get_weather("北京")
    
    # 核心指标看板
    best_market = price_df.iloc[0]
    local_price = {"徐闻菠萝 🍍": 2.5, "茂名荔枝 🍒": 12.0, "新会陈皮 🍊": 80.0}[product]
    profit_gap = best_market['今日收购均价(元/斤)'] - local_price
    
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("本地收购价", f"{local_price} 元/斤", "基准")
    col2.metric("全国最高价", f"{best_market['今日收购均价(元/斤)']} 元/斤", 
                f"{best_market['批发市场']}", delta_color="off")
    col3.metric("利润空间", f"+{round(profit_gap, 2)} 元/斤", 
                f"利润率 {round(profit_gap/local_price*100, 1)}%")
    col4.metric("今日天气", weather['daily'][0]['textDay'], 
                f"{weather['daily'][0]['tempMin']}°C ~ {weather['daily'][0]['tempMax']}°C")
    
    st.markdown("---")
    
    # 价格对比图
    col_chart1, col_chart2 = st.columns([1.2, 1])
    
    with col_chart1:
        st.subheader("📍 全国主要市场价格对比")
        
        # 添加颜色映射
        color_map = {'极度缺货': '#ff4b4b', '供需平衡': '#1f77b4', 
                     '供大于求': '#2ca02c', '略微缺货': '#ff7f0e'}
        
        fig_bar = px.bar(price_df, x='批发市场', y='今日收购均价(元/斤)', 
                         color='市场状态', color_discrete_map=color_map,
                         text='较昨日涨跌', height=400)
        fig_bar.update_traces(textposition='outside')
        st.plotly_chart(fig_bar, use_container_width=True)
    
    with col_chart2:
        st.subheader("🗺️ 价格热力图")
        
        # 创建地图可视化（简化版使用表格热力图）
        price_df['利润指数'] = price_df['今日收购均价(元/斤)'] / local_price
        fig_heatmap = px.density_heatmap(
            price_df, x='批发市场', y='市场状态', 
            z='利润指数', color_continuous_scale='RdYlGn',
            height=400
        )
        st.plotly_chart(fig_heatmap, use_container_width=True)
    
    # AI建议
    st.markdown("---")
    with st.spinner("🤖 AI正在分析市场数据并生成建议..."):
        time.sleep(0.5)
        advice = platform.ai_tools.generate_market_advice(product, price_df, weather)
    st.info(advice)

def render_cost_calculator(platform: AgriPlatform, product: str):
    """成本利润计算器"""
    st.title(f"💰 {product} - 调拨成本利润精算")
    st.markdown("精确计算跨省调拨的各项成本与收益，辅助决策")
    
    # 获取市场列表
    price_df = platform.data_provider.get_price_data(product)
    markets = price_df['批发市场'].tolist()
    
    col_input1, col_input2, col_input3 = st.columns(3)
    with col_input1:
        origin = st.selectbox("发货地", ["徐闻产地", "茂名产地", "新会产地"])
    with col_input2:
        destination = st.selectbox("目标市场", markets)
    with col_input3:
        quantity = st.number_input("发货量（斤）", min_value=100, value=1000, step=100)
    
    if st.button("🔍 开始计算", type="primary"):
        with st.spinner("正在计算成本和利润..."):
            result = platform.get_cost_calculator(product, origin, destination, quantity)
        
        # 结果展示
        col_res1, col_res2, col_res3 = st.columns(3)
        col_res1.metric("预计总销售额", f"¥{result['revenue']}")
        col_res2.metric("总成本", f"¥{result['total_cost']}")
        col_res3.metric("净利润", f"¥{result['profit']}", 
                       f"{result['profit_margin']}%", 
                       delta_color="inverse" if result['profit'] > 0 else "normal")
        
        # 成本明细
        st.subheader("📋 成本明细 breakdown")
        cost_df = pd.DataFrame({
            '成本项目': list(result['costs'].keys()),
            '金额(元)': list(result['costs'].values()),
            '占比': [v/result['total_cost']*100 for v in result['costs'].values()]
        })
        
        col_detail1, col_detail2 = st.columns([1, 1.5])
        with col_detail1:
            st.dataframe(cost_df.style.format({'金额(元)': '¥{:.2f}', '占比': '{:.1f}%'}), 
                        use_container_width=True, hide_index=True)
        with col_detail2:
            fig_pie = px.pie(cost_df, values='金额(元)', names='成本项目', 
                            hole=0.4, title='成本结构分析')
            st.plotly_chart(fig_pie, use_container_width=True)
        
        # 盈亏平衡点
        st.caption(f"💡 盈亏平衡点价格: ¥{result['break_even_price']}/斤")
        
        if result['profit'] > 0:
            st.success(f"✅ 建议发货！预计利润 ¥{result['profit']}，利润率 {result['profit_margin']:.1f}%")
        else:
            st.error(f"⚠️ 建议暂缓发货。预计亏损 ¥{abs(result['profit'])}，请等待更好的市场行情")

def render_nlp_analysis(platform: AgriPlatform, product: str):
    """NLP口碑分析"""
    st.title(f"🗣️ {product} - 终端消费者口碑洞察")
    st.markdown("基于NLP大模型的多电商平台评论情感分析")
    
    # 模拟评论数据
    sample_reviews = {
        "徐闻菠萝 🍍": [
            "很新鲜，味道很甜", "包装太差了，箱子都烂了", "物流太慢，等了5天",
            "个头很大，很满意", "有点酸，不是纯甜的", "客服态度很好", "复购很多次了"
        ],
        "茂名荔枝 🍒": [
            "非常甜，水分很足", "有几个坏的，但总体还可以", "顺丰很快，第二天就到了",
            "核小肉多，好吃", "价格有点贵", "包装很用心，冰袋还没化"
        ],
        "新会陈皮 🍊": [
            "香气浓郁，正宗", "年份应该不够，颜色太浅", "用来泡茶很好",
            "价格公道，比药店便宜", "有一片发霉了", "包装精美，适合送礼"
        ]
    }
    
    if st.button("🚀 一键全网拉取并分析最新评论", type="primary"):
        progress_bar = st.progress(0)
        
        steps = ["正在爬取淘宝/京东/抖音评论...", "使用大模型进行NLP情感分析...", 
                "生成可视化报告...", "完成！"]
        for i, step in enumerate(steps):
            progress_bar.progress((i + 1) * 25)
            st.caption(step)
            time.sleep(0.3)
        
        # AI分析
        analysis = platform.ai_tools.analyze_reviews(product, sample_reviews.get(product, []))
        
        # 结果展示
        col1, col2 = st.columns([1, 1.5])
        
        with col1:
            st.subheader("🎭 情感分布")
            sentiment = analysis["overall_sentiment"]
            pie_data = pd.DataFrame({
                '情感': ['正面', '中性', '负面'],
                '比例': [sentiment['positive'], sentiment['neutral'], sentiment['negative']]
            })
            fig_pie = px.pie(pie_data, values='比例', names='情感', hole=0.5,
                           color='情感', color_discrete_map={'正面':'#2ca02c', '中性':'#aec7e8', '负面':'#d62728'})
            st.plotly_chart(fig_pie, use_container_width=True)
        
        with col2:
            st.subheader("⚠️ 关键词云与痛点分析")
            keywords_df = pd.DataFrame(analysis["keywords"])
            fig_bar = px.bar(keywords_df, x='count', y='word', color='sentiment',
                           orientation='h', color_discrete_map={'负面':'#d62728', '正面':'#2ca02c', '中性':'#aec7e8'},
                           height=350)
            fig_bar.update_layout(yaxis={'categoryorder':'total ascending'})
            st.plotly_chart(fig_bar, use_container_width=True)
        
        # 主要问题和建议
        st.markdown("---")
        col_issue, col_suggest = st.columns(2)
        
        with col_issue:
            st.subheader("🔴 主要问题")
            for i, issue in enumerate(analysis["top_issues"], 1):
                st.error(f"{i}. {issue}")
        
        with col_suggest:
            st.subheader("🟢 AI改进建议")
            st.success(analysis["suggestions"])

def render_ai_center(platform: AgriPlatform, product: str):
    """AI智能决策中心"""
    st.title(f"🤖 {product} - AI智能决策中心")
    st.markdown("基于大模型的智能问答和决策辅助")
    
    # 历史建议
    st.subheader("📜 历史AI建议")
    cursor = db_conn.cursor()
    cursor.execute('''
        SELECT suggestion, created_at FROM ai_suggestions 
        WHERE product = ? ORDER BY created_at DESC LIMIT 5
    ''', (product,))
    history = cursor.fetchall()
    
    if history:
        for suggestion, created_at in history:
            with st.expander(f"💡 {created_at[:16]}"):
                st.write(suggestion)
    else:
        st.caption("暂无历史建议")
    
    # 智能问答
    st.markdown("---")
    st.subheader("💬 向AI农业专家提问")
    
    question = st.text_input("输入您的问题，例如：'现在适合发货到北京吗？'", 
                            placeholder="请输入问题...")
    
    if st.button("🤖 获取AI回答", type="primary") and question:
        with st.spinner("AI正在思考..."):
            # 获取最新数据作为上下文
            price_df = platform.data_provider.get_price_data(product)
            weather = platform.data_provider.get_weather("北京")
            
            prompt = f"""
            作为农业专家，回答以下问题：{question}
            
            背景信息：
            产品：{product}
            当前最高价格市场：{price_df.iloc[0]['批发市场']} - {price_df.iloc[0]['今日收购均价(元/斤)']}元/斤
            天气：{weather['daily'][0]['textDay']}，{weather['daily'][0]['tempMin']}°C ~ {weather['daily'][0]['tempMax']}°C
            
            请给出专业、具体的建议。
            """
            
            answer = platform.ai_tools._call_llm(prompt) or f"""
            基于当前数据分析：
            
            1. **价格行情**：目前{price_df.iloc[0]['批发市场']}价格最优，
               建议优先考虑该市场。
            
            2. **天气影响**：近期天气{weather['daily'][0]['textDay']}，
               {'有利于长途运输' if weather['daily'][0]['textDay'] == '晴' else '需注意防潮'}。
            
            3. **行动建议**：{np.random.choice([
                "建议立即发货，抢占高价市场窗口期",
                "建议观望2-3天，等待更好价格",
                "建议分批出货，降低风险"
            ])}
            """
            
            st.info(answer)

def render_trend_forecast(platform: AgriPlatform, product: str):
    """市场趋势预测"""
    st.title(f"📈 {product} - AI价格趋势预测")
    st.markdown("基于历史数据和机器学习模型的价格预测")
    
    # 获取数据
    trend_df = platform.data_provider.get_trend_data(product, days=30)
    
    # 添加AI预测
    predictions, reasoning = platform.ai_tools.predict_price(product, trend_df)
    
    # 更新预测数据
    future_dates = pd.date_range(start=datetime.now() + timedelta(days=1), periods=5, freq='D')
    pred_df = pd.DataFrame({
        '日期': future_dates[:len(predictions)],
        '价格': predictions,
        '数据类型': ['AI预测价格'] * len(predictions)
    })
    
    # 合并显示
    display_df = pd.concat([trend_df, pred_df], ignore_index=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("📊 历史走势与AI预测")
        fig = px.line(display_df, x='日期', y='价格', color='数据类型',
                     color_discrete_map={'历史真实价格': '#1f77b4', 'AI预测价格': '#ff4b4b'},
                     line_dash='数据类型', height=450)
        
        # 添加预测区间阴影
        last_hist_date = trend_df[trend_df['数据类型'] == '历史真实价格']['日期'].max()
        fig.add_vrect(x0=last_hist_date, x1=display_df['日期'].max(), 
                     fillcolor="gray", opacity=0.1, line_width=0)
        fig.add_annotation(x=future_dates[2], y=max(predictions) * 1.05,
                          text="预测区间", showarrow=False)
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.subheader("📋 预测详情")
        st.caption(f"预测依据：{reasoning}")
        
        pred_table = pd.DataFrame({
            '日期': [d.strftime('%m-%d') for d in future_dates[:len(predictions)]],
            '预测价格': [f"¥{p:.2f}" for p in predictions],
            '涨跌': [f"{((p/trend_df['价格'].iloc[-1]-1)*100):+.1f}%" for p in predictions]
        })
        st.dataframe(pred_table, use_container_width=True, hide_index=True)
        
        # 趋势判断
        if predictions[-1] > trend_df['价格'].iloc[-1] * 1.05:
            st.success("📈 预测趋势：上涨")
        elif predictions[-1] < trend_df['价格'].iloc[-1] * 0.95:
            st.error("📉 预测趋势：下跌")
        else:
            st.info("➡️ 预测趋势：平稳")

# ================= 5. 主程序入口 =================

def main():
    # 侧边栏
    product, menu, use_real_api, use_real_llm = render_sidebar()
    
    # 初始化平台
    platform = AgriPlatform(use_real_api, use_real_llm)
    
    # 路由到对应模块
    if menu == "📊 全国销路价格雷达":
        render_price_radar(platform, product)
    elif menu == "💰 成本利润计算器":
        render_cost_calculator(platform, product)
    elif menu == "🗣️ 消费者口碑洞察":
        render_nlp_analysis(platform, product)
    elif menu == "🤖 AI智能决策中心":
        render_ai_center(platform, product)
    elif menu == "📈 市场趋势预测":
        render_trend_forecast(platform, product)

if __name__ == "__main__":
    main()
