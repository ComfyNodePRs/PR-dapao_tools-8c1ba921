"""
Janus 图像反推提示词节点
使用 DeepSeek Janus 模型进行图像理解和提示词生成
项目地址: https://github.com/deepseek-ai/Janus
"""

import torch
import numpy as np
from PIL import Image
import os


class JanusImageToTextNode:
    """
    Janus 图像反推提示词节点
    
    功能说明：
    - 使用 Janus 多模态模型分析图片
    - 自动生成描述性提示词
    - 支持多种提示词生成模式（详细描述、简短标签、艺术风格等）
    """
    
    def __init__(self):
        """初始化节点，延迟加载模型（第一次使用时才加载）"""
        self.vl_chat_processor = None  # 视觉-语言处理器
        self.vl_gpt = None  # Janus 模型
        self.tokenizer = None  # 分词器
        self.model_loaded = False  # 模型是否已加载的标记
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """节点每次都重新执行（因为每次输入的图片可能不同）"""
        return float("NaN")
    
    @classmethod
    def INPUT_TYPES(cls):
        """定义节点的输入参数"""
        return {
            "required": {
                # 输入图片（ComfyUI 的 IMAGE 类型）
                "image": ("IMAGE", {
                    "tooltip": "需要分析的图片"
                }),
                
                # 模型选择
                "model_select": ([
                    "Janus-Pro-1B (推荐，速度快)",
                    "Janus-Pro-7B (高精度，需要更多显存)",
                    "Janus-1.3B (旧版)",
                    "JanusFlow-1.3B (旧版)"
                ], {
                    "default": "Janus-Pro-1B (推荐，速度快)",
                    "tooltip": "选择模型版本，优先使用本地已下载模型"
                }),
                
                # 提示词生成模式
                "prompt_mode": ([
                    "detailed_description",  # 详细描述
                    "short_tags",  # 简短标签
                    "art_style",  # 艺术风格描述
                    "character_focus",  # 角色聚焦
                    "scene_description",  # 场景描述
                    "custom"  # 自定义问题
                ], {
                    "default": "detailed_description",
                    "tooltip": "选择提示词生成的模式"
                }),
                
                # 自定义问题（仅在 custom 模式下使用）
                "custom_question": ("STRING", {
                    "multiline": True,
                    "default": "Describe this image in detail.",
                    "placeholder": "在 custom 模式下，输入你想问的问题...",
                    "tooltip": "自定义模式下对图片的提问"
                }),
                
                # 最大生成令牌数
                "max_tokens": ("INT", {
                    "default": 512,
                    "min": 64,
                    "step": 64,
                    "tooltip": "生成文本的最大长度（令牌数）"
                }),
                
                # 是否采样（False=贪婪解码，True=随机采样）
                "do_sample": ("BOOLEAN", {
                    "default": False,
                    "label_on": "随机采样",
                    "label_off": "贪婪解码",
                    "tooltip": "贪婪解码更稳定，随机采样更多样"
                }),
            },
            
            "optional": {
                
                # 温度参数（仅在 do_sample=True 时生效）
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.1,
                    "step": 0.1,
                    "tooltip": "采样温度，越高越随机（仅随机采样模式）"
                }),
                
                # Top-p 采样
                "top_p": ("FLOAT", {
                    "default": 0.9,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.05,
                    "tooltip": "Top-p 核采样参数（仅随机采样模式）"
                }),
                
                # 是否添加提示词权重
                "add_weights": ("BOOLEAN", {
                    "default": False,
                    "label_on": "添加权重",
                    "label_off": "纯文本",
                    "tooltip": "是否在关键词上添加权重标记 (word:1.2)"
                }),
                
                # 语言选择
                "language": (["auto", "english", "chinese"], {
                    "default": "auto",
                    "tooltip": "输出语言（auto=自动检测）"
                }),
            }
        }
    
    # 定义输出类型
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("prompt", "raw_description", "info")
    FUNCTION = "generate_prompt"
    CATEGORY = "dapao"
    
    def download_model_to_local(self, hf_id, local_path):
        """
        从 HuggingFace 下载模型到指定本地路径
        
        参数：
        - hf_id: HuggingFace 模型 ID
        - local_path: 本地保存路径
        
        返回：
        - 是否成功
        """
        try:
            import os
            from huggingface_hub import snapshot_download
            
            print(f"[JanusNode] 🚀 开始下载模型: {hf_id}")
            print(f"[JanusNode] 📂 目标路径: {local_path}")
            
            # 确保目标目录存在
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            
            # 下载模型到指定路径
            snapshot_download(
                repo_id=hf_id,
                local_dir=local_path,
                local_dir_use_symlinks=False,  # 不使用符号链接，直接复制文件
                resume_download=True  # 支持断点续传
            )
            
            print(f"[JanusNode] ✅ 模型下载完成: {local_path}")
            return True
            
        except Exception as e:
            import traceback
            error_msg = f"模型下载失败: {str(e)}\n{traceback.format_exc()}"
            print(f"[JanusNode] {error_msg}")
            return False
    
    def load_model(self, model_info):
        """
        加载 Janus 模型（仅在第一次使用时加载）
        
        参数：
        - model_info: (本地路径, 是否需要下载, HF ID) 元组
        """
        if self.model_loaded:
            print("[JanusNode] 模型已加载，跳过重复加载")
            return True
        
        try:
            local_path, need_download, hf_id = model_info
            
            # 如果需要下载，先下载到本地
            if need_download:
                print(f"[JanusNode] 本地模型不存在，开始下载...")
                if not self.download_model_to_local(hf_id, local_path):
                    return False
            
            print(f"[JanusNode] 开始加载 Janus 模型: {local_path}")
            
            # 检查是否安装了必要的依赖
            try:
                from janus.models import MultiModalityCausalLM, VLChatProcessor
            except ImportError:
                error_msg = (
                    "错误: 未安装 Janus 依赖包！\n"
                    "请运行以下命令安装:\n"
                    "pip install git+https://github.com/deepseek-ai/Janus.git\n"
                    "或者:\n"
                    "git clone https://github.com/deepseek-ai/Janus.git\n"
                    "cd Janus\n"
                    "pip install -e ."
                )
                print(f"[JanusNode] {error_msg}")
                return False
            
            # 加载处理器和分词器
            self.vl_chat_processor = VLChatProcessor.from_pretrained(local_path)
            self.tokenizer = self.vl_chat_processor.tokenizer
            
            # 加载模型
            self.vl_gpt = MultiModalityCausalLM.from_pretrained(
                local_path, 
                trust_remote_code=True
            )
            
            # 转换为 bfloat16 并移动到 GPU（如果可用）
            if torch.cuda.is_available():
                self.vl_gpt = self.vl_gpt.to(torch.bfloat16).cuda().eval()
                print("[JanusNode] 模型已加载到 GPU")
            else:
                self.vl_gpt = self.vl_gpt.eval()
                print("[JanusNode] 模型已加载到 CPU（警告：速度较慢）")
            
            self.model_loaded = True
            print("[JanusNode] 模型加载成功！")
            return True
            
        except Exception as e:
            import traceback
            error_msg = f"模型加载失败: {str(e)}\n{traceback.format_exc()}"
            print(f"[JanusNode] {error_msg}")
            return False
    
    def tensor_to_pil(self, image_tensor):
        """
        将 ComfyUI 的 IMAGE tensor 转换为 PIL 图片
        
        参数：
        - image_tensor: ComfyUI 图片张量 [B, H, W, C]，值域 [0, 1]
        
        返回：
        - PIL Image 对象
        """
        # 取第一张图片（如果是批次）
        if len(image_tensor.shape) == 4:
            image_tensor = image_tensor[0]
        
        # 确保值在 0-1 范围
        image_tensor = torch.clamp(image_tensor, 0, 1)
        
        # 转换为 numpy 数组 [H, W, C]
        np_image = (image_tensor.cpu().numpy() * 255).astype(np.uint8)
        
        # 转换为 PIL 图片
        pil_image = Image.fromarray(np_image, 'RGB')
        
        return pil_image
    
    def get_prompt_template(self, mode, language="auto"):
        """
        根据模式获取提示词模板
        
        参数：
        - mode: 生成模式
        - language: 语言选择
        
        返回：
        - 提示词文本
        """
        # 英文模板
        templates_en = {
            "detailed_description": "Describe this image in detail, including objects, colors, composition, lighting, and mood.",
            "short_tags": "Generate concise tags and keywords to describe this image, separated by commas.",
            "art_style": "Describe the artistic style, technique, and aesthetic qualities of this image.",
            "character_focus": "Describe the characters or people in this image, including their appearance, pose, expression, and clothing.",
            "scene_description": "Describe the scene, environment, and atmosphere of this image.",
        }
        
        # 中文模板
        templates_zh = {
            "detailed_description": "详细描述这张图片，包括物体、颜色、构图、光照和氛围。",
            "short_tags": "生成简洁的标签和关键词来描述这张图片，用逗号分隔。",
            "art_style": "描述这张图片的艺术风格、技法和美学特质。",
            "character_focus": "描述图片中的角色或人物，包括外观、姿势、表情和服装。",
            "scene_description": "描述图片的场景、环境和氛围。",
        }
        
        # 根据语言选择模板
        if language == "chinese":
            templates = templates_zh
        elif language == "english":
            templates = templates_en
        else:  # auto
            templates = templates_en  # 默认使用英文
        
        return templates.get(mode, templates["detailed_description"])
    
    def get_local_model_path(self, model_name):
        """
        获取本地模型路径，如果本地存在则返回本地路径，否则返回需要下载的信息
        
        参数：
        - model_name: 模型名称（如 "Janus-Pro-1B"）
        
        返回：
        - (本地路径, 是否需要下载, HuggingFace ID)
        """
        import os
        
        # 获取 ComfyUI 根目录（从当前文件路径向上推导）
        current_file = os.path.abspath(__file__)
        # 当前文件在: ComfyUI/custom_nodes/dapao_node/Janus_text.py
        dapao_node_dir = os.path.dirname(current_file)  # dapao_node 目录
        custom_nodes_dir = os.path.dirname(dapao_node_dir)  # custom_nodes 目录
        comfyui_root = os.path.dirname(custom_nodes_dir)  # ComfyUI 根目录
        
        # 构建本地模型路径
        local_model_path = os.path.join(comfyui_root, "models", "LLM", model_name)
        
        # HuggingFace ID 映射
        hf_id_map = {
            "Janus-Pro-1B": "deepseek-ai/Janus-Pro-1B",
            "Janus-Pro-7B": "deepseek-ai/Janus-Pro-7B",
            "Janus-1.3B": "deepseek-ai/Janus-1.3B",
            "JanusFlow-1.3B": "deepseek-ai/JanusFlow-1.3B"
        }
        hf_id = hf_id_map.get(model_name, f"deepseek-ai/{model_name}")
        
        # 检查本地路径是否存在且包含必要文件
        if os.path.exists(local_model_path):
            # 检查是否包含 config.json（验证模型完整性）
            config_file = os.path.join(local_model_path, "config.json")
            if os.path.exists(config_file):
                print(f"[JanusNode] ✅ 发现本地模型: {local_model_path}")
                return (local_model_path, False, hf_id)  # 本地存在，无需下载
            else:
                print(f"[JanusNode] ⚠️ 本地路径存在但模型文件不完整: {local_model_path}")
        else:
            print(f"[JanusNode] ℹ️ 本地模型不存在: {local_model_path}")
        
        # 本地不存在或不完整，需要下载
        print(f"[JanusNode] 📥 将从 HuggingFace 下载到: {local_model_path}")
        return (local_model_path, True, hf_id)  # 返回本地路径、需要下载标记、HF ID
    
    def generate_prompt(self, image, model_select="Janus-Pro-1B (推荐，速度快)",
                       prompt_mode="detailed_description", 
                       custom_question="Describe this image in detail.",
                       max_tokens=512, do_sample=False,
                       temperature=0.7, top_p=0.9,
                       add_weights=False, language="auto"):
        """
        主函数：生成图片的提示词
        
        参数：
        - image: 输入图片（ComfyUI IMAGE 类型）
        - model_select: 模型选择
        - prompt_mode: 提示词模式
        - custom_question: 自定义问题
        - max_tokens: 最大令牌数
        - do_sample: 是否采样
        - temperature: 采样温度
        - top_p: Top-p 采样
        - add_weights: 是否添加权重
        - language: 输出语言
        
        返回：
        - (prompt, raw_description, info): 提示词、原始描述、信息
        """
        
        try:
            # 0. 根据选择确定模型名称和路径
            model_name_map = {
                "Janus-Pro-1B (推荐，速度快)": "Janus-Pro-1B",
                "Janus-Pro-7B (高精度，需要更多显存)": "Janus-Pro-7B",
                "Janus-1.3B (旧版)": "Janus-1.3B",
                "JanusFlow-1.3B (旧版)": "JanusFlow-1.3B"
            }
            
            model_name = model_name_map.get(model_select, "Janus-Pro-1B")
            
            # 智能检测本地路径，返回 (本地路径, 是否需要下载, HF ID)
            model_info = self.get_local_model_path(model_name)
            local_path, need_download, hf_id = model_info
            
            if need_download:
                print(f"[JanusNode] 📥 将下载 {hf_id} 到 {local_path}")
            else:
                print(f"[JanusNode] ✅ 使用本地模型: {local_path}")
            
            # 1. 加载模型（如果还没加载）
            if not self.model_loaded:
                if not self.load_model(model_info):
                    error_msg = "模型加载失败，请检查依赖和模型路径"
                    return (error_msg, error_msg, "错误")
            
            # 2. 转换图片格式
            pil_image = self.tensor_to_pil(image)
            print(f"[JanusNode] 图片尺寸: {pil_image.size}")
            
            # 3. 构建对话（Janus 使用对话格式）
            if prompt_mode == "custom":
                question = custom_question
            else:
                question = self.get_prompt_template(prompt_mode, language)
            
            conversation = [
                {
                    "role": "User",
                    "content": f"<image_placeholder>{question}",
                    "images": [pil_image],
                },
                {"role": "Assistant", "content": ""},
            ]
            
            # 4. 准备模型输入（直接使用 PIL 图片列表）
            pil_images = [pil_image]  # 直接使用 PIL 图片，不需要额外的 load_pil_images
            
            # 处理输入
            prepare_inputs = self.vl_chat_processor(
                conversations=conversation, 
                images=pil_images, 
                force_batchify=True
            ).to(self.vl_gpt.device)
            
            # 5. 编码图片
            inputs_embeds = self.vl_gpt.prepare_inputs_embeds(**prepare_inputs)
            
            # 6. 生成文本
            print(f"[JanusNode] 开始生成，模式: {prompt_mode}, 采样: {do_sample}")
            
            # 构建生成参数
            gen_kwargs = {
                "inputs_embeds": inputs_embeds,
                "attention_mask": prepare_inputs.attention_mask,
                "pad_token_id": self.tokenizer.eos_token_id,
                "bos_token_id": self.tokenizer.bos_token_id,
                "eos_token_id": self.tokenizer.eos_token_id,
                "max_new_tokens": max_tokens,
                "do_sample": do_sample,
                "use_cache": True,
            }
            
            # 添加采样参数（如果启用）
            if do_sample:
                gen_kwargs["temperature"] = temperature
                gen_kwargs["top_p"] = top_p
            
            # 执行生成
            outputs = self.vl_gpt.language_model.generate(**gen_kwargs)
            
            # 7. 解码输出
            raw_description = self.tokenizer.decode(
                outputs[0].cpu().tolist(), 
                skip_special_tokens=True
            )
            
            print(f"[JanusNode] 生成完成，长度: {len(raw_description)}")
            
            # 8. 后处理：生成最终提示词
            prompt = self.post_process_prompt(raw_description, add_weights, prompt_mode)
            
            # 9. 生成信息摘要
            model_name = model_select.split(" ")[0]  # 提取模型简称
            info = (
                f"模型: {model_name} | "
                f"模式: {prompt_mode} | "
                f"令牌数: {len(outputs[0])} | "
                f"采样: {'是' if do_sample else '否'} | "
                f"语言: {language}"
            )
            
            return (prompt, raw_description, info)
            
        except Exception as e:
            # 错误处理
            import traceback
            error_msg = f"生成失败: {str(e)}\n{traceback.format_exc()}"
            print(f"[JanusNode] {error_msg}")
            
            return (
                f"错误: {str(e)}", 
                error_msg, 
                "生成失败"
            )
    
    def post_process_prompt(self, text, add_weights=False, mode="detailed_description"):
        """
        后处理生成的文本，转换为更适合 Stable Diffusion 的提示词
        
        参数：
        - text: 原始生成的文本
        - add_weights: 是否添加权重
        - mode: 生成模式
        
        返回：
        - 处理后的提示词
        """
        # 移除多余的空白
        text = text.strip()
        
        # 如果是 short_tags 模式，已经是逗号分隔的标签，直接返回
        if mode == "short_tags":
            if add_weights:
                # 给关键词添加权重
                tags = [tag.strip() for tag in text.split(',')]
                # 前几个标签权重更高
                weighted_tags = []
                for i, tag in enumerate(tags[:5]):
                    weight = 1.3 - i * 0.05  # 递减权重 1.3, 1.25, 1.2, 1.15, 1.1
                    weighted_tags.append(f"({tag}:{weight:.2f})")
                # 其余标签保持原样
                weighted_tags.extend(tags[5:])
                return ", ".join(weighted_tags)
            return text
        
        # 对于描述性文本，提取关键词
        # 简单处理：将句子转换为逗号分隔的短语
        # 移除常见的连接词
        text = text.replace(" and ", ", ")
        text = text.replace(". ", ", ")
        text = text.replace("; ", ", ")
        
        # 如果需要添加权重
        if add_weights and mode != "short_tags":
            # 简单的权重添加（实际使用中可以根据关键词重要性调整）
            parts = [p.strip() for p in text.split(',')[:5]]  # 只取前5个
            weighted = [f"({p}:1.2)" for p in parts if p]
            return ", ".join(weighted)
        
        return text


# ========== 节点注册 ==========
NODE_CLASS_MAPPINGS = {
    "JanusImageToTextNode": JanusImageToTextNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "JanusImageToTextNode": "Janus图像反推提示词 🔮@炮老师的小课堂"
}

