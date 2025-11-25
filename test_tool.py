#!/usr/bin/env python3
"""
测试水印去除工具的基本功能
"""

import numpy as np
import cv2
from watermark_remover import WatermarkRemover
import tempfile
from pathlib import Path


def create_test_image_with_watermark():
    """创建一个带有模拟水印的测试图片"""
    # 创建一个简单的渐变背景
    width, height = 800, 600
    image = np.zeros((height, width, 3), dtype=np.uint8)

    # 创建渐变背景
    for i in range(height):
        for j in range(width):
            image[i, j] = [
                int(255 * i / height),  # R
                int(255 * j / width),   # G
                128                      # B
            ]

    # 添加模拟水印（白色文字）
    watermark_text = "WATERMARK"
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 2
    thickness = 3
    color = (255, 255, 255)

    # 在右下角添加水印
    text_size = cv2.getTextSize(watermark_text, font, font_scale, thickness)[0]
    text_x = width - text_size[0] - 50
    text_y = height - 50

    cv2.putText(image, watermark_text, (text_x, text_y),
                font, font_scale, color, thickness)

    return image, (text_x, text_y, text_size[0], text_size[1])


def test_auto_detection():
    """测试自动检测功能"""
    print("=" * 60)
    print("测试1: 自动检测水印")
    print("=" * 60)

    # 创建测试图片
    image, watermark_region = create_test_image_with_watermark()

    # 保存到临时文件
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        input_path = tmp.name
        cv2.imwrite(input_path, image)

    print(f"创建测试图片: {input_path}")
    print(f"水印区域: x={watermark_region[0]}, y={watermark_region[1]}, "
          f"w={watermark_region[2]}, h={watermark_region[3]}")

    # 使用工具去除水印
    remover = WatermarkRemover()
    try:
        output_path = remover.remove_watermark(
            input_path,
            method='inpaint_telea',
            auto_detect=True,
            radius=3
        )
        print(f"✅ 自动检测测试通过")
        print(f"输出文件: {output_path}")
        return True
    except Exception as e:
        print(f"❌ 自动检测测试失败: {e}")
        return False


def test_manual_region():
    """测试手动指定区域功能"""
    print("\n" + "=" * 60)
    print("测试2: 手动指定水印区域")
    print("=" * 60)

    # 创建测试图片
    image, watermark_region = create_test_image_with_watermark()

    # 保存到临时文件
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        input_path = tmp.name
        cv2.imwrite(input_path, image)

    print(f"创建测试图片: {input_path}")

    # 使用工具去除水印（手动指定区域）
    remover = WatermarkRemover()
    try:
        output_path = remover.remove_watermark_manual(
            input_path,
            x=watermark_region[0],
            y=watermark_region[1],
            width=watermark_region[2],
            height=watermark_region[3],
            method='inpaint_telea',
            radius=5
        )
        print(f"✅ 手动指定区域测试通过")
        print(f"输出文件: {output_path}")
        return True
    except Exception as e:
        print(f"❌ 手动指定区域测试失败: {e}")
        return False


def test_with_mask():
    """测试使用掩码功能"""
    print("\n" + "=" * 60)
    print("测试3: 使用掩码图片")
    print("=" * 60)

    # 创建测试图片
    image, watermark_region = create_test_image_with_watermark()

    # 保存到临时文件
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        input_path = tmp.name
        cv2.imwrite(input_path, image)

    # 创建掩码
    mask = np.zeros((image.shape[0], image.shape[1]), dtype=np.uint8)
    x, y, w, h = watermark_region
    mask[y:y+h, x:x+w] = 255

    # 保存掩码
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        mask_path = tmp.name
        cv2.imwrite(mask_path, mask)

    print(f"创建测试图片: {input_path}")
    print(f"创建掩码图片: {mask_path}")

    # 使用工具去除水印
    remover = WatermarkRemover()
    try:
        output_path = remover.remove_watermark(
            input_path,
            mask_path=mask_path,
            method='inpaint_ns',
            auto_detect=False,
            radius=3
        )
        print(f"✅ 掩码测试通过")
        print(f"输出文件: {output_path}")
        return True
    except Exception as e:
        print(f"❌ 掩码测试失败: {e}")
        return False


def test_batch_processing():
    """测试批量处理功能"""
    print("\n" + "=" * 60)
    print("测试4: 批量处理")
    print("=" * 60)

    # 创建临时目录
    import tempfile
    temp_dir = tempfile.mkdtemp()
    print(f"创建临时目录: {temp_dir}")

    # 创建多个测试图片
    num_images = 3
    for i in range(num_images):
        image, _ = create_test_image_with_watermark()
        output_path = Path(temp_dir) / f"test_image_{i}.png"
        cv2.imwrite(str(output_path), image)
        print(f"创建测试图片 {i+1}: {output_path}")

    # 批量处理
    remover = WatermarkRemover()
    try:
        results = remover.batch_remove(
            temp_dir,
            method='inpaint_telea',
            auto_detect=True,
            radius=3
        )

        success_count = sum(1 for r in results if r['status'] == 'success')
        print(f"✅ 批量处理测试通过")
        print(f"处理结果: {success_count}/{len(results)} 成功")
        return success_count == num_images
    except Exception as e:
        print(f"❌ 批量处理测试失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("水印去除工具 - 功能测试")
    print("=" * 60)

    tests = [
        test_auto_detection,
        test_manual_region,
        test_with_mask,
        test_batch_processing
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"测试异常: {e}")
            results.append(False)

    # 打印总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"通过: {passed}/{total}")

    if passed == total:
        print("✅ 所有测试通过！")
        return 0
    else:
        print("❌ 部分测试失败")
        return 1


if __name__ == '__main__':
    import sys
    sys.exit(main())
