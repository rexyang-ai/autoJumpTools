import pygetwindow as gw
import pyautogui
import cv2
import numpy as np

class Capturer:
    def __init__(self, window_title="微信"):
        self.window_title = window_title
        self.window = None
        self.update_window()

    def update_window(self):
        try:
            # 可能的窗口标题
            titles = ["跳一跳", "微信", "WeChat"]
            
            valid_windows = []
            
            for title in titles:
                windows = gw.getWindowsWithTitle(title)
                if windows:
                    for w in windows:
                        # 检查是否最小化或太小
                        if w.left <= -32000 or w.top <= -32000 or w.width < 100 or w.height < 100:
                            continue
                        valid_windows.append(w)
            
            self.window = None
            if valid_windows:
                # 选择最可能是游戏的窗口
                # 如果找到“跳一跳”则优先（会在列表中）
                # 或者直接选择标题包含“跳一跳”的
                
                # 排序：1. 标题确切为“跳一跳”，2. 区域大小
                def sort_key(w):
                    score = 0
                    if "跳一跳" in w.title:
                        score += 1000
                    score += w.width * w.height
                    return score
                
                self.window = max(valid_windows, key=sort_key)
                print(f"找到有效窗口：{self.window.title} 位置 {self.window.left}, {self.window.top}, {self.window.width}x{self.window.height}")
            else:
                 print(f"未找到标题为 {titles} 的窗口或已全部最小化。")

            if not self.window:
                print("未找到游戏窗口。")
        except Exception as e:
            print(f"查找窗口错误：{e}")

    def capture(self):
        if self.window:
            try:
                # 确保窗口激活/可见（可选，如果抢占焦点可能会打扰用户）
                # self.window.activate() 
                
                # 捕获区域
                # 注意：如果最小化，window.left/top 可能是负数，但假设它是可见的
                x, y, w, h = self.window.left, self.window.top, self.window.width, self.window.height
                
                # 如有必要调整窗口边框（Windows 10/11 不可见边框）
                # 通常标准边框没问题，但有时需要偏移
                # 目前，捕获整个窗口
                if w > 0 and h > 0:
                    img = pyautogui.screenshot(region=(x, y, w, h))
                    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            except Exception as e:
                print(f"截屏失败：{e}")
                return None
        
        # 后备方案：全屏截图
        img = pyautogui.screenshot()
        return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

    def get_window_rect(self):
        if self.window:
            return (self.window.left, self.window.top, self.window.width, self.window.height)
        return None
