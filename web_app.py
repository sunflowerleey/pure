#!/usr/bin/env python3
"""
水印去除工具的Web界面
使用Streamlit构建简单易用的图形界面
"""

import streamlit as st
import cv2
import numpy as np
from pathlib import Path
import tempfile
from PIL import Image
import io

# 导入核心功能
from watermark_remover import WatermarkRemover


def main():
    st.set_page_config(
        page_title="一键去除图片水印工具",
        page_icon="🖼️",
        layout="wide"
    )

    st.title("🖼️ 一键去除图片水印工具")
    st.markdown("""
    这是一个基于图像修复技术的水印去除工具，支持：
    - 🤖 自动检测水印区域
    - ✋ 手动指定水印位置
    - 📁 批量处理多张图片
    - 🎨 多种修复算法选择
    """)

    # 侧边栏配置
    st.sidebar.header("⚙️ 配置选项")

    # 算法选择
    method = st.sidebar.selectbox(
        "选择修复算法",
        options=['inpaint_telea', 'inpaint_ns'],
        format_func=lambda x: {
            'inpaint_telea': 'Telea算法（推荐）',
            'inpaint_ns': 'Navier-Stokes方法'
        }[x]
    )

    # 修复半径
    radius = st.sidebar.slider(
        "修复半径",
        min_value=1,
        max_value=20,
        value=3,
        help="较大的半径可以修复更大的区域，但可能会更慢"
    )

    # 主界面选项卡
    tab1, tab2, tab3 = st.tabs(["📷 单张图片处理", "📁 批量处理", "ℹ️ 使用说明"])

    with tab1:
        single_image_mode(method, radius)

    with tab2:
        batch_mode(method, radius)

    with tab3:
        show_instructions()


def single_image_mode(method, radius):
    """单张图片处理模式"""
    st.header("单张图片处理")

    # 处理模式选择
    process_mode = st.radio(
        "选择处理模式",
        options=['auto', 'manual', 'mask'],
        format_func=lambda x: {
            'auto': '自动检测水印',
            'manual': '手动指定区域',
            'mask': '上传掩码图片'
        }[x],
        horizontal=True
    )

    # 上传图片
    uploaded_file = st.file_uploader(
        "上传图片",
        type=['jpg', 'jpeg', 'png', 'bmp'],
        help="支持 JPG, PNG, BMP 等常见格式"
    )

    if uploaded_file is not None:
        # 显示原图
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("原始图片")
            image = Image.open(uploaded_file)
            st.image(image, use_container_width=True)

        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            input_path = tmp_file.name

        # 根据不同模式处理
        if process_mode == 'auto':
            process_auto_mode(input_path, col2, method, radius)
        elif process_mode == 'manual':
            process_manual_mode(input_path, col2, method, radius, image)
        elif process_mode == 'mask':
            process_mask_mode(input_path, col2, method, radius)


def process_auto_mode(input_path, display_col, method, radius):
    """自动检测模式"""
    with display_col:
        st.subheader("处理结果")

        if st.button("🚀 一键去除水印", type="primary"):
            with st.spinner("正在处理..."):
                try:
                    remover = WatermarkRemover()

                    # 创建临时输出文件
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_out:
                        output_path = tmp_out.name

                    # 处理图片
                    remover.remove_watermark(
                        input_path,
                        output_path=output_path,
                        method=method,
                        auto_detect=True,
                        radius=radius
                    )

                    # 显示结果
                    result_image = Image.open(output_path)
                    st.image(result_image, use_container_width=True)

                    # 提供下载
                    with open(output_path, 'rb') as f:
                        st.download_button(
                            label="📥 下载处理后的图片",
                            data=f.read(),
                            file_name=f"no_watermark_{Path(input_path).name}",
                            mime="image/png"
                        )

                    st.success("✅ 处理完成！")

                except Exception as e:
                    st.error(f"❌ 处理失败: {str(e)}")


