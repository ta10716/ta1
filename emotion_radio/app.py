import streamlit as st
import pandas as pd
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.environ["PYTHONUTF8"] = "1"
import json
import base64
from zhipuai import ZhipuAI
from recommend import recommend_songs

# ================= 页面配置 =================
st.set_page_config(page_title="情绪音乐电台", page_icon="🎵", layout="centered")
# ================= 完美无缺、无切边、连贯雪花 =================
snow_css = """
<style>
@keyframes snow-fall-fast {
    0% { background-position: 0px 0px; }
    100% { background-position: -100px 300px; } 
}

@keyframes snow-fall-slow {
    0% { background-position: 0px 0px; }
    100% { background-position: 100px 200px; }
}

.snow-container {
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    pointer-events: none; 
    z-index: 9999; 
    /* 坐标全部控制在 40px 到 260px 之间，避开 0 和 300 的边缘 */
    background-image: 
        radial-gradient(4px 4px at 40px 60px, rgba(255,255,255,0.9), transparent),
        radial-gradient(5px 5px at 120px 180px, rgba(255,255,255,0.7), transparent),
        radial-gradient(3px 3px at 80px 250px, rgba(255,255,255,0.8), transparent),
        radial-gradient(6px 6px at 220px 90px, rgba(255,255,255,0.6), transparent),
        radial-gradient(4px 4px at 260px 210px, rgba(255,255,255,0.9), transparent),
        radial-gradient(5px 5px at 180px 280px, rgba(255,255,255,0.7), transparent),
        radial-gradient(3px 3px at 250px 150px, rgba(255,255,255,0.8), transparent);
    background-size: 300px 300px; 
    animation: snow-fall-fast 10s linear infinite;
}

.snow-container::after {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    /* 同理，远离边缘 */
    background-image: 
        radial-gradient(5px 5px at 150px 190px, rgba(255,255,255,0.8), transparent),
        radial-gradient(3px 3px at 70px 110px, rgba(255,255,255,0.9), transparent),
        radial-gradient(6px 6px at 210px 70px, rgba(255,255,255,0.7), transparent),
        radial-gradient(4px 4px at 90px 220px, rgba(255,255,255,0.8), transparent),
        radial-gradient(7px 7px at 240px 260px, rgba(255,255,255,0.5), transparent);
    background-size: 300px 300px;
    animation: snow-fall-slow 15s linear infinite;
}
</style>
<div class="snow-container"></div>
"""
st.markdown(snow_css, unsafe_allow_html=True)
import base64
import os

# 读取背景图片
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
bg_path = os.path.join(BASE_DIR, "assets", "bg.jpg")

# 将图片转为 base64，用 CSS 设置为全屏背景
with open(bg_path, "rb") as f:
    bg_base64 = base64.b64encode(f.read()).decode()

bg_css = f"""
<style>
/* 设置主背景图 */
[data-testid="stAppViewContainer"] {{
    background-image: url("data:image/jpeg;base64,{bg_base64}");
    background-size: cover;       /* 背景图覆盖全屏 */
    background-position: center 30%;  /* 居中显示 */
    background-attachment: fixed; /* 背景图固定，不随页面滚动 */
    background-repeat: no-repeat;
}}

/* 主内容区加一点半透明黑色遮罩，防止背景太花导致文字看不清 */
[data-testid="stHeader"] {{
    background: rgba(0,0,0,0);
}}

/* 让所有文字变白并加一点阴影，提升可读性 */
h1, h2, h3, h4, h5, h6, p, span, label, .stMarkdown {{
    color: #ffffff !important;
    text-shadow: 1px 1px 3px rgba(0,0,0,0.8); /* 文字阴影，绝杀！ */
}}

/* 侧边栏半透明 */
[data-testid="stSidebar"] {{
    background-color: rgba(0, 0, 0, 0.6) !important;
}}
</style>
"""
st.markdown(bg_css, unsafe_allow_html=True)
st.title("🎵 情绪音乐电台")
st.markdown("输入你现在的想法，我来猜猜你的心情，并为你推荐专属歌单～")
st.info("💡 小提示：如果您使用的是手机，可以点击左上角的 `>>` 箭头展开侧边栏，随时调整推荐歌曲数量和情绪强度哦～")
import base64

# 读取透明图片并转为 base64
import os
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
img_path = os.path.join(BASE_DIR, "assets", "nailong.png")

with open(img_path, "rb") as f:
    img_bytes = f.read()
