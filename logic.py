class ImageSwitchNode:
    """
    图片开关节点 - 通过布尔开关在两张图片之间进行选择
    
    功能说明：
    - 输入两张图片 (image1 和 image2)
    - 使用布尔开关选择输出哪张图片
    - 当开关为 True 时，输出 image1
    - 当开关为 False 时，输出 image2
    """
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """
        这个方法告诉ComfyUI这个节点每次都需要重新计算
        返回 NaN 表示节点总是会重新执行
        """
        return float("NaN")
    
    @classmethod
    def INPUT_TYPES(cls):
        """
        定义节点的输入端口
        
        返回值说明：
        - required: 必需的输入参数
        - optional: 可选的输入参数
        """
        return {
            "required": {
                # 第一张图片输入
                "image1": ("IMAGE", {
                    "tooltip": "第一张输入图片"
                }),
                # 第二张图片输入
                "image2": ("IMAGE", {
                    "tooltip": "第二张输入图片"
                }),
                # 布尔开关，用于选择输出哪张图片
                "switch": ("BOOLEAN", {
                    "default": True,  # 默认值为 True (选择 image1)
                    "label_on": "输出图片1 ✓",   # 开关打开时显示的文字
                    "label_off": "输出图片2 ✓",  # 开关关闭时显示的文字
                    "tooltip": "True=输出图片1, False=输出图片2"
                }),
            },
            "optional": {
                # 反转开关逻辑（可选功能）
                "invert_switch": ("BOOLEAN", {
                    "default": False,  # 默认不反转
                    "label_on": "反转选择 ⇄",
                    "label_off": "正常选择",
                    "tooltip": "反转开关逻辑：True时选择图片2，False时选择图片1"
                }),
            }
        }
    
    # 定义返回值的类型
    RETURN_TYPES = ("IMAGE", "STRING")
    # 定义返回值的名称（在ComfyUI界面上显示）
    RETURN_NAMES = ("image", "info")
    # 定义执行的函数名
    FUNCTION = "switch_image"
    # 定义节点在ComfyUI菜单中的分类
    CATEGORY = "dapao/Logic"
    
    def switch_image(self, image1, image2, switch=True, invert_switch=False):
        """
        图片切换的主要逻辑函数
        
        参数说明：
        - image1: 第一张输入图片
        - image2: 第二张输入图片
        - switch: 布尔开关，True选择image1，False选择image2
        - invert_switch: 是否反转开关逻辑
        
        返回值：
        - 选中的图片
        - 信息文本（显示当前选择的是哪张图片）
        """
        
        # 如果启用了反转选择，就反转开关的值
        if invert_switch:
            switch = not switch
        
        # 根据开关状态选择输出哪张图片
        if switch:
            # 开关为 True，输出 image1
            selected_image = image1
            info_text = "✓ 当前输出: 图片1"
        else:
            # 开关为 False，输出 image2
            selected_image = image2
            info_text = "✓ 当前输出: 图片2"
        
        # 如果反转了逻辑，在信息中说明
        if invert_switch:
            info_text += " (已反转选择)"
        
        # 返回选中的图片和信息文本
        return (selected_image, info_text)


class ImageMultiSwitchNode:
    """
    多图片开关节点 - 可以在最多4张图片之间进行选择
    
    功能说明：
    - 支持2-4张图片输入
    - 使用下拉选择器选择输出哪张图片
    - 支持自动检测有效图片
    """
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        """节点每次都重新计算"""
        return float("NaN")
    
    @classmethod
    def INPUT_TYPES(cls):
        """定义节点的输入端口"""
        return {
            "required": {
                # 第一张图片（必需）
                "image1": ("IMAGE", {
                    "tooltip": "第一张输入图片（必需）"
                }),
                # 选择器：选择输出第几张图片
                "select_index": (["1", "2", "3", "4"], {
                    "default": "1",
                    "tooltip": "选择要输出的图片编号"
                }),
            },
            "optional": {
                # 第二张图片（可选）
                "image2": ("IMAGE", {
                    "tooltip": "第二张输入图片（可选）"
                }),
                # 第三张图片（可选）
                "image3": ("IMAGE", {
                    "tooltip": "第三张输入图片（可选）"
                }),
                # 第四张图片（可选）
                "image4": ("IMAGE", {
                    "tooltip": "第四张输入图片（可选）"
                }),
                # 自动跳过空图片
                "skip_empty": ("BOOLEAN", {
                    "default": True,
                    "label_on": "跳过空图片 ⏭",
                    "label_off": "不跳过",
                    "tooltip": "如果选中的图片为空，自动使用第一张有效图片"
                }),
            }
        }
    
    RETURN_TYPES = ("IMAGE", "STRING", "INT")
    RETURN_NAMES = ("image", "info", "selected_index")
    FUNCTION = "switch_multi_image"
    CATEGORY = "dapao/Logic"
    
    def switch_multi_image(self, image1, select_index="1", image2=None, 
                          image3=None, image4=None, skip_empty=True):
        """
        多图片切换的主要逻辑函数
        
        参数说明：
        - image1: 第一张图片（必需）
        - select_index: 选择的图片编号（字符串"1"到"4"）
        - image2-4: 可选的额外图片
        - skip_empty: 是否跳过空图片
        
        返回值：
        - 选中的图片
        - 信息文本
        - 实际选中的索引号（整数）
        """
        
        # 将所有图片放入列表中
        images = [image1, image2, image3, image4]
        
        # 将选择的索引转换为整数（从1开始，所以要减1变成从0开始的索引）
        try:
            index = int(select_index) - 1
        except:
            index = 0
        
        # 确保索引在有效范围内（0-3）
        index = max(0, min(index, 3))
        
        # 获取选中的图片
        selected_image = images[index]
        
        # 如果选中的图片为空且启用了跳过空图片
        if selected_image is None and skip_empty:
            # 找到第一张有效的图片
            for i, img in enumerate(images):
                if img is not None:
                    selected_image = img
                    index = i
                    break
        
        # 如果还是没有找到有效图片，返回第一张（即使可能是None）
        if selected_image is None:
            selected_image = image1
            index = 0
        
        # 生成信息文本
        actual_index = index + 1  # 转换回从1开始的编号
        info_text = f"✓ 当前输出: 图片{actual_index}"
        
        # 统计有效图片数量
        valid_count = sum(1 for img in images if img is not None)
        info_text += f" (可用图片: {valid_count}/4)"
        
        if skip_empty and int(select_index) - 1 != index:
            info_text += " ⚠ 自动跳过了空图片"
        
        # 返回结果
        return (selected_image, info_text, actual_index)


# ========== 节点注册配置 ==========
# 这部分代码告诉ComfyUI有哪些节点可以使用

# 节点类映射：将节点的内部名称映射到类
NODE_CLASS_MAPPINGS = {
    "ImageSwitchNode": ImageSwitchNode,           # 双图片开关节点
    "ImageMultiSwitchNode": ImageMultiSwitchNode, # 多图片开关节点
}

# 节点显示名称映射：定义节点在ComfyUI界面上显示的名称
NODE_DISPLAY_NAME_MAPPINGS = {
    "ImageSwitchNode": "图片开关节点 🔀",
    "ImageMultiSwitchNode": "多图片开关节点 🔢",
}

