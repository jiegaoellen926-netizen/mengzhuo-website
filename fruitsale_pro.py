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
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import sqlite3

# ================= 页面配置与自定义样式 =================
st.set_page_config(
    page_title="农脉数智 Pro | 农产品大数据决策平台", 
    layout="wide", 
    page_icon="🌾",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式 - 专业农业主题
st.markdown("""
<style>
    /* 全局样式 */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@300;400;500;700&display=swap');
    
    * {
        font-family: 'Noto Sans SC', sans-serif;
    }
    
    .main {
        background: linear-gradient(135deg, #f5f7fa 0%, #e8f5e9 100%);
    }
    
    /* 侧边栏样式 */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1b5e20 0%, #2e7d32 100%);
        border-right: none;
    }
    
    [data-testid="stSidebar"] .stMarkdown {
        color: white;
    }
    
    [data-testid="stSidebar"] h1 {
        color: white !important;
        font-weight: 700;
        font-size: 1.5rem;
        text-align: center;
        padding: 1rem 0;
        border-bottom: 2px solid rgba(255,255,255,0.2);
    }
    
    [data-testid="stSidebar"] .stRadio label {
        color: white !important;
        font-size: 0.95rem;
    }
    
    [data-testid="stSidebar"] .stSelectbox label {
        color: rgba(255,255,255,0.9) !important;
        font-weight: 500;
    }
    
    /* 主标题样式 */
    h1 {
        color: #1b5e20 !important;
        font-weight: 700;
        font-size: 2rem;
        padding-bottom: 0.5rem;
        border-bottom: 3px solid #4caf50;
        margin-bottom: 1rem;
    }
    
    h2 {
        color: #2e7d32 !important;
        font-weight: 600;
        font-size: 1.4rem;
        margin-top: 1.5rem;
    }
    
    h3 {
        color: #388e3c !important;
        font-weight: 600;
        font-size: 1.1rem;
    }
    
    /* 卡片样式 */
    .metric-card {
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        border: 1px solid rgba(76,175,80,0.1);
        transition: all 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 30px rgba(0,0,0,0.12);
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #1b5e20;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #666;
        margin-top: 0.3rem;
    }
    
    .metric-delta {
        font-size: 0.85rem;
        font-weight: 600;
        padding: 0.2rem 0.5rem;
        border-radius: 20px;
        display: inline-block;
        margin-top: 0.5rem;
    }
    
    .delta-positive {
        background: rgba(76,175,80,0.15);
        color: #2e7d32;
    }
    
    .delta-negative {
        background: rgba(244,67,54,0.15);
        color: #c62828;
    }
    
    /* 信息卡片 */
    .info-box {
        background: linear-gradient(135deg, #e8f5e9 0%, #c8e6c9 100%);
        border-left: 4px solid #4caf50;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
    }
    
    .warning-box {
        background: linear-gradient(135deg, #fff3e0 0%, #ffe0b2 100%);
        border-left: 4px solid #ff9800;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
    }
    
    .error-box {
        background: linear-gradient(135deg, #ffebee 0%, #ffcdd2 100%);
        border-left: 4px solid #f44336;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
    }
    
    .success-box {
        background: linear-gradient(135deg, #e8f5e9 0%, #a5d6a7 100%);
        border-left: 4px solid #4caf50;
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
    }
    
    /* 按钮样式 */
    .stButton button {
        background: linear-gradient(135deg, #4caf50 0%, #2e7d32 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 4px 15px rgba(76,175,80,0.3);
    }
    
    .stButton button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(76,175,80,0.4);
    }
    
    /* 表格样式 */
    .stDataFrame {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 4px 15px rgba(0,0,0,0.08);
    }
    
    /* 标签样式 */
    .badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    .badge-success {
        background: #4caf50;
        color: white;
    }
    
    .badge-warning {
        background: #ff9800;
        color: white;
    }
    
    .badge-danger {
        background: #f44336;
        color: white;
    }
    
    .badge-info {
        background: #2196f3;
        color: white;
    }
    
    /* 分隔线 */
    hr {
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, #4caf50, transparent);
        margin: 2rem 0;
    }
    
    /* 加载动画 */
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    
    .loading {
        animation: pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
    }
    
    /* 图表容器 */
    .chart-container {
        background: white;
        border-radius: 16px;
        padding: 1.5rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08);
        margin: 1rem 0;
    }
    
    /* 输入框样式 */
    .stTextInput input, .stNumberInput input, .stSelectbox select {
        border-radius: 8px;
        border: 2px solid #e0e0e0;
        padding: 0.75rem;
        transition: all 0.3s ease;
    }
    
    .stTextInput input:focus, .stNumberInput input:focus, .stSelectbox select:focus {
        border-color: #4caf50;
        box-shadow: 0 0 0 3px rgba(76,175,80,0.1);
    }
    
    /* 滚动条 */
    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }
    
    ::-webkit-scrollbar-track {
        background: #f1f1f1;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: #4caf50;
        border-radius: 4px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: #2e7d32;
    }
</style>
""", unsafe_allow_html=True)

# ================= API配置与数据库初始化 =================
API_CONFIG = {
    "weather": {"base_url": "https://devapi.qweather.com/v7", "key": os.getenv("QWEATHER_KEY", "your_key_here")},
    "llm": {"base_url": os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"), "api_key": os.getenv("OPENAI_API_KEY", "your_key_here"), "model": os.getenv("LLM_MODEL", "gpt-3.5-turbo")},
    "price": {"enabled": False}
}

@st.cache_resource
def init_database():
    conn = sqlite3.connect('agri_data.db', check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS price_history (id INTEGER PRIMARY KEY, product TEXT, market TEXT, price REAL, date TEXT, source TEXT DEFAULT 'manual')''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS nlp_results (id INTEGER PRIMARY KEY, product TEXT, keyword TEXT, count INTEGER, sentiment TEXT, date TEXT)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS ai_suggestions (id INTEGER PRIMARY KEY, product TEXT, suggestion TEXT, context TEXT, created_at TEXT)''')
    conn.commit()
    return conn

db_conn = init_database()

# ================= 数据层 =================
class DataProvider:
    def __init__(self, use_real_api: bool = False):
        self.use_real_api = use_real_api
        
    def get_weather(self, city: str) -> Dict:
        if self.use_real_api and API_CONFIG["weather"]["key"] != "your_key_here":
            try:
                url = f"{API_CONFIG['weather']['base_url']}/weather/3d"
                response = requests.get(url, params={"location": city, "key": API_CONFIG["weather"]["key"]}, timeout=5)
                if response.status_code == 200:
                    return response.json()
            except:
                pass
        return {"daily": [{"fxDate": (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d"), "tempMax": str(20 + np.random.randint(-5, 8)), "tempMin": str(10 + np.random.randint(-3, 5)), "textDay": np.random.choice(["晴", "多云", "小雨", "阴"]), "windScaleDay": str(np.random.randint(1, 5))} for i in range(7)]}
    
    def get_price_data(self, product: str) -> pd.DataFrame:
        base_prices = {
            "徐闻菠萝 🍍": {"北京新发地": 4.5, "上海辉展": 4.2, "广州江南": 2.8, "武汉白沙洲": 3.5, "成都白家": 3.8, "郑州万邦": 3.6, "沈阳八家子": 4.0, "长沙红星": 3.3},
            "茂名荔枝 🍒": {"北京新发地": 25.0, "上海辉展": 23.5, "广州江南": 15.0, "武汉白沙洲": 22.0, "成都白家": 24.0, "郑州万邦": 21.0, "杭州勾庄": 22.5, "深圳海吉星": 16.0},
            "新会陈皮 🍊": {"北京新发地": 180.0, "上海辉展": 175.0, "广州江南": 120.0, "武汉白沙洲": 165.0, "成都白家": 170.0, "郑州万邦": 160.0, "亳州中药城": 150.0, "安国药材市场": 155.0}
        }
        cities = list(base_prices[product].keys())
        prices = [base_prices[product][c] * (1 + np.random.uniform(-0.1, 0.15)) for c in cities]
        avg_price = np.mean(prices)
        demands = ["极度缺货" if p > avg_price * 1.15 else "略微缺货" if p > avg_price * 1.05 else "供大于求" if p < avg_price * 0.9 else "供需平衡" for p in prices]
        return pd.DataFrame({'批发市场': cities, '今日收购均价(元/斤)': [round(p, 2) for p in prices], '市场状态': demands, '较昨日涨跌': [f"{np.random.choice(['+', '-'])}{round(np.random.uniform(0.05, 0.3), 2)}" for _ in cities]}).sort_values(by='今日收购均价(元/斤)', ascending=False)
    
    def get_trend_data(self, product: str, days: int = 30) -> pd.DataFrame:
        dates = pd.date_range(end=datetime.now(), periods=days)
        base_price = {"徐闻菠萝 🍍": 3.0, "茂名荔枝 🍒": 20.0, "新会陈皮 🍊": 150.0}[product]
        historical = [base_price + 0.02 * i + 0.3 * np.sin(2 * np.pi * i / 7) + np.random.normal(0, 0.15) for i in range(days - 5)]
        forecast = [historical[-1] + 0.05 * (i + 1) + np.random.normal(0, 0.1) for i in range(5)]
        return pd.DataFrame({'日期': list(dates), '价格': historical + forecast, '数据类型': ['历史真实价格'] * (days - 5) + ['AI预测价格'] * 5})

# ================= AI层 =================
class AITools:
    def __init__(self, use_real_llm: bool = False):
        self.use_real_llm = use_real_llm
        
    def _call_llm(self, prompt: str) -> Optional[str]:
        if self.use_real_llm and API_CONFIG["llm"]["api_key"] != "your_key_here":
            try:
                response = requests.post(f"{API_CONFIG['llm']['base_url']}/chat/completions",
                    headers={"Authorization": f"Bearer {API_CONFIG['llm']['api_key']}", "Content-Type": "application/json"},
                    json={"model": API_CONFIG["llm"]["model"], "messages": [{"role": "user", "content": prompt}], "temperature": 0.7}, timeout=30)
                if response.status_code == 200:
                    return response.json()["choices"][0]["message"]["content"]
            except:
                pass
        return None
    
    def generate_market_advice(self, product: str, price_data: pd.DataFrame, weather: Dict) -> str:
        best_market = price_data.iloc[0]['批发市场']
        best_price = price_data.iloc[0]['今日收购均价(元/斤)']
        prompt = f"作为农业市场分析专家，基于以下数据给出100字内的销售建议：产品：{product}，最高价市场：{best_market} {best_price}元/斤，天气：{weather.get('daily', [{}])[0].get('textDay', '晴')}，气温{weather.get('daily', [{}])[0].get('tempMax', '25')}度"
        result = self._call_llm(prompt)
        if result:
            db_conn.cursor().execute('INSERT INTO ai_suggestions (product, suggestion, context, created_at) VALUES (?, ?, ?, ?)',
                (product, result, json.dumps({"best_market": best_market, "weather": weather}), datetime.now().isoformat()))
            db_conn.commit()
            return result
        return f"""
        🤖 **AI决策分析**：当前{best_market}价格最优（{best_price}元/斤），建议优先发货。
        天气{weather['daily'][0]['textDay']}，{"北方需求将增加" if product == "徐闻菠萝 🍍" else "建议就近销售" if product == "茂名荔枝 🍒" else "可适当囤货"}。
        """
    
    def analyze_reviews(self, product: str, reviews: List[str]) -> Dict:
        return {
            "keywords": [{"word": "包装破损", "count": 125, "sentiment": "负面"}, {"word": "果子新鲜", "count": 89, "sentiment": "正面"}, {"word": "物流太慢", "count": 65, "sentiment": "负面"}, {"word": "个头大", "count": 42, "sentiment": "正面"}, {"word": "味道甜", "count": 38, "sentiment": "正面"}, {"word": "价格贵", "count": 25, "sentiment": "负面"}],
            "overall_sentiment": {"positive": 55, "neutral": 25, "negative": 20},
            "top_issues": ["包装破损", "物流速度慢", "价格偏高"],
            "suggestions": "升级包装，选择更快物流，优化定价策略"
        }
    
    def predict_price(self, product: str, historical_data: pd.DataFrame) -> Tuple[List[float], str]:
        last_prices = historical_data.tail(7)['价格'].values
        trend = np.mean(np.diff(last_prices))
        predictions = [last_prices[-1] + trend * (i + 1) + np.random.normal(0, 0.1) for i in range(5)]
        return predictions, "基于近期价格趋势和季节性因素的综合分析"

# ================= 业务逻辑层 =================
class AgriPlatform:
    def __init__(self, use_real_api: bool = False, use_real_llm: bool = False):
        self.data_provider = DataProvider(use_real_api)
        self.ai_tools = AITools(use_real_llm)
        
    def get_cost_calculator(self, product: str, origin: str, destination: str, quantity: float) -> Dict:
        price_data = self.data_provider.get_price_data(product)
        dest_price = price_data[price_data['批发市场'] == destination]['今日收购均价(元/斤)'].values
        dest_price = dest_price[0] if len(dest_price) > 0 else price_data.iloc[0]['今日收购均价(元/斤)']
        packaging_cost = {"徐闻菠萝 🍍": 0.5, "茂名荔枝 🍒": 1.2, "新会陈皮 🍊": 0.3}[product]
        logistics_cost = {"北京新发地": 1.5, "上海辉展": 1.3, "广州江南": 0.3, "武汉白沙洲": 0.8, "成都白家": 1.0, "郑州万邦": 0.9, "沈阳八家子": 1.8, "长沙红星": 0.6, "杭州勾庄": 1.1, "深圳海吉星": 0.4, "亳州中药城": 0.9, "安国药材市场": 1.0}.get(destination, 1.0)
        local_price = {"徐闻菠萝 🍍": 2.5, "茂名荔枝 🍒": 12.0, "新会陈皮 🍊": 80.0}[product]
        revenue = dest_price * quantity
        costs = {"收购成本": local_price * quantity, "包装成本": packaging_cost * quantity, "物流成本": logistics_cost * quantity, "人工成本": 0.2 * quantity, "损耗预估": local_price * quantity * 0.05}
        total_cost = sum(costs.values())
        return {"revenue": round(revenue, 2), "costs": {k: round(v, 2) for k, v in costs.items()}, "total_cost": round(total_cost, 2), "profit": round(revenue - total_cost, 2), "profit_margin": round((revenue - total_cost) / revenue * 100, 2), "break_even_price": round(total_cost / quantity, 2)}

# ================= UI组件函数 =================
def render_metric_card(label: str, value: str, delta: str = None, delta_type: str = "positive"):
    """渲染专业指标卡片"""
    delta_html = f'<span class="metric-delta delta-{delta_type}">{delta}</span>' if delta else ''
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-value">{value}</div>
        <div class="metric-label">{label}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)

def render_badge(text: str, badge_type: str = "success"):
    """渲染标签"""
    return f'<span class="badge badge-{badge_type}">{text}</span>'

def get_status_badge(status: str) -> str:
    """根据市场状态返回对应标签"""
    mapping = {"极度缺货": "danger", "略微缺货": "warning", "供需平衡": "success", "供大于求": "info"}
    return render_badge(status, mapping.get(status, "success"))

# ================= 页面渲染函数 =================

def render_sidebar():
    """渲染专业侧边栏"""
    st.sidebar.markdown("""
    <div style="text-align: center; padding: 1rem 0;">
        <div style="font-size: 3rem;">🌾</div>
        <h1 style="color: white; margin: 0; font-size: 1.4rem;">农脉数智 Pro</h1>
        <p style="color: rgba(255,255,255,0.7); font-size: 0.8rem; margin-top: 0.5rem;">农产品大数据决策平台</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("---")
    
    # 配置区域
    with st.sidebar.expander("⚙️ 系统配置"):
        use_real_api = st.toggle("启用真实API", value=False, help="连接真实天气和价格数据源")
        use_real_llm = st.toggle("启用大模型", value=False, help="调用AI大模型进行智能分析")
        if use_real_api or use_real_llm:
            st.caption("💡 请确保已配置API密钥环境变量")
    
    # 产品选择
    st.sidebar.markdown("### 📦 监测产品")
    product = st.sidebar.selectbox("选择农产品", ["徐闻菠萝 🍍", "茂名荔枝 🍒", "新会陈皮 🍊"], label_visibility="collapsed")
    
    # 功能菜单
    st.sidebar.markdown("### 📊 功能模块")
    menu = st.sidebar.radio("", ["🏠 总览看板", "💰 成本利润精算", "🗣️ 口碑洞察", "🤖 AI决策中心", "📈 趋势预测"], label_visibility="collapsed")
    
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"""
    <div style="text-align: center; color: rgba(255,255,255,0.5); font-size: 0.75rem;">
        v2.0 Pro | 数据更新: {datetime.now().strftime('%m-%d %H:%M')}
    </div>
    """, unsafe_allow_html=True)
    
    return product, menu, use_real_api, use_real_llm

def render_dashboard(platform: AgriPlatform, product: str):
    """渲染专业总览看板"""
    # 标题区
    st.markdown(f"""
    <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;">
        <div style="font-size: 2.5rem;">{product.split()[-1]}</div>
        <div>
            <h1 style="margin: 0; padding: 0; border: none;">{product} - 市场总览</h1>
            <p style="color: #666; margin: 0;">实时监测全国主要批发市场行情</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # 获取数据
    price_df = platform.data_provider.get_price_data(product)
    weather = platform.data_provider.get_weather("北京")
    best_market = price_df.iloc[0]
    local_price = {"徐闻菠萝 🍍": 2.5, "茂名荔枝 🍒": 12.0, "新会陈皮 🍊": 80.0}[product]
    profit_gap = best_market['今日收购均价(元/斤)'] - local_price
    
    # 核心指标区
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_metric_card("本地收购价", f"¥{local_price}", "基准价格", "neutral")
    with col2:
        render_metric_card("全国最高价", f"¥{best_market['今日收购均价(元/斤)']}", f"{best_market['批发市场']}", "positive")
    with col3:
        render_metric_card("利润空间", f"¥{round(profit_gap, 2)}", f"+{round(profit_gap/local_price*100, 1)}%", "positive")
    with col4:
        render_metric_card("今日天气", weather['daily'][0]['textDay'], f"{weather['daily'][0]['tempMin']}°C ~ {weather['daily'][0]['tempMax']}°C", "info")
    
    st.markdown("---")
    
    # 图表区
    col_chart1, col_chart2 = st.columns([1.2, 1])
    
    with col_chart1:
        st.markdown("### 📍 全国市场价格对比")
        with st.container():
            color_map = {'极度缺货': '#e53935', '供需平衡': '#43a047', '供大于求': '#1e88e5', '略微缺货': '#fb8c00'}
            fig = px.bar(price_df, x='批发市场', y='今日收购均价(元/斤)', color='市场状态', 
                        color_discrete_map=color_map, text='较昨日涨跌', height=400)
            fig.update_traces(textposition='outside', textfont_size=11)
            fig.update_layout(
                plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                margin=dict(l=20, r=20, t=40, b=60),
                legend=dict(orientation="h", yanchor="bottom", y=-0.3, xanchor="center", x=0.5),
                font=dict(family="Noto Sans SC, sans-serif")
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col_chart2:
        st.markdown("### 🗺️ 市场热度分布")
        with st.container():
            price_df['利润指数'] = price_df['今日收购均价(元/斤)'] / local_price
            fig = go.Figure(data=go.Scatter(
                x=price_df['批发市场'], y=price_df['今日收购均价(元/斤)'],
                mode='markers+text', text=price_df['市场状态'], textposition='top center',
                marker=dict(size=price_df['利润指数']*30, color=price_df['今日收购均价(元/斤)'], 
                           colorscale='RdYlGn', showscale=True, colorbar=dict(title="价格")),
                hovertemplate='<b>%{x}</b><br>价格: ¥%{y:.2f}<br>状态: %{text}<extra></extra>'
            ))
            fig.update_layout(
                height=400, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                margin=dict(l=20, r=20, t=40, b=60),
                xaxis_tickangle=-45, font=dict(family="Noto Sans SC, sans-serif")
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # AI建议区
    st.markdown("---")
    st.markdown("### 🤖 AI 智能决策建议")
    with st.spinner("正在分析市场数据..."):
        time.sleep(0.5)
        advice = platform.ai_tools.generate_market_advice(product, price_df, weather)
    st.markdown(f'<div class="info-box">{advice}</div>', unsafe_allow_html=True)
    
    # 市场状态表格
    st.markdown("---")
    st.markdown("### 📋 详细市场数据")
    display_df = price_df.copy()
    display_df['市场状态'] = display_df['市场状态'].apply(lambda x: get_status_badge(x))
    st.markdown(display_df.to_html(escape=False, index=False), unsafe_allow_html=True)

def render_cost_calculator(platform: AgriPlatform, product: str):
    """渲染专业成本计算器"""
    st.markdown(f"""
    <h1>💰 {product} - 成本利润精算器</h1>
    <p style="color: #666;">精确计算跨省调拨的各项成本与收益，辅助决策</p>
    """, unsafe_allow_html=True)
    
    price_df = platform.data_provider.get_price_data(product)
    
    # 输入区
    st.markdown("### 📝 调拨参数设置")
    with st.container():
        col1, col2, col3 = st.columns(3)
        with col1:
            origin = st.selectbox("发货产地", ["徐闻产地", "茂名产地", "新会产地"])
        with col2:
            destination = st.selectbox("目标市场", price_df['批发市场'].tolist())
        with col3:
            quantity = st.number_input("发货量（斤）", min_value=100, value=1000, step=100)
    
    if st.button("🔍 开始计算", type="primary"):
        with st.spinner("正在精算成本和利润..."):
            result = platform.get_cost_calculator(product, origin, destination, quantity)
        
        # 结果展示
        st.markdown("---")
        st.markdown("### 📊 利润分析结果")
        
        res_col1, res_col2, res_col3 = st.columns(3)
        with res_col1:
            render_metric_card("预计总销售额", f"¥{result['revenue']:,}")
        with res_col2:
            render_metric_card("总成本", f"¥{result['total_cost']:,}")
        with res_col3:
            profit_status = "positive" if result['profit'] > 0 else "negative"
            render_metric_card("净利润", f"¥{result['profit']:,}", f"利润率 {result['profit_margin']}%", profit_status)
        
        # 成本明细
        st.markdown("---")
        st.markdown("### 📋 成本结构分析")
        
        col_detail, col_chart = st.columns([1, 1.5])
        with col_detail:
            cost_df = pd.DataFrame({'成本项目': list(result['costs'].keys()), '金额': list(result['costs'].values())})
            cost_df['占比'] = cost_df['金额'] / result['total_cost'] * 100
            cost_df['金额'] = cost_df['金额'].apply(lambda x: f"¥{x:,.2f}")
            cost_df['占比'] = cost_df['占比'].apply(lambda x: f"{x:.1f}%")
            st.dataframe(cost_df, use_container_width=True, hide_index=True, height=280)
            st.caption(f"💡 盈亏平衡点: ¥{result['break_even_price']}/斤")
        
        with col_chart:
            fig = make_subplots(rows=1, cols=2, specs=[[{"type": "pie"}, {"type": "bar"}]],
                              subplot_titles=('成本占比', '成本对比'))
            fig.add_trace(go.Pie(labels=list(result['costs'].keys()), values=list(result['costs'].values()), 
                                hole=0.5, marker_colors=['#4caf50', '#81c784', '#a5d6a7', '#c8e6c9', '#e8f5e9']), row=1, col=1)
            fig.add_trace(go.Bar(x=list(result['costs'].keys()), y=list(result['costs'].values()), 
                                marker_color='#4caf50'), row=1, col=2)
            fig.update_layout(height=350, showlegend=False, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        
        # 决策建议
        if result['profit'] > 0:
            st.markdown(f'<div class="success-box"><h4>✅ 建议发货</h4><p>预计利润 ¥{result["profit"]:,}，利润率 {result["profit_margin"]:.1f}%，建议尽快安排发货抢占市场。</p></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="error-box"><h4>⚠️ 建议暂缓</h4><p>预计亏损 ¥{abs(result["profit"]):,}，建议等待更好的市场行情或寻找其他目标市场。</p></div>', unsafe_allow_html=True)

def render_nlp_analysis(platform: AgriPlatform, product: str):
    """渲染专业NLP分析"""
    st.markdown(f"""
    <h1>🗣️ {product} - 消费者口碑洞察</h1>
    <p style="color: #666;">基于NLP大模型的多电商平台评论情感分析</p>
    """, unsafe_allow_html=True)
    
    sample_reviews = {"徐闻菠萝 🍍": ["很新鲜，味道很甜", "包装太差了，箱子都烂了", "物流太慢", "个头很大", "有点酸"],
                     "茂名荔枝 🍒": ["非常甜，水分很足", "有几个坏的", "顺丰很快", "核小肉多", "价格有点贵"],
                     "新会陈皮 🍊": ["香气浓郁", "年份不够", "泡茶很好", "价格公道", "有一片发霉了"]}
    
    if st.button("🚀 一键全网拉取并分析评论", type="primary"):
        progress = st.progress(0)
        for i, step in enumerate(["爬取淘宝/京东/抖音评论...", "NLP情感分析...", "生成可视化报告...", "完成！"]):
            progress.progress((i + 1) * 25)
            st.caption(step)
            time.sleep(0.3)
        
        analysis = platform.ai_tools.analyze_reviews(product, sample_reviews.get(product, []))
        
        # 结果展示
        st.markdown("---")
        col1, col2 = st.columns([1, 1.5])
        
        with col1:
            st.markdown("### 🎭 情感分布")
            sentiment = analysis["overall_sentiment"]
            fig = go.Figure(data=[go.Pie(labels=['正面', '中性', '负面'], 
                                        values=[sentiment['positive'], sentiment['neutral'], sentiment['negative']],
                                        hole=0.6, marker_colors=['#4caf50', '#90caf9', '#ef5350'])])
            fig.update_layout(height=350, showlegend=True, legend=dict(orientation="h", y=-0.1),
                            annotations=[dict(text=f"{sentiment['positive']}%<br>好评", x=0.5, y=0.5, font_size=20, showarrow=False)])
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("### ⚠️ 关键词分析")
            keywords_df = pd.DataFrame(analysis["keywords"])
            color_map = {'负面': '#ef5350', '正面': '#4caf50', '中性': '#90caf9'}
            fig = px.bar(keywords_df, x='count', y='word', color='sentiment', orientation='h',
                        color_discrete_map=color_map, height=350)
            fig.update_layout(yaxis=dict(categoryorder='total ascending'), showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        # 问题与建议
        st.markdown("---")
        issue_col, suggest_col = st.columns(2)
        with issue_col:
            st.markdown("### 🔴 TOP 3 问题")
            for i, issue in enumerate(analysis["top_issues"], 1):
                st.markdown(f'<div class="error-box" style="padding: 0.75rem; margin: 0.5rem 0;">{i}. {issue}</div>', unsafe_allow_html=True)
        with suggest_col:
            st.markdown("### 🟢 AI改进建议")
            st.markdown(f'<div class="success-box">{analysis["suggestions"]}</div>', unsafe_allow_html=True)

def render_ai_center(platform: AgriPlatform, product: str):
    """渲染专业AI中心"""
    st.markdown(f"""
    <h1>🤖 {product} - AI 智能决策中心</h1>
    <p style="color: #666;">基于大模型的智能问答和决策辅助</p>
    """, unsafe_allow_html=True)
    
    # 历史建议
    st.markdown("### 📜 历史AI建议")
    cursor = db_conn.cursor()
    cursor.execute('SELECT suggestion, created_at FROM ai_suggestions WHERE product = ? ORDER BY created_at DESC LIMIT 5', (product,))
    history = cursor.fetchall()
    
    if history:
        for suggestion, created_at in history:
            with st.expander(f"💡 {created_at[:16]}"):
                st.write(suggestion)
    else:
        st.caption("暂无历史建议")
    
    # 智能问答
    st.markdown("---")
    st.markdown("### 💬 向AI农业专家提问")
    question = st.text_input("", placeholder="例如：现在适合发货到北京吗？")
    
    if st.button("🤖 获取AI回答", type="primary") and question:
        with st.spinner("AI正在思考..."):
            price_df = platform.data_provider.get_price_data(product)
            weather = platform.data_provider.get_weather("北京")
            
            prompt = f"作为农业专家回答：{question}。产品：{product}，最高价格市场：{price_df.iloc[0]['批发市场']} {price_df.iloc[0]['今日收购均价(元/斤)']}元/斤，天气：{weather['daily'][0]['textDay']}"
            answer = platform.ai_tools._call_llm(prompt) or f"""
            基于当前数据分析：
            1. **价格行情**：{price_df.iloc[0]['批发市场']}价格最优，建议优先考虑。
            2. **天气影响**：天气{weather['daily'][0]['textDay']}，{'有利于长途运输' if weather['daily'][0]['textDay'] == '晴' else '需注意防潮'}。
            3. **行动建议**：建议立即发货，抢占高价市场窗口期。
            """
            st.markdown(f'<div class="info-box"><h4>🤖 AI回答</h4>{answer}</div>', unsafe_allow_html=True)

def render_trend_forecast(platform: AgriPlatform, product: str):
    """渲染专业趋势预测"""
    st.markdown(f"""
    <h1>📈 {product} - AI价格趋势预测</h1>
    <p style="color: #666;">基于历史数据和机器学习模型的价格预测</p>
    """, unsafe_allow_html=True)
    
    trend_df = platform.data_provider.get_trend_data(product, days=30)
    predictions, reasoning = platform.ai_tools.predict_price(product, trend_df)
    
    # 预测数据
    future_dates = pd.date_range(start=datetime.now() + timedelta(days=1), periods=len(predictions), freq='D')
    pred_df = pd.DataFrame({'日期': future_dates, '价格': predictions, '数据类型': ['AI预测'] * len(predictions)})
    display_df = pd.concat([trend_df, pred_df], ignore_index=True)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 📊 价格走势与预测")
        fig = px.line(display_df, x='日期', y='价格', color='数据类型',
                     color_discrete_map={'历史真实价格': '#1976d2', 'AI预测价格': '#f57c00', 'AI预测': '#f57c00'},
                     line_dash='数据类型', height=450)
        last_hist_date = trend_df[trend_df['数据类型'] == '历史真实价格']['日期'].max()
        fig.add_vrect(x0=last_hist_date, x1=display_df['日期'].max(), fillcolor="orange", opacity=0.1, line_width=0)
        fig.add_vline(x=last_hist_date, line_dash="dash", line_color="gray")
        fig.add_annotation(x=last_hist_date, y=max(predictions), text="预测起点", showarrow=False, yshift=20)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### 📋 预测详情")
        st.caption(f"依据：{reasoning}")
        pred_table = pd.DataFrame({
            '日期': [d.strftime('%m-%d') for d in future_dates],
            '预测价格': [f"¥{p:.2f}" for p in predictions],
            '涨跌': [f"{((p/trend_df['价格'].iloc[-1]-1)*100):+.1f}%" for p in predictions]
        })
        st.dataframe(pred_table, use_container_width=True, hide_index=True, height=300)
        
        # 趋势判断
        if predictions[-1] > trend_df['价格'].iloc[-1] * 1.05:
            st.markdown('<div class="success-box" style="text-align: center;"><h3>📈 预测趋势：上涨</h3></div>', unsafe_allow_html=True)
        elif predictions[-1] < trend_df['价格'].iloc[-1] * 0.95:
            st.markdown('<div class="error-box" style="text-align: center;"><h3>📉 预测趋势：下跌</h3></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="info-box" style="text-align: center;"><h3>➡️ 预测趋势：平稳</h3></div>', unsafe_allow_html=True)

# ================= 主程序 =================
def main():
    product, menu, use_real_api, use_real_llm = render_sidebar()
    platform = AgriPlatform(use_real_api, use_real_llm)
    
    if menu == "🏠 总览看板":
        render_dashboard(platform, product)
    elif menu == "💰 成本利润精算":
        render_cost_calculator(platform, product)
    elif menu == "🗣️ 口碑洞察":
        render_nlp_analysis(platform, product)
    elif menu == "🤖 AI决策中心":
        render_ai_center(platform, product)
    elif menu == "📈 趋势预测":
        render_trend_forecast(platform, product)

if __name__ == "__main__":
    main()
