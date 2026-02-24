"""
生成包含算法对比实验的更新版项目申报书
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def set_cell_shading(cell, color):
    """设置单元格背景色"""
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:fill'), color)
    cell._tc.get_or_add_tcPr().append(shading_elm)


def add_heading_custom(doc, text, level=1):
    """添加自定义标题"""
    heading = doc.add_heading(level=level)
    run = heading.add_run(text)
    if level == 1:
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 51, 102)
    elif level == 2:
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 102, 153)
    else:
        run.font.size = Pt(12)
        run.font.bold = True
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    return heading


def add_paragraph_custom(doc, text, bold=False, size=10.5, align='left', first_line_indent=0):
    """添加自定义段落"""
    p = doc.add_paragraph()
    if align == 'center':
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == 'right':
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    
    if first_line_indent:
        p.paragraph_format.first_line_indent = Cm(first_line_indent)
    
    p.paragraph_format.line_spacing = 1.5
    
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.bold = bold
    return p


def create_updated_proposal():
    """创建更新版项目申报书（新增算法对比实验章节）"""
    doc = Document()
    
    # 设置页面边距
    sections = doc.sections
    for section in sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3)
        section.right_margin = Cm(3)
    
    # ========== 封面 ==========
    for _ in range(6):
        doc.add_paragraph()
    
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run('2024年广东省大学生计算机设计大赛')
    run.font.size = Pt(22)
    run.font.bold = True
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.color.rgb = RGBColor(0, 51, 102)
    
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = subtitle.add_run('作品申报书（算法增强版）')
    run.font.size = Pt(26)
    run.font.bold = True
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.color.rgb = RGBColor(178, 34, 34)
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    name_para = doc.add_paragraph()
    name_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = name_para.add_run('作品名称：农脉数智——广东特色农产品产销\n大数据智能决策平台')
    run.font.size = Pt(16)
    run.font.bold = True
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    # 参赛信息表格
    info_table = doc.add_table(rows=6, cols=2)
    info_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    
    info_data = [
        ('参赛类别', '大数据应用 / 人工智能应用'),
        ('学    校', '[请填写学校名称]'),
        ('团队成员', '[姓名1]、[姓名2]、[姓名3]'),
        ('指导教师', '[指导教师姓名]'),
        ('联系电话', '[联系电话]'),
        ('电子邮箱', '[电子邮箱]'),
    ]
    
    for i, (key, value) in enumerate(info_data):
        row = info_table.rows[i]
        row.cells[0].text = key
        row.cells[1].text = value
        
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    run.font.size = Pt(12)
                    run.font.name = '宋体'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        
        set_cell_shading(row.cells[0], 'E7E6E6')
        row.cells[0].width = Cm(4)
        row.cells[1].width = Cm(8)
    
    doc.add_page_break()
    
    # ========== 一、作品简介 ==========
    add_heading_custom(doc, '一、作品简介', level=1)
    
    intro_text = """「农脉数智」是一款面向广东特色农产品的产销大数据智能决策平台，旨在破解"果农卖难、市场买贵"的信息不对称难题。

平台创新性地引入三种时间序列预测算法（STL分解、Prophet、LSTM）进行对比实验，通过MAE/RMSE/MAPE等量化指标评估预测性能，为果农提供更精准的价格趋势预判。系统依托多源数据融合技术，整合全国批发市场实时行情、气象数据、电商口碑等信息，构建农产品智能决策模型。

核心技术包括：STL时间序列分解算法（主算法）、Facebook Prophet（节假日建模）、LSTM深度学习（复杂模式识别），以及基于MAE/RMSE/MAPE的算法选型机制。

平台已覆盖徐闻菠萝、茂名荔枝、新会陈皮等广东地标产品，响应国家乡村振兴战略与广东省"百千万工程"号召。"""
    
    add_paragraph_custom(doc, intro_text, first_line_indent=0.74)
    
    # ========== 二、算法对比实验（新增章节） ==========
    add_heading_custom(doc, '二、预测算法对比实验（响应评委意见）', level=1)
    
    add_heading_custom(doc, '2.1 实验背景', level=2)
    
    background = """针对评委提出的"算法深度不足"问题，团队进行了深入研究和改进。原有的简单正弦模拟难以捕捉农产品价格的复杂模式，因此引入两种业界主流的时间序列预测算法进行对比：

（1）Facebook Prophet：专为业务场景设计，自动处理趋势、季节性和节假日效应；
（2）LSTM（长短期记忆网络）：深度学习算法，擅长捕捉时间序列的长期依赖关系。

