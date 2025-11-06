class UnifiedPromptNode:
    """统一的提示词处理节点，集成合并、分割和自动分行功能"""
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("NaN")
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "prompt1": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "输入第一个提示词..."
                }),
                "prompt2": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "输入第二个提示词..."
                }),
                "operation": (["merge", "split", "auto_linebreak"], {
                    "default": "merge"
                }),
                "separator": ("STRING", {
                    "default": ",",
                    "placeholder": "分隔符 (例如: , 或 | 或空格)"
                }),
                "linebreak_marker": ("STRING", {
                    "default": "---",
                    "placeholder": "自动分行标记 (例如: --- 或 \\n\\n)"
                }),
                "remove_empty": ("BOOLEAN", {
                    "default": True,
                    "label_on": "移除空白",
                    "label_off": "保留空白"
                }),
                "trim_whitespace": ("BOOLEAN", {
                    "default": True,
                    "label_on": "去除首尾空格",
                    "label_off": "保留空格"
                })
            },
            "optional": {
                "prompt3": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "输入第三个提示词 (可选)..."
                }),
                "prompt4": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "输入第四个提示词 (可选)..."
                }),
                "prompt5": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "输入第五个提示词 (可选)..."
                }),
                "merge_mode": (["append", "prepend", "replace"], {
                    "default": "append"
                }),
                "enable_weights": ("BOOLEAN", {
                    "default": False,
                    "label_on": "启用权重",
                    "label_off": "禁用权重"
                }),
                "base_weight": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1
                }),
                "additional_weight": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1
                }),
                "max_parts": ("INT", {
                    "default": 5,
                    "min": 2,
                    "max": 10,
                    "step": 1
                }),
                "condition_prompt": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "条件提示词 (可选)..."
                }),
                "enable_condition": ("BOOLEAN", {
                    "default": False,
                    "label_on": "启用条件",
                    "label_off": "禁用条件"
                })
            }
        }
    
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING", "STRING", "STRING", "INT")
    RETURN_NAMES = ("result", "part1", "part2", "part3", "part4", "debug_info", "count")
    FUNCTION = "process_prompt"
    CATEGORY = "dapao"
    
    def process_prompt(self, prompt1, prompt2, operation="merge", separator=",", 
                      linebreak_marker="---", remove_empty=True, trim_whitespace=True,
                      prompt3="", prompt4="", prompt5="", merge_mode="append",
                      enable_weights=False, base_weight=1.0, additional_weight=1.0,
                      max_parts=5, condition_prompt="", enable_condition=False):
        """统一的提示词处理函数"""
        
        if operation == "merge":
            return self._merge_prompts(
                prompt1, prompt2, separator, remove_empty, trim_whitespace,
                prompt3, prompt4, prompt5, merge_mode, enable_weights,
                base_weight, additional_weight, condition_prompt, enable_condition
            )
        elif operation == "split":
            return self._split_prompt(
                prompt1, separator, max_parts, trim_whitespace
            )
        elif operation == "auto_linebreak":
            return self._auto_linebreak(
                prompt1, linebreak_marker, trim_whitespace
            )
        else:
            return ("", "", "", "", "", "未知操作", 0)
    
    def _merge_prompts(self, prompt1, prompt2, separator, remove_empty, trim_whitespace,
                      prompt3, prompt4, prompt5, merge_mode, enable_weights,
                      base_weight, additional_weight, condition_prompt, enable_condition):
        """合并提示词功能"""
        
        # 收集所有提示词
        prompts = [prompt1, prompt2, prompt3, prompt4, prompt5]
        
        # 处理空白和空格
        if remove_empty:
            prompts = [p for p in prompts if p.strip()]
        
        if trim_whitespace:
            prompts = [p.strip() for p in prompts]
        
        # 应用权重
        if enable_weights and len(prompts) >= 2:
            if prompts[0]:
                prompts[0] = f"({prompts[0]}:{base_weight})"
            if prompts[1]:
                prompts[1] = f"({prompts[1]}:{additional_weight})"
        
        # 处理条件提示词
        if enable_condition and condition_prompt.strip():
            condition = condition_prompt.strip()
            if prompts:
                prompts[0] = f"[{condition}:{prompts[0]}]"
        
        # 根据合并模式处理
        if merge_mode == "prepend" and len(prompts) >= 2:
            prompts[0], prompts[1] = prompts[1], prompts[0]
        elif merge_mode == "replace" and len(prompts) >= 2:
            prompts = [prompts[1]]
        
        # 合并提示词
        result = separator.join(prompts) if prompts else ""
        
        # 生成调试信息
        debug_info = f"合并模式: {merge_mode}, 权重: {enable_weights}, 条件: {enable_condition}, 提示词数量: {len(prompts)}"
        
        return (result, "", "", "", "", debug_info, len(prompts))
    
    def _split_prompt(self, input_prompt, separator, max_parts, trim_whitespace):
        """分割提示词功能"""
        
        if not input_prompt.strip():
            return ("", "", "", "", "", "输入为空", 0)
        
        # 分割提示词
        parts = input_prompt.split(separator)
        
        # 处理空格
        if trim_whitespace:
            parts = [part.strip() for part in parts]
        
        # 限制部分数量
        parts = parts[:max_parts]
        
        # 填充到5个部分
        while len(parts) < 5:
            parts.append("")
        
        result = separator.join([p for p in parts[:max_parts] if p])
        debug_info = f"分割符: '{separator}', 最大部分: {max_parts}, 实际部分: {len([p for p in parts if p])}"
        
        return (result, parts[0], parts[1], parts[2], parts[3], debug_info, len([p for p in parts if p]))
    
    def _auto_linebreak(self, input_prompt, linebreak_marker, trim_whitespace):
        """自动分行功能"""
        
        if not input_prompt.strip():
            return ("", "", "", "", "", "输入为空", 0)
        
        # 按分行标记分割
        parts = input_prompt.split(linebreak_marker)
        
        # 处理空格
        if trim_whitespace:
            parts = [part.strip() for part in parts if part.strip()]
        else:
            parts = [part for part in parts if part]
        
        # 用换行符重新连接
        result = "\n".join(parts)
        
        # 填充到5个部分
        while len(parts) < 5:
            parts.append("")
        
        debug_info = f"分行标记: '{linebreak_marker}', 分行数量: {len([p for p in parts if p])}"
        
        return (result, parts[0] if len(parts) > 0 else "", 
                parts[1] if len(parts) > 1 else "",
                parts[2] if len(parts) > 2 else "",
                parts[3] if len(parts) > 3 else "",
                debug_info, len([p for p in parts if p]))


# 节点注册
NODE_CLASS_MAPPINGS = {
    "UnifiedPromptNode": UnifiedPromptNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "UnifiedPromptNode": "Unified Prompt Node"
}