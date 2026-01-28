import os
import json
import cv2
import numpy as np
import math
import config
from detector import Detector

def analyze():
    history_dir = "history"
    if not os.path.exists(history_dir):
        print("未找到历史记录文件夹。")
        return

    detector = Detector()
    
    # 收集回归数据: (归一化实际距离, 按压时间ms)
    data_points = []
    
    sessions = [d for d in os.listdir(history_dir) if os.path.isdir(os.path.join(history_dir, d))]
    print(f"找到 {len(sessions)} 个历史会话。")
    
    for session in sessions:
        session_path = os.path.join(history_dir, session)
        log_path = os.path.join(session_path, "session_log.json")
        
        if not os.path.exists(log_path):
            continue
        
        with open(log_path, "r", encoding="utf-8") as f:
            steps = json.load(f)
            
        print(f"正在分析会话: {session} ({len(steps)} 步)")
        
        for step in steps:
            # 获取记录的数据
            start_pos = step["piece_pos"] # [x, y]
            aimed_target_pos = step["target_pos"] # [x, y]
            press_time_sec = step["press_time"]
            
            # 检查是否有 img_after
            if "img_after_path" not in step:
                continue
            
            img_after_path = os.path.join(session_path, step["img_after_path"])
            if not os.path.exists(img_after_path):
                continue
            
            img_after = cv2.imread(img_after_path)
            if img_after is None:
                continue
            
            # 在 img_after 中检测棋子落地位置
            landing_pos = detector.find_piece(img_after)
            
            if not landing_pos:
                print(f"  Step {step['step']}: 无法在跳跃后图像中检测到棋子。")
                continue
                
            # 计算距离
            # 1. 计划距离 (Start -> Target)
            aimed_dist = math.sqrt((aimed_target_pos[0] - start_pos[0])**2 + (aimed_target_pos[1] - start_pos[1])**2)
            
            # 2. 实际距离 (Start -> Landing)
            actual_dist = math.sqrt((landing_pos[0] - start_pos[0])**2 + (landing_pos[1] - start_pos[1])**2)
            
            if actual_dist < 10: # 距离太小，可能是误判或原地跳
                continue
            
            # 归一化距离 (根据屏幕宽度调整到 1080p 标准)
            img_width = img_after.shape[1]
            norm_actual_dist = actual_dist * (config.REF_SCREEN_WIDTH / img_width)
            
            # 收集数据点
            data_points.append((norm_actual_dist, press_time_sec * 1000))
            
            ratio = aimed_dist / actual_dist
            status = "准确"
            if ratio > 1.05: status = "跳短了 (Undershot)"
            if ratio < 0.95: status = "跳远了 (Overshot)"
            
            print(f"  Step {step['step']}: 计划 {aimed_dist:.1f}, 实际 {actual_dist:.1f} -> 按压 {press_time_sec*1000:.0f}ms [{status}]")

    if not data_points:
        print("没有足够的数据进行分析。")
        return

    # 线性回归分析 (y = kx + b)
    # x = 归一化实际距离, y = 按压时间(ms)
    X = np.array([p[0] for p in data_points])
    Y = np.array([p[1] for p in data_points])
    
    # 使用 numpy polyfit 进行一次多项式拟合
    k, b = np.polyfit(X, Y, 1)
    
    print("\n" + "="*50)
    print("线性回归分析结果")
    print("="*50)
    print(f"样本数量: {len(data_points)}")
    print(f"拟合公式: Time(ms) = {k:.4f} * Distance + ({b:.4f})")
    print(f"R² (决定系数): {np.corrcoef(X, Y)[0, 1]**2:.4f}")
    
    # 建议参数
    suggested_k = k
    suggested_offset = -b
    
    print("-" * 50)
    print(f"当前参数: K={config.PRESS_COEFFICIENT_REF}, Offset={config.PRESS_OFFSET_MS}")
    print(f"建议参数: K={suggested_k:.4f}, Offset={suggested_offset:.4f}")
    print("-" * 50)
    
    if abs(suggested_offset) < 5:
        print("Offset 很小，可能不需要启用。")
    else:
        print("Offset 显著，建议启用截距修正。")

    # 简单的启发式：如果 R² > 0.8，说明线性关系强，可以更新
    r_squared = np.corrcoef(X, Y)[0, 1]**2
    if r_squared > 0.8: 
        print(f"\nR² ({r_squared:.4f}) 较高，拟合可靠。")
        update_config(suggested_k, suggested_offset)
    else:
        print(f"\n警告：R² ({r_squared:.4f}) 较低，数据离散度大，建议先检查检测稳定性，暂不自动更新系数。")

def update_config(new_coeff, new_offset):
    config_path = "config.py"
    with open(config_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    new_lines = []
    coeff_updated = False
    offset_updated = False
    
    for line in lines:
        if line.strip().startswith("PRESS_COEFFICIENT_REF ="):
            new_lines.append(f"PRESS_COEFFICIENT_REF = {new_coeff:.3f}\n")
            coeff_updated = True
        elif line.strip().startswith("PRESS_OFFSET_MS ="):
            new_lines.append(f"PRESS_OFFSET_MS = {int(new_offset)}\n")
            offset_updated = True
        else:
            new_lines.append(line)
            
    # 如果没找到 OFFSET 定义，可能需要添加（但我们假设 config.py 已经有了）
    if not offset_updated and coeff_updated:
         # 尝试插入到 coeff 后面几行，或者直接忽略（假设用户已手动添加）
         pass

    if coeff_updated:
        with open(config_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        print(f"已自动更新 {config_path} 为推荐值。")

if __name__ == "__main__":
    analyze()