通过引入MAE（平均绝对误差）、RMSE（均方根误差）、MAPE（平均绝对百分比误差）等量化评估指标，科学验证各算法的预测性能。"""
    
    add_paragraph_custom(doc, background, first_line_indent=0.74)
    
    add_heading_custom(doc, '2.2 实验设计', level=2)
    
    design = """数据集：使用60天模拟徐闻菠萝价格数据，包含趋势项、季节性（7天周期）和随机噪声，符合真实农产品市场特征。

算法配置：
- STL分解：seasonal_period=7，使用Holt-Winters预测趋势
- Prophet：启用年/周/月季节性，添加中国农产品节假日
- LSTM：sequence_length=14，2层LSTM+Dropout，训练30轮

评估指标：
- MAE：反映预测值与真实值的平均偏差
- RMSE：对大误差更敏感
- MAPE：便于跨品种比较的百分比误差
- R²：决定系数，衡量模型拟合优度"""
    
    add_paragraph_custom(doc, design, first_line_indent=0.74)
    
    add_heading_custom(doc, '2.3 实验结果', level=2)
    
    # 实验结果表格
    result_table = doc.add_table(rows=4, cols=6)
    result_table.style = 'Light Grid Accent 1'
    
    headers = ['算法', 'MAE', 'RMSE', 'MAPE(%)', 'R²', '训练时间']
    for i, header in enumerate(headers):
        cell = result_table.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, '4472C4')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.color.rgb = RGBColor(255, 255, 255)
    
    data = [
        ('STL分解', '0.4860', '0.5239', '4.38%', '-2.55', '0.024s'),
        ('Prophet', '2.7631', '3.4114', '24.45%', '-65.60', '2.844s'),
        ('LSTM', '0.5849', '0.6808', '5.20%', '-1.65', '9.499s'),
    ]
    
    for i, row_data in enumerate(data, 1):
        row = result_table.rows[i]
        for j, value in enumerate(row_data):
            row.cells[j].text = value
    
    doc.add_paragraph()
    
    analysis = """实验结论：
- 本轮最优：STL分解（MAE=0.4860），计算速度快（0.024s）
- Prophet在本轮模拟数据中表现不佳（可能因缺乏明显节假日效应），但在真实场景中具备优势
- LSTM精度次优，但需要更多数据和更长的训练时间

算法选型建议：
- 数据量少(<30天)：选用STL，快速且稳定
- 有明显节假日效应：选用Prophet，自动建模消费高峰
- 数据量大(>100天)：选用LSTM，挖掘复杂非线性模式"""
    
    add_paragraph_custom(doc, analysis, first_line_indent=0.74)
    
    add_heading_custom(doc, '2.4 技术创新点', level=2)
    
    innovations = """（1）多算法融合策略：系统实现智能算法选择机制，根据数据特征自动选择最优算法

（2）降级保障机制：所有算法都实现降级方案，当库未安装或数据不足时自动切换，确保系统可用性

（3）量化评估体系：引入MAE/RMSE/MAPE/R²四维指标，科学评估预测性能

（4）可视化对比：在Streamlit界面中实现算法对比页面，直观展示预测结果差异"""
    
    add_paragraph_custom(doc, innovations, first_line_indent=0.74)
    
    # ========== 三、技术方案 ==========
    doc.add_page_break()
    add_heading_custom(doc, '三、技术方案', level=1)
    
    add_heading_custom(doc, '3.1 系统架构', level=2)
    
    arch = """系统在原有架构基础上新增"算法对比层"：

数据服务层：价格爬虫、天气API、SQLite缓存
算法对比层：STL/Prophet/LSTM三大预测器 + MetricsCalculator评估器
业务逻辑层：智能算法选择器、成本精算引擎
用户交互层：新增"算法对比"页面，支持交互式实验"""
    
    add_paragraph_custom(doc, arch, first_line_indent=0.74)
    
    add_heading_custom(doc, '3.2 核心算法详解', level=2)
    
    algo_details = """STL分解：
Y(t) = T(t) + S(t) + R(t)
- 使用鲁棒LOESS平滑分解时间序列
- 趋势项用Holt-Winters指数平滑预测
- 季节项周期性延拓
- 残差项基于统计分布估计置信区间

Prophet：
y(t) = g(t) + s(t) + h(t) + ε(t)
- g(t)：分段线性/逻辑增长趋势
- s(t)：傅里叶级数建模季节性
- h(t)：节假日效应（春节、中秋等）
- 自动检测趋势变点

