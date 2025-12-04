import os
import requests

# Use raw string or forward slashes to avoid escape-sequence issues
img_path = r".\testImg\LB.JPG"   # or: "./tesImg/EB.JPG"

if not os.path.exists(img_path):
    print("File not found:", os.path.abspath(img_path))
    raise SystemExit(1)

url = "http://localhost:5000/upload"
with open(img_path, "rb") as f:
    files = {"image": f}
    resp = requests.post(url, files=files)

print(resp.status_code)
print(resp.text)