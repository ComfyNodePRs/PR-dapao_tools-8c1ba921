#!/bin/bash
# Janus 节点依赖安装脚本（Linux/Mac 版）
# 炮老师的小课堂

echo "========================================"
echo " Janus 图像反推提示词节点 - 依赖安装"
echo "========================================"
echo ""

echo "[1/3] 正在安装基础依赖..."
pip install torch torchvision transformers pillow numpy

echo ""
echo "[2/3] 正在安装 Janus 模型库..."
pip install git+https://github.com/deepseek-ai/Janus.git

echo ""
echo "[3/3] 检查安装是否成功..."
python -c "try: from janus.models import MultiModalityCausalLM; print('✓ Janus 安装成功!'); except: print('✗ Janus 安装失败，请手动安装')"

echo ""
echo "========================================"
echo " 安装完成！"
echo " 请重启 ComfyUI 以使用新节点"
echo "========================================"
echo ""

