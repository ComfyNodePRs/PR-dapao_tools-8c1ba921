import torch
import numpy as np
from PIL import Image, ImageDraw
import math


class ImageLayoutNode:
    """
    图片自动排列节点 - 左侧大图，右侧网格排列
    
    功能说明：
    - 基准图片放在左侧，显示为大图
    - 批次图片在右侧按照网格自动排列
    - 支持自动计算最优行列数或手动设置
    """
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """节点每次都重新计算"""
        return float("NaN")
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                # 基准图片（左侧大图）
                "base_image": ("IMAGE", {
                    "tooltip": "基准图片，将放置在左侧作为大图显示"
                }),
                # 批次图片（右侧网格）
                "batch_images": ("IMAGE", {
                    "tooltip": "批次图片，将在右侧按网格排列"
                }),
                # 布局模式
                "layout_mode": (["auto", "fixed_columns", "fixed_rows"], {
                    "default": "auto",
                    "tooltip": "auto=自动计算最优布局, fixed_columns=固定列数, fixed_rows=固定行数"
                }),
                # 固定列数（仅在 fixed_columns 模式下生效）
                "columns": ("INT", {
                    "default": 2,
                    "min": 1,
                    "step": 1,
                    "tooltip": "右侧网格的列数"
                }),
                # 固定行数（仅在 fixed_rows 模式下生效）
                "rows": ("INT", {
                    "default": 2,
                    "min": 1,
                    "step": 1,
                    "tooltip": "右侧网格的行数"
                }),
                # 小图尺寸（批次图片的尺寸）
                "small_size": ("INT", {
                    "default": 256,
                    "min": 64,
                    "step": 64,
                    "tooltip": "右侧批次图片的尺寸（正方形）"
                }),
                # 图片间距
                "spacing": ("INT", {
                    "default": 10,
                    "min": 0,
                    "step": 1,
                    "tooltip": "图片之间的间距（像素）"
                }),
                # 批次图片缩放模式
                "batch_resize_mode": (["crop", "fit", "stretch"], {
                    "default": "fit",
                    "tooltip": "crop=裁剪填充, fit=保持比例适应, stretch=拉伸填充"
                }),
                # 背景颜色
                "background_color": (["white", "black", "gray", "transparent"], {
                    "default": "white",
                    "tooltip": "背景颜色"
                }),
            },
            "optional": {
                # 基准图片的宽度比例
                "base_width_ratio": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.5,
                    "step": 0.1,
                    "tooltip": "基准图片宽度相对于自动计算值的比例"
                }),
                # 最大显示图片数
                "max_batch_images": ("INT", {
                    "default": 20,
                    "min": 1,
                    "step": 1,
                    "tooltip": "最大显示的批次图片数量"
                }),
                # 是否添加边框
                "add_border": ("BOOLEAN", {
                    "default": False,
                    "label_on": "显示边框",
                    "label_off": "不显示边框"
                }),
                # 边框颜色
                "border_color": (["black", "white", "gray", "red", "blue"], {
                    "default": "black",
                    "tooltip": "边框颜色"
                }),
                # 边框宽度
                "border_width": ("INT", {
                    "default": 2,
                    "min": 1,
                    "step": 1,
                    "tooltip": "边框宽度（像素）"
                })
            }
        }
    
    RETURN_TYPES = ("IMAGE", "STRING", "INT", "INT")
    RETURN_NAMES = ("layout_image", "layout_info", "total_images", "grid_size")
    FUNCTION = "create_layout"
    CATEGORY = "dapao"
    
    def create_layout(self, base_image, batch_images, layout_mode="auto", columns=2, rows=2,
                     small_size=256, spacing=10, batch_resize_mode="fit", background_color="white",
                     base_width_ratio=1.0, max_batch_images=20, add_border=False,
                     border_color="black", border_width=2):
        """
        创建图片排列布局 - 左侧大图，右侧网格
        
        布局结构：
        ┌─────────┬───┬───┐
        │         │ 1 │ 2 │
        │  Base   ├───┼───┤
        │  Image  │ 3 │ 4 │
        │         ├───┼───┤
        └─────────┴───┴───┘
        
        参数说明：
        - layout_mode: 
            * auto: 自动计算最优行列数
            * fixed_columns: 固定列数（例如设置5列，行数自动）
            * fixed_rows: 固定行数（例如设置4行，列数自动）
        
        - batch_resize_mode:
            * fit: 适应模式（推荐）- 不裁剪，保持完整图片，添加背景
            * crop: 裁剪模式 - 可能裁掉部分内容，填满正方形
            * stretch: 拉伸模式 - 直接拉伸，可能变形
        
        示例：
        - 20张图片 + fixed_columns(5列) → 自动排列为 5列 × 4行
        - 15张图片 + auto → 自动排列为 4列 × 4行（最优）
        """
        
        try:
            # 1. 转换图片格式
            base_pil = self.tensor_to_pil(base_image[0])
            batch_pils = [self.tensor_to_pil(img) for img in batch_images]
            
            # 2. 限制批次图片数量
            if len(batch_pils) > max_batch_images:
                batch_pils = batch_pils[:max_batch_images]
            
            batch_count = len(batch_pils)
            
            # 3. 计算右侧网格的行列数
            if layout_mode == "auto":
                # 自动计算最优行列数（尽量接近正方形网格）
                grid_cols = math.ceil(math.sqrt(batch_count))
                grid_rows = math.ceil(batch_count / grid_cols)
            elif layout_mode == "fixed_columns":
                # 固定列数，自动计算行数
                grid_cols = columns
                grid_rows = math.ceil(batch_count / grid_cols)
            elif layout_mode == "fixed_rows":
                # 固定行数，自动计算列数
                grid_rows = rows
                grid_cols = math.ceil(batch_count / grid_rows)
            else:
                grid_cols = 2
                grid_rows = math.ceil(batch_count / 2)
            
            # 确保至少有1行1列
            grid_cols = max(1, grid_cols)
            grid_rows = max(1, grid_rows)
            
            # 4. 计算右侧网格区域的尺寸
            grid_width = grid_cols * small_size + (grid_cols - 1) * spacing
            grid_height = grid_rows * small_size + (grid_rows - 1) * spacing
            
            # 5. 计算左侧基准图片的尺寸（高度与右侧网格相同，宽度按比例缩放）
            base_height = grid_height
            # 保持基准图片的宽高比
            base_aspect_ratio = base_pil.width / base_pil.height
            base_width = int(base_height * base_aspect_ratio * base_width_ratio)
            
            # 调整基准图片尺寸
            base_resized = base_pil.resize((base_width, base_height), Image.Resampling.LANCZOS)
            
            # 6. 计算总画布尺寸
            canvas_width = base_width + spacing + grid_width
            canvas_height = max(base_height, grid_height)
            
            # 7. 创建背景画布
            bg_color = self.get_background_color(background_color)
            canvas = Image.new('RGB', (canvas_width, canvas_height), bg_color)
            
            # 8. 粘贴基准图片到左侧
            base_x = 0
            base_y = (canvas_height - base_height) // 2  # 垂直居中
            
            if add_border:
                # 添加边框
                bordered_base = self.add_image_border(base_resized, border_color, border_width)
                canvas.paste(bordered_base, (base_x, base_y))
            else:
                canvas.paste(base_resized, (base_x, base_y))
            
            # 9. 在右侧排列批次图片
            grid_start_x = base_width + spacing
            grid_start_y = 0
            
            for i, batch_img in enumerate(batch_pils):
                # 计算当前图片在网格中的位置
                row = i // grid_cols
                col = i % grid_cols
                
                # 如果超出网格范围，停止添加
                if row >= grid_rows:
                    break
                
                # 根据缩放模式调整批次图片
                if batch_resize_mode == "crop":
                    # 裁剪模式：居中裁剪填充正方形
                    batch_resized = self.resize_to_square_crop(batch_img, small_size)
                elif batch_resize_mode == "fit":
                    # 适应模式：保持比例，添加背景
                    batch_resized = self.resize_to_square_fit(batch_img, small_size, bg_color)
                elif batch_resize_mode == "stretch":
                    # 拉伸模式：直接拉伸到正方形
                    batch_resized = self.resize_to_square_stretch(batch_img, small_size)
                else:
                    # 默认使用适应模式
                    batch_resized = self.resize_to_square_fit(batch_img, small_size, bg_color)
                
                # 计算粘贴位置
                x = grid_start_x + col * (small_size + spacing)
                y = grid_start_y + row * (small_size + spacing)
                
                # 粘贴图片
                if add_border:
                    bordered_batch = self.add_image_border(batch_resized, border_color, border_width)
                    canvas.paste(bordered_batch, (x, y))
                else:
                    canvas.paste(batch_resized, (x, y))
            
            # 10. 转换回tensor
            result_tensor = self.pil_to_tensor(canvas)
            
            # 11. 生成布局信息
            resize_mode_name = {"crop": "裁剪", "fit": "适应", "stretch": "拉伸"}.get(batch_resize_mode, "适应")
            layout_info = (
                f"模式: {layout_mode} | "
                f"缩放: {resize_mode_name} | "
                f"基准图: {base_width}x{base_height} | "
                f"右侧网格: {grid_rows}行×{grid_cols}列 | "
                f"批次图片: {batch_count}张 | "
                f"画布: {canvas_width}x{canvas_height}"
            )
            
            total_images = 1 + batch_count  # 1张基准图 + N张批次图
            grid_size_str = f"{grid_rows}x{grid_cols}"
            
            return (result_tensor, layout_info, total_images, grid_size_str)
            
        except Exception as e:
            # 错误处理：返回错误提示图片
            import traceback
            error_msg = f"错误: {str(e)}\n{traceback.format_exc()}"
            print(f"[ImageLayoutNode] {error_msg}")
            
            error_img = Image.new('RGB', (800, 600), (255, 100, 100))
            draw = ImageDraw.Draw(error_img)
            draw.text((10, 10), f"布局生成失败:\n{str(e)}", fill="white")
            
            error_tensor = self.pil_to_tensor(error_img)
            return (error_tensor, f"错误: {str(e)}", 0, "0x0")
    
    def tensor_to_pil(self, tensor):
        """将tensor转换为PIL图片"""
        # tensor格式: [H, W, C]
        if len(tensor.shape) == 4:
            tensor = tensor[0]  # 移除batch维度
        
        # 确保值在0-1范围内
        tensor = torch.clamp(tensor, 0, 1)
        
        # 转换为numpy并调整到0-255范围
        np_image = (tensor.cpu().numpy() * 255).astype(np.uint8)
        
        # 转换为PIL图片
        if np_image.shape[2] == 3:  # RGB
            return Image.fromarray(np_image, 'RGB')
        elif np_image.shape[2] == 4:  # RGBA
            return Image.fromarray(np_image, 'RGBA')
        else:
            # 灰度图转RGB
            return Image.fromarray(np_image[:,:,0], 'L').convert('RGB')
    
    def pil_to_tensor(self, pil_image):
        """将PIL图片转换为tensor"""
        # 转换为RGB模式
        if pil_image.mode != 'RGB':
            pil_image = pil_image.convert('RGB')
        
        # 转换为numpy数组
        np_image = np.array(pil_image).astype(np.float32) / 255.0
        
        # 转换为tensor并添加batch维度
        tensor = torch.from_numpy(np_image).unsqueeze(0)  # [1, H, W, C]
        
        return tensor
    
    def resize_to_square_crop(self, image, target_size):
        """
        将图片调整为正方形 - 裁剪模式
        保持宽高比，居中裁剪（会裁掉部分内容）
        """
        original_width, original_height = image.size
        
        # 计算缩放比例（填充满正方形）
        scale = max(target_size / original_width, target_size / original_height)
        
        # 按比例缩放
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # 居中裁剪为正方形
        left = (new_width - target_size) // 2
        top = (new_height - target_size) // 2
        cropped = resized.crop((left, top, left + target_size, top + target_size))
        
        return cropped
    
    def resize_to_square_fit(self, image, target_size, bg_color):
        """
        将图片调整为正方形 - 适应模式
        保持宽高比，不裁剪，添加背景填充（推荐）
        
        参数：
        - image: PIL图片
        - target_size: 目标尺寸
        - bg_color: 背景颜色元组 (R, G, B)
        """
        original_width, original_height = image.size
        
        # 计算缩放比例（适应正方形内）
        scale = min(target_size / original_width, target_size / original_height)
        
        # 按比例缩放
        new_width = int(original_width * scale)
        new_height = int(original_height * scale)
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # 创建正方形背景
        background = Image.new('RGB', (target_size, target_size), bg_color)
        
        # 居中粘贴缩放后的图片
        offset_x = (target_size - new_width) // 2
        offset_y = (target_size - new_height) // 2
        background.paste(resized, (offset_x, offset_y))
        
        return background
    
    def resize_to_square_stretch(self, image, target_size):
        """
        将图片调整为正方形 - 拉伸模式
        直接拉伸到目标尺寸（会变形）
        """
        return image.resize((target_size, target_size), Image.Resampling.LANCZOS)
    
    def add_image_border(self, image, border_color, border_width):
        """
        给图片添加边框
        
        参数：
        - image: PIL图片
        - border_color: 边框颜色名称
        - border_width: 边框宽度（像素）
        """
        # 获取边框颜色
        color_map = {
            "black": (0, 0, 0),
            "white": (255, 255, 255),
            "gray": (128, 128, 128),
            "red": (255, 0, 0),
            "blue": (0, 0, 255)
        }
        border_rgb = color_map.get(border_color, (0, 0, 0))
        
        # 创建带边框的新图片
        new_width = image.width + 2 * border_width
        new_height = image.height + 2 * border_width
        
        # 创建边框背景
        bordered = Image.new('RGB', (new_width, new_height), border_rgb)
        
        # 将原图粘贴到中心
        bordered.paste(image, (border_width, border_width))
        
        return bordered
    
    def get_background_color(self, color_name):
        """获取背景颜色"""
        colors = {
            "white": (255, 255, 255),
            "black": (0, 0, 0),
            "gray": (128, 128, 128),
            "transparent": (255, 255, 255)  # PIL不支持真正的透明，用白色代替
        }
        return colors.get(color_name, (255, 255, 255))


# ========== 节点注册配置 ==========
# 节点类映射
NODE_CLASS_MAPPINGS = {
    "ImageLayoutNode": ImageLayoutNode
}

# 节点显示名称映射
NODE_DISPLAY_NAME_MAPPINGS = {
    "ImageLayoutNode": "图片排列节点 📐@炮老师的小课堂"
}