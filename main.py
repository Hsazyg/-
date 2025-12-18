#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
表情包生成器主程序
"""

from pathlib import Path
import sys
import importlib.util
from typing import Dict, List, Tuple
from PIL import Image

# 导入配置
from config import MEME_CONFIG, OUTPUT_DIR, SUPPORTED_FORMATS
from utils import save_gif

# 创建输出目录
OUTPUT_DIR.mkdir(exist_ok=True)


def get_meme_list() -> List[Tuple[int, str, str]]:
    """获取表情包列表"""
    meme_list = []
    for i, (meme_id, config) in enumerate(MEME_CONFIG.items(), 1):
        meme_list.append((i, meme_id, config["name"]))
    return meme_list


def show_meme_menu() -> None:
    """显示表情包菜单"""
    print("=" * 50)
    print("          表情包生成器")
    print("=" * 50)
    meme_list = get_meme_list()
    for idx, meme_id, name in meme_list:
        print(f"{idx:2d}. {name}")
    print("=" * 50)


def get_user_choice() -> str:
    """获取用户选择"""
    meme_list = get_meme_list()
    while True:
        try:
            choice = int(input("请输入要生成的表情包编号: "))
            if 1 <= choice <= len(meme_list):
                return meme_list[choice - 1][1]  # 返回 meme_id
            else:
                print(f"请输入1-{len(meme_list)}之间的数字!")
        except ValueError:
            print("请输入有效的数字!")


def show_image_requirements(meme_id: str) -> None:
    """显示图片要求"""
    config = MEME_CONFIG[meme_id]
    print("\n" + "-" * 30)
    print(f"表情包: {config['name']}")
    print("图片要求:")
    print(f"  - 需要图片数量: {config['required_images']}")
    print(f"  - 图片形状: {config['image_shape']}")
    if config['image_shape'] == "方形":
        print("  - 建议比例: 1:1")
    else:
        print(f"  - 建议比例: {config['suggested_ratio']}")
    print(f"  - 支持格式: {', '.join(SUPPORTED_FORMATS)}")
    print("-" * 30)


def get_image_paths(required_count: int) -> List[Path]:
    """获取用户输入的图片路径"""
    image_paths = []
    for i in range(required_count):
        while True:
            path_str = input(f"请输入第{i+1}张图片的路径: ").strip()
            # 处理引号
            if path_str.startswith(('"', "'")) and path_str.endswith(('"', "'")):
                path_str = path_str[1:-1]
            
            img_path = Path(path_str)
            if img_path.exists() and img_path.is_file():
                if img_path.suffix.lower() in SUPPORTED_FORMATS:
                    image_paths.append(img_path)
                    break
                else:
                    print(f"不支持的图片格式! 仅支持 {', '.join(SUPPORTED_FORMATS)}")
            else:
                print("文件不存在或不是有效文件!")
    return image_paths


def validate_image(image_path: Path, shape: str, suggested_ratio: str = None) -> bool:
    """验证图片是否符合要求"""
    try:
        with Image.open(image_path) as img:
            width, height = img.size
            ratio = width / height
            
            print(f"\n图片信息: {image_path.name}")
            print(f"  尺寸: {width}x{height}")
            print(f"  比例: {ratio:.2f}:1")
            
            if shape == "方形":
                # 允许±0.1的误差
                if abs(ratio - 1) > 0.1:
                    print("  ⚠️  警告: 建议使用方形图片(1:1)")
                    # 不强制要求，继续执行
            else:
                if suggested_ratio:
                    print(f"  建议比例: {suggested_ratio}")
            
            return True
    except Exception as e:
        print(f"  ❌ 图片验证失败: {e}")
        return False


def load_meme_module(meme_id: str) -> Dict:
    """加载表情包处理模块"""
    meme_dir = Path(__file__).parent / "表情包" / f"{meme_id}"
    
    # 查找Python文件
    py_files = list(meme_dir.glob("*.py"))
    if not py_files:
        raise FileNotFoundError(f"未找到{meme_id}的处理脚本")
    
    py_file = py_files[0]
    
    # 动态导入模块
    spec = importlib.util.spec_from_file_location(meme_id, py_file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[meme_id] = module
    spec.loader.exec_module(module)
    
    return module


def generate_meme(meme_id: str, image_paths: List[Path]) -> None:
    """生成表情包"""
    config = MEME_CONFIG[meme_id]
    
    # 验证图片
    for img_path in image_paths:
        if not validate_image(img_path, config["image_shape"], config.get("suggested_ratio")):
            print("图片验证失败，取消生成!")
            return
    
    try:
        # 加载处理模块
        module = load_meme_module(meme_id)
        
        # 检查是否有generate函数
        if not hasattr(module, "generate"):
            print(f"\n❌ 错误: 该表情包尚未支持自动生成!")
            return
        
        # 调用处理函数
        if config["required_images"] == 1:
            result = module.generate(image_paths[0])
        else:
            result = module.generate(image_paths)
        
        # 保存结果
        output_path = OUTPUT_DIR / f"{meme_id}_{Path(image_paths[0]).stem}.gif"
        
        if isinstance(result, bytes):
            # 直接保存字节数据
            with open(output_path, "wb") as f:
                f.write(result)
        elif hasattr(result, "getvalue"):  # 处理BytesIO对象
            # 获取字节数据并保存
            with open(output_path, "wb") as f:
                f.write(result.getvalue())
        else:
            # 保存GIF帧
            save_gif(result, 0.1, output_path)
        
        print(f"\n✅ 生成成功!")
        print(f"输出路径: {output_path}")
        
    except Exception as e:
        print(f"\n❌ 生成失败: {e}")
        import traceback
        traceback.print_exc()


def main() -> None:
    """主函数"""
    try:
        while True:
            # 显示菜单
            show_meme_menu()
            
            # 获取用户选择
            meme_id = get_user_choice()
            
            # 显示图片要求
            show_image_requirements(meme_id)
            
            # 获取图片路径
            config = MEME_CONFIG[meme_id]
            image_paths = get_image_paths(config["required_images"])
            
            # 生成表情包
            generate_meme(meme_id, image_paths)
            
            # 询问用户是否继续
            while True:
                continue_choice = input("\n是否继续生成其他表情包？(y/n): ").strip().lower()
                if continue_choice in ['y', 'n']:
                    break
                print("请输入有效的选择(y/n)!")
            
            if continue_choice == 'n':
                break
        
    except KeyboardInterrupt:
        print("\n\n程序已终止!")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n程序出错: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        input("\n按回车键退出...")


if __name__ == "__main__":
    main()