def process_manual_mode(input_path, display_col, method, radius, original_image):
    """手动指定区域模式"""
    st.subheader("手动指定水印区域")

    # 获取图片尺寸
    width, height = original_image.size

    col_x, col_y = st.columns(2)
    with col_x:
        x = st.number_input("X坐标", min_value=0, max_value=width, value=0)
        w = st.number_input("宽度", min_value=1, max_value=width, value=min(200, width))

    with col_y:
        y = st.number_input("Y坐标", min_value=0, max_value=height, value=0)
        h = st.number_input("高度", min_value=1, max_value=height, value=min(100, height))

    with display_col:
        st.subheader("处理结果")

        if st.button("🚀 去除指定区域", type="primary"):
            with st.spinner("正在处理..."):
                try:
                    remover = WatermarkRemover()

                    # 创建临时输出文件
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_out:
                        output_path = tmp_out.name

                    # 处理图片
                    remover.remove_watermark_manual(
                        input_path,
                        output_path=output_path,
                        x=x, y=y, width=w, height=h,
                        method=method,
                        radius=radius
                    )

                    # 显示结果
                    result_image = Image.open(output_path)
                    st.image(result_image, use_container_width=True)

                    # 提供下载
                    with open(output_path, 'rb') as f:
                        st.download_button(
                            label="📥 下载处理后的图片",
                            data=f.read(),
                            file_name=f"no_watermark_{Path(input_path).name}",
                            mime="image/png"
                        )

                    st.success("✅ 处理完成！")

                except Exception as e:
                    st.error(f"❌ 处理失败: {str(e)}")


def process_mask_mode(input_path, display_col, method, radius):
    """使用掩码图片模式"""
    st.subheader("上传水印掩码")
    st.info("💡 掩码应该是黑白图片，白色区域表示要去除的水印部分")

    mask_file = st.file_uploader(
        "上传掩码图片",
        type=['jpg', 'jpeg', 'png', 'bmp'],
        key="mask_uploader"
    )

    if mask_file is not None:
        st.image(mask_file, caption="掩码预览", width=200)

        # 保存掩码文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(mask_file.name).suffix) as tmp_mask:
            tmp_mask.write(mask_file.getvalue())
            mask_path = tmp_mask.name

        with display_col:
            st.subheader("处理结果")

            if st.button("🚀 使用掩码去除水印", type="primary"):
                with st.spinner("正在处理..."):
                    try:
                        remover = WatermarkRemover()

                        # 创建临时输出文件
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_out:
                            output_path = tmp_out.name

                        # 处理图片
                        remover.remove_watermark(
                            input_path,
                            output_path=output_path,
                            mask_path=mask_path,
                            method=method,
                            auto_detect=False,
                            radius=radius
                        )

                        # 显示结果
                        result_image = Image.open(output_path)
                        st.image(result_image, use_container_width=True)

                        # 提供下载
                        with open(output_path, 'rb') as f:
                            st.download_button(
                                label="📥 下载处理后的图片",
                                data=f.read(),
                                file_name=f"no_watermark_{Path(input_path).name}",
                                mime="image/png"
                            )

                        st.success("✅ 处理完成！")

                    except Exception as e:
                        st.error(f"❌ 处理失败: {str(e)}")


