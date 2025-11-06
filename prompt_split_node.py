class PromptSplitNode:
    """提示词分割节点 - 按照指定符号将提示词分割成独立的行"""
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("NaN")
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_text": ("STRING", {
                    "multiline": True,
                    "default": "",
                    "placeholder": "输入需要分割的提示词..."
                }),
                "split_symbol": ("STRING", {
                    "default": ",",
                    "placeholder": "分割符号 (例如: , 或 | 或 ; 等)"
                }),
                "output_format": (["newline", "numbered", "bullet"], {
                    "default": "newline"
                }),
                "trim_each_part": ("BOOLEAN", {
                    "default": True,
                    "label_on": "去除首尾空格",
                    "label_off": "保留空格"
                }),
                "remove_empty_lines": ("BOOLEAN", {
                    "default": True,
                    "label_on": "移除空行",
                    "label_off": "保留空行"
                }),
                "sort_output": ("BOOLEAN", {
                    "default": False,
                    "label_on": "排序输出",
                    "label_off": "保持原序"
                }),
                "reverse_order": ("BOOLEAN", {
                    "default": False,
                    "label_on": "反转顺序",
                    "label_off": "正常顺序"
                })
            },
            "optional": {
                "prefix": ("STRING", {
                    "default": "",
                    "placeholder": "每行前缀 (可选)..."
                }),
                "suffix": ("STRING", {
                    "default": "",
                    "placeholder": "每行后缀 (可选)..."
                }),
                "max_lines": ("INT", {
                    "default": 0,
                    "min": 0,
                    "max": 100,
                    "step": 1,
                    "tooltip": "最大行数限制，0表示不限制"
                })
            }
        }
    
    RETURN_TYPES = ("STRING", "STRING", "INT")
    RETURN_NAMES = ("output", "preview", "line_count")
    OUTPUT_IS_LIST = (True, False, False)
    FUNCTION = "split_prompt"
    CATEGORY = "dapao"
    
    def split_prompt(self, input_text, split_symbol=",", output_format="newline",
                    trim_each_part=True, remove_empty_lines=True, sort_output=False,
                    reverse_order=False, prefix="", suffix="", max_lines=0):
        """分割提示词的主函数"""
        
        # 检查输入是否为空
        if not input_text or not input_text.strip():
            return ([], "输入为空，无内容可分割", 0)
        
        # 按照分割符号分割文本
        parts = input_text.split(split_symbol)
        
        # 去除每部分的首尾空格
        if trim_each_part:
            parts = [part.strip() for part in parts]
        
        # 移除空行
        if remove_empty_lines:
            parts = [part for part in parts if part]
        
        # 如果没有有效内容
        if not parts:
            return ([], "分割后无有效内容", 0)
        
        # 排序
        if sort_output:
            parts = sorted(parts)
        
        # 反转顺序
        if reverse_order:
            parts = parts[::-1]
        
        # 限制最大行数
        if max_lines > 0:
            parts = parts[:max_lines]
        
        # 添加前缀和后缀
        if prefix or suffix:
            parts = [f"{prefix}{part}{suffix}" for part in parts]
        
        # 根据输出格式处理
        formatted_parts = self._format_output(parts, output_format)
        
        # 生成预览信息
        preview = self._generate_preview(parts, split_symbol, output_format, 
                                         max_lines, sort_output, reverse_order)
        
        # 返回列表形式的多行输出（每一行作为列表的一个元素）
        return (formatted_parts, preview, len(formatted_parts))
    
    def _format_output(self, parts, output_format):
        """根据格式类型格式化输出"""
        
        if output_format == "newline":
            # 纯文本，每行一个
            return parts
        
        elif output_format == "numbered":
            # 带编号的列表
            return [f"{i+1}. {part}" for i, part in enumerate(parts)]
        
        elif output_format == "bullet":
            # 带项目符号的列表
            return [f"• {part}" for part in parts]
        
        else:
            return parts
    
    def _generate_preview(self, parts, split_symbol, output_format, 
                         max_lines, sort_output, reverse_order):
        """生成预览信息"""
        
        info_parts = []
        info_parts.append(f"分割符号: '{split_symbol}'")
        info_parts.append(f"输出格式: {output_format}")
        info_parts.append(f"总行数: {len(parts)}")
        
        if max_lines > 0:
            info_parts.append(f"行数限制: {max_lines}")
        
        if sort_output:
            info_parts.append("已排序")
        
        if reverse_order:
            info_parts.append("已反转")
        
        # 显示前3行预览
        preview_lines = parts[:3]
        if len(parts) > 3:
            info_parts.append(f"\n前3行预览:\n" + "\n".join(f"  {line}" for line in preview_lines))
            info_parts.append(f"... 还有 {len(parts) - 3} 行")
        else:
            info_parts.append(f"\n所有内容:\n" + "\n".join(f"  {line}" for line in preview_lines))
        
        return " | ".join(info_parts[:4]) + (info_parts[4] if len(info_parts) > 4 else "")


# 节点注册
NODE_CLASS_MAPPINGS = {
    "PromptSplitNode": PromptSplitNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "PromptSplitNode": "Prompt Split Node 🔀"
}

