# modules/image_utils.py
import cv2
import numpy as np
import base64
from PIL import Image, ImageOps
import io

def create_thumbnail(image_source, size=(80, 80)):
    """
    将图片（路径或OpenCV格式）转为固定尺寸的略缩图
    采用先缩放、后中心裁切的方式
    """
    if isinstance(image_source, str):
        img = Image.open(image_source)
    else:
        # 如果是OpenCV格式(BGR)
        img = Image.fromarray(cv2.cvtColor(image_source, cv2.COLOR_BGR2RGB))
    
    # ImageOps.fit 会自动进行等比例缩放并从中心裁切
    thumb = ImageOps.fit(img, size, Image.Resampling.LANCZOS)
    
    # 转为 base64
    buffered = io.BytesIO()
    thumb.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode()

def process_ros_image(msg):
    """处理ROS传来的图像数据"""
    try:
        if 'data' in msg:
            encoded_data = np.frombuffer(base64.b64decode(msg['data']), np.uint8)
            frame = cv2.imdecode(encoded_data, cv2.IMREAD_COLOR)
            return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    except Exception as e:
        print(f"Decode error: {e}")
    return None