def batch_mode(method, radius):
    """批量处理模式"""
    st.header("批量处理")
    st.info("💡 上传多张图片进行批量处理")

    uploaded_files = st.file_uploader(
        "上传多张图片",
        type=['jpg', 'jpeg', 'png', 'bmp'],
        accept_multiple_files=True
    )

    if uploaded_files:
        st.write(f"已上传 {len(uploaded_files)} 张图片")

        if st.button("🚀 批量处理所有图片", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()

            results = []
            remover = WatermarkRemover()

            for idx, uploaded_file in enumerate(uploaded_files):
                status_text.text(f"正在处理: {uploaded_file.name} ({idx + 1}/{len(uploaded_files)})")

                try:
                    # 保存上传的文件
                    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_in:
                        tmp_in.write(uploaded_file.getvalue())
                        input_path = tmp_in.name

                    # 创建输出文件
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_out:
                        output_path = tmp_out.name

                    # 处理图片
                    remover.remove_watermark(
                        input_path,
                        output_path=output_path,
                        method=method,
                        auto_detect=True,
                        radius=radius
                    )

                    # 读取结果
                    with open(output_path, 'rb') as f:
                        output_data = f.read()

                    results.append({
                        'name': uploaded_file.name,
                        'status': 'success',
                        'data': output_data
                    })

                except Exception as e:
                    results.append({
                        'name': uploaded_file.name,
                        'status': 'failed',
                        'error': str(e)
                    })

                progress_bar.progress((idx + 1) / len(uploaded_files))

            status_text.text("处理完成！")

            # 显示结果
            st.subheader("处理结果")
            success_count = sum(1 for r in results if r['status'] == 'success')
            st.write(f"✅ 成功: {success_count} | ❌ 失败: {len(results) - success_count}")

            # 显示每个结果
            for result in results:
                col1, col2 = st.columns([3, 1])
                with col1:
                    if result['status'] == 'success':
                        st.success(f"✅ {result['name']}")
                    else:
                        st.error(f"❌ {result['name']}: {result.get('error', 'Unknown error')}")

                with col2:
                    if result['status'] == 'success':
                        st.download_button(
                            label="📥 下载",
                            data=result['data'],
                            file_name=f"no_watermark_{result['name']}",
                            mime="image/png",
                            key=f"download_{result['name']}"
                        )


def show_instructions():
    """显示使用说明"""
    st.header("使用说明")

    st.markdown("""
    ## 📖 功能介绍

    ### 1. 自动检测模式
    - 自动识别图片中的水印区域
    - 适用于常见的文字水印、logo水印
    - 基于亮度、边缘检测等多种算法

    ### 2. 手动指定模式
    - 精确指定水印所在的矩形区域
    - 适合位置固定的水印
    - 可以通过坐标和尺寸精确控制

    ### 3. 掩码模式
    - 使用自定义的掩码图片
    - 适合复杂形状的水印
    - 掩码中白色区域会被修复

    ### 4. 批量处理
    - 一次处理多张图片
    - 使用相同的参数和算法
    - 方便批量操作

    ## 🎨 算法说明

    ### Telea算法 (推荐)
    - 基于快速行进方法（Fast Marching Method）
    - 速度快，效果好
    - 适合大多数场景

    ### Navier-Stokes方法
    - 基于流体动力学
    - 修复效果更自然
    - 处理速度较慢

    ## 💡 使用技巧

    1. **选择合适的修复半径**
       - 小水印：使用较小半径（1-3）
       - 大水印：使用较大半径（5-10）

    2. **自动检测效果不佳时**
       - 尝试手动指定区域
       - 或者使用图像编辑软件创建精确掩码

    3. **批量处理前先测试**
       - 先用单张图片测试效果
       - 确认参数合适后再批量处理

    ## 📝 命令行使用

    本工具也支持命令行使用：

    ```bash
    # 自动检测并去除水印
    python watermark_remover.py input.jpg

    # 指定输出文件
    python watermark_remover.py input.jpg -o output.jpg

    # 手动指定区域
    python watermark_remover.py input.jpg --manual 100 50 200 100

    # 批量处理
    python watermark_remover.py -b ./images -od ./output
    ```

    查看完整帮助：
    ```bash
    python watermark_remover.py --help
    ```

    ## ⚠️ 注意事项

    - 水印去除效果取决于图片质量和水印类型
    - 复杂背景上的水印可能难以完全去除
    - 建议在处理前备份原始图片
    - 请确保有合法权利去除图片水印
    """)


if __name__ == '__main__':
    main()
