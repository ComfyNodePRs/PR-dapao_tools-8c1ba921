# -*- coding: utf-8 -*-
"""
BEN2 背景移除节点 - 完全兼容 easy-use 实现
Created by: 炮老师的小课堂
Version: 2.0.0
"""

import os
import torch
import numpy as np
from PIL import Image

# ========== 辅助函数 ==========

def tensor2pil(image):
    """将 ComfyUI tensor 转换为 PIL 图片"""
    return Image.fromarray(np.clip(255. * image.cpu().numpy().squeeze(), 0, 255).astype(np.uint8))

def pil2tensor(image):
    """将 PIL 图片转换为 ComfyUI tensor（支持 RGBA！）"""
    return torch.from_numpy(np.array(image).astype(np.float32) / 255.0).unsqueeze(0)


# ========== 模型加载节点 ==========

class LoadBEN2Model:
    """
    BEN2 模型加载节点
    
    专门负责加载 BEN2 模型，输出模型对象供其他节点使用
    避免重复加载，提高性能
    """
    
    def __init__(self):
        self.model = None
        self.device = None
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {}
        }
    
    RETURN_TYPES = ("BEN2_MODEL",)
    RETURN_NAMES = ("model",)
    FUNCTION = "load_model"
    CATEGORY = "dapao"
    
    def get_local_model_path(self):
        """获取本地模型路径信息"""
        import os
        
        # 获取 ComfyUI 根目录
        current_file = os.path.abspath(__file__)
        dapao_node_dir = os.path.dirname(current_file)
        custom_nodes_dir = os.path.dirname(dapao_node_dir)
        comfyui_root = os.path.dirname(custom_nodes_dir)
        
        # 本地模型路径
        local_model_path = os.path.join(comfyui_root, "models", "background_removal", "BEN2")
        hf_id = "PramaLLC/BEN2"
        
        # 检查本地模型
        if os.path.exists(local_model_path):
            possible_files = ["BEN_Base.pth", "pytorch_model.bin", "model.safetensors", "model.pth"]
            for filename in possible_files:
                test_path = os.path.join(local_model_path, filename)
                if os.path.exists(test_path):
                    print(f"[LoadBEN2] ✅ 发现本地模型: {test_path}")
                    return (local_model_path, False, hf_id)
            
            print(f"[LoadBEN2] ⚠️ 本地路径存在但模型文件不完整: {local_model_path}")
        else:
            print(f"[LoadBEN2] ℹ️ 本地模型不存在: {local_model_path}")
        
        print(f"[LoadBEN2] 📥 将从 HuggingFace 下载到: {local_model_path}")
        return (local_model_path, True, hf_id)
    
    def download_model_to_local(self, hf_id, local_path):
        """下载模型到本地"""
        try:
            import os
            from huggingface_hub import hf_hub_download
            
            print(f"[LoadBEN2] 🚀 开始下载模型: {hf_id}")
            print(f"[LoadBEN2] 📂 目标路径: {local_path}")
            
            os.makedirs(local_path, exist_ok=True)
            
            model_file = hf_hub_download(
                repo_id=hf_id,
                filename="BEN_Base.pth",
                local_dir=local_path,
                local_dir_use_symlinks=False
            )
            
            print(f"[LoadBEN2] ✅ 模型下载完成: {model_file}")
            return True
            
        except Exception as e:
            import traceback
            print(f"[LoadBEN2] ❌ 下载失败: {str(e)}\n{traceback.format_exc()}")
            print(f"[LoadBEN2] 💡 请手动从 https://huggingface.co/{hf_id} 下载到: {local_path}")
            return False
    
    def load_model(self):
        """加载模型"""
        try:
            # 获取模型路径
            local_path, need_download, hf_id = self.get_local_model_path()
            
            # 如果需要下载
            if need_download:
                if not self.download_model_to_local(hf_id, local_path):
                    raise Exception("模型下载失败，请检查网络或手动下载")
            
            # 导入 BEN2 模型
            from .ben_model import BEN_Base
            print("[LoadBEN2] ✅ 成功导入 BEN_Base 模型")
            
            # 设置设备
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            
            # 创建模型实例
            self.model = BEN_Base().to(self.device).eval()
            
            # 查找权重文件
            possible_files = ["BEN_Base.pth", "pytorch_model.bin", "model.safetensors", "model.pth"]
            model_file = None
            
            for filename in possible_files:
                test_path = os.path.join(local_path, filename)
                if os.path.exists(test_path):
                    model_file = test_path
                    break
            
            if not model_file:
                raise FileNotFoundError(
                    f"❌ 未找到模型权重文件！\n"
                    f"目录: {local_path}\n"
                    f"内容: {os.listdir(local_path) if os.path.exists(local_path) else '目录不存在'}\n"
                    f"请手动下载模型"
                )
            
            # 加载权重
            print(f"[LoadBEN2] 📂 加载权重: {model_file}")
            print(f"[LoadBEN2] 📊 大小: {os.path.getsize(model_file) / (1024*1024):.2f} MB")
            
            self.model.loadcheckpoints(model_file)
            
            print(f"[LoadBEN2] ✅ 权重加载成功")
            print(f"[LoadBEN2] {'✅ GPU' if torch.cuda.is_available() else '⚠️ CPU'} 模式")
            
            return (self.model,)
            
        except Exception as e:
            import traceback
            error_msg = f"模型加载失败: {str(e)}\n{traceback.format_exc()}"
            print(f"[LoadBEN2] ❌ {error_msg}")
            raise Exception(error_msg)


