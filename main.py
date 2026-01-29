import time
import cv2
import math
import numpy as np
import random
import keyboard
import pyautogui
from capturer import Capturer
from detector import Detector
from recorder import Recorder
import config

def smart_sleep(seconds):
    """
    休眠 'seconds' 秒，但每 0.05 秒检查一次 'q' 键。
    如果按下 'q' 返回 True，否则返回 False。
    """
    end_time = time.time() + seconds
    while time.time() < end_time:
        if keyboard.is_pressed('q'):
            return True
        time.sleep(0.05)
    return False

def main():
    print("正在初始化自动跳一跳工具...")
    capturer = Capturer()
    detector = Detector()
    recorder = Recorder()
    
    print("--------------------------------------------------")
    print("  [s]  : 开始 / 停止自动跳跃")
    print("  [q]  : 退出程序（如果忙碌请长按）")
    print("--------------------------------------------------")
    
    running = False
    recorder.start_session()
    
    while True:
        # 检查退出
        if keyboard.is_pressed('q'):
            print("\n正在退出...")
            break
            
        # 检查开始/停止
        if keyboard.is_pressed('s'):
            running = not running
            state_str = "运行中" if running else "已停止"
            print(f"\n>>> 状态: {state_str}")
            
            if running:
                recorder.start_session()
            else:
                # 停止时保存数据
                if recorder.current_session:
                    print("正在保存本次会话数据...")
                    recorder.save_session(reason="manual_stop")
                
            # 释放所有鼠标按键以防万一
            pyautogui.mouseUp()
            time.sleep(0.5) # 防抖
            
        if running:
            # 1. 截屏
            img = capturer.capture()
            if img is None:
                print("截屏失败。")
                if smart_sleep(1): break
                continue
            
            # 检查游戏结束
            if detector.check_game_over(img):
                print("检测到游戏结束！正在保存数据...")
                recorder.save_session(reason="game_over")
                print("等待 3 秒后继续检测...")
                if smart_sleep(3): break
                # 重置会话
                recorder.start_session()
                continue
                
            # 2. 检测
            piece_pos = detector.find_piece(img)
            if piece_pos:
                target_pos = detector.find_target(img, piece_pos)
            else:
                target_pos = None
                print("未找到棋子。")

            # 调试视图
            debug_img = img.copy()
            if piece_pos:
                cv2.circle(debug_img, piece_pos, 5, (0, 0, 255), -1)
            if piece_pos and target_pos:
                cv2.circle(debug_img, target_pos, 5, (255, 0, 0), -1)
                cv2.line(debug_img, piece_pos, target_pos, (0, 255, 0), 2)
            
            # 显示调试窗口
            h, w = debug_img.shape[:2]
            scale = 0.5
            resized = cv2.resize(debug_img, (int(w*scale), int(h*scale)))
            cv2.imshow("Debug", resized)
            # 使用带小延迟的 waitKey 允许 UI 更新
            # 但手动检查 'q' 以获得更好的响应
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

            if piece_pos and target_pos:
                # 3. 计算距离
                distance = math.sqrt((target_pos[0] - piece_pos[0])**2 + (target_pos[1] - piece_pos[1])**2)
                
                # 4. 计算按压时间
                screen_width = img.shape[1]
                press_coefficient = config.PRESS_COEFFICIENT_REF * (config.REF_SCREEN_WIDTH / screen_width)
                
                # 引入 Offset 修正 (y = kx - b)
                # 对短距离防止过冲，对长距离增加力度
                press_time_ms = distance * press_coefficient - config.PRESS_OFFSET_MS
                press_time_sec = press_time_ms / 1000.0
                
                # 限制时间范围
                press_time_sec = max(0.08, min(press_time_sec, 2.0))
                
                print(f"距离: {distance:.1f} | 系数: {press_coefficient:.2f} | 时间: {press_time_sec:.3f}s")
                
                # 记录数据（跳跃前）
                recorder.record_step(img.copy(), piece_pos, target_pos, press_time_sec)
                
                # 5. 跳跃
                # 获取窗口矩形以计算点击偏移
                rect = capturer.get_window_rect()
                if rect:
                    win_x, win_y, win_w, win_h = rect
                    # 在“安全”区域点击（例如，下半部分中心）以避开 UI 元素
                    # 稍微随机化
                    # 用户要求：鼠标放在屏幕的靠上部分位置，避免跳结束后误点再玩一局等按钮
                    # 将点击区域上移至 20%-30% 高度处
                    click_x = win_x + win_w // 2 + random.randint(-50, 50)
                    click_y = win_y + int(win_h * 0.25) + random.randint(-50, 50)
                else:
                    click_x = piece_pos[0]
                    click_y = piece_pos[1]
                
                # 执行按压
                pyautogui.mouseDown(x=click_x, y=click_y)
                
                # 等待按压时间，但允许中断
                if smart_sleep(press_time_sec):
                    pyautogui.mouseUp(x=click_x, y=click_y)
                    print("跳跃过程中断！")
                    break
                    
                pyautogui.mouseUp(x=click_x, y=click_y)
                
                # 6. 等待动画
                # 随机化等待时间（1.0s 到 1.5s 通常足够）
                sleep_time = 1.2 + random.random() * 0.5
                if smart_sleep(sleep_time): break

                # 捕获跳跃后的图像（可选，用于验证）
                img_after = capturer.capture()
                if recorder.current_session:
                    recorder.current_session[-1]["img_after"] = img_after
                
            else:
                # 如果检测失败，稍作等待
                if smart_sleep(0.5): break
        else:
            # 空闲
            cv2.imshow("Debug", np.zeros((200, 200, 3), dtype=np.uint8))
            if cv2.waitKey(100) & 0xFF == ord('q'):
                break

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
