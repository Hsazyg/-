#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
表情包生成器工具函数
"""

from pathlib import Path
from io import BytesIO
from typing import List, Optional, Union
from PIL.Image import Image as IMG
from PIL import Image


def save_gif(frames: List[IMG], duration: float, output_path: Optional[Union[Path, str]] = None) -> Optional[BytesIO]:
    """
    保存GIF动画
    
    Args:
        frames: 帧列表
        duration: 每帧持续时间（秒）
        output_path: 输出路径，若为None则返回BytesIO对象
    
    Returns:
        BytesIO对象或None
    """
    if not frames:
        raise ValueError("帧列表不能为空")
    
    # 转换为毫秒
    duration_ms = duration * 1000
    
    if output_path:
        # 保存到文件
        frames[0].save(
            output_path,
            format="GIF",
            append_images=frames[1:],
            save_all=True,
            duration=duration_ms,
            loop=0,
            disposal=2
        )
        return None
    else:
        # 保存到内存
        buffer = BytesIO()
        frames[0].save(
            buffer,
            format="GIF",
            append_images=frames[1:],
            save_all=True,
            duration=duration_ms,
            loop=0,
            disposal=2
        )
        buffer.seek(0)
        return buffer


def get_image_info(image_path: Union[Path, str]) -> dict:
    """
    获取图片信息
    
    Args:
        image_path: 图片路径
    
    Returns:
        图片信息字典
    """
    with Image.open(image_path) as img:
        width, height = img.size
        return {
            "width": width,
            "height": height,
            "ratio": width / height,
            "format": img.format,
            "mode": img.mode
        }
