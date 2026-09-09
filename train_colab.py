"""
============================================================
  TRAINING SCRIPT — Run this on Google Colab
  Run once to produce best.pt then use locally
============================================================
"""

# ── Step 1: Install dependencies ──────────────────────────
# !pip install ultralytics

# ── Step 2: Download dataset from Kaggle ──────────────────
# import os, json
# os.makedirs('/root/.kaggle', exist_ok=True)
# kaggle_creds = {"username": "YOUR_KAGGLE_USERNAME", "key": "YOUR_KAGGLE_KEY"}
# with open('/root/.kaggle/kaggle.json', 'w') as f:
#     json.dump(kaggle_creds, f)
# os.chmod('/root/.kaggle/kaggle.json', 600)
# !pip install kaggle
# !kaggle datasets download -d aneesarom/rider-with-helmet-without-helmet-number-plate
# !unzip rider-with-helmet-without-helmet-number-plate.zip -d dataset/

# ── Step 3: Fix data.yaml ──────────────────────────────────
import os

yaml_content = """path: /content/dataset
train: train/images
val: val/images

nc: 4
names: ["with helmet", "without helmet", "rider", "number plate"]
"""
with open('/content/dataset/data.yaml', 'w') as f:
    f.write(yaml_content)
print("data.yaml created!")

# ── Step 4: Split val if missing ──────────────────────────
import shutil, random

os.makedirs('/content/dataset/val/images', exist_ok=True)
os.makedirs('/content/dataset/val/labels', exist_ok=True)

images = os.listdir('/content/dataset/train/images')
val_images = random.sample(images, int(len(images) * 0.2))

for img in val_images:
    shutil.move(f'/content/dataset/train/images/{img}',
                f'/content/dataset/val/images/{img}')
    label = img.replace('.jpg', '.txt').replace('.png', '.txt')
    src   = f'/content/dataset/train/labels/{label}'
    if os.path.exists(src):
        shutil.move(src, f'/content/dataset/val/labels/{label}')

print(f"Moved {len(val_images)} images to val!")

# ── Step 5: Train ─────────────────────────────────────────
from ultralytics import YOLO

model = YOLO('yolo11s.pt')

model.train(
    data    = '/content/dataset/data.yaml',
    epochs  = 50,
    imgsz   = 640,
    batch   = 16,
    name    = 'toll_detector',
    project = '/content/runs/train',

    # Built-in augmentation
    hsv_h   = 0.015,
    hsv_s   = 0.7,
    hsv_v   = 0.4,
    degrees = 10,
    translate = 0.1,
    scale   = 0.5,
    fliplr  = 0.5,
    mosaic  = 1.0,
)

print("Training complete!")
print("Best weights: /content/runs/train/toll_detector/weights/best.pt")

# ── Step 6: Download best.pt to your PC ───────────────────
from google.colab import files
files.download('/content/runs/train/toll_detector/weights/best.pt')
