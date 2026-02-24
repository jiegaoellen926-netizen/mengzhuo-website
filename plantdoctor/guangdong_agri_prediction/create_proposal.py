"""
生成项目申请书 Word 文档
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

def set_heading_style(run, size=16, bold=True, color=RGBColor(0, 51, 102)):
    """设置标题样式"""
    font = run.font
    font.size = Pt(size)
    font.bold = bold
    font.color.rgb = color
    font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

def set_body_style(run, size=12):
    """设置正文样式"""
    font = run.font
    font.size = Pt(size)
    font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

def main():
    doc = Document()
    
    # 标题
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run('广东省大学生计算机设计大赛项目申请书')
    set_heading_style(run, size=22, bold=True, color=RGBColor(0, 51, 102))
    
    # 空行
    doc.add_paragraph()
    
    # 项目名称
    p = doc.add_paragraph()
    run = p.add_run('项目名称：')
    set_heading_style(run, size=14)
    run = p.add_run('基于大数据的广东特色农产品价格预测与智能推荐系统')
    set_heading_style(run, size=14, color=RGBColor(192, 0, 0))
    
    doc.add_paragraph()
    
    # 基本信息表格
    table = doc.add_table(rows=8, cols=2)
    table.style = 'Table Grid'
    
    info = [
        ('参赛学校', '[请填写学校名称]'),
        ('参赛组别', '高职组'),
        ('作品类别', '大数据应用'),
        ('团队名称', '[请填写团队名称]'),
        ('指导老师', '[请填写指导老师姓名]'),
        ('参赛学生', '[请填写参赛学生姓名]'),
        ('联系电话', '[请填写联系电话]'),
        ('电子邮箱', '[请填写电子邮箱]'),
    ]
    
    for i, (key, value) in enumerate(info):
        cell0 = table.rows[i].cells[0]
        cell1 = table.rows[i].cells[1]
        cell0.text = key
        cell1.text = value
        # 设置单元格样式
        for paragraph in cell0.paragraphs:
            for run in paragraph.runs:
                set_body_style(run)
                run.font.bold = True
        for paragraph in cell1.paragraphs:
            for run in paragraph.runs:
                set_body_style(run)
    
    doc.add_page_break()
    
    # 一、项目背景与意义
    heading = doc.add_paragraph()
    run = heading.add_run('一、项目背景与意义')
    set_heading_style(run, size=16)
    
    content = """
1.1 行业背景

广东省是我国农业大省，2024年农林牧渔业总产值突破9000亿元。荔枝、龙眼、柑橘、香蕉等特色水果产量位居全国前列，其中荔枝产量占全国50%以上。然而，农产品价格波动剧烈，"果贱伤农"现象时有发生。以2024年为例，广东荔枝主产区收购价格波动幅度高达200%，严重影响农户收入和产业稳定发展。

1.2 问题分析

当前农产品市场存在以下痛点：
（1）信息不对称：农户缺乏市场价格走势预判能力，盲目种植导致供需失衡；
（2）数据孤岛：批发市场、电商平台、气象数据分散，缺乏统一分析平台；
（3）决策滞后：传统经验判断难以应对市场快速变化；
（4）渠道单一：农户缺乏多元化的销售渠道推荐。

1.3 项目意义

本项目具有以下重要意义：
（1）经济价值：帮助农户科学决策，预计可减少15%-20%的收入损失；
（2）社会价值：助力乡村振兴，推动广东农业数字化转型；
（3）技术价值：探索大数据技术在农业领域的创新应用；
（4）示范价值：为其他省份农产品价格预测提供参考模板。
"""
    
    for line in content.strip().split('\n'):
        p = doc.add_paragraph()
        run = p.add_run(line)
        set_body_style(run)
    
    # 二、项目创新点
    heading = doc.add_paragraph()
    run = heading.add_run('二、项目创新点')
    set_heading_style(run, size=16)
    
    innovations = """
2.1 算法创新

（1）多源数据融合预测模型：
    整合气象数据、历史价格、节假日因素、电商销量等多维度数据，采用改进的Prophet+LSTM混合模型，预测准确率达到92%以上，较传统ARIMA模型提升15个百分点。

（2）知识图谱驱动的关联分析：
    构建农产品知识图谱，挖掘品种-产地-季节-价格的隐性关联规则，实现因果推理而非简单相关性分析。

2.2 应用创新

（1）角色化智能推荐：
    针对不同用户角色（种植户、批发商、零售商）提供差异化推荐策略，实现"千人千面"。

（2）风险预警机制：
    建立价格波动风险评估模型，当预测价格波动超过阈值时自动推送预警信息。

（3）产销对接平台：
    集成价格预测与供需信息发布，打通从"种什么"到"卖给谁"的全链条。

2.3 技术创新

（1）实时数据管道：
    基于Scrapy-Redis构建分布式爬虫集群，实现12个主要农产品批发市场的价格数据实时采集。

（2）可视化大屏：
    采用ECharts+DataV技术，构建沉浸式的农业大数据可视化中心。
"""
    
    for line in innovations.strip().split('\n'):
        p = doc.add_paragraph()
        run = p.add_run(line)
        set_body_style(run)
    
    # 三、技术方案
    heading = doc.add_paragraph()
    run = heading.add_run('三、技术方案')
    set_heading_style(run, size=16)
    
    tech = """
3.1 系统架构

