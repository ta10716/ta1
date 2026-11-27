import pandas as pd
import numpy as np

EMOTIONS = ["快乐", "悲伤", "爱", "愤怒", "焦虑", "惊讶"]

def recommend_songs(prob_dict, songs_df, top_n=5, intensity="中度"):
    # 1. 根据情绪强度，先过滤一波歌曲
    if intensity == "轻度":
        filtered = songs_df[songs_df["energy"] <= 0.5]
        if not filtered.empty:
            songs_df = filtered
    elif intensity == "强烈":
        filtered = songs_df[songs_df["energy"] >= 0.5]
        if not filtered.empty:
            songs_df = filtered

    # 2. 计算每一首歌的基础权重（直接映射大模型输出的概率）
    def get_weight(emotion_label):
        return prob_dict.get(emotion_label, 0.0)

    songs_df = songs_df.copy()
    songs_df["weight"] = songs_df["emotion"].apply(get_weight)
    
    # 3. 如果某种情绪概率极低（比如0），过滤掉对应的歌，防止污染随机池
    valid_songs = songs_df[songs_df["weight"] > 0.01]
    
    # 如果因为过滤太狠导致没歌了，就退回原曲库
    if len(valid_songs) < top_n:
        valid_songs = songs_df

    # 4. 终极核心：加权随机采样（综合所有心情比例，每一首歌都有机会）
    # pandas 的 sample 函数，weights 参数会自动将所有 weight 归一化为概率
    sample_size = min(top_n, len(valid_songs))
    result = valid_songs.sample(n=sample_size, weights="weight")
    
    # 5. 为了界面好看，把相似度（其实就是对应的概率）作为一列返回
    result["similarity"] = result["weight"]
    
    # 按相似度降序排一下展示顺序
    result = result.sort_values("similarity", ascending=False)
    
    return result[["title", "artist", "emotion", "energy", "tags", "similarity"]]