# ========== 背景移除节点 ==========

class BEN2BackgroundRemoveNode:
    """
    BEN2 背景移除节点
    
    接收已加载的模型进行背景移除处理
    支持批量处理，不会重复加载模型，性能更优
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": ("BEN2_MODEL",),
                "image": ("IMAGE",),
                "refine_foreground": ("BOOLEAN", {"default": False}),
                "output_mode": (["foreground_only", "with_alpha", "mask_only"], {"default": "with_alpha"}),
            },
            "optional": {
                "background_color": (["none", "white", "black", "green"], {"default": "none"}),
            }
        }
    
    RETURN_TYPES = ("IMAGE", "MASK", "STRING")
    RETURN_NAMES = ("image", "mask", "info")
    FUNCTION = "remove_background"
    CATEGORY = "dapao"
    
    def remove_background(self, model, image, refine_foreground=False, 
                         output_mode="with_alpha", background_color="none"):
        """
        主函数：移除背景
        
        参数：
        - model: BEN2 模型（从 LoadBEN2Model 节点获取）
        - image: 输入图片（ComfyUI IMAGE 类型）
        - refine_foreground: 是否精细化前景
        - output_mode: 输出模式
        - background_color: 背景颜色
        
        返回：
        (image, mask, info): 图片、遮罩、信息
        """
        
        try:
            # 1. 处理图片
            new_images = []
            masks = []
            
            for img in image:
                # 转换为 PIL
                input_image = tensor2pil(img)
                
                # 确保是 RGBA
                if input_image.mode != 'RGBA':
                    input_image = input_image.convert("RGBA")
                
                # 调用模型推理
                print(f"[BEN2Remove] 开始处理，精细化: {refine_foreground}")
                mask, foreground = model.inference(input_image)
                
                # foreground 是 RGBA PIL 图片
                # mask 是 L 模式 PIL 图片
                print(f"[BEN2Remove] foreground 模式: {foreground.mode}")
                
                # 转换为 tensor
                foreground_tensor = pil2tensor(foreground)  # RGBA: [1, H, W, 4]
                
                # mask 是 L 模式，转换为 tensor 后是 [1, H, W]
                mask_array = np.array(mask).astype(np.float32) / 255.0
                mask_tensor = torch.from_numpy(mask_array).unsqueeze(0)  # [1, H, W]
                
                print(f"[BEN2Remove] 输出 tensor 形状: foreground={foreground_tensor.shape}, mask={mask_tensor.shape}")
                
                new_images.append(foreground_tensor)
                masks.append(mask_tensor)
            
            # 4. 合并批次
            new_images = torch.cat(new_images, dim=0)
            masks = torch.cat(masks, dim=0)
            
            # 5. 根据输出模式处理
            if output_mode == "mask_only":
                # 仅输出遮罩（转换为 RGB 可视化）
                # masks: [batch, H, W] -> [batch, H, W, 3]
                output_image = masks.unsqueeze(-1).repeat(1, 1, 1, 3)
                
            elif output_mode == "with_alpha":
                # 输出 RGBA 图片
                output_image = new_images
                
            else:  # foreground_only
                # 如果需要添加背景颜色
                if background_color != "none":
                    output_list = []
                    for foreground_tensor in new_images:
                        foreground_pil = tensor2pil(foreground_tensor)
                        
                        # 应用背景颜色
                        if background_color == "white":
                            bg = Image.new('RGB', foreground_pil.size, (255, 255, 255))
                        elif background_color == "black":
                            bg = Image.new('RGB', foreground_pil.size, (0, 0, 0))
                        elif background_color == "green":
                            bg = Image.new('RGB', foreground_pil.size, (0, 255, 0))
                        else:
                            bg = Image.new('RGB', foreground_pil.size, (255, 255, 255))
                        
                        bg.paste(foreground_pil, mask=foreground_pil.split()[-1])
                        output_list.append(pil2tensor(bg))
                    
                    output_image = torch.cat(output_list, dim=0)
                else:
                    # 保持 RGBA
                    output_image = new_images
            
            # 6. 生成信息摘要
            info = (
                f"模式: {output_mode} | "
                f"精细化: {'是' if refine_foreground else '否'} | "
                f"尺寸: {image.shape[2]}x{image.shape[1]} | "
                f"背景: {background_color if output_mode == 'foreground_only' else 'N/A'}"
            )
            
            # masks 已经是 [batch, H, W] 形状，直接返回
            return (output_image, masks, info)
            
        except Exception as e:
            # 错误处理
            import traceback
            error_msg = f"背景移除失败: {str(e)}\n{traceback.format_exc()}"
            print(f"[BEN2Remove] ❌ {error_msg}")
            
            # 返回原图和空mask
            empty_mask = torch.zeros((image.shape[0], image.shape[1], image.shape[2]))
            return (
                image, 
                empty_mask, 
                f"错误: {str(e)}"
            )


# ========== 节点注册 ==========
NODE_CLASS_MAPPINGS = {
    "LoadBEN2Model": LoadBEN2Model,
    "BEN2BackgroundRemoveNode": BEN2BackgroundRemoveNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "LoadBEN2Model": "加载BEN2模型 📦@炮老师的小课堂",
    "BEN2BackgroundRemoveNode": "BEN2背景移除 ✂️@炮老师的小课堂"
}
