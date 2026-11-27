from huggingface_hub import hf_hub_download
import shutil, os

target_dir = r"D:/emotion_radio/data"

os.makedirs(target_dir, exist_ok=True)

path = hf_hub_download(
    repo_id="TIX007/chinese-sentiment",
    filename="data/train.csv",
    repo_type="dataset"
)
shutil.copy(path, os.path.join(target_dir, "train.csv"))
print("已下载到：", os.path.join(target_dir, "train.csv"))