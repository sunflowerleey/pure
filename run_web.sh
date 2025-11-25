#!/bin/bash
# 启动Web界面的便捷脚本

echo "启动水印去除工具Web界面..."
echo "浏览器将自动打开 http://localhost:8501"
echo ""
echo "提示："
echo "- 首次运行前请先安装依赖: pip install -r requirements.txt"
echo "- 按 Ctrl+C 停止服务器"
echo ""

streamlit run web_app.py