img_base64 = base64.b64encode(img_bytes).decode()

# 使用 HTML 绝对定位让它悬浮起来
st.markdown(
    f"""
    <div style="position: relative; height: 0;">
        <img src="data:image/png;base64,{img_base64}" 
             style="position: absolute; 
                    top: -135px;  /* 向上位移，数值你可以自己微调 */
                    right: 20px;  /* 靠右对齐，也就是趴在右侧 */
                    width: 220px; /* 图片大小 */
                    z-index: 999;"> <!-- 保证它在最上层，不被输入框遮挡 -->
    </div>
    """, 
    unsafe_allow_html=True
)

# ================= 1. 数据与密钥加载 =================
# 从 Streamlit Secrets 或系统环境变量中安全读取 Key
ZHIPU_API_KEY = st.secrets.get("ZHIPU_API_KEY", os.getenv("ZHIPU_API_KEY", ""))

# 读取曲库
songs_df = pd.read_csv(os.path.join(BASE_DIR, "data", "songs.csv"))

# ================= 2. 虚拟形象配置 =================
IMG_PATH = {
    "快乐": os.path.join(BASE_DIR, "assets", "avatar", "happy.gif"),
    "悲伤": os.path.join(BASE_DIR, "assets", "avatar", "sad.png"),
    "爱": os.path.join(BASE_DIR, "assets", "avatar", "love.gif"),
    "焦虑": os.path.join(BASE_DIR, "assets", "avatar", "anxious.gif"),
    "愤怒": os.path.join(BASE_DIR, "assets", "avatar", "angry.gif"),
    "惊讶": os.path.join(BASE_DIR, "assets", "avatar", "surprise.png")
}
EMOJI_AVATAR = {
    "快乐": "😄", "悲伤": "😢", "爱": "❤️", "焦虑": "😰", "愤怒": "😡", "惊讶": "😲"
}
BUBBLE_TEXT = {
    "快乐": "听起来你今天心情不错！给你挑了些轻快的歌～",
    "悲伤": "抱抱你，先听几首安静治愈的歌吧。",
    "爱": "心里暖暖的呢，来点温柔浪漫的歌陪你～",
    "焦虑": "别急，我帮你选了放松一点的歌单。",
    "愤怒": "先深呼吸～这些歌帮你降降火。",
    "惊讶": "哇，发生什么了？先来首歌压压惊。"
}

# ================= 3. 侧边栏交互 =================
if "history" not in st.session_state:
    st.session_state.history = []

