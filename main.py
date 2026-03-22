import cv2
from pyzbar.pyzbar import decode
import webbrowser
import time
import numpy as np
import sys
import os

def resource_path(relative_path):
    """获取打包后资源的绝对路径"""
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

def isurl(text):
    if text.startswith(('http://', 'https://', 'ftp://')):
        return True
    if text.startswith(('weixin://', 'wxp://')):
        return True
    return False




def decode_qr(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    objects = decode(gray)
    if not objects:
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                       cv2.THRESH_BINARY, 11, 2)
        objects = decode(thresh)
    return objects


def decode_with_wechat(image, detector):
    res, points = detector.detectAndDecode(image)
    objects = []
    if res:
        for i, data in enumerate(res):
            if not data:
                continue
            # 创建简单的对象，模拟 pyzbar 返回的结构
            class WeChatObj:
                pass
            obj = WeChatObj()
            obj.data = data.encode('utf-8')
            obj.type = 'QRCODE'
            if points is not None and len(points) > i:
                pts = points[i].reshape(-1, 2).astype(int)  # 转为整数坐标
                obj.polygon = pts
                # 计算外接矩形
                x = min(pts[:, 0])
                y = min(pts[:, 1])
                w = max(pts[:, 0]) - x
                h = max(pts[:, 1]) - y
                class Rect:
                    pass
                rect = Rect()
                rect.left = x
                rect.top = y
                rect.width = w
                rect.height = h
                obj.rect = rect
            else:
                obj.polygon = None
                obj.rect = None
            objects.append(obj)
    return objects


def camera(mode='normal'):
    cap = cv2.VideoCapture(0)

    detector = None
    if mode == 'wechat':
        detect_prototxt = resource_path("models/detect.prototxt")
        detect_caffemodel = resource_path("models/detect.caffemodel")
        sr_prototxt = resource_path("models/sr.prototxt")
        sr_caffemodel = resource_path("models/sr.caffemodel")
        if not all(os.path.exists(f) for f in [detect_prototxt, detect_caffemodel, sr_prototxt, sr_caffemodel]):
            return
        detector = cv2.wechat_qrcode.WeChatQRCode(detect_prototxt, detect_caffemodel,
                                                  sr_prototxt, sr_caffemodel)

    print("按 'Esc' 键或点击窗口 'X' 按钮退出。")
    print("识别到网址后将自动在浏览器中打开（相同网址5秒内不会重复打开）。")

    chuangkou = 'output'
    cv2.namedWindow(chuangkou)

    lasturl = None  # 记录上一次的网址
    lasttime = 0  # 记录上一次的时间
    cooltime = 5  # 扫描冷却时间

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        if mode == 'normal':
            objects = decode_qr(frame)
        else:
            objects = decode_with_wechat(frame, detector)

        if objects:
            obj = objects[0]
            data = obj.data.decode('utf-8')


            points = obj.polygon
            if points is not None and len(points) >= 4:
                if hasattr(points[0], 'x'):  # pyzbar 的 Point 对象
                    pts = [[[int(p.x), int(p.y)]] for p in points]
                else:
                    pts = [[[int(p[0]), int(p[1])]] for p in points]
                cv2.polylines(frame, [np.array(pts)], True, (0, 255, 0), 3)




            #冷却时间的代码，当冷却时间超过5秒，会重新扫描，或者和上次不一样了也会打开
            if isurl(data):
                now = time.time()
                if data != lasturl or (now - lasttime > cooltime):
                    print(f"识别到网址，正在自动打开: {data}")
                    if data.startswith(('weixin://', 'wxp://')):
                        os.startfile(data)
                    else:
                        webbrowser.open(data)
                    lasturl, lasttime = data, now

        cv2.imshow(chuangkou, frame)
        if cv2.waitKey(1) & 0xFF == 27 or cv2.getWindowProperty(chuangkou, cv2.WND_PROP_VISIBLE) < 1:
            break

    cap.release()
    cv2.destroyAllWindows()


def useimage(mode='normal'):
    detector = None
    if mode == 'wechat':
        detect_prototxt = resource_path("models/detect.prototxt")
        detect_caffemodel = resource_path("models/detect.caffemodel")
        sr_prototxt = resource_path("models/sr.prototxt")
        sr_caffemodel = resource_path("models/sr.caffemodel")
        if not all(os.path.exists(f) for f in [detect_prototxt, detect_caffemodel, sr_prototxt, sr_caffemodel]):
            return
        detector = cv2.wechat_qrcode.WeChatQRCode(detect_prototxt, detect_caffemodel,sr_prototxt, sr_caffemodel)

    print("按回车可退出程序")
    while True:
        image_path = input("\n请输入图片路径: ").strip()
        if not image_path:
            break

        img = cv2.imread(image_path)
        if img is None:
            print(f"错误：无法读取图片 '{image_path}'")
            continue
        if mode == 'normal':
            objects = decode_qr(img)
        else:
            objects = decode_with_wechat(img, detector)

        if not objects:
            print("图片中未发现二维码或条形码")
        else:
            for obj in objects:
                data = obj.data.decode('utf-8')
                print(f"图片识别结果 [{obj.type}]: {data}")
                if isurl(data):
                    print(f"正在打开: {data}")
                    if data.startswith(('weixin://', 'wxp://')):
                        os.startfile(data)
                    else:
                        webbrowser.open(data)


if __name__ == "__main__":
    print("二维码/条形码扫描识别工具")
    print("1. 开启摄像头实时扫描")
    print("2. 从图片文件识别（通过图片地址）")
    print("3. 摄像头识别（增强模式，可识别一些微信二维码）")
    print("4. 图片文件识别（增强模式，可识别一些微信二维码）")

    choice = input("请选择功能 (1-4): ")

    if choice == '1':
        camera(mode='normal')
    elif choice == '2':
        useimage(mode='normal')
    elif choice == '3':
        camera(mode='wechat')
    elif choice == '4':
        useimage(mode='wechat')
    else:
        print("无效选择")