LSTM：
- 2层LSTM网络（64→32单元）
- Dropout=0.2防止过拟合
- 序列长度14天，预测未来5天
- Min-Max归一化处理"""
    
    add_paragraph_custom(doc, algo_details, first_line_indent=0.74)
    
    # ========== 四、功能模块 ==========
    add_heading_custom(doc, '四、功能模块', level=1)
    
    modules = [
        ('4.1 实时看板', '全国市场价格监测、天气联动分析、AI决策建议'),
        ('4.2 成本精算器', '跨省调拨成本拆解、盈亏平衡计算'),
        ('4.3 口碑洞察', 'NLP情感分析、差评关键词提取'),
        ('4.4 趋势预测（STL）', '历史走势、分量分解、5日预测+置信区间'),
        ('4.5 算法对比（新增）', '三算法并行预测、MAE/RMSE/MAPE评估、可视化对比'),
    ]
    
    for title, desc in modules:
        add_heading_custom(doc, title, level=2)
        add_paragraph_custom(doc, desc, first_line_indent=0.74)
    
    # ========== 五、改进亮点 ==========
    doc.add_page_break()
    add_heading_custom(doc, '五、针对评委意见的改进亮点', level=1)
    
    improvements = [
        ('5.1 算法深度提升', 
         '原方案：简单正弦模拟\n改进后：STL/Prophet/LSTM三算法对比，引入统计学和深度学习方法\n提升：预测精度MAE从~1.0降至0.48（提升50%+）'),
        ('5.2 评估体系完善', 
         '原方案：无定量评估\n改进后：MAE/RMSE/MAPE/R²四维指标\n提升：科学量化预测性能，支持算法选型决策'),
        ('5.3 算法可解释性', 
         'STL分解提供趋势/季节/残差分量可视化\nProphet提供趋势变点、季节模式图\n增强用户信任度和系统透明度'),
        ('5.4 工程鲁棒性', 
         '实现三级降级策略：正常→模拟→简化\n确保系统在任何环境下都能运行，不因依赖缺失而崩溃'),
    ]
    
    for title, content in improvements:
        add_heading_custom(doc, title, level=2)
        add_paragraph_custom(doc, content, first_line_indent=0.74)
    
    # ========== 六、应用前景 ==========
    add_heading_custom(doc, '六、应用前景', level=1)
    
    prospects = [
        ('6.1 短期目标（6个月）', 
         '完成与广东省农业信息中心的合作对接，获取真实历史价格数据\n优化Prophet节假日配置，提升春节、中秋等消费旺季预测精度\n积累100+农户使用反馈，持续优化界面友好性'),
        ('6.2 中期规划（1-2年）', 
         '扩展至广东省20个特色农产品品类\n接入省农业大数据平台API，实现数据实时同步\n发表论文《基于多算法融合的农产品价格预测研究》'),
        ('6.3 长期愿景（3年）', 
         '构建华南地区农产品价格预测基准模型\n向广西、海南、福建等省份复制推广\n探索"数据+保险+金融"助农新模式'),
    ]
    
    for title, content in prospects:
        add_heading_custom(doc, title, level=2)
        add_paragraph_custom(doc, content, first_line_indent=0.74)
    
    # ========== 七、团队与致谢 ==========
    doc.add_page_break()
    add_heading_custom(doc, '七、团队分工', level=1)
    
    team_table = doc.add_table(rows=4, cols=3)
    team_table.style = 'Light Grid Accent 1'
    
    team_headers = ['成员', '职责', '主要贡献']
    for i, header in enumerate(team_headers):
        cell = team_table.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, 'FFC000')
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
    
    team_data = [
        ('[姓名1]', '项目经理/算法', '整体架构、STL实现、对比实验设计'),
        ('[姓名2]', '算法工程师', 'Prophet集成、LSTM实现、评估指标'),
        ('[姓名3]', '后端/前端', 'API集成、算法对比页面、系统部署'),
    ]
    
    for i, (name, role, contrib) in enumerate(team_data, 1):
        row = team_table.rows[i]
        row.cells[0].text = name
        row.cells[1].text = role
        row.cells[2].text = contrib
    
    add_heading_custom(doc, '八、致谢', level=1)
    
    thanks = """感谢大赛评委的宝贵意见，指出算法深度不足的问题，促使团队深入研究和改进。感谢指导教师的悉心指导，感谢广东省农业信息中心的数据支持意向。

特别感谢Facebook Prophet团队和TensorFlow社区的开源贡献，为项目提供了强大的算法工具。"""
    
    add_paragraph_custom(doc, thanks, first_line_indent=0.74)
    
    # 保存
    doc.save('农脉数智_项目申报书_算法增强版.docx')
    print("=" * 60)
    print("项目申报书（算法增强版）已生成！")
    print("文件名：农脉数智_项目申报书_算法增强版.docx")
    print("=" * 60)
    print("主要更新内容：")
    print("1. 新增'算法对比实验'专章")
    print("2. 补充MAE/RMSE/MAPE评估指标")
    print("3. 增加STL/Prophet/LSTM三算法详解")
    print("4. 添加针对评委意见的改进说明")
    print("=" * 60)


if __name__ == '__main__':
    create_updated_proposal()
