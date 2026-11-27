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
st.title("🎵 情绪音乐电台")
st.markdown("输入你现在的想法，我来猜猜你的心情，并为你推荐专属歌单～")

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
        
        # ================= 5. 调用智谱大模型 =================
        try:
            client = ZhipuAI(api_key=ZHIPU_API_KEY)
            
            prompt = f"""
            你是一个情感分析专家。请分析下面这句话中包含的情绪，并给六种情绪打分。
            这六个词是：【快乐, 悲伤, 爱, 愤怒, 焦虑, 惊讶】。
            打分必须是 0 到 1 之间的浮点数，且六个数字加起来等于 1。
            请严格只输出一个 JSON 格式，不要包含任何其他解释、代码块符号或多余文字。格式如下：
            {{"快乐": 0.1, "悲伤": 0.8, "爱": 0.0, "愤怒": 0.0, "焦虑": 0.1, "惊讶": 0.0}}
            
            句子：{user_text}
            """
            
            response = client.chat.completions.create(
                model="glm-4-flash",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # 解析 JSON 数据
            try:
                if result_text.startswith("```json"):
                    result_text = result_text.replace("```json", "").replace("```", "").strip()
                
                prob_dict = json.loads(result_text)
                final_emotion = max(prob_dict, key=prob_dict.get)
                max_prob = prob_dict[final_emotion]
                
            except Exception as parse_error:
                final_emotion = "惊讶"
                max_prob = 1.0
                prob_dict = {e: 0.0 for e in ["快乐", "悲伤", "爱", "愤怒", "焦虑", "惊讶"]}
                prob_dict[final_emotion] = 1.0
            
            final_bubble = BUBBLE_TEXT.get(final_emotion, "来听听这些歌吧～")
        except Exception as e:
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
            
            for idx, (_, row) in enumerate(recs.iterrows()):
                st.markdown(f"**{idx + 1}. {row['title']}** —— {row['artist']}")
                st.caption(f"标签：{row['emotion']} | 氛围值：{row['energy']} | 匹配度：{row['similarity']:.2f}")
