import cv2
import numpy as np
import math
import config

import os

class Detector:
    def __init__(self):
        # 棋子颜色范围 (BGR)
        self.piece_lower = np.array(config.PIECE_COLOR_LOWER)
        self.piece_upper = np.array(config.PIECE_COLOR_UPPER)
        
        # 尝试加载“再玩一局”模板
        self.game_over_template = None
        template_path = "resources/game_over_template.png"
        if os.path.exists(template_path):
            self.game_over_template = cv2.imread(template_path, cv2.IMREAD_GRAYSCALE)
            print("已加载游戏结束模板。")
        else:
            print("未找到游戏结束模板 (resources/game_over_template.png)，将使用备用检测策略。")

    def check_game_over(self, img):
        """
        检查是否处于“再玩一局”界面
        """
        if self.game_over_template is not None:
            t_h, t_w = self.game_over_template.shape[:2]
            i_h, i_w = img.shape[:2]
            
            # 检查图像是否比模板小，如果是，则无法匹配（且会导致 OpenCV 崩溃）
            if i_h < t_h or i_w < t_w:
                print(f"警告: 截图尺寸 ({i_w}x{i_h}) 小于游戏结束模板尺寸 ({t_w}x{t_h})，跳过检测。")
                return False

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            # 尝试多尺度匹配（可选），或者简单匹配
            # 鉴于模板大小固定，如果游戏窗口缩放，直接匹配可能失败。
            # 这里我们简单添加一个保护，防止崩溃。
            
            try:
                res = cv2.matchTemplate(gray, self.game_over_template, cv2.TM_CCOEFF_NORMED)
                threshold = 0.8
                loc = np.where(res >= threshold)
                if len(loc[0]) > 0:
                    return True
            except cv2.error as e:
                print(f"模板匹配错误: {e}")
                return False
        
        # 备用策略：如果无法使用模板，我们无法确切知道。
        # 但通常如果找不到棋子，我们会怀疑是游戏结束。
        # 此函数仅在有确切证据时返回 True。
        return False

    def find_piece(self, img):
        """
        查找棋子底部中心。
        返回 (x, y)
        """
        h, w, _ = img.shape
        
        # 裁剪底部部分进行扫描（优化）
        # 棋子通常在下 3/4 区域
        scan_start_y = int(h * config.SCAN_START_H_RATIO)
        scan_img = img[scan_start_y:, :, :]
        
        # 颜色阈值处理
        mask = cv2.inRange(scan_img, self.piece_lower, self.piece_upper)
        
        # 查找轮廓
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        max_area = 0
        piece_contour = None
        
        for cnt in contours:
            area = cv2.contourArea(cnt)
            # 过滤小噪点
            if area > 100:
                if area > max_area:
                    max_area = area
                    piece_contour = cnt
        
        # 备用：如果标准范围找不到，尝试更宽的范围（或 HSV 空间，这里暂且简单扩大）
        if piece_contour is None:
             # 尝试更宽松的阈值
             # BGR 范围：更宽的紫色/深色
             fallback_lower = np.array([40, 30, 30])
             fallback_upper = np.array([160, 100, 100])
             mask = cv2.inRange(scan_img, fallback_lower, fallback_upper)
             contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
             for cnt in contours:
                area = cv2.contourArea(cnt)
                if area > 100:
                    if area > max_area:
                        max_area = area
                        piece_contour = cnt

        if piece_contour is not None:
            # 找到轮廓的最底点
            # 这是棋子的“脚”
            # 轮廓形状为 (N, 1, 2)
            points = piece_contour[:, 0, :]
            # 按 Y 降序排序，然后按 X
            # 实际上我们想要最底行的中心
            
            # 简单方法：边界框
            x, y, w_rect, h_rect = cv2.boundingRect(piece_contour)
            
            # 2. 找到最低点 (最大 Y)
            # piece_contour 是 [[[x, y]], ...] 数组
            # 我们想要具有最大 Y 的点。
            # 如果有多个点具有相同的最大 Y，取平均 X。
            
            points = piece_contour[:, 0, :] # Shape (N, 2)
            max_y = np.max(points[:, 1])
            
            # 获取 max_y 处的所有点（或非常接近的点，例如 2 像素内）
            bottom_points = points[points[:, 1] >= max_y - 2]
            
            if len(bottom_points) > 0:
                center_x = int(np.mean(bottom_points[:, 0]))
                # 计算相对于 ROI 的局部 Y
                local_center_y = int(np.mean(bottom_points[:, 1]))
                # 全局 Y
                center_y = scan_start_y + local_center_y - config.PIECE_BASE_HEIGHT_OFFSET
            else:
                center_x = x + w_rect // 2
                center_y = scan_start_y + y + h_rect - config.PIECE_BASE_HEIGHT_OFFSET

            if config.DEBUG:
                # 绘制调试信息
                cv2.rectangle(img, (x, scan_start_y + y), (x + w_rect, scan_start_y + y + h_rect), (0, 255, 0), 2)
                cv2.circle(img, (int(center_x), int(center_y)), 5, (0, 0, 255), -1)
                
            return (int(center_x), int(center_y))
            
        return None

    def find_target(self, img, piece_pos):
        """
        查找目标方块中心。
        返回 (x, y)
        """
        if not piece_pos:
            return None
            
        px, py = piece_pos
        h, w, _ = img.shape
        
        # 扫描范围：
        # Y：从 1/3 高度到 piece_y
        # 增加顶部偏移以避开分数显示区域
        scan_start_y = h // 3
        scan_end_y = py - 20 # 不要扫描棋子本身
        
        if scan_end_y <= scan_start_y:
            scan_end_y = py
            
        # 我们需要检测背景颜色以查找“非背景”物体
        # 假设左上角像素是背景（或右上角）
        # 我们采样几个点
        bg_color = img[10, 10] # 左上角
        
        # 转换为 Canny 进行边缘检测？
        # 或者仅用色差
        
        # Canny 算法适合边缘检测
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        # 调整阈值以检测低对比度边缘（如浅色背景上的绿色方块）
        # 降低阈值以检测更微弱的边缘
        edges = cv2.Canny(blurred, 20, 100)
        
        # 我们从上到下扫描以找到第一条边
        # 但必须忽略棋子的 x 范围，以免如果棋子很高时检测到棋子头部
        # 虽然我们将 scan_end_y 设置为 py，但棋子头部可能更高？
        # 棋子通常在目标下方，但如果刚跳过，我们在当前方块上。
        # 目标是下一个方块。
        
        # 重要：我们必须忽略当前方块（棋子所在的方块）。
        # 但等等，“find_piece”找到的是棋子。棋子在当前方块上。
        # 目标是另一个方块。
        # 所以我们查找不是棋子也不是当前方块的方块。
        # 通常目标在棋子的左侧或右侧。
        
        # 简单逻辑：在扫描区域中找到最高的物体。
        # 如果最高物体的 X 接近棋子 X，忽略它（它是棋子或当前方块）。
        # 实际上，因为我们从顶部扫描，目标通常是屏幕上最高的物体（除了分数字本等）。
        # 分数字本在最顶部。 scan_start_y = h // 4 应该会跳过它。
        
        target_x = 0
        target_y = 0
        found = False
        
        # 迭代行
        # 我们直接访问像素或使用 numpy 操作以提高速度
        # 使用 Canny 边缘比颜色更安全，因为方块颜色会变
        
        # 过滤边缘：移除棋子区域
        # 屏蔽棋子周围的列
        # piece_width_approx = 60
        # 动态计算棋子屏蔽宽度 (约 10% 屏幕宽度)
        piece_width_approx = int(w * 0.10)
        edges[:, max(0, px - piece_width_approx):min(w, px + piece_width_approx)] = 0
        
        # 过滤边缘：移除屏幕边界（噪点、分数等）
        # 增加边距以避免检测到窗口边框
        border_margin = int(w * 0.05) # 5% 的边距
        edges[:, :border_margin] = 0
        edges[:, w-border_margin:] = 0
        
        # 查找边缘中的非零点
        # argwhere 返回 (y, x)
        points = np.argwhere(edges[scan_start_y:scan_end_y, :])
        
        if len(points) > 0:
            # 最高点（最小 y）
            top_point = points[0]
            top_y = top_point[0] + scan_start_y
            top_x = top_point[1]
            
            # 这是目标方块的顶点
            target_top_x = top_x
            target_top_y = top_y
            
            # 现在我们需要找到中心。
            # 策略：
            # 1. 寻找白点（最高优先级）。
            # 2. 如果没有白点，使用几何方法。
            
            # 检查白点
            # 白点颜色约为 (245, 245, 245)
            # 我们在方块附近搜索
            # 在顶点周围创建 ROI
            roi_h = 200
            roi_w = 200
            roi_y1 = max(0, top_y - 50)
            roi_y2 = min(h, top_y + 150)
            roi_x1 = max(0, top_x - 100)
            roi_x2 = min(w, top_x + 100)
            
            roi = img[roi_y1:roi_y2, roi_x1:roi_x2]
            
            # 白色范围
            lower_white = np.array([240, 240, 240])
            upper_white = np.array([255, 255, 255])
            white_mask = cv2.inRange(roi, lower_white, upper_white)
            
            white_points = np.argwhere(white_mask > 0)
            if len(white_points) > 10: # 如果找到有意义的白色斑点
                # 白色斑点中心
                cy, cx = np.mean(white_points, axis=0)
                target_x = int(cx) + roi_x1
                target_y = int(cy) + roi_y1
                found = True
                if config.DEBUG:
                    cv2.circle(img, (target_x, target_y), 5, (255, 0, 0), -1)
                return (int(target_x), int(target_y))
            
            # 如果没有白点，使用 FloodFill 查找顶面质心
            # 这可以准确处理正方形（菱形视图）和圆形（椭圆）。
            
            # Flood fill 种子点：顶点稍下方
            # 我们假设顶点是方块的顶角
            seed_x = top_x
            seed_y = top_y + 3 # 向下移动一点以进入颜色区域
            
            # 安全检查
            if seed_y >= h or seed_x >= w:
                return (top_x, top_y + 30)
                
            # 创建 floodFill 掩码
            # 掩码大小需要比图像大 2 像素
            h_mask, w_mask = h + 2, w + 2
            mask_ff = np.zeros((h_mask, w_mask), np.uint8)
            
            # FloodFill 参数
            # LoDiff 和 UpDiff：颜色变化容差
            # 降低容差以避免泄漏到背景或图案中
            # 增加容差以适应表面渐变（如绿色方块）
            tol = config.TARGET_FLOODFILL_TOLERANCE
            lo_diff = (tol, tol, tol)
            up_diff = (tol, tol, tol)
            
            # 我们在副本上操作，以免弄乱原始图像
            ff_img = img.copy()
            
            # 执行 FloodFill
            try:
                # 使用 MASK_ONLY 模式获取掩码区域
                flags = 4 | (255 << 8) | cv2.FLOODFILL_FIXED_RANGE | cv2.FLOODFILL_MASK_ONLY
                cv2.floodFill(ff_img, mask_ff, (seed_x, seed_y), (255, 0, 0), lo_diff, up_diff, flags)
                
                # 掩码现在包含填充区域（值为 255？）
                # 实际上，掩码值被设置为 flags 中指定的值 (255)
                # 但我们需要从掩码中提取“斑点”
                
                # 裁剪掩码到图像大小
                roi_mask = mask_ff[1:h+1, 1:w+1]
                
                # 查找掩码中的非零点
                points_y, points_x = np.where(roi_mask > 0)
                
                # 合理性检查 1：区域大小
                if len(points_y) > 20: 
                    # 计算质心
                    center_x = np.mean(points_x)
                    center_y = np.mean(points_y)
                    
                    # 合理性检查 2：距离顶点的距离
                    # 质心不应太远（例如，最大 150px）
                    dist_from_top = math.sqrt((center_x - top_x)**2 + (center_y - top_y)**2)
                    
                    if dist_from_top > 120:
                        # 太远，可能是泄漏。回退。
                        raise Exception("FloodFill centroid too far from top vertex")
                        
                    target_x = center_x
                    target_y = center_y
                else:
                    raise Exception("FloodFill area too small")

            except Exception as e:
                # print(f"FloodFill 错误: {e}") # 静默错误
                # 回退到形状分析（最大宽度）

                # 为最大宽度法准备膨胀边缘
                kernel = np.ones((3,3), np.uint8)
                dilated_edges = cv2.dilate(edges, kernel, iterations=1)
                    
                # 使用之前的最大宽度逻辑作为后备
                max_width = 0
                best_y = top_y
                best_x = top_x
                scan_height_limit = 150
                
                for y_offset in range(0, scan_height_limit):
                    curr_y = top_y + y_offset
                    if curr_y >= scan_end_y: break
                    row_idx = curr_y - scan_start_y
                    if row_idx >= dilated_edges.shape[0]: break
                    
                    row = dilated_edges[row_idx, :]
                    x_start = max(0, top_x - 150)
                    x_end = min(w, top_x + 150)
                    row_segment = row[x_start:x_end]
                    non_zeros = np.nonzero(row_segment)[0]
                    
                    if len(non_zeros) >= 2:
                        width = non_zeros[-1] - non_zeros[0]
                        curr_mid_x = x_start + (non_zeros[0] + non_zeros[-1]) // 2
                        
                        if width > max_width: 
                            max_width = width
                            best_y = curr_y
                            best_x = curr_mid_x
                        elif width >= max_width * 0.95:
                            pass
                        else:
                            if max_width > 20 and width < max_width * 0.7:
                                break
                
                target_x = best_x
                target_y = best_y

            if config.DEBUG:
                cv2.circle(img, (target_top_x, target_top_y), 3, (0, 255, 255), -1)
                cv2.circle(img, (int(target_x), int(target_y)), 5, (255, 0, 0), -1)
            
            return (int(target_x), int(target_y))

        return None
