import cv2
from detector import Detector
import config

def test():
    img = cv2.imread("diagnosis_capture.png")
    if img is None:
        print("错误: 无法读取 diagnosis_capture.png")
        return

    print(f"图像形状: {img.shape}")
    
    detector = Detector()
    
    # 检测棋子
    piece_pos = detector.find_piece(img)
    print(f"棋子位置: {piece_pos}")
    
    # 检测目标
    target_pos = None
    if piece_pos:
        target_pos = detector.find_target(img, piece_pos)
        print(f"目标位置: {target_pos}")
    else:
        print("未找到棋子，跳过目标检测。")
        
    # 绘制调试信息
    if piece_pos:
        cv2.circle(img, piece_pos, 5, (0, 0, 255), -1)
    if target_pos:
        cv2.circle(img, target_pos, 5, (255, 0, 0), -1)
        
    cv2.imwrite("detection_test.png", img)
    print("已保存 detection_test.png")

if __name__ == "__main__":
    test()
