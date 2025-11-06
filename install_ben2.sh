#!/bin/bash

echo "========================================"
echo "BEN2 背景移除节点 - 依赖安装脚本"
echo "炮老师的小课堂"
echo "========================================"
echo ""

echo "[1/3] 安装基础依赖..."
pip install torch torchvision pillow numpy

echo ""
echo "[2/3] 安装额外依赖..."
pip install einops timm huggingface-hub safetensors

echo ""
echo "[3/3] 安装完成！"
echo ""
echo "========================================"
echo "📝 注意事项："
echo ""
echo "1. BEN2 模型代码已内置在节点中"
echo "2. 首次使用会自动下载模型权重（约 1.5GB）"
echo "3. 模型会保存到：ComfyUI/models/background_removal/BEN2/"
echo "4. 如需手动下载，请访问："
echo "   https://huggingface.co/PramaLLC/BEN2"
echo ""
echo "========================================"
echo ""
echo "请重启 ComfyUI 以加载节点！"
echo ""