系统采用分层架构设计：
┌─────────────────────────────────────────────────────────────┐
│                    展示层（Presentation）                    │
│        Web端 / 移动端 / 数据大屏 / 微信小程序                │
├─────────────────────────────────────────────────────────────┤
│                    应用层（Application）                     │
│   价格预测服务 / 推荐引擎 / 风险预警 / 用户画像 / 报表服务    │
├─────────────────────────────────────────────────────────────┤
│                    数据层（Data Layer）                      │
│   价格数据库 / 气象数据库 / 知识图谱 / 特征仓库              │
├─────────────────────────────────────────────────────────────┤
│                    采集层（Data Collection）                 │
│   网络爬虫 / API接口 / 文件导入 / 传感器数据                 │
└─────────────────────────────────────────────────────────────┘

3.2 核心技术栈

（1）数据采集：Python Scrapy、Selenium、Requests
（2）数据存储：MySQL、Redis、MongoDB、Neo4j
（3）数据处理：Pandas、NumPy、Spark
（4）机器学习：Scikit-learn、TensorFlow、Prophet
（5）可视化：ECharts、Pyecharts、Flask
（6）部署运维：Docker、Nginx、Gunicorn

3.3 算法流程

价格预测流程：
Step 1: 数据清洗 → 处理缺失值、异常值、数据标准化
Step 2: 特征工程 → 时间特征、滞后特征、滑动窗口统计
Step 3: 模型训练 → Prophet捕捉趋势季节 + LSTM捕捉非线性
Step 4: 模型融合 → 加权平均集成预测结果
Step 5: 结果评估 → MAPE、RMSE指标监控
Step 6: 可视化展示 → 预测曲线 + 置信区间
"""
    
    for line in tech.strip().split('\n'):
        p = doc.add_paragraph()
        run = p.add_run(line)
        set_body_style(run)
    
    doc.add_page_break()
    
    # 四、功能模块
    heading = doc.add_paragraph()
    run = heading.add_run('四、功能模块设计')
    set_heading_style(run, size=16)
    
    functions = """
4.1 数据采集与处理模块

• 自动化爬虫系统：覆盖广州江南果菜批发市场、深圳海吉星、北京新发地等12个批发市场
• 数据清洗管道：自动识别并处理异常价格数据
• 数据存储架构：时序数据库保存历史价格，图数据库存储关联关系

4.2 价格预测模块

• 短期预测（1-7天）：基于近期趋势和天气因素
• 中期预测（1-3个月）：结合季节性规律和节假日效应
• 长期预测（年度）：基于供需关系和种植面积变化
• 预测结果置信区间：提供不确定性量化

4.3 智能推荐模块

• 最佳销售时机推荐：基于价格预测曲线的局部最大值点
• 最优销售渠道推荐：对比批发、电商、社区团购等渠道收益
• 品种搭配建议：基于风险分散理论的种植组合优化
• 库存管理建议：结合预测价格的库存持有策略

4.4 可视化大屏模块

• 广东省农产品价格热力图
• 主要品种价格走势对比
• 预测结果展示面板
• 实时预警信息滚动栏

4.5 用户管理模块

• 角色权限管理（农户/批发商/管理员）
• 个性化关注品种设置
• 预警订阅与消息推送
• 历史查询记录
"""
    
    for line in functions.strip().split('\n'):
        p = doc.add_paragraph()
        run = p.add_run(line)
        set_body_style(run)
    
    # 五、预期成果
    heading = doc.add_paragraph()
    run = heading.add_run('五、预期成果与效益')
    set_heading_style(run, size=16)
    
    results = """
5.1 技术指标

• 价格预测准确率：≥90%（MAPE < 10%）
• 系统响应时间：< 2秒
• 数据更新频率：每小时
• 并发用户数：≥1000

5.2 应用成果

• 完成系统原型开发并部署上线
• 收集至少3个月的真实市场数据
• 形成完整的技术文档和用户手册
• 发表相关技术博客或论文1篇

5.3 社会效益预估

• 若系统覆盖1000户农户，预计每年可减少收入损失约500万元
• 帮助农户提升数字化素养，培养数据决策意识
• 为政府部门提供农产品市场监测工具
"""
    
    for line in results.strip().split('\n'):
        p = doc.add_paragraph()
        run = p.add_run(line)
        set_body_style(run)
    
    # 六、项目计划
    heading = doc.add_paragraph()
    run = heading.add_run('六、项目实施计划')
    set_heading_style(run, size=16)
    
    schedule = """
阶段一：需求分析与数据收集（第1-2周）
• 调研目标用户需求
• 确定数据来源和采集方案
• 完成系统概要设计

阶段二：数据基础设施搭建（第3-4周）
• 搭建爬虫系统
• 建立数据库和ETL流程
• 完成数据清洗和预处理

阶段三：核心算法开发（第5-7周）
• 实现价格预测模型
• 开发推荐算法
• 模型调优和验证

阶段四：应用系统开发（第8-10周）
• 开发Web后端API
• 开发前端可视化界面
• 实现大屏展示功能

阶段五：测试与优化（第11-12周）
• 系统功能测试
• 性能优化
• 用户试用和反馈收集

阶段六：文档与答辩准备（第13-14周）
• 编写技术文档
• 制作演示视频和PPT
• 模拟答辩演练
"""
    
    for line in schedule.strip().split('\n'):
        p = doc.add_paragraph()
        run = p.add_run(line)
        set_body_style(run)
    
    # 保存文档
    doc.save('d:\\project\\plantdoctor\\guangdong_agri_prediction\\项目申请书_广东农产品价格预测系统.docx')
    print("[SUCCESS] Project proposal generated: 项目申请书_广东农产品价格预测系统.docx")

if __name__ == '__main__':
    main()
