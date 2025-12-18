# ui.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
表情包生成器 - 图形用户界面
"""
import sys
import os
from pathlib import Path
from datetime import datetime

from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QHBoxLayout, QLabel, QPushButton, QListWidget,
                            QListWidgetItem, QFrame, QFileDialog, QMessageBox,
                            QProgressBar, QTextEdit, QScrollArea, QGroupBox,
                            QGridLayout, QStackedWidget, QSizePolicy, QLineEdit,
                            QSplitter)
from PyQt5.QtCore import Qt, QSize, QTimer, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt5.QtGui import (QFont, QColor, QPalette, QLinearGradient, QBrush,
                        QPixmap, QIcon, QPainter, QPainterPath, QPen, QMovie)
from config import MEME_CONFIG, OUTPUT_DIR, SUPPORTED_FORMATS
import main as meme_main
from utils import get_image_info


class RoundedWidget(QWidget):
    """圆角Widget基类"""
    def __init__(self, radius=15, parent=None):
        super().__init__(parent)
        self.radius = radius
        self.setAttribute(Qt.WA_TranslucentBackground)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 创建圆角路径
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 
                           self.radius, self.radius)
        
        # 填充背景
        painter.fillPath(path, self.palette().window())
        
        # 绘制边框
        pen = QPen(QColor(100, 100, 100, 50), 1)
        painter.setPen(pen)
        painter.drawPath(path)


class GradientButton(QPushButton):
    """渐变色按钮"""
    def __init__(self, text="", parent=None, color1="#667eea", color2="#764ba2"):
        super().__init__(text, parent)
        self.color1 = QColor(color1)
        self.color2 = QColor(color2)
        self._radius = 10
        self.setCursor(Qt.PointingHandCursor)
        
        # 设置样式
        self.setFixedHeight(40)
        self.setFont(QFont("Microsoft YaHei", 10, QFont.Medium))
        
    @pyqtProperty(int)
    def radius(self):
        return self._radius
    
    @radius.setter
    def radius(self, value):
        self._radius = value
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        # 创建渐变
        gradient = QLinearGradient(0, 0, self.width(), 0)
        gradient.setColorAt(0, self.color1)
        gradient.setColorAt(1, self.color2)
        
        # 绘制圆角矩形背景
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 
                           self._radius, self._radius)
        
        painter.fillPath(path, QBrush(gradient))
        
        # 绘制文字
        painter.setPen(Qt.white)
        painter.setFont(self.font())
        painter.drawText(self.rect(), Qt.AlignCenter, self.text())


class AnimatedGIFLabel(QLabel):
    """支持GIF动画的标签"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.movie = None
        self.setAlignment(Qt.AlignCenter)
        self.setText("暂无预览")
        self.setStyleSheet("""
            AnimatedGIFLabel {
                background-color: #f8f9fa;
                border: 2px dashed #ccc;
                border-radius: 12px;
                color: #999;
                font-size: 14px;
            }
        """)
        
    def load_gif(self, gif_path):
        """加载并播放GIF"""
        # 清理之前的movie
        if self.movie:
            self.movie.stop()
            self.movie.deleteLater()
            self.movie = None
        
        if not gif_path or not gif_path.exists():
            self.setText("GIF文件不存在")
            return False
            
        try:
            self.movie = QMovie(str(gif_path))
            if not self.movie.isValid():
                self.setText("无效的GIF文件")
                return False
                
            self.setMovie(self.movie)
            self.movie.start()
            self.setStyleSheet("""
                AnimatedGIFLabel {
                    background-color: #f0f2f5;
                    border: 2px solid #667eea;
                    border-radius: 12px;
                }
            """)
            return True
        except Exception as e:
            self.setText(f"加载失败: {str(e)}")
            return False
            
    def clear_gif(self):
        """清除GIF预览"""
        if self.movie:
            self.movie.stop()
            self.movie.deleteLater()
            self.movie = None
        self.setText("等待生成...")
        self.setStyleSheet("""
            AnimatedGIFLabel {
                background-color: #f8f9fa;
                border: 2px dashed #ccc;
                border-radius: 12px;
                color: #999;
                font-size: 14px;
            }
        """)


