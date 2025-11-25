#!/usr/bin/env python3
"""
一键去除图片水印工具
支持多种水印去除算法，包括基于修复的方法
"""

import cv2
import numpy as np
from pathlib import Path
import argparse
import sys


class WatermarkRemover:
    """水印去除工具类"""

    def __init__(self):
        self.methods = {
            'inpaint_ns': cv2.INPAINT_NS,      # Navier-Stokes方法
            'inpaint_telea': cv2.INPAINT_TELEA  # Telea算法
        }

    def detect_watermark_auto(self, image):
        """
        自动检测水印区域（基于颜色和亮度异常）

        Args:
            image: 输入图像

        Returns:
            mask: 水印掩码图像
        """
        # 转换到HSV色彩空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # 计算亮度通道的统计信息
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # 方法1: 检测高亮度区域（白色水印）
        _, bright_mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)

        # 方法2: 检测低亮度区域（黑色水印）
        _, dark_mask = cv2.threshold(gray, 50, 255, cv2.THRESH_BINARY_INV)

        # 方法3: 使用边缘检测找文字边缘
        edges = cv2.Canny(gray, 100, 200)
        kernel = np.ones((3, 3), np.uint8)
        edges_dilated = cv2.dilate(edges, kernel, iterations=1)

        # 合并所有检测结果
        combined_mask = cv2.bitwise_or(bright_mask, dark_mask)
        combined_mask = cv2.bitwise_or(combined_mask, edges_dilated)

        # 形态学操作：闭运算，连接断开的区域
        kernel = np.ones((5, 5), np.uint8)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)

        # 去除小噪点
        kernel = np.ones((3, 3), np.uint8)
        combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_OPEN, kernel)

        return combined_mask

    def remove_watermark(self, image_path, output_path=None, mask_path=None,
                        method='inpaint_telea', auto_detect=True, radius=3):
        """
        去除图片水印

        Args:
            image_path: 输入图片路径
            output_path: 输出图片路径（可选，默认添加_no_watermark后缀）
            mask_path: 水印掩码图片路径（可选，如果提供则不自动检测）
            method: 修复算法 ('inpaint_ns' 或 'inpaint_telea')
            auto_detect: 是否自动检测水印区域
            radius: 修复半径

        Returns:
            result_path: 输出图片路径
        """
        # 读取图片
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"无法读取图片: {image_path}")

        # 获取水印掩码
        if mask_path:
            # 从文件读取掩码
            mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
            if mask is None:
                raise ValueError(f"无法读取掩码图片: {mask_path}")
            # 确保掩码和图片尺寸一致
            if mask.shape[:2] != image.shape[:2]:
                mask = cv2.resize(mask, (image.shape[1], image.shape[0]))
        elif auto_detect:
            # 自动检测水印
            print("自动检测水印区域...")
            mask = self.detect_watermark_auto(image)
        else:
            raise ValueError("必须提供mask_path或启用auto_detect")

        # 保存检测到的掩码（用于调试）
        if auto_detect:
            mask_output = Path(image_path).parent / f"{Path(image_path).stem}_mask.png"
            cv2.imwrite(str(mask_output), mask)
            print(f"水印掩码已保存到: {mask_output}")

        # 应用修复算法
        inpaint_method = self.methods.get(method, cv2.INPAINT_TELEA)
        print(f"使用 {method} 算法去除水印...")
        result = cv2.inpaint(image, mask, radius, inpaint_method)

        # 保存结果
        if output_path is None:
            output_path = Path(image_path).parent / f"{Path(image_path).stem}_no_watermark{Path(image_path).suffix}"

        cv2.imwrite(str(output_path), result)
        print(f"处理完成！输出文件: {output_path}")

        return output_path

    def remove_watermark_manual(self, image_path, output_path=None,
                               x=0, y=0, width=100, height=100,
                               method='inpaint_telea', radius=3):
        """
        手动指定水印区域并去除

        Args:
            image_path: 输入图片路径
            output_path: 输出图片路径
            x, y: 水印区域左上角坐标
            width, height: 水印区域宽度和高度
            method: 修复算法
            radius: 修复半径

        Returns:
            result_path: 输出图片路径
        """
        # 读取图片
        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"无法读取图片: {image_path}")

        # 创建掩码
        mask = np.zeros(image.shape[:2], dtype=np.uint8)
        mask[y:y+height, x:x+width] = 255

        # 应用修复算法
        inpaint_method = self.methods.get(method, cv2.INPAINT_TELEA)
        print(f"在区域 ({x}, {y}, {width}, {height}) 使用 {method} 算法去除水印...")
        result = cv2.inpaint(image, mask, radius, inpaint_method)

        # 保存结果
        if output_path is None:
            output_path = Path(image_path).parent / f"{Path(image_path).stem}_no_watermark{Path(image_path).suffix}"

        cv2.imwrite(str(output_path), result)
        print(f"处理完成！输出文件: {output_path}")

        return output_path

    def batch_remove(self, input_dir, output_dir=None, **kwargs):
        """
        批量处理目录中的图片

        Args:
            input_dir: 输入目录
            output_dir: 输出目录（可选）
            **kwargs: 传递给remove_watermark的其他参数

        Returns:
            results: 处理结果列表
        """
        input_path = Path(input_dir)
        if not input_path.exists():
            raise ValueError(f"目录不存在: {input_dir}")

        # 支持的图片格式
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.webp'}
        image_files = [f for f in input_path.iterdir()
                      if f.suffix.lower() in image_extensions]

        if not image_files:
            print(f"在 {input_dir} 中没有找到图片文件")
            return []

        # 创建输出目录
        if output_dir:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

        results = []
        total = len(image_files)

        for idx, image_file in enumerate(image_files, 1):
            print(f"\n处理 {idx}/{total}: {image_file.name}")
            try:
                if output_dir:
                    out_file = Path(output_dir) / f"{image_file.stem}_no_watermark{image_file.suffix}"
                else:
                    out_file = None

                result_path = self.remove_watermark(
                    image_file,
                    output_path=out_file,
                    **kwargs
                )
                results.append({'input': image_file, 'output': result_path, 'status': 'success'})
            except Exception as e:
                print(f"处理失败: {e}")
                results.append({'input': image_file, 'output': None, 'status': 'failed', 'error': str(e)})

        return results


