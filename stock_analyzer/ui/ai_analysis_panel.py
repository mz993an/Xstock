"""
AI分析面板
用于与DeepSeek模型集成进行股票分析
"""
import os
import sys
import uuid
import pandas as pd
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
                            QPushButton, QLabel, QLineEdit, QComboBox, QFileDialog,
                            QTextEdit, QProgressBar, QMessageBox, QRadioButton, 
                            QButtonGroup, QGroupBox, QCheckBox, QListWidget, 
                            QListWidgetItem, QSplitter, QSpinBox, QDateEdit, QAction, QMenu)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QDate
from PyQt5.QtGui import QFont, QTextCursor, QTextCharFormat, QColor

# 导入自定义对话框
from .chat_input_dialog import ChatInputDialog

# 导入数据存储和AI分析模块
import sys
import os
# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.data_storage import StockDataStorage
from core.indicators import TechnicalIndicators
from ai.deepseek_analyzer import AIAnalyzer
from ai.api_key_manager import APIKeyManager
from .api_settings_dialog import APISettingsDialog


class AnalysisThread(QThread):
    """AI分析线程"""
    progress_signal = pyqtSignal(int, str)  # 参数: 进度值, 消息
    result_signal = pyqtSignal(dict)  # 参数: 分析结果
    
    def __init__(self, analyzer, stock_code, data, indicators, days, force_refresh=False):
        super().__init__()
        self.analyzer = analyzer
        self.stock_code = stock_code
        self.data = data
        self.indicators = indicators
        self.days = days
        self.force_refresh = force_refresh
    
    def run(self):
        try:
            self.progress_signal.emit(10, "正在准备数据...")
            
            # 检查数据
            if self.data.empty:
                self.result_signal.emit({"error": "没有可用的股票数据"})
                return
            
            self.progress_signal.emit(30, "正在计算技术指标...")
            
            # 计算技术指标
            for indicator in self.indicators:
                if indicator == 'MA':
                    self.data = TechnicalIndicators.calculate_ma(self.data)
                elif indicator == 'MACD':
                    self.data = TechnicalIndicators.calculate_macd(self.data)
                elif indicator == 'KDJ':
                    self.data = TechnicalIndicators.calculate_kdj(self.data)
                elif indicator == 'RSI':
                    self.data = TechnicalIndicators.calculate_rsi(self.data)
                elif indicator == 'BOLL':
                    self.data = TechnicalIndicators.calculate_bollinger_bands(self.data)
            
            self.progress_signal.emit(50, "正在调用AI分析...")
            
            # 调用AI分析
            result = self.analyzer.analyze_stock(
                self.stock_code, self.data, self.indicators, 
                self.days, self.force_refresh
            )
            
            self.progress_signal.emit(100, "分析完成")
            
            # 返回结果
            self.result_signal.emit(result)
            
        except Exception as e:
            self.result_signal.emit({"error": f"分析出错: {str(e)}"})


class ChatThread(QThread):
    """对话线程"""
    result_signal = pyqtSignal(dict)  # 参数: 对话结果
    
    def __init__(self, analyzer, session_id, query, stock_code=None, stream=False):
        super().__init__()
        self.analyzer = analyzer
        self.session_id = session_id
        self.query = query
        self.stock_code = stock_code
        self.stream = stream
    
    def run(self):
        try:
            # 调用AI对话，传入股票代码和流式输出设置
            result = self.analyzer.continue_analysis(self.session_id, self.query, self.stock_code, self.stream)
            
            # 返回结果
            self.result_signal.emit(result)
            
        except Exception as e:
            self.result_signal.emit({"error": f"对话出错: {str(e)}"})


