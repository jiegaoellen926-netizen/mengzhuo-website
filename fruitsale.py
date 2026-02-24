import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import time

# 设置页面配置
st.set_page_config(page_title="农脉数智-助农大数据平台", layout="wide", page_icon="🍍")

# ================= 1. 模拟数据生成 =================
@st.cache_data
def get_price_data():
    # 模拟徐闻菠萝在全国主要批发市场的今日价格
    cities = ['北京新发地', '上海辉展', '广州江南', '武汉白沙洲', '成都白家', '郑州万邦']
    prices = [4.5, 4.2, 2.8, 3.5, 3.8, 3.6]
    demand = ['极度缺货', '供需平衡', '供大于求', '供需平衡', '略微缺货', '供需平衡']
    df = pd.DataFrame({'批发市场': cities, '今日收购均价(元/斤)': prices, '市场状态': demand})
    return df.sort_values(by='今日收购均价(元/斤)', ascending=False)

@st.cache_data
def get_trend_data():
    # 模拟过去15天和未来5天的价格走势
    dates = pd.date_range(start="2026-02-06", periods=20)
    # 前15天真实数据，后5天预测数据
    prices = [2.5, 2.6, 2.5, 2.8, 3.0, 3.1, 2.9, 3.2, 3.4, 3.5, 3.3, 3.6, 3.8, 4.0, 4.2,  # 历史
              4.3, 4.5, 4.4, 4.6, 4.8] # 预测
    types = ['历史真实价格']*15 + ['AI预测价格']*5
    return pd.DataFrame({'日期': dates, '价格': prices, '数据类型': types})

@st.cache_data
def get_nlp_reviews():
    # 模拟NLP电商评论情感分析结果
    keywords = ['包装破损', '果子偏酸', '物流太慢', '个头小', '客服态度差', '水分不足']
    counts = [125, 89, 65, 42, 15, 12]
    return pd.DataFrame({'差评痛点关键词': keywords, '出现频次': counts})

# ================= 2. 侧边栏与全局控制 =================
st.sidebar.title("🌱 农脉数智")
st.sidebar.markdown("**广东特色农产品产销大数据护航平台**")
st.sidebar.markdown("---")
product = st.sidebar.selectbox("当前监测农产品种类：", ["徐闻菠萝 🍍", "茂名荔枝 🍒", "新会陈皮 🍊"])
menu = st.sidebar.radio("核心大数据模块：", ["🚛 全国销路价格雷达 (去哪卖)", "🗣️ 终端消费者口碑洞察 (听反馈)"])

# ================= 3. 模块一：销路与价格分析 =================
if menu == "🚛 全国销路价格雷达 (去哪卖)":
    st.title(f"📊 {product} - 全国行情监测与调拨决策")
    st.markdown("痛点解决：**打破信息差，帮果农告别盲目发货，将果子发往最赚钱的市场。**")
    
    price_df = get_price_data()
    best_market = price_df.iloc[0]
    
    # 核心指标看板
    c1, c2, c3 = st.columns(3)
    c1.metric("本地收购商压价", "2.5 元/斤", "-0.2元", delta_color="inverse")
    c2.metric("全国最高价市场", f"{best_market['批发市场']}", f"{best_market['今日收购均价(元/斤)']} 元/斤")
    c3.metric("AI跨省调拨建议利润差", f"+ {best_market['今日收购均价(元/斤)'] - 2.5} 元/斤", "强烈建议发货")
    
    st.markdown("---")
    col_chart1, col_chart2 = st.columns([1, 1])
    
    with col_chart1:
        st.subheader("📍 今日各大市场收购价对比")
        fig_bar = px.bar(price_df, x='批发市场', y='今日收购均价(元/斤)', color='市场状态',
                         color_discrete_map={'极度缺货': '#ff4b4b', '供需平衡': '#1f77b4', '供大于求': '#2ca02c', '略微缺货': '#ff7f0e'})
        st.plotly_chart(fig_bar, use_container_width=True)
        
    with col_chart2:
        st.subheader("📈 历史行情与 AI 未来走势预测")
        trend_df = get_trend_data()
        fig_line = px.line(trend_df, x='日期', y='价格', color='数据类型', line_dash='数据类型',
                           color_discrete_map={'历史真实价格': '#1f77b4', 'AI预测价格': '#ff4b4b'})
        fig_line.add_shape(type="line", x0=trend_df['日期'].iloc[14], x1=trend_df['日期'].iloc[14], y0=0, y1=1,
                           xref='x', yref='paper', line=dict(color="gray", width=2, dash="dash"))
        fig_line.add_annotation(x=trend_df['日期'].iloc[14], y=1.05, text="今日", showarrow=False, xref='x', yref='paper')
        st.plotly_chart(fig_line, use_container_width=True)
        
    st.info(f"🤖 **AI 助农决策大脑提示**：根据气象数据与历史模型预测，未来5天北方将迎来降温，{product}在【北方市场】的需求将激增，建议合作社暂缓贱卖给本地收购商，加紧打包发往**北京、郑州**方向。")

