import cv2
import time
import pygetwindow as gw
from capturer import Capturer

def diagnose():
    print("开始诊断...")
    
    print("列出所有窗口:")
    all_windows = gw.getAllWindows()
    for w in all_windows:
        if w.width > 0 and w.height > 0 and w.title:
            print(f" - '{w.title}' 位置 {w.left}, {w.top}, {w.width}x{w.height}")
            
    capturer = Capturer()
    
    if not capturer.window:
        print("错误: 未找到游戏窗口！")
        return
        
    print(f"检测到窗口: {capturer.window.title}")
    print(f"几何信息: {capturer.window.left}, {capturer.window.top}, {capturer.window.width}x{capturer.window.height}")
    
    # 截图
    img = capturer.capture()
    if img is None:
        print("错误: 截图返回 None")
        return
        
    print(f"截图形状: {img.shape}")
    
    # 保存到磁盘
    filename = "diagnosis_capture.png"
    cv2.imwrite(filename, img)
    print(f"已保存截图到 {filename}。请检查是否正确显示了游戏画面。")
    
    # 检查是否纯黑/纯白（失败迹象）
    if img.mean() < 5:
        print("警告: 图像似乎非常暗/全黑。")
    if img.mean() > 250:
        print("警告: 图像似乎非常亮/全白。")

if __name__ == "__main__":
    diagnose()