with st.sidebar:
    st.subheader("⚙️ 偏好设置")
    intensity = st.radio("情绪强度：", ["轻度", "中度", "强烈"], index=1, key="intensity_radio")
    top_n = st.slider("推荐歌曲数量：", 3, 50, 10)
    
    st.markdown("---")
    
    # 查看曲库功能
    with st.expander("🎵 查看系统曲库 (点击展开)"):
        filter_emotion = st.selectbox("按情绪筛选：", ["全部", "快乐", "悲伤", "爱", "愤怒", "焦虑", "惊讶"])
        if filter_emotion == "全部":
            display_df = songs_df[["title", "artist", "emotion", "energy"]]
        else:
            display_df = songs_df[songs_df["emotion"] == filter_emotion][["title", "artist", "emotion", "energy"]]
        st.dataframe(display_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("📜 历史心情记录")
    if not st.session_state.history:
        st.caption("还没有记录哦，快去测测吧～")
    else:
        for item in st.session_state.history[-5:]:
            st.write(f"{item['emoji']} **{item['emotion']}** · {item['text'][:10]}...")

# ================= 4. 用户输入区 =================
user_text = st.text_area("✍️ 输入你现在想说的话：", height=100, 
                         placeholder="例如：今天考试终于结束了，好开心！")

if st.button("分析情绪并推荐", type="primary") and user_text.strip():
    with st.spinner("大模型正在深度理解你的心情..."):
        
        # ================= 1. 调用智谱大模型 =================
        try:
            client = ZhipuAI(api_key=ZHIPU_API_KEY)
            
            prompt = f"""
            你是一个高情商、温暖的情感陪伴助手。请分析下面这句话中包含的情绪，并给六种情绪打分。
            这六个词是：【快乐, 悲伤, 爱, 愤怒, 焦虑, 惊讶】。
            打分必须是 0 到 1 之间的浮点数，且六个数字加起来等于 1。
            同时，请你针对用户的这句话，给出**一句简短、贴心、高情商的回应**（比如安慰、恭喜、共情等），字数限制在30字以内。
            请严格只输出一个 JSON 格式，不要包含任何其他解释或代码块符号。格式如下：
            {{
                "emotions": {{"快乐": 0.1, "悲伤": 0.8, "爱": 0.0, "愤怒": 0.0, "焦虑": 0.1, "惊讶": 0.0}},
                "reply": "抱抱你，别太难过了，我会一直陪着你听歌的。"
            }}
            
            句子：{user_text}
            """
            
            response = client.chat.completions.create(
                model="glm-4-flash",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.5, # 稍微调高了一点，让回复更生动
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # 解析 JSON 数据
            import json, re
            try:
                # 正则强行提取花括号内容防翻车
                match = re.search(r'\{.*\}', result_text, re.DOTALL)
                if match:
                    result_text = match.group()
                
                data = json.loads(result_text)
                prob_dict = data["emotions"]
                dynamic_reply = data.get("reply", "")
                
                final_emotion = max(prob_dict, key=prob_dict.get)
                max_prob = prob_dict[final_emotion]
                
                # 如果大模型没生成回复，用固定文案兜底
                final_bubble = dynamic_reply if dynamic_reply else BUBBLE_TEXT.get(final_emotion, "来听听这些歌吧～")
                
            except Exception as parse_error:
                final_emotion = "惊讶"
                max_prob = 1.0
                prob_dict = {e: 0.0 for e in ["快乐", "悲伤", "爱", "愤怒", "焦虑", "惊讶"]}
                prob_dict[final_emotion] = 1.0
                final_bubble = BUBBLE_TEXT.get(final_emotion, "来听听这些歌吧～")

        except Exception as e:
            # ⚠️ 注意这里：st.error 必须比 except 往右缩进 4 个空格！
            st.error(f"大模型调用失败。报错信息：{e}")
            st.stop()
        # ================= 6. 保存历史记录 =================
        st.session_state.history.append({
            "text": user_text,
            "emotion": final_emotion,
            "emoji": EMOJI_AVATAR.get(final_emotion, "🤖")
        })

        # ================= 7. 自定义展示界面 =================
        col1, col2 = st.columns([1.5, 6])
        
        with col1:
            if os.path.exists(IMG_PATH.get(final_emotion, "")):
                with open(IMG_PATH[final_emotion], "rb") as f:
                    img_bytes = f.read()
                img_base64 = base64.b64encode(img_bytes).decode()
                st.markdown(
                    f'<img src="data:image/gif;base64,{img_base64}" width="150" style="border-radius: 15px; box-shadow: 2px 2px 8px rgba(0,0,0,0.1);">', 
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f"<div style='font-size: 100px; text-align: center; line-height: 1;'>{EMOJI_AVATAR.get(final_emotion, '🤖')}</div>", 
                    unsafe_allow_html=True
                )

        with col2:
            st.markdown(
                f"""
                <div style="background-color: #f7f9fc; padding: 20px; border-radius: 15px; border: 1px solid #e1e5ee; border-left: 5px solid #ff4b4b; margin-bottom: 15px; box-shadow: 2px 2px 8px rgba(0,0,0,0.05);">
                    <h3 style="margin-top: 0; color: #333; font-size: 22px;">{final_bubble}</h3>
                    <p style="font-size: 14px; color: #666; margin-bottom: 0;">识别结果：<b>{final_emotion}</b> (大模型置信度 {max_prob:.1%})</p>
                </div>
                """, 
                unsafe_allow_html=True
            )
            
            st.bar_chart(pd.Series(prob_dict))
            
            st.markdown("---")
            st.markdown("🎧 **为你生成的专属歌单：**")
            recs = recommend_songs(prob_dict, songs_df, top_n=top_n, intensity=intensity)
            
            # 引入网页链接编码库
            import urllib.parse
            
            for idx, (_, row) in enumerate(recs.iterrows()):
                song_name = row['title']
                artist = row['artist']
                # 拼接网易云搜索链接，并进行 URL 编码（防止中文和特殊字符报错）
                search_url = f"https://music.163.com/#/search/m/?s={urllib.parse.quote(song_name + ' ' + artist)}"
                
                # 使用 markdown 语法将歌名变成超链接
                st.markdown(f"**{idx + 1}. [{row['title']}]({search_url})** —— {row['artist']}")
                st.caption(f"标签：{row['emotion']} | 氛围值：{row['energy']} | 匹配度：{row['similarity']:.2f}")
