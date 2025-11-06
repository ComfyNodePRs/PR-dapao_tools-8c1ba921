"""
豆包图片反推节点
使用豆包 Seed-1.6 多模态模型进行图像理解和提示词生成
API文档: https://console.volcengine.com/ark/region:ark+cn-beijing/model/detail?Id=doubao-seed-1-6
"""

import torch
import numpy as np
from PIL import Image
import base64
import io
import requests
import json
import os


class DoubaoImageToPromptNode:
    """
    豆包图片反推提示词节点
    
    功能说明:
    - 使用豆包 Seed-1.6 多模态模型分析图片
    - 自动生成描述性提示词
    - 支持多种提示词生成模式
    """
    
    def __init__(self):
        """初始化节点"""
        self.config = self.load_config()
    
    @classmethod
    def INPUT_TYPES(cls):
        """定义节点的输入参数"""
        return {
            "required": {
                # 输入图片
                "image": ("IMAGE", {
                    "tooltip": "需要分析的图片"
                }),
                
                # API配置
                "api_key": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "豆包API密钥，从火山引擎控制台获取"
                }),
                
                # 端点ID
                "endpoint_id": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "模型端点ID，例如: ep-20241105xxxxx-xxxxx"
                }),
                
                # 提示词生成模式
                "prompt_mode": ([
                    "详细描述",
                    "简短标签", 
                    "艺术风格",
                    "角色聚焦",
                    "场景描述",
                    "自定义提问"
                ], {
                    "default": "详细描述",
                    "tooltip": "选择提示词生成的模式"
                }),
                
                # 自定义问题
                "custom_question": ("STRING", {
                    "multiline": True,
                    "default": "请详细描述这张图片的内容。",
                    "tooltip": "自定义提问模式下的问题"
                }),
                
                # 最大生成令牌数
                "max_tokens": ("INT", {
                    "default": 1024,
                    "min": 128,
                    "max": 4096,
                    "step": 128,
                    "tooltip": "生成文本的最大长度"
                }),
                
                # 温度参数
                "temperature": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "控制生成文本的随机性，越高越随机"
                }),
            },
            
            "optional": {
                # Top-p 采样
                "top_p": ("FLOAT", {
                    "default": 0.9,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.05,
                    "tooltip": "Top-p 核采样参数"
                }),
                
                # 是否使用英文输出
                "english_output": ("BOOLEAN", {
                    "default": False,
                    "label_on": "英文",
                    "label_off": "中文",
                    "tooltip": "是否使用英文输出提示词"
                }),
            }
        }
    
    # 定义输出类型
    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("prompt", "raw_response", "info")
    FUNCTION = "generate_prompt"
    CATEGORY = "dapao/豆包"
    
    def load_config(self):
        """加载配置文件"""
        config_file = os.path.join(os.path.dirname(__file__), "doubao_config.json")
        default_config = {
            "base_url": "https://ark.cn-beijing.volces.com/api/v3",
            "default_model": "doubao-seed-1-6",
            "timeout": 60
        }
        
        try:
            if os.path.exists(config_file):
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    return {**default_config, **config}
        except Exception as e:
            print(f"[DoubaoImageToPrompt] 加载配置失败: {e}")
        
        return default_config
    
    def tensor_to_base64(self, image_tensor):
        """
        将 ComfyUI 的 IMAGE tensor 转换为 base64 字符串
        
        参数:
        - image_tensor: ComfyUI 图片张量 [B, H, W, C]，值域 [0, 1]
        
        返回:
        - base64 字符串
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
        
        # 转换为 base64
        buffer = io.BytesIO()
        pil_image.save(buffer, format='PNG')
        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        
        return f"data:image/png;base64,{image_base64}"
    
    def get_prompt_template(self, mode, english=False):
        """
        根据模式获取提示词模板
        
        参数:
        - mode: 生成模式
        - english: 是否使用英文
        
        返回:
        - 提示词文本
        """
        if english:
            templates = {
                "详细描述": "Please describe this image in detail, including objects, colors, composition, lighting, and mood. Format the output as comma-separated keywords suitable for AI image generation.",
                "简短标签": "Generate concise tags and keywords to describe this image, separated by commas. Focus on key visual elements.",
                "艺术风格": "Describe the artistic style, technique, and aesthetic qualities of this image in detail.",
                "角色聚焦": "Describe the characters or people in this image, including their appearance, pose, expression, clothing, and any notable features.",
                "场景描述": "Describe the scene, environment, atmosphere, and spatial composition of this image.",
            }
        else:
            templates = {
                "详细描述": "请详细描述这张图片，包括物体、颜色、构图、光照和氛围。将输出格式化为适合AI图像生成的关键词，用逗号分隔。",
                "简短标签": "生成简洁的标签和关键词来描述这张图片，用逗号分隔，聚焦于关键视觉元素。",
                "艺术风格": "详细描述这张图片的艺术风格、技法和美学特质。",
                "角色聚焦": "描述图片中的角色或人物，包括外观、姿势、表情、服装和显著特征。",
                "场景描述": "描述图片的场景、环境、氛围和空间构成。",
            }
        
        return templates.get(mode, templates["详细描述"])
    
    def call_doubao_api(self, image_base64, question, api_key, endpoint_id, 
                        max_tokens, temperature, top_p):
        """
        调用豆包API进行图片分析
        
        参数:
        - image_base64: base64编码的图片
        - question: 提问内容
        - api_key: API密钥
        - endpoint_id: 端点ID
        - max_tokens: 最大令牌数
        - temperature: 温度参数
        - top_p: top_p参数
        
        返回:
        - API响应文本
        """
        try:
            base_url = self.config.get("base_url", "https://ark.cn-beijing.volces.com/api/v3")
            
            # 构建请求URL
            url = f"{base_url}/chat/completions"
            
            # 构建请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            }
            
            # 构建请求体
            payload = {
                "model": endpoint_id,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": image_base64
                                }
                            },
                            {
                                "type": "text",
                                "text": question
                            }
                        ]
                    }
                ],
                "max_tokens": max_tokens,
                "temperature": temperature,
                "top_p": top_p,
                "stream": False
            }
            
            print(f"[DoubaoImageToPrompt] 正在调用API: {url}")
            print(f"[DoubaoImageToPrompt] 端点ID: {endpoint_id}")
            
            # 发送请求
            timeout = self.config.get("timeout", 60)
            response = requests.post(
                url, 
                headers=headers, 
                json=payload, 
                timeout=timeout,
                verify=True
            )
            
            # 检查响应
            if response.status_code != 200:
                error_msg = f"API调用失败: {response.status_code} - {response.text}"
                print(f"[DoubaoImageToPrompt] {error_msg}")
                return None, error_msg
            
            # 解析响应
            result = response.json()
            
            # 提取生成的文本
            if "choices" in result and len(result["choices"]) > 0:
                content = result["choices"][0]["message"]["content"]
                print(f"[DoubaoImageToPrompt] API调用成功，生成长度: {len(content)}")
                return content, None
            else:
                error_msg = f"响应格式错误: {result}"
                print(f"[DoubaoImageToPrompt] {error_msg}")
                return None, error_msg
                
        except Exception as e:
            error_msg = f"API调用异常: {str(e)}"
            print(f"[DoubaoImageToPrompt] {error_msg}")
            import traceback
            traceback.print_exc()
            return None, error_msg
    
    def generate_prompt(self, image, api_key, endpoint_id, prompt_mode="详细描述",
                       custom_question="请详细描述这张图片的内容。",
                       max_tokens=1024, temperature=0.7, top_p=0.9,
                       english_output=False):
        """
        主函数：生成图片的提示词
        
        参数:
        - image: 输入图片（ComfyUI IMAGE 类型）
        - api_key: API密钥
        - endpoint_id: 端点ID
        - prompt_mode: 提示词模式
        - custom_question: 自定义问题
        - max_tokens: 最大令牌数
        - temperature: 温度参数
        - top_p: top_p参数
        - english_output: 是否使用英文输出
        
        返回:
        - (prompt, raw_response, info): 提示词、原始响应、信息
        """
        
        try:
            # 检查API配置
            if not api_key or not endpoint_id:
                error_msg = "错误: 请配置API Key和Endpoint ID"
                print(f"[DoubaoImageToPrompt] {error_msg}")
                return (error_msg, error_msg, "配置错误")
            
            # 1. 转换图片为base64
            print(f"[DoubaoImageToPrompt] 开始转换图片...")
            image_base64 = self.tensor_to_base64(image)
            print(f"[DoubaoImageToPrompt] 图片转换完成，base64长度: {len(image_base64)}")
            
            # 2. 构建问题
            if prompt_mode == "自定义提问":
                question = custom_question
            else:
                question = self.get_prompt_template(prompt_mode, english_output)
            
            print(f"[DoubaoImageToPrompt] 问题: {question}")
            
            # 3. 调用API
            print(f"[DoubaoImageToPrompt] 调用豆包API...")
            raw_response, error = self.call_doubao_api(
                image_base64, 
                question,
                api_key,
                endpoint_id,
                max_tokens,
                temperature,
                top_p
            )
            
            if error:
                return (f"API错误: {error}", str(error), "API调用失败")
            
            # 4. 后处理提示词
            prompt = self.post_process_prompt(raw_response, prompt_mode)
            
            # 5. 生成信息摘要
            info = (
                f"模式: {prompt_mode} | "
                f"长度: {len(raw_response)} 字符 | "
                f"温度: {temperature} | "
                f"语言: {'英文' if english_output else '中文'}"
            )
            
            print(f"[DoubaoImageToPrompt] 生成完成!")
            return (prompt, raw_response, info)
            
        except Exception as e:
            # 错误处理
            import traceback
            error_msg = f"生成失败: {str(e)}\n{traceback.format_exc()}"
            print(f"[DoubaoImageToPrompt] {error_msg}")
            
            return (
                f"错误: {str(e)}", 
                error_msg, 
                "生成失败"
            )
    
    def post_process_prompt(self, text, mode="详细描述"):
        """
        后处理生成的文本，转换为更适合 Stable Diffusion 的提示词
        
        参数:
        - text: 原始生成的文本
        - mode: 生成模式
        
        返回:
        - 处理后的提示词
        """
        if not text:
            return ""
        
        # 移除多余的空白
        text = text.strip()
        
        # 如果是简短标签模式，直接返回
        if mode == "简短标签":
            return text
        
        # 对于其他模式，进行简单的格式化
        # 移除多余的换行
        text = text.replace('\n\n', '\n').replace('\n', ' ')
        
        return text


# ========== 节点注册 ==========
NODE_CLASS_MAPPINGS = {
    "DoubaoImageToPromptNode": DoubaoImageToPromptNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "DoubaoImageToPromptNode": "豆包图片反推 🎯@炮老师的小课堂"
}


