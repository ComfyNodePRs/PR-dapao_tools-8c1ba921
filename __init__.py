from .enhanced_mask_node import EnhancedMaskNode
from .text import UnifiedPromptNode
from .prompt_split_node import PromptSplitNode
from .logic import ImageSwitchNode, ImageMultiSwitchNode
from .image_layout_node import ImageLayoutNode
from .Janus_text import JanusImageToTextNode
from .ben2_background_remove import LoadBEN2Model, BEN2BackgroundRemoveNode
from .doubao_image_to_prompt import DoubaoImageToPromptNode

# 前端资源目录
WEB_DIRECTORY = "web"

# 节点注册配置
NODE_CLASS_MAPPINGS = {
    "EnhancedMaskNode": EnhancedMaskNode,
    "UnifiedPromptNode": UnifiedPromptNode,
    "PromptSplitNode": PromptSplitNode,
    "ImageSwitchNode": ImageSwitchNode,
    "ImageMultiSwitchNode": ImageMultiSwitchNode,
    "ImageLayoutNode": ImageLayoutNode,
    "JanusImageToTextNode": JanusImageToTextNode,
    "LoadBEN2Model": LoadBEN2Model,
    "BEN2BackgroundRemoveNode": BEN2BackgroundRemoveNode,
    "DoubaoImageToPromptNode": DoubaoImageToPromptNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "EnhancedMaskNode": "增强版遮罩节点@炮老师的小课堂",
    "UnifiedPromptNode": "统一提示词节点@炮老师的小课堂",
    "PromptSplitNode": "提示词分割节点 🔀@炮老师的小课堂",
    "ImageSwitchNode": "图片开关节点 🔀@炮老师的小课堂",
    "ImageMultiSwitchNode": "多图片开关节点 🔢@炮老师的小课堂",
    "ImageLayoutNode": "图片排列节点 📐@炮老师的小课堂",
    "JanusImageToTextNode": "Janus图像反推提示词 🔮@炮老师的小课堂",
    "LoadBEN2Model": "加载BEN2模型 📦@炮老师的小课堂",
    "BEN2BackgroundRemoveNode": "BEN2背景移除 ✂️@炮老师的小课堂",
    "DoubaoImageToPromptNode": "豆包图片反推 🎯@炮老师的小课堂"
}
