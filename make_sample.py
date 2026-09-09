import cv2
import numpy as np
from pathlib import Path

h, w = 720, 1280
img = np.zeros((h, w, 3), dtype=np.uint8)
img[:] = (50, 50, 50)

# Road Lane markings
cv2.line(img, (w // 2, int(h * 0.4)), (w // 2, h), (0, 215, 255), 8)

# Toll Booth Gantry (top)
cv2.rectangle(img, (0, 0), (w, 70), (30, 41, 59), -1)

# Simulated Motorcycle (dark body)
mx1, my1, mx2, my2 = 480, 280, 780, 680
cv2.rectangle(img, (mx1, my1), (mx2, my2), (30, 30, 30), -1)
cv2.rectangle(img, (mx1, my1), (mx2, my2), (90, 90, 90), 3)

# Simulated License plate (yellow Indian plate)
px1, py1, px2, py2 = 530, 570, 730, 630
cv2.rectangle(img, (px1, py1), (px2, py2), (0, 220, 220), -1)
cv2.rectangle(img, (px1, py1), (px2, py2), (0, 0, 0), 2)
cv2.putText(img, "MH12AB1234", (px1 + 10, py1 + 42), cv2.FONT_HERSHEY_DUPLEX, 0.9, (0, 0, 0), 2)

out_file = Path("test_assets/sample_toll_image.jpg")
out_file.parent.mkdir(parents=True, exist_ok=True)
cv2.imwrite(str(out_file), img)
print(f"Sample test image generated at {out_file}")
