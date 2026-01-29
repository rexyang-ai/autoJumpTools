# config.py

# 时间系数：每像素距离的毫秒数
# 这是标准 1080px 宽屏幕（例如 1080x1920）的参考系数
# 常见值在 1.35 到 1.45 之间
# 优化后：增加系数以适应长距离，同时通过 Offset 修正短距离
# 恢复标准系数 -> 用户反馈跳太远，是因为 REF_SCREEN_WIDTH 设置过大 (2080) 导致的倍率错误
# 修正回标准 1080p 参考系，并重置系数
PRESS_COEFFICIENT_REF = 1.35
REF_SCREEN_WIDTH = 1080

# 按压时间修正（毫秒）
# 减去一个固定值，以防止短距离跳跃时因系统延迟导致的过冲
# 减少 Offset，之前的值 (528) 可能过大导致跳跃失败
PRESS_OFFSET_MS = 15

# 实际系数计算公式：
# COEFF = PRESS_COEFFICIENT_REF * (REF_SCREEN_WIDTH / CURRENT_SCREEN_WIDTH)
# TIME = DISTANCE * COEFF - PRESS_OFFSET_MS

# 棋子颜色（偏紫）
# OpenCV 的 BGR 格式
# 大致 RGB: (54, 60, 102) -> BGR: (102, 60, 54)
# 我们使用一个范围来捕捉变化
# 扩大颜色范围以适应不同分辨率和渲染差异
PIECE_COLOR_LOWER = [50, 40, 40]
PIECE_COLOR_UPPER = [150, 95, 95]

# 扫描区域配置
# 顶部偏移以跳过分数（高度的比例）
SCAN_START_H_RATIO = 0.3

# 棋子底部偏移修正
# 检测到的棋子底部是最低像素点。
# 实际落地点的“重心”稍微高一点。
# 这取决于棋子大小，但一个固定的微小偏移有帮助。
PIECE_BASE_HEIGHT_OFFSET = 20

# 目标识别 FloodFill 容差
# 增加容差以适应渐变色或纹理方块（如绿色方块）
TARGET_FLOODFILL_TOLERANCE = 15

# 调试模式
DEBUG = True