class MemeCard(QFrame):
    """表情包卡片"""
    def __init__(self, meme_id, name, image_count, parent=None):
        super().__init__(parent)
        self.meme_id = meme_id
        self.name = name
        self.image_count = image_count
        
        self.setup_ui()
        self.setup_styles()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        # 标题
        self.title_label = QLabel(self.name)
        self.title_label.setFont(QFont("Microsoft YaHei", 12, QFont.Bold))
        self.title_label.setAlignment(Qt.AlignCenter)
        
        # ID标签
        self.id_label = QLabel(f"ID: {self.meme_id}")
        self.id_label.setFont(QFont("Microsoft YaHei", 9))
        self.id_label.setAlignment(Qt.AlignCenter)
        
        # 图片数量
        self.count_label = QLabel(f"需要图片: {self.image_count}张")
        self.count_label.setFont(QFont("Microsoft YaHei", 9))
        self.count_label.setAlignment(Qt.AlignCenter)
        
        # 选择按钮
        self.select_btn = QPushButton("选择")
        self.select_btn.setFont(QFont("Microsoft YaHei", 10))
        self.select_btn.setCursor(Qt.PointingHandCursor)
        
        layout.addWidget(self.title_label)
        layout.addWidget(self.id_label)
        layout.addWidget(self.count_label)
        layout.addWidget(self.select_btn)
        
    def setup_styles(self):
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
        self.setStyleSheet("""
            MemeCard {
                background-color: white;
                border-radius: 12px;
                border: 1px solid #e0e0e0;
            }
            MemeCard:hover {
                border: 2px solid #667eea;
                background-color: #f8f9ff;
            }
            QLabel {
                color: #333;
            }
            QPushButton {
                background-color: #667eea;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5a6fd8;
            }
        """)
        
        # 根据图片数量设置不同颜色
        if self.image_count == 1:
            self.select_btn.setStyleSheet("""
                QPushButton {
                    background-color: #4CAF50;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 8px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #43A047;
                }
            """)
        elif self.image_count == 2:
            self.select_btn.setStyleSheet("""
                QPushButton {
                    background-color: #FF9800;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 8px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #F57C00;
                }
            """)


