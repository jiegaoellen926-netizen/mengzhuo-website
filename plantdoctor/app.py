import streamlit as st
import cv2
import numpy as np
from openai import OpenAI

# 1. 页面基本配置
st.set_page_config(page_title="植物医生 AI", page_icon="🌿")
st.title("🌿 植物医生：智能养护系统")

# 2. 模拟环境数据接入 (未来可替换为真实的 IoT 传感器 API)
def get_sensor_data():
    st.sidebar.header("实时环境数据")
    light = st.sidebar.slider("光照强度 (Lux)", 0, 10000, 5000)
    moisture = st.sidebar.slider("土壤水分 (%)", 0, 100, 30)
    temp = st.sidebar.number_input("环境温度 (°C)", value=25)
    return {"light": light, "moisture": moisture, "temp": temp}

env_data = get_sensor_data()

# 3. 设置 API Key (建议在 Anaconda 环境变量中设置)
# 这里先用输入框演示，实际开发建议存入 .env 文件
api_key = st.text_input("请输入 OpenAI API Key:", type="password")
client = OpenAI(api_key=api_key) if api_key else None

# 4. 图像上传与展示
uploaded_file = st.file_uploader("上传一张植物的照片进行诊断...", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    # 将上传的文件转为 OpenCV 格式供后续处理（如果需要）
    file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=uint8)
    image = cv2.imdecode(file_bytes, 1)
    
    # 在界面展示图片
    st.image(uploaded_file, caption='待诊断的植物', use_column_width=True)

    if st.button("开始 AI 诊断"):
        if not client:
            st.error("请先输入 API Key！")
        else:
            with st.spinner('AI 正在结合环境数据分析中...'):
                try:
                    # 5. 构建 Agent 的推理提示词 (Prompt)
                    # 这里融合了多模态思想：虽然简化版只传文本描述，但逻辑一致
                    prompt = f"""
                    你是一个资深的植物医生。
                    【环境数据】：温度{env_data['temp']}℃，土壤水分{env_data['moisture']}%，光照{env_data['light']} Lux。
                    【用户观察】：用户上传了植物图片。
                    请根据以上信息，判断植物的健康状况，并给出 1. 诊断结论 2. 养护建议（水、肥、光）。
                    """
                    
                    # 调用大模型 (此处以文本模型演示框架，多模态需传入 base64 图片)
                    response = client.chat.completions.create(
                        model="gpt-4o", # 或者使用支持识图的 gpt-4o-mini
                        messages=[{"role": "user", "content": prompt}]
                    )
                    
                    # 6. 输出结果
                    st.success("诊断完成！")
                    st.markdown("### 🩺 诊断报告")
                    st.write(response.choices[0].message.content)
                    
                except Exception as e:
                    st.error(f"分析出错: {e}")

else:
    st.info("请在左侧侧边栏确认环境参数，并上传植物照片开始诊断。")