def main():
    """命令行界面"""
    parser = argparse.ArgumentParser(
        description='一键去除图片水印工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 自动检测并去除水印
  python watermark_remover.py input.jpg

  # 指定输出文件
  python watermark_remover.py input.jpg -o output.jpg

  # 使用自定义掩码
  python watermark_remover.py input.jpg -m mask.png

  # 手动指定水印区域 (x, y, width, height)
  python watermark_remover.py input.jpg --manual 100 50 200 100

  # 批量处理
  python watermark_remover.py -b ./images -od ./output

  # 选择算法和修复半径
  python watermark_remover.py input.jpg --method inpaint_ns --radius 5
        """
    )

    parser.add_argument('input', nargs='?', help='输入图片路径或目录')
    parser.add_argument('-o', '--output', help='输出图片路径')
    parser.add_argument('-m', '--mask', help='水印掩码图片路径')
    parser.add_argument('--method', choices=['inpaint_ns', 'inpaint_telea'],
                       default='inpaint_telea', help='修复算法 (默认: inpaint_telea)')
    parser.add_argument('--radius', type=int, default=3, help='修复半径 (默认: 3)')
    parser.add_argument('--no-auto-detect', action='store_true',
                       help='禁用自动检测（需要提供掩码）')
    parser.add_argument('--manual', nargs=4, type=int, metavar=('X', 'Y', 'W', 'H'),
                       help='手动指定水印区域: x y width height')
    parser.add_argument('-b', '--batch', help='批量处理目录')
    parser.add_argument('-od', '--output-dir', help='批量处理输出目录')

    args = parser.parse_args()

    # 检查参数
    if not args.input and not args.batch:
        parser.print_help()
        return

    remover = WatermarkRemover()

    try:
        if args.batch:
            # 批量处理
            print(f"批量处理目录: {args.batch}")
            results = remover.batch_remove(
                args.batch,
                output_dir=args.output_dir,
                mask_path=args.mask,
                method=args.method,
                auto_detect=not args.no_auto_detect,
                radius=args.radius
            )

            # 打印结果统计
            success_count = sum(1 for r in results if r['status'] == 'success')
            print(f"\n处理完成: {success_count}/{len(results)} 成功")

        elif args.manual:
            # 手动指定区域
            x, y, w, h = args.manual
            remover.remove_watermark_manual(
                args.input,
                output_path=args.output,
                x=x, y=y, width=w, height=h,
                method=args.method,
                radius=args.radius
            )
        else:
            # 单个文件处理
            remover.remove_watermark(
                args.input,
                output_path=args.output,
                mask_path=args.mask,
                method=args.method,
                auto_detect=not args.no_auto_detect,
                radius=args.radius
            )

    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
