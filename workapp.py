import streamlit as st
import pandas as pd
import plotly.express as px
import time
import random

# 设置页面配置，宽屏模式
st.set_page_config(page_title="职引未来-大湾区技能图谱平台", layout="wide", page_icon="🚀")

# ================= 1. 模拟生成大数据集 =================
@st.cache_data
def load_mock_data():
    # 模拟爬取的大湾区招聘数据（简化版）
    cities = ['广州', '深圳', '东莞', '佛山', '珠海']
    positions = ['数据分析师', '大数据运维', '前端开发', '实施工程师', '测试工程师']
    skills_pool = ['Python', 'SQL', 'Hadoop', 'Spark', 'Vue', 'Java', 'Linux', '沟通能力', 'Excel', 'PPT']
    
    data = []
    for _ in range(1000): # 模拟1000条数据
        job = random.choice(positions)
        city = random.choice(cities)
        # 根据岗位不同设定薪资范围
        if job in ['大数据运维', '数据分析师']:
            salary = random.randint(6000, 12000)
            req_skills = random.sample(['Python', 'SQL', 'Hadoop', 'Spark', 'Linux', 'Excel'], 3)
        else:
            salary = random.randint(5000, 10000)
            req_skills = random.sample(['Vue', 'Java', 'SQL', '沟通能力', 'Linux', 'PPT'], 3)
            
        data.append({
            '岗位名称': job,
            '工作城市': city,
            '平均月薪': salary,
            '核心技能需求': ", ".join(req_skills)
        })
    return pd.DataFrame(data)

df = load_mock_data()

# ================= 2. 侧边栏导航 =================
st.sidebar.title("🚀 职引未来")
st.sidebar.markdown("大湾区高职生技能图谱匹配平台")
menu = st.sidebar.radio("请选择功能模块：", ["📊 产业需求大屏", "🎯 技能体检与AI规划"])

# ================= 3. 模块一：产业需求大屏 =================
if menu == "📊 产业需求大屏":
    st.title("📊 大湾区高职技术岗位需求时空洞察")
    
    # 顶部核心指标
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("今日新增岗位数据", "1,204 条", "+12%")
    col2.metric("覆盖企业数量", "342 家", "+5")
    col3.metric("大湾区高职平均起薪", f"¥ {int(df['平均月薪'].mean())}", "+¥120")
    col4.metric("最热门岗位", df['岗位名称'].value_counts().index[0])

    st.markdown("---")

    # 绘制图表
    c1, c2 = st.columns(2)
    
    with c1:
        st.subheader("📍 各城市岗位需求分布")
        city_count = df['工作城市'].value_counts().reset_index()
        city_count.columns = ['城市', '岗位数量']
        fig_pie = px.pie(city_count, values='岗位数量', names='城市', hole=0.4)
        st.plotly_chart(fig_pie, use_container_width=True)
        
    with c2:
        st.subheader("💰 各岗位平均薪资对比")
        salary_df = df.groupby('岗位名称')['平均月薪'].mean().reset_index()
        fig_bar = px.bar(salary_df, x='岗位名称', y='平均月薪', color='岗位名称')
        st.plotly_chart(fig_bar, use_container_width=True)
        
    st.subheader("🛠️ 全网急需技能词频统计 (Top 10)")
    # 统计技能词频
    all_skills = df['核心技能需求'].str.split(', ').sum()
    skill_counts = pd.Series(all_skills).value_counts().head(10).reset_index()
    skill_counts.columns = ['技能', '出现次数']
    fig_line = px.line(skill_counts, x='技能', y='出现次数', markers=True)
    st.plotly_chart(fig_line, use_container_width=True)

# ================= 4. 模块二：技能体检与AI规划 =================
elif menu == "🎯 技能体检与AI规划":
    st.title("🎯 个人技能体检与 AI 学习路线定制")
    st.info("基于平台大湾区岗位知识图谱，测一测你离心仪岗位的距离。")
    
    col_input, col_result = st.columns([1, 1])
    
    with col_input:
        target_job = st.selectbox("选择你未来的目标岗位：", ['数据分析师', '大数据运维', '前端开发', '实施工程师'])
        user_skills = st.multiselect("选择你目前已经掌握的技能：", 
                                     ['Python', 'SQL', 'Hadoop', 'Spark', 'Vue', 'Java', 'Linux', '沟通能力', 'Excel', 'PPT'])
        
        analyze_btn = st.button("🚀 开始技能匹配诊断", type="primary")
        
    with col_result:
        if analyze_btn:
            with st.spinner("AI正在比对大湾区3万+岗位JD数据..."):
                time.sleep(2) # 模拟计算延迟
                
                # 简单计算匹配度逻辑 (演示用)
                required_by_market = ['Python', 'SQL', 'Excel', '沟通能力'] if target_job == '数据分析师' else ['Linux', 'Hadoop', 'Spark', 'Python']
                match_count = len(set(user_skills) & set(required_by_market))
                total_req = len(required_by_market)
                match_rate = int((match_count / total_req) * 100) if total_req > 0 else 0
                
                missing_skills = list(set(required_by_market) - set(user_skills))
                
                st.success(f"诊断完成！你与【{target_job}】岗位的匹配度为：**{match_rate}%**")
                st.progress(match_rate / 100.0)
                
                if missing_skills:
                    st.warning(f"⚠️ 技能预警：企业大量要求但你尚未掌握的技能：**{', '.join(missing_skills)}**")
                else:
                    st.balloons()
                    st.success("🎉 完美！你的技能树已经点满，随时可以投递简历！")
                
                # 模拟接入大语言模型 (此处用预设文本代替真实API调用，方便本地运行)
                if missing_skills:
                    st.markdown("### 🤖 AI 为您生成的专属提升路径：")
                    st.write(f"1. **第一阶段 (重点突击)**：建议本周开始学习 `{missing_skills[0]}`，这是大湾区此类岗位的硬通货。您可以去B站搜索相关高职技能大赛教程。")
                    if len(missing_skills) > 1:
                        st.write(f"2. **第二阶段 (项目实战)**：结合已有的 `{user_skills[0] if user_skills else '基础知识'}`，使用 `{missing_skills[1]}` 完成一个校园内的小型实战项目。")
                    st.write("3. **认证建议**：建议考取工信部或华为的相关的初级微认证证书，为简历增加亮点。")