class ImagePreviewWidget(QWidget):
    """图片预览控件"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.image_path = None
        self.setup_ui()
        
    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # 预览标签
        self.preview_label = QLabel("暂无图片")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setFixedSize(200, 200)
        self.preview_label.setStyleSheet("""
            QLabel {
                background-color: #f5f5f5;
                border: 2px dashed #ccc;
                border-radius: 10px;
                font-size: 12px;
                color: #999;
            }
        """)
        
        # 图片信息
        self.info_label = QLabel("")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setFont(QFont("Microsoft YaHei", 9))
        
        layout.addWidget(self.preview_label)
        layout.addWidget(self.info_label)
        
    def load_image(self, image_path):
        """加载并显示图片"""
        self.image_path = image_path
        
        try:
            pixmap = QPixmap(str(image_path))
            if pixmap.isNull():
                raise Exception("无法加载图片")
                
            # 缩放以适应预览区域
            pixmap = pixmap.scaled(180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.preview_label.setPixmap(pixmap)
            self.preview_label.setStyleSheet("""
                QLabel {
                    background-color: transparent;
                    border: 2px solid #667eea;
                    border-radius: 10px;
                }
            """)
            
            # 显示图片信息
            info = get_image_info(image_path)
            self.info_label.setText(f"{image_path.name}\n{info['width']}×{info['height']}")
            
        except Exception as e:
            self.preview_label.setText(f"加载失败\n{str(e)}")
            self.info_label.setText("")


class MainWindow(QMainWindow):
    """主窗口"""
    def __init__(self):
        super().__init__()
        self.current_meme = None
        self.selected_images = []
        self.output_gif_path = None
        self.setup_ui()
        self.setup_styles()
        self.load_memes()
        
    def setup_ui(self):
        """设置UI界面"""
        self.setWindowTitle("表情包生成器")
        self.setGeometry(100, 100, 1200, 800)  # 稍微增加窗口大小
        
        # 主Widget和布局
        main_widget = RoundedWidget(radius=20)
        self.setCentralWidget(main_widget)
        
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(20)
        
        # 左侧面板 - 表情包列表
        left_panel = self.create_left_panel()
        main_layout.addWidget(left_panel, 1)
        
        # 右侧面板 - 详细信息
        right_panel = self.create_right_panel()
        main_layout.addWidget(right_panel, 2)
        
    def create_left_panel(self):
        """创建左侧面板"""
        panel = RoundedWidget(radius=15)
        panel.setStyleSheet("background-color: white;")
        
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)
        
        # 标题
        title = QLabel("🎭 表情包生成器")
        title.setFont(QFont("Microsoft YaHei", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #667eea; padding: 10px;")
        
        # 搜索框
        search_frame = QFrame()
        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(10, 5, 10, 5)
        
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("搜索表情包...")
        self.search_box.setStyleSheet("""
            QLineEdit {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                padding: 8px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 2px solid #667eea;
            }
        """)
        self.search_box.textChanged.connect(self.filter_memes)
        
        search_layout.addWidget(self.search_box)
        
        # 表情包网格
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: #f0f0f0;
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: #c0c0c0;
                border-radius: 5px;
                min-height: 20px;
            }
        """)
        
        self.meme_container = QWidget()
        self.meme_grid = QGridLayout(self.meme_container)
        self.meme_grid.setSpacing(15)
        self.meme_grid.setContentsMargins(5, 5, 5, 5)
        
        scroll_area.setWidget(self.meme_container)
        
        layout.addWidget(title)
        layout.addWidget(search_frame)
        layout.addWidget(scroll_area)
        
        return panel
        
    def create_right_panel(self):
        """创建右侧面板"""
        panel = RoundedWidget(radius=15)
        panel.setStyleSheet("background-color: white;")
        
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(20)
        
        # 顶部信息区域
        info_frame = QFrame()
        info_layout = QVBoxLayout(info_frame)
        
        self.meme_title = QLabel("选择表情包")
        self.meme_title.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        self.meme_title.setStyleSheet("color: #333; padding-bottom: 10px;")
        
        self.meme_desc = QLabel("请从左侧选择一个表情包开始")
        self.meme_desc.setFont(QFont("Microsoft YaHei", 11))
        self.meme_desc.setStyleSheet("color: #666;")
        
        info_layout.addWidget(self.meme_title)
        info_layout.addWidget(self.meme_desc)
        
        # 图片上传区域
        upload_frame = QGroupBox("📷 上传图片")
        upload_frame.setFont(QFont("Microsoft YaHei", 12, QFont.Medium))
        upload_layout = QVBoxLayout(upload_frame)
        
        self.image_previews = []
        
        # 创建图片预览区域
        previews_layout = QHBoxLayout()
        for i in range(2):  # 最多支持2张图片
            preview_widget = ImagePreviewWidget()
            preview_widget.hide()  # 初始隐藏
            self.image_previews.append(preview_widget)
            previews_layout.addWidget(preview_widget)
            
        upload_layout.addLayout(previews_layout)
        
        # 上传按钮
        self.upload_btn = GradientButton("选择图片", color1="#4CAF50", color2="#2E7D32")
        self.upload_btn.clicked.connect(self.select_images)
        upload_layout.addWidget(self.upload_btn)
        
        # 生成按钮
        self.generate_btn = GradientButton("✨ 生成表情包", color1="#667eea", color2="#764ba2")
        self.generate_btn.clicked.connect(self.generate_meme)
        self.generate_btn.setEnabled(False)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                text-align: center;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #667eea;
                border-radius: 8px;
            }
        """)
        
        # 输出区域 - 分成左右两部分
        output_frame = QGroupBox("📁 生成结果")
        output_frame.setFont(QFont("Microsoft YaHei", 12, QFont.Medium))
        output_layout = QVBoxLayout(output_frame)
        
        # 创建分割器，左侧文本日志，右侧GIF预览
        output_splitter = QSplitter(Qt.Horizontal)
        output_splitter.setHandleWidth(2)
        output_splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #e0e0e0;
                border-radius: 1px;
            }
            QSplitter::handle:hover {
                background-color: #667eea;
            }
        """)
        
        # 左侧：文本日志区域
        log_container = QWidget()
        log_layout = QVBoxLayout(log_container)
        log_layout.setContentsMargins(0, 0, 0, 0)
        
        log_title = QLabel("📝 生成日志")
        log_title.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        log_title.setStyleSheet("color: #667eea; padding: 5px;")
        
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setFont(QFont("Consolas", 9))
        self.output_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        
        log_layout.addWidget(log_title)
        log_layout.addWidget(self.output_text)
        
        # 右侧：GIF预览区域
        preview_container = QWidget()
        preview_layout = QVBoxLayout(preview_container)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        
        preview_title = QLabel("🎬 GIF预览")
        preview_title.setFont(QFont("Microsoft YaHei", 10, QFont.Bold))
        preview_title.setStyleSheet("color: #667eea; padding: 5px;")
        
        # GIF预览标签
        self.gif_preview_label = AnimatedGIFLabel()
        self.gif_preview_label.setMinimumSize(300, 300)
        self.gif_preview_label.setMaximumSize(400, 400)
        
        # 预览控制按钮
        preview_control_layout = QHBoxLayout()
        
        self.play_pause_btn = QPushButton("⏸️ 暂停")
        self.play_pause_btn.setEnabled(False)
        self.play_pause_btn.clicked.connect(self.toggle_gif_playback)
        self.play_pause_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        self.save_gif_btn = QPushButton("💾 保存副本")
        self.save_gif_btn.setEnabled(False)
        self.save_gif_btn.clicked.connect(self.save_gif_copy)
        self.save_gif_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        
        preview_control_layout.addWidget(self.play_pause_btn)
        preview_control_layout.addWidget(self.save_gif_btn)
        preview_control_layout.addStretch()
        
        preview_layout.addWidget(preview_title)
        preview_layout.addWidget(self.gif_preview_label, 1)
        preview_layout.addLayout(preview_control_layout)
        
        # 添加到分割器
        output_splitter.addWidget(log_container)
        output_splitter.addWidget(preview_container)
        
        # 设置分割器比例 (2:1)
        output_splitter.setStretchFactor(0, 2)
        output_splitter.setStretchFactor(1, 1)
        
        # 底部按钮
        button_layout = QHBoxLayout()
        
        self.open_output_btn = QPushButton("📂 打开输出文件夹")
        self.open_output_btn.clicked.connect(self.open_output_folder)
        self.open_output_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 15px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        self.open_output_btn.hide()
        
        button_layout.addWidget(self.open_output_btn)
        button_layout.addStretch()
        
        output_layout.addWidget(output_splitter)
        output_layout.addLayout(button_layout)
        
        # 添加到主布局
        layout.addWidget(info_frame)
        layout.addWidget(upload_frame)
        layout.addWidget(self.generate_btn)
        layout.addWidget(self.progress_bar)
        layout.addWidget(output_frame)
        
        return panel
        
    def setup_styles(self):
        """设置全局样式"""
        # 设置应用样式
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f2f5;
            }
            QGroupBox {
                border: 2px solid #e0e0e0;
                border-radius: 12px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px 0 10px;
                color: #667eea;
            }
        """)
        
        # 设置字体
        font = QFont("Microsoft YaHei", 9)
        QApplication.setFont(font)
        
    def load_memes(self):
        """加载表情包列表"""
        row, col = 0, 0
        max_cols = 2
        
        for meme_id, config in MEME_CONFIG.items():
            card = MemeCard(meme_id, config["name"], config["required_images"])
            card.select_btn.clicked.connect(lambda checked, mid=meme_id: self.select_meme(mid))
            
            self.meme_grid.addWidget(card, row, col)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
                
        # 添加拉伸
        self.meme_grid.setRowStretch(row + 1, 1)
        
    def filter_memes(self, text):
        """过滤表情包"""
        for i in range(self.meme_grid.count()):
            widget = self.meme_grid.itemAt(i).widget()
            if isinstance(widget, MemeCard):
                if text.lower() in widget.name.lower() or text.lower() in widget.meme_id.lower():
                    widget.show()
                else:
                    widget.hide()
                    
    def select_meme(self, meme_id):
        """选择表情包"""
        self.current_meme = meme_id
        config = MEME_CONFIG[meme_id]
        
        # 清除之前的GIF预览
        self.gif_preview_label.clear_gif()
        self.play_pause_btn.setEnabled(False)
        self.play_pause_btn.setText("⏸️ 暂停")
        self.save_gif_btn.setEnabled(False)
        self.open_output_btn.hide()
        
        # 更新UI
        self.meme_title.setText(f"🎭 {config['name']}")
        
        desc_text = f"""
        <b>表情包ID:</b> {meme_id}<br>
        <b>需要图片数量:</b> {config['required_images']}张<br>
        <b>图片要求:</b> {config['image_shape']}<br>
        <b>建议比例:</b> {config['suggested_ratio']}<br>
        <b>支持格式:</b> {', '.join(SUPPORTED_FORMATS)}
        """
        self.meme_desc.setText(desc_text)
        
        # 重置图片选择
        self.selected_images = []
        for preview in self.image_previews:
            preview.hide()
            
        # 显示需要的图片预览框
        for i in range(config["required_images"]):
            if i < len(self.image_previews):
                self.image_previews[i].show()
                
        # 更新生成按钮状态
        self.generate_btn.setEnabled(False)
        self.upload_btn.setText("选择图片")
        
    def select_images(self):
        """选择图片文件"""
        if not self.current_meme:
            QMessageBox.warning(self, "提示", "请先选择表情包！")
            return
            
        config = MEME_CONFIG[self.current_meme]
        required_count = config["required_images"]
        
        # 构建文件过滤器
        filter_str = "图片文件 ("
        filter_str += " ".join([f"*{fmt}" for fmt in SUPPORTED_FORMATS])
        filter_str += ")"
        
        # 打开文件对话框
        files, _ = QFileDialog.getOpenFileNames(
            self, 
            "选择图片", 
            str(Path.home()), 
            filter_str
        )
        
        if not files:
            return
            
        if len(files) != required_count:
            QMessageBox.warning(
                self, 
                "提示", 
                f"该表情包需要{required_count}张图片，请选择{required_count}张图片！"
            )
            return
            
        # 验证图片格式
        invalid_files = []
        for file in files:
            if Path(file).suffix.lower() not in SUPPORTED_FORMATS:
                invalid_files.append(file)
                
        if invalid_files:
            QMessageBox.warning(
                self,
                "格式错误",
                f"以下文件格式不支持:\n" + "\n".join(invalid_files)
            )
            return
            
        self.selected_images = [Path(file) for file in files]
        
        # 更新预览
        for i, (file_path, preview) in enumerate(zip(files, self.image_previews)):
            if i < len(self.selected_images):
                preview.load_image(self.selected_images[i])
                
        # 更新按钮
        self.upload_btn.setText(f"已选择 {len(files)} 张图片 ✓")
        self.upload_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px;
                font-weight: bold;
            }
        """)
        
        self.generate_btn.setEnabled(True)
        
    def generate_meme(self):
        """生成表情包"""
        if not self.current_meme or not self.selected_images:
            return
            
        # 清除之前的GIF预览
        self.gif_preview_label.clear_gif()
        self.play_pause_btn.setEnabled(False)
        self.play_pause_btn.setText("⏸️ 暂停")
        self.save_gif_btn.setEnabled(False)
        
        # 显示进度条
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(30)
        
        # 清空输出文本
        self.output_text.clear()
        self.open_output_btn.hide()
        
        # 开始生成
        try:
            # 验证图片
            config = MEME_CONFIG[self.current_meme]
            self.output_text.append("🔄 正在验证图片...")
            
            for img_path in self.selected_images:
                info = get_image_info(img_path)
                ratio = info['width'] / info['height']
                
                self.output_text.append(f"  ✓ {img_path.name}: {info['width']}×{info['height']} (比例: {ratio:.2f}:1)")
                
            self.progress_bar.setValue(50)
            
            # 动态导入模块
            self.output_text.append("🔧 加载处理模块...")
            module = meme_main.load_meme_module(self.current_meme)
            
            self.progress_bar.setValue(70)
            
            # 调用生成函数
            self.output_text.append("🎨 生成表情包...")
            
            if config["required_images"] == 1:
                result = module.generate(self.selected_images[0])
            else:
                result = module.generate(self.selected_images)
                
            self.progress_bar.setValue(90)
            
            # 保存结果
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{self.current_meme}_{self.selected_images[0].stem}_{timestamp}.gif"
            self.output_gif_path = OUTPUT_DIR / output_filename
            
            if isinstance(result, bytes):
                with open(self.output_gif_path, "wb") as f:
                    f.write(result)
            elif hasattr(result, "getvalue"):  # BytesIO对象
                with open(self.output_gif_path, "wb") as f:
                    f.write(result.getvalue())
            else:
                # 使用utils保存GIF
                from utils import save_gif
                save_gif(result, 0.1, self.output_gif_path)
                
            self.progress_bar.setValue(100)
            
            # 显示成功信息
            self.output_text.append(f"\n✅ 生成成功！")
            self.output_text.append(f"📂 保存路径: {self.output_gif_path}")
            
            # 显示GIF预览
            if self.gif_preview_label.load_gif(self.output_gif_path):
                self.output_text.append("🎬 GIF预览已加载")
                self.play_pause_btn.setEnabled(True)
                self.save_gif_btn.setEnabled(True)
            else:
                self.output_text.append("⚠️  GIF预览加载失败")
            
            # 显示打开按钮
            self.open_output_btn.show()
            
            # 添加完成动画效果
            self.show_success_animation()
            
        except Exception as e:
            self.output_text.append(f"\n❌ 生成失败！")
            self.output_text.append(f"错误信息: {str(e)}")
            self.progress_bar.setValue(0)
            
            import traceback
            error_details = traceback.format_exc()
            self.output_text.append(f"详细错误:\n{error_details}")
            
        finally:
            QTimer.singleShot(1000, lambda: self.progress_bar.setVisible(False))
            
    def toggle_gif_playback(self):
        """切换GIF播放/暂停状态"""
        if self.gif_preview_label.movie:
            if self.gif_preview_label.movie.state() == QMovie.Running:
                self.gif_preview_label.movie.setPaused(True)
                self.play_pause_btn.setText("▶️ 播放")
            else:
                self.gif_preview_label.movie.setPaused(False)
                self.play_pause_btn.setText("⏸️ 暂停")
                
    def save_gif_copy(self):
        """保存GIF副本"""
        if not self.output_gif_path or not self.output_gif_path.exists():
            QMessageBox.warning(self, "错误", "没有可保存的GIF文件！")
            return
            
        # 打开文件对话框选择保存位置
        default_name = f"{self.output_gif_path.stem}_副本.gif"
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "保存GIF副本",
            str(Path.home() / default_name),
            "GIF文件 (*.gif)"
        )
        
        if save_path:
            try:
                # 复制文件
                import shutil
                shutil.copy2(self.output_gif_path, save_path)
                self.output_text.append(f"💾 副本已保存到: {save_path}")
                QMessageBox.information(self, "成功", "GIF副本保存成功！")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存失败: {str(e)}")
                self.output_text.append(f"❌ 副本保存失败: {str(e)}")
            
    def show_success_animation(self):
        """显示成功动画"""
        original_style = self.generate_btn.styleSheet()
        
        # 动画效果：按钮闪烁
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 8px;
                font-weight: bold;
            }
        """)
        
        QTimer.singleShot(500, lambda: self.generate_btn.setStyleSheet(original_style))
        
    def open_output_folder(self):
        """打开输出文件夹"""
        if OUTPUT_DIR.exists():
            if sys.platform == "win32":
                os.startfile(OUTPUT_DIR)
            elif sys.platform == "darwin":  # macOS
                os.system(f'open "{OUTPUT_DIR}"')
            else:  # Linux
                os.system(f'xdg-open "{OUTPUT_DIR}"')
                
    def closeEvent(self, event):
        """关闭事件"""
        reply = QMessageBox.question(
            self, 
            "退出确认",
            "确定要退出表情包生成器吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()


def main():
    """主函数"""
    app = QApplication(sys.argv)
    
    # 设置应用程序图标
    app.setWindowIcon(QIcon())
    
    # 创建主窗口
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()