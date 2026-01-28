import os
import time
import cv2
import json
import shutil
from datetime import datetime

class Recorder:
    def __init__(self, base_dir="history"):
        self.base_dir = base_dir
        self.current_session = []
        self.session_id = None
        
    def start_session(self):
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_session = []
        print(f"开始新会话记录: {self.session_id}")
        
    def record_step(self, img_before, piece_pos, target_pos, press_time, img_after=None):
        """
        记录单次跳跃的数据
        """
        step_data = {
            "timestamp": time.time(),
            "piece_pos": piece_pos,
            "target_pos": target_pos,
            "press_time": press_time,
            # 图像稍后保存，先只存数据
            "img_before": img_before, 
            "img_after": img_after
        }
        self.current_session.append(step_data)
        
    def save_session(self, reason="game_over"):
        """
        将会话数据保存到磁盘
        """
        if not self.session_id or not self.current_session:
            return
            
        session_dir = os.path.join(self.base_dir, f"{self.session_id}_{reason}")
        os.makedirs(session_dir, exist_ok=True)
        
        log_data = []
        
        for i, step in enumerate(self.current_session):
            step_info = {
                "step": i,
                "timestamp": step["timestamp"],
                "piece_pos": step["piece_pos"],
                "target_pos": step["target_pos"],
                "press_time": step["press_time"]
            }
            
            # 保存图片
            # 命名: step_001_before.png, step_001_after.png
            img_before_path = os.path.join(session_dir, f"step_{i:03d}_before.png")
            cv2.imwrite(img_before_path, step["img_before"])
            step_info["img_before_path"] = f"step_{i:03d}_before.png"
            
            if step["img_after"] is not None:
                img_after_path = os.path.join(session_dir, f"step_{i:03d}_after.png")
                cv2.imwrite(img_after_path, step["img_after"])
                step_info["img_after_path"] = f"step_{i:03d}_after.png"
                
            log_data.append(step_info)
            
        # 保存 JSON 日志
        json_path = os.path.join(session_dir, "session_log.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(log_data, f, indent=2, ensure_ascii=False)
            
        print(f"会话数据已保存至: {session_dir}")
        self.current_session = [] # 清空