class AIAnalysisPanel(QWidget):
    """AI分析面板"""
    
    status_signal = pyqtSignal(str)  # 状态信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 使用绝对路径方式找到data目录
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        self.meta_dir = os.path.join(self.data_dir, "meta")
        self.cache_dir = os.path.join(self.data_dir, "cache")
        
        # 初始化数据存储
        self.storage = StockDataStorage(data_dir=self.data_dir)
        
        # 初始化API密钥管理器
        self.key_manager = APIKeyManager(storage_dir=self.meta_dir)
        
        # 初始化AI分析器
        self.analyzer = AIAnalyzer(cache_dir=self.cache_dir, meta_dir=self.meta_dir)
        
        # 会话ID
        self.session_id = str(uuid.uuid4())
        
        # 创建界面
        self.init_ui()
        
        # 线程
        self.analysis_thread = None
        self.chat_thread = None
        
        # 检查API密钥配置
        self.check_api_key_configuration()
    
    def init_ui(self):
        """初始化界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建左右分割器
        self.main_splitter = QSplitter(Qt.Horizontal)
        main_layout.addWidget(self.main_splitter)
        
        # 左侧 - 参数设置
        left_widget = QWidget()
        self.main_splitter.addWidget(left_widget)
        
        # 右侧 - 分析结果
        right_widget = QWidget()
        self.main_splitter.addWidget(right_widget)
        
        # 设置比例
        self.main_splitter.setSizes([300, 700])
        
        # 设置左侧布局
        self.setup_left_panel(left_widget)
        
        # 设置右侧布局
        self.setup_right_panel(right_widget)
        
        # 加载股票列表
        self.refresh_stock_list()
    
    def setup_left_panel(self, widget):
        """设置左侧面板"""
        # 左侧布局
        left_layout = QVBoxLayout(widget)
        
        # 股票选择区域
        stock_group = QGroupBox("股票选择")
        stock_layout = QFormLayout()
        
        # 股票代码
        stock_layout.addRow(QLabel("股票代码:"))
        self.stock_code_combo = QComboBox()
        self.stock_code_combo.setEditable(True)
        stock_layout.addRow(self.stock_code_combo)
        
        # 查询日期
        stock_layout.addRow(QLabel("查询日期范围:"))
        date_layout = QHBoxLayout()
        
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate().addMonths(-3))
        
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate())
        
        date_layout.addWidget(self.start_date_edit)
        date_layout.addWidget(QLabel(" - "))
        date_layout.addWidget(self.end_date_edit)
        
        stock_layout.addRow(date_layout)
        
        # 分析天数
        stock_layout.addRow(QLabel("分析天数:"))
        self.days_spin = QSpinBox()
        self.days_spin.setRange(5, 365)
        self.days_spin.setValue(60)
        stock_layout.addRow(self.days_spin)
        
        # 完成股票选择组
        stock_group.setLayout(stock_layout)
        
        # 指标选择区域
        indicators_group = QGroupBox("技术指标")
        indicators_layout = QVBoxLayout()
        
        self.ma_check = QCheckBox("移动平均线 (MA)")
        self.macd_check = QCheckBox("MACD指标")
        self.kdj_check = QCheckBox("KDJ指标")
        self.rsi_check = QCheckBox("RSI指标")
        self.boll_check = QCheckBox("布林带 (BOLL)")
        
        # 默认选中部分指标
        self.ma_check.setChecked(True)
        self.macd_check.setChecked(True)
        
        indicators_layout.addWidget(self.ma_check)
        indicators_layout.addWidget(self.macd_check)
        indicators_layout.addWidget(self.kdj_check)
        indicators_layout.addWidget(self.rsi_check)
        indicators_layout.addWidget(self.boll_check)
        
        indicators_group.setLayout(indicators_layout)
        
        # 分析按钮
        self.analyze_button = QPushButton("开始分析")
        self.analyze_button.clicked.connect(self.on_analyze)
        self.analyze_button.setMinimumHeight(40)
        
        self.refresh_button = QPushButton("刷新股票列表")
        self.refresh_button.clicked.connect(self.refresh_stock_list)
        
        self.api_settings_button = QPushButton("配置API设置")
        self.api_settings_button.clicked.connect(self.show_api_settings)
        
        self.force_refresh_check = QCheckBox("强制刷新分析（不使用缓存）")
        
        # 组装左侧面板
        left_layout.addWidget(stock_group)
        left_layout.addWidget(indicators_group)
        left_layout.addWidget(self.force_refresh_check)
        left_layout.addWidget(self.analyze_button)
        left_layout.addWidget(self.refresh_button)
        left_layout.addWidget(self.api_settings_button)
        left_layout.addStretch(1)  # 添加弹性空间
    
    def setup_right_panel(self, widget):
        """设置右侧面板"""
        # 右侧布局
        right_layout = QVBoxLayout(widget)
        
        # 创建上下分割器
        right_splitter = QSplitter(Qt.Vertical)
        right_layout.addWidget(right_splitter)
        
        # 上部分 - 分析结果
        top_right_widget = QWidget()
        right_splitter.addWidget(top_right_widget)
        
        # 下部分 - 对话
        bottom_right_widget = QWidget()
        right_splitter.addWidget(bottom_right_widget)
        
        # 设置比例
        right_splitter.setSizes([500, 300])
        
        # 上部分布局
        top_right_layout = QVBoxLayout(top_right_widget)
        
        # 分析结果
        result_group = QGroupBox("分析结果")
        result_layout = QVBoxLayout()
        
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        
        result_layout.addWidget(self.result_text)
        result_group.setLayout(result_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        
        # 组装上部分
        top_right_layout.addWidget(result_group)
        top_right_layout.addWidget(self.progress_bar)
        top_right_layout.addWidget(self.status_label)
        
        # 下部分布局
        bottom_right_layout = QVBoxLayout(bottom_right_widget)
        
        # 对话区域
        chat_group = QGroupBox("对话")
        chat_layout = QVBoxLayout()
        
        # 对话历史
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setMinimumHeight(200)  # 设置最小高度
        
        # 对话输入
        input_layout = QHBoxLayout()
        
        self.chat_input = QTextEdit()
        self.chat_input.setPlaceholderText("输入问题...")
        self.chat_input.setMaximumHeight(60)  # 设置最大高度为60像素
        self.chat_input.setMinimumHeight(60)  # 设置最小高度为60像素
        self.chat_input.setAcceptRichText(False)  # 只接受纯文本
        
        button_layout = QVBoxLayout()
        
        self.send_button = QPushButton("发送")
        self.send_button.clicked.connect(self.on_chat_send)
        button_layout.addWidget(self.send_button)
        
        self.detailed_button = QPushButton("详细问题")
        self.detailed_button.clicked.connect(self.show_detailed_input)
        button_layout.addWidget(self.detailed_button)
        
        input_layout.addWidget(self.chat_input, 1)  # 添加拉伸因子，让输入框占据更多空间
        input_layout.addLayout(button_layout)
        
        # 组装对话区域
        chat_layout.addWidget(self.chat_history)
        chat_layout.addLayout(input_layout)
        chat_group.setLayout(chat_layout)
        
        # 组装下部分
        bottom_right_layout.addWidget(chat_group)
        
        # 设置欢迎消息
        self.add_system_message("欢迎使用AI股票分析助手！请先选择股票并点击分析按钮进行分析。分析完成后，您可以在此对话框中提问。")
    
    def refresh_stock_list(self):
        """刷新股票列表"""
        # 保存当前选择
        current_code = self.stock_code_combo.currentText()
        
        # 清空列表
        self.stock_code_combo.clear()
        
        # 获取股票列表
        stocks = self.storage.get_stock_list()
        
        # 添加到下拉框
        self.stock_code_combo.addItems(stocks)
        
        # 恢复选择
        if current_code:
            index = self.stock_code_combo.findText(current_code)
            if index >= 0:
                self.stock_code_combo.setCurrentIndex(index)
        
        # 更新状态
        self.status_label.setText(f"股票列表已刷新，共 {len(stocks)} 只股票")
    
    def on_analyze(self):
        """开始分析"""
        # 检查API密钥是否已配置
        if not self.key_manager.is_key_configured():
            reply = QMessageBox.question(
                self, "未配置API密钥", 
                "您尚未配置DeepSeek API密钥，无法进行AI分析。\n\n是否现在配置？",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.show_api_settings()
            return
        
        # 获取股票代码
        stock_code = self.stock_code_combo.currentText().strip()
        
        if not stock_code:
            QMessageBox.warning(self, "分析错误", "请输入股票代码")
            return
        
        # 获取日期范围
        start_date = self.start_date_edit.date().toString("yyyy-MM-dd")
        end_date = self.end_date_edit.date().toString("yyyy-MM-dd")
        
        # 获取分析天数
        days = self.days_spin.value()
        
        # 获取选中的技术指标
        indicators = []
        if self.ma_check.isChecked(): indicators.append('MA')
        if self.macd_check.isChecked(): indicators.append('MACD')
        if self.kdj_check.isChecked(): indicators.append('KDJ')
        if self.rsi_check.isChecked(): indicators.append('RSI')
        if self.boll_check.isChecked(): indicators.append('BOLL')
        
        # 是否强制刷新
        force_refresh = self.force_refresh_check.isChecked()
        
        # 设置界面状态
        self.analyze_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("正在分析...")
        
        # 获取股票数据
        data = self.storage.get_stock_data(stock_code, start_date, end_date)
        
        if data.empty:
            QMessageBox.warning(self, "分析错误", f"没有找到股票 {stock_code} 的数据")
            self.analyze_button.setEnabled(True)
            self.status_label.setText("分析失败: 数据不存在")
            return
        
        # 创建并启动分析线程
        self.analysis_thread = AnalysisThread(
            self.analyzer, stock_code, data, indicators, days, force_refresh
        )
        self.analysis_thread.progress_signal.connect(self.update_analysis_progress)
        self.analysis_thread.result_signal.connect(self.on_analysis_finished)
        self.analysis_thread.start()
        
        # 新建会话
        self.session_id = str(uuid.uuid4())
    
    def update_analysis_progress(self, progress, message):
        """更新分析进度"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(message)
        
        # 通知父窗口更新状态栏
        self.status_signal.emit(message)
    
    def on_analysis_finished(self, result):
        """分析完成回调"""
        # 恢复界面状态
        self.analyze_button.setEnabled(True)
        
        if "error" in result:
            self.progress_bar.setValue(0)
            self.status_label.setText("分析失败: " + result["error"])
            QMessageBox.warning(self, "分析失败", result["error"])
            return
        
        # 显示分析结果
        self.display_analysis_result(result)
        
        # 清理工作线程
        self.analysis_thread = None
    
    def display_analysis_result(self, result):
        """显示分析结果"""
        # 清空结果区
        self.result_text.clear()
        
        # 设置字体
        font = QFont("Microsoft YaHei", 10)
        self.result_text.setFont(font)
        
        # 显示内容
        if "content" in result:
            self.result_text.setMarkdown(result["content"])
        else:
            self.result_text.setPlainText("无法获取分析结果")
        
        # 清空对话历史
        self.chat_history.clear()
        
        # 添加系统消息
        self.add_system_message("分析完成！您可以在下方输入问题，进一步了解分析结果或询问相关内容。")
    
    def on_chat_send(self):
        """发送对话消息"""
        # 获取用户输入
        query = self.chat_input.toPlainText().strip()
        
        if not query:
            return
        
        # 禁用发送按钮
        self.send_button.setEnabled(False)
        self.chat_input.setEnabled(False)
        
        # 添加用户消息到对话框
        self.add_user_message(query)
        
        # 清空输入框
        self.chat_input.clear()
        
        # 获取当前分析的股票代码
        stock_code = self.stock_code_combo.currentText().strip()
        
        # 创建并启动对话线程，启用流式输出
        self.chat_thread = ChatThread(self.analyzer, self.session_id, query, stock_code, True)
        self.chat_thread.result_signal.connect(self.on_chat_finished)
        self.chat_thread.start()
    
    def on_chat_finished(self, result):
        """对话完成回调"""
        # 恢复界面状态
        self.send_button.setEnabled(True)
        self.chat_input.setEnabled(True)
        
        # 显示回复
        if "error" in result:
            self.add_system_message(f"回复出错: {result['error']}")
        else:
            self.add_ai_message(result.get("content", "无法获取回复"))
        
        # 清理线程
        self.chat_thread = None
        
        # 设置焦点到输入框
        self.chat_input.setFocus()
    
    def add_user_message(self, message):
        """添加用户消息到对话框"""
        self.chat_history.append(f'<p style="color:#0066CC;"><b>我:</b> {message}</p>')
    
    def add_ai_message(self, message):
        """添加AI消息到对话框"""
        # 将markdown格式的消息转换为HTML
        formatted_message = message.replace("\n", "<br>")
        # 添加到对话框
        self.chat_history.append(f'<p style="color:#008800;"><b>AI助手:</b> {formatted_message}</p>')
    
    def add_system_message(self, message):
        """添加系统消息到对话框"""
        self.chat_history.append(f'<p style="color:#888888;"><i>系统: {message}</i></p>')
    
    def reset_layout(self):
        """重置布局"""
        # 重置分割器大小
        self.main_splitter.setSizes([300, 700])
        
    def show_detailed_input(self):
        """显示详细问题输入对话框"""
        # 获取当前输入框的内容
        current_text = self.chat_input.toPlainText()
        
        # 创建并显示对话框
        dialog = ChatInputDialog(self, placeholder="请输入您的详细问题，可以包含多行文本...")
        dialog.set_text(current_text)
        dialog.input_submitted.connect(self.process_detailed_input)
        dialog.exec_()  # 模态显示
    
    def process_detailed_input(self, text):
        """处理详细问题输入"""
        # 获取详细问题输入
        if text:
            # 将详细问题输入到聚焦输入框
            self.chat_input.setText(text)
            # 立即发送消息
            self.on_chat_send()
        
    def check_api_key_configuration(self):
        """检查API密钥配置"""
        if not self.key_manager.is_key_configured():
            # 如果未配置密钥，显示配置对话框
            dialog = APISettingsDialog(self, first_run=True)
            dialog.api_updated.connect(self.on_api_updated)
            dialog.exec_()
    
    def show_api_settings(self):
        """显示API设置对话框"""
        dialog = APISettingsDialog(self)
        dialog.api_updated.connect(self.on_api_updated)
        dialog.exec_()
    
    def on_api_updated(self, success):
        """API设置更新回调"""
        if success:
            # 重新初始化AI分析器，使新设置生效
            self.analyzer = AIAnalyzer(cache_dir=self.cache_dir, meta_dir=self.meta_dir)
            self.add_system_message("API设置已更新。")
            
            # 更新状态栏
            self.status_signal.emit("API设置已更新")


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    panel = AIAnalysisPanel()
    panel.show()
    sys.exit(app.exec_())