# ================= 4. 模块二：口碑与NLP分析 =================
elif menu == "🗣️ 终端消费者口碑洞察 (听反馈)":
    st.title(f"🗣️ {product} - 电商终端评价 NLP 挖掘")
    st.markdown("痛点解决：**穿透中间商，直接提取淘宝/抖音消费者差评，倒逼包装与种植技术升级。**")
    
    # 模拟实时爬取与分析过程
    if st.button("🚀 一键全网拉取最新评论并进行 NLP 情感分析", type="primary"):
        with st.spinner("正在爬取淘宝、京东、抖音店铺最新 2000 条带图评价..."):
            time.sleep(1.5)
        with st.spinner("正在使用大语言模型进行非结构化文本情感抽提..."):
            time.sleep(1.5)
        st.success("数据清洗与文本挖掘完成！")
        
        c1, c2 = st.columns([1, 1.5])
        
        with c1:
            st.subheader("🎭 消费者综合情感打分分布")
            # 情感极性模拟
            pie_data = pd.DataFrame({'情感极性': ['积极(好吃/新鲜)', '中性(一般/还行)', '消极(差评/吐槽)'], '占比': [65, 20, 15]})
            fig_pie = px.pie(pie_data, values='占比', names='情感极性', hole=0.5,
                             color='情感极性', color_discrete_map={'积极(好吃/新鲜)':'#2ca02c', '中性(一般/还行)':'#aec7e8', '消极(差评/吐槽)':'#d62728'})
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with c2:
            st.subheader("⚠️ 负面评论（痛点）关键词词频统计")
            st.caption("基于 Jieba 分词与 TF-IDF 算法提取")
            nlp_df = get_nlp_reviews()
            fig_bar_h = px.bar(nlp_df, x='出现频次', y='差评痛点关键词', orientation='h', color='出现频次', color_continuous_scale='Reds')
            fig_bar_h.update_layout(yaxis={'categoryorder':'total ascending'})
            st.plotly_chart(fig_bar_h, use_container_width=True)
            
        st.warning(f"🚨 **品控整改预警**：系统发现本周提及 **“包装破损”** 的负面评论激增（达125次）。")
        st.markdown("""
        ### 🛠️ AI 生成的整改行动指南：
        1. **包装升级**：建议废弃当前的单层薄纸箱，更换为【加厚五层瓦楞纸箱 + 珍珠棉网套】。虽然单件成本增加 0.8 元，但能使坏果理赔率下降 80%。
        2. **物流优化**：差评集中在发往内蒙古、新疆的订单，建议此类偏远地区暂停发货或仅限顺丰空运。
        3. **种植端反馈**：“果子偏酸”可能与近期产区连续降雨有关，建议指导果农喷洒叶面肥促进糖分积累。
        """)