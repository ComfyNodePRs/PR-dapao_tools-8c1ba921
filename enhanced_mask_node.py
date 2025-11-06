import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageDraw
try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("[EnhancedMaskNode] Warning: cv2 not available, feather effect will be disabled")

class EnhancedMaskNode:
    """
    增强版遮罩节点，支持图像定位和遮罩生成
    """
    
    # 添加热重载支持
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """支持热重载的变更检测 - 兼容LG_HotReload插件"""
        # 返回None让LG_HotReload插件处理热重载
        # 这样可以避免与插件的冲突
        return None
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image1": ("IMAGE",),  # 背景图像
                "image2": ("IMAGE",),  # 要定位的图像
                "x_position": ("FLOAT", {
                    "default": 0.5,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01
                }),
                "y_position": ("FLOAT", {
                    "default": 0.5,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01
                }),
                "feather": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 100,
                    "step": 1
                }),
                "image2_opacity": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.01
                }),
                "output_width": ("INT", {
                    "default": 512,
                    "min": 0,
                    "max": 4096,
                    "step": 1
                }),
                "output_height": ("INT", {
                    "default": 512,
                    "min": 0,
                    "max": 4096,
                    "step": 1
                }),
            },
            "optional": {
                "image2_mask": ("MASK",),
            }
        }
    
    RETURN_TYPES = ("IMAGE", "MASK")
    RETURN_NAMES = ("result_image", "mask")
    FUNCTION = "process_image"
    CATEGORY = "dapao"
    
    def constrain_image2_size(self, image1, image2):
        """约束图2的尺寸，确保最长边不超过图1的对应边"""
        # 获取图像尺寸
        h1, w1 = image1.shape[1:3]  # [B, H, W, C]
        h2, w2 = image2.shape[1:3]  # [B, H, W, C]
        
        # 计算缩放比例
        scale_w = w1 / w2 if w2 > w1 else 1.0
        scale_h = h1 / h2 if h2 > h1 else 1.0
        scale = min(scale_w, scale_h)
        
        if scale < 1.0:
            # 需要缩放
            new_h = int(h2 * scale)
            new_w = int(w2 * scale)
            
            print(f"缩放图2: 原始尺寸 {w2}x{h2} -> 新尺寸 {new_w}x{new_h}, 缩放比例: {scale:.3f}")
            
            # 使用双线性插值缩放
            image2_scaled = F.interpolate(
                image2.permute(0, 3, 1, 2),  # [B, C, H, W]
                size=(new_h, new_w),
                mode='bilinear',
                align_corners=False
            ).permute(0, 2, 3, 1)  # [B, H, W, C]
            
            return image2_scaled
        else:
            print(f"图2尺寸 {w2}x{h2} 无需缩放")
            return image2
    
    def position_image2(self, image1, image2, x_position, y_position, image2_opacity=1.0, image2_mask=None):
        """将图2放置到图1上的指定位置，支持透明度控制和遮罩控制"""
        # 确保输入是单张图像（移除批次维度进行处理）
        if len(image1.shape) == 4:
            img1 = image1[0]  # [H, W, C]
        else:
            img1 = image1
            
        if len(image2.shape) == 4:
            img2 = image2[0]  # [H, W, C]
        else:
            img2 = image2
        
        h1, w1, c1 = img1.shape
        h2, w2, c2 = img2.shape
        
        # 创建结果图像（复制image1）
        result = img1.clone()
        
        # 计算放置位置（使用浮点位置）
        center_x = int(x_position * w1)
        center_y = int(y_position * h1)
        
        # 计算图2的起始位置（居中放置）
        start_x = center_x - w2 // 2
        start_y = center_y - h2 // 2
        end_x = start_x + w2
        end_y = start_y + h2
        
        # 计算在画布内的有效区域
        canvas_start_x = max(0, start_x)
        canvas_start_y = max(0, start_y)
        canvas_end_x = min(w1, end_x)
        canvas_end_y = min(h1, end_y)
        
        # 计算在image2中对应的区域
        img2_start_x = max(0, -start_x)
        img2_start_y = max(0, -start_y)
        img2_end_x = img2_start_x + (canvas_end_x - canvas_start_x)
        img2_end_y = img2_start_y + (canvas_end_y - canvas_start_y)
        
        # 如果有有效的重叠区域，进行图像放置
        if canvas_start_x < canvas_end_x and canvas_start_y < canvas_end_y:
            # 获取要放置的图像区域
            img2_region = img2[img2_start_y:img2_end_y, img2_start_x:img2_end_x]
            
            # 处理遮罩
            if image2_mask is not None:
                # 确保遮罩格式正确
                if len(image2_mask.shape) == 3:
                    mask = image2_mask[0]  # [H, W]
                else:
                    mask = image2_mask
                
                # 调整遮罩尺寸以匹配image2
                if mask.shape != (h2, w2):
                    mask = F.interpolate(
                        mask.unsqueeze(0).unsqueeze(0),  # [1, 1, H, W]
                        size=(h2, w2),
                        mode='bilinear',
                        align_corners=False
                    ).squeeze(0).squeeze(0)  # [H, W]
                
                # 获取对应区域的遮罩
                mask_region = mask[img2_start_y:img2_end_y, img2_start_x:img2_end_x]
                
                # 扩展遮罩到RGB通道
                mask_region = mask_region.unsqueeze(-1).expand(-1, -1, c1)
                
                # 应用遮罩和透明度混合
                original_region = result[canvas_start_y:canvas_end_y, canvas_start_x:canvas_end_x]
                blended_region = original_region * (1 - mask_region * image2_opacity) + img2_region * mask_region * image2_opacity
                result[canvas_start_y:canvas_end_y, canvas_start_x:canvas_end_x] = blended_region
            else:
                # 没有遮罩，直接应用透明度混合
                if image2_opacity < 1.0:
                    # 透明度混合：result = img1 * (1 - opacity) + img2 * opacity
                    original_region = result[canvas_start_y:canvas_end_y, canvas_start_x:canvas_end_x]
                    blended_region = original_region * (1 - image2_opacity) + img2_region * image2_opacity
                    result[canvas_start_y:canvas_end_y, canvas_start_x:canvas_end_x] = blended_region
                else:
                    # 完全不透明，直接替换
                    result[canvas_start_y:canvas_end_y, canvas_start_x:canvas_end_x] = img2_region
        
        # 恢复批次维度
        return result.unsqueeze(0)  # [1, H, W, C]
    
    def apply_feather(self, mask, feather_radius):
        """对遮罩应用羽化效果"""
        print(f"[EnhancedMaskNode] apply_feather调用，feather_radius: {feather_radius}, 类型: {type(feather_radius)}")
        
        if feather_radius <= 0:
            print("[EnhancedMaskNode] feather_radius <= 0，跳过羽化")
            return mask
        
        if not CV2_AVAILABLE:
            print("[EnhancedMaskNode] Warning: cv2 not available, skipping feather effect")
            return mask
        
        print(f"[EnhancedMaskNode] 输入遮罩形状: {mask.shape}")
        
        try:
            # 确保mask是正确的格式 [B, H, W] 或 [H, W]
            if len(mask.shape) == 3:
                # 批处理格式 [B, H, W]
                batch_size, height, width = mask.shape
                result = torch.zeros_like(mask)
                
                for b in range(batch_size):
                    single_mask = mask[b]  # [H, W]
                    feathered = self._apply_feather_single(single_mask, feather_radius)
                    result[b] = feathered
                
                return result
            else:
                # 单张图像格式 [H, W]
                return self._apply_feather_single(mask, feather_radius)
                
        except Exception as e:
            print(f"[EnhancedMaskNode] 羽化处理失败: {e}")
            import traceback
            traceback.print_exc()
            return mask
    
    def _apply_feather_single(self, mask, feather_radius):
        """对单张遮罩应用羽化效果"""
        if not CV2_AVAILABLE:
            print("[EnhancedMaskNode] cv2不可用，跳过羽化效果")
            return mask
            
        try:
            print(f"[EnhancedMaskNode] 开始羽化处理，feather_radius: {feather_radius}")
            
            # 确保mask是2D的
            if len(mask.shape) != 2:
                raise ValueError(f"期望2D遮罩，但得到形状: {mask.shape}")
            
            # 转换为numpy进行处理
            mask_np = mask.cpu().numpy()
            print(f"[EnhancedMaskNode] 原始遮罩形状: {mask_np.shape}, 值范围: {mask_np.min():.3f} - {mask_np.max():.3f}")
            
            # 确保数据类型正确
            if mask_np.dtype != np.float32:
                mask_np = mask_np.astype(np.float32)
            
            # 简化的羽化算法 - 直接使用高斯模糊
            # 计算高斯核大小（必须是奇数）
            kernel_size = max(int(feather_radius * 2 + 1), 3)
            if kernel_size % 2 == 0:
                kernel_size += 1
            
            # 确保kernel_size不超过图像尺寸的一半
            height, width = mask_np.shape
            max_kernel = min(height, width) // 2
            if max_kernel > 0:
                kernel_size = min(kernel_size, max_kernel * 2 - 1)
            
            print(f"[EnhancedMaskNode] 使用kernel_size: {kernel_size}")
            
            # 计算sigma值 - 使用更大的sigma值确保效果明显
            sigma = max(feather_radius / 2.0, 1.0)
            print(f"[EnhancedMaskNode] 使用sigma: {sigma}")
            
            # 使用高斯模糊实现羽化
            if kernel_size >= 3:
                feathered_mask = cv2.GaussianBlur(mask_np, (kernel_size, kernel_size), sigma)
                print(f"[EnhancedMaskNode] 羽化后值范围: {feathered_mask.min():.3f} - {feathered_mask.max():.3f}")
            else:
                print("[EnhancedMaskNode] kernel_size太小，跳过羽化")
                feathered_mask = mask_np
            
            # 转换回tensor
            result = torch.from_numpy(feathered_mask).to(mask.device)
            print(f"[EnhancedMaskNode] 羽化完成，结果形状: {result.shape}")
            return result
            
        except Exception as e:
            print(f"[EnhancedMaskNode] 单张羽化处理失败: {e}")
            import traceback
            traceback.print_exc()
            return mask
    
    def generate_mask_from_position(self, image1, image2, x_position, y_position):
        """基于image2的位置生成遮罩"""
        # 确保输入是单张图像
        if len(image1.shape) == 4:
            img1 = image1[0]  # [H, W, C]
        else:
            img1 = image1
            
        if len(image2.shape) == 4:
            img2 = image2[0]  # [H, W, C]
        else:
            img2 = image2
        
        h1, w1, c1 = img1.shape
        h2, w2, c2 = img2.shape
        
        # 创建遮罩
        mask = torch.zeros((h1, w1), dtype=torch.float32, device=img1.device)
        
        # 计算放置位置（使用浮点位置）
        center_x = int(x_position * w1)
        center_y = int(y_position * h1)
        
        # 计算图2的起始位置（居中放置）
        start_x = center_x - w2 // 2
        start_y = center_y - h2 // 2
        end_x = start_x + w2
        end_y = start_y + h2
        
        # 计算在画布内的有效区域
        canvas_start_x = max(0, start_x)
        canvas_start_y = max(0, start_y)
        canvas_end_x = min(w1, end_x)
        canvas_end_y = min(h1, end_y)
        
        # 在遮罩中标记图2的位置（白色区域）
        if canvas_start_x < canvas_end_x and canvas_start_y < canvas_end_y:
            mask[canvas_start_y:canvas_end_y, canvas_start_x:canvas_end_x] = 1.0
        
        # 恢复批次维度
        return mask.unsqueeze(0)  # [1, H, W]
    
    def process_image(self, image1, image2, x_position, y_position, feather, image2_opacity, output_width, output_height, image2_mask=None):
        """处理图像，生成合成图像和遮罩"""
        print(f"开始处理图像 - image1: {image1.shape}, image2: {image2.shape}")
        print(f"位置参数 - x_position: {x_position}, y_position: {y_position}")
        print(f"其他参数 - feather: {feather}, image2_opacity: {image2_opacity}")
        print(f"输出尺寸 - width: {output_width}, height: {output_height}")
        
        # 约束image2的尺寸
        image2_constrained = self.constrain_image2_size(image1, image2)
        print(f"约束后的image2尺寸: {image2_constrained.shape}")
        
        # 处理输出尺寸
        if output_width > 0 and output_height > 0:
            # 调整image1到指定的输出尺寸
            image1_resized = F.interpolate(
                image1.permute(0, 3, 1, 2),  # [B, C, H, W]
                size=(output_height, output_width),
                mode='bilinear',
                align_corners=False
            ).permute(0, 2, 3, 1)  # [B, H, W, C]
            print(f"调整后的image1尺寸: {image1_resized.shape}")
        else:
            # 使用原始image1尺寸
            image1_resized = image1
        
        # 将image2放置到image1上
        result_image = self.position_image2(
            image1_resized, 
            image2_constrained, 
            x_position, 
            y_position, 
            image2_opacity,
            image2_mask
        )
        print(f"合成后的图像尺寸: {result_image.shape}")
        
        # 生成遮罩（基于image2的实际位置）
        mask = self.generate_mask_from_position(
            image1_resized, 
            image2_constrained, 
            x_position, 
            y_position
        )
        print(f"生成的遮罩尺寸: {mask.shape}")
        
        # 应用羽化效果
        if feather > 0:
            print(f"[EnhancedMaskNode] 应用羽化效果，feather值: {feather}")
            mask_before = mask.clone()
            mask = self.apply_feather(mask, feather)
            print(f"[EnhancedMaskNode] 羽化前遮罩值范围: {mask_before.min().item():.3f} - {mask_before.max().item():.3f}")
            print(f"[EnhancedMaskNode] 羽化后遮罩值范围: {mask.min().item():.3f} - {mask.max().item():.3f}")
            print(f"羽化后的遮罩尺寸: {mask.shape}")
        else:
            print(f"[EnhancedMaskNode] 跳过羽化效果，feather值: {feather}")
        
        return result_image, mask

# 节点映射
NODE_CLASS_MAPPINGS = {
    "EnhancedMaskNode": EnhancedMaskNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "EnhancedMaskNode": "Enhanced Mask Node"
}