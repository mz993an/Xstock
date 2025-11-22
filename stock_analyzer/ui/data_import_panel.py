"""
数据导入面板
用于导入通达信数据文件
"""
import os
import sys
import threading
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
                            QPushButton, QLabel, QLineEdit, QComboBox, QFileDialog,
                            QListWidget, QProgressBar, QMessageBox, QRadioButton,
                            QButtonGroup, QGroupBox, QCheckBox, QTextEdit, QSplitter,
                            QListWidgetItem, QStackedWidget)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QTimer

# 导入数据存储
import sys
import os
# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.data_storage import StockDataStorage


class ImportWorker(QThread):
    """导入数据的工作线程"""
    progress_signal = pyqtSignal(int, str)  # 参数: 进度值, 消息
    finished_signal = pyqtSignal(bool, str)  # 参数: 是否成功, 消息
    
    def __init__(self, import_type, file_path, storage):
        super().__init__()
        self.import_type = import_type  # 'blk' 或 'day' 或 'batch'
        self.file_path = file_path
        self.storage = storage
        self.is_running = True
    
    def run(self):
        try:
            if self.import_type == 'blk':
                # 导入板块文件
                self.progress_signal.emit(10, "正在读取板块文件...")
                stock_codes = self.storage.import_from_blk(self.file_path)
                
                if stock_codes:
                    self.progress_signal.emit(100, f"成功导入 {len(stock_codes)} 只股票")
                    self.finished_signal.emit(True, f"成功导入 {len(stock_codes)} 只股票")
                else:
                    self.finished_signal.emit(False, "导入失败，未找到有效的股票代码")
            
            elif self.import_type == 'day':
                # 导入日线文件
                self.progress_signal.emit(10, "正在读取日线文件...")
                result = self.storage.import_from_day(self.file_path)
                
                if result:
                    self.progress_signal.emit(100, "成功导入日线数据")
                    self.finished_signal.emit(True, "成功导入日线数据")
                else:
                    self.finished_signal.emit(False, "导入失败，请检查文件格式")
            
            elif self.import_type == 'batch':
                # 批量导入日线文件
                self.progress_signal.emit(5, "正在准备数据...")
                
                # 获取股票列表
                stock_codes = self.storage.get_stock_list()
                
                if not stock_codes:
                    self.finished_signal.emit(False, "没有股票列表，请先导入板块文件")
                    return
                
                self.progress_signal.emit(10, f"开始批量导入，共 {len(stock_codes)} 只股票...")
                
                # 导入数据
                results = self.storage.batch_import(self.file_path, stock_codes)
                
                # 统计结果
                success_count = sum(1 for result in results.values() if result)
                fail_count = len(results) - success_count
                
                if self.is_running:
                    self.progress_signal.emit(100, f"导入完成: 成功 {success_count}/{len(results)}")
                    self.finished_signal.emit(True, f"成功导入 {success_count}/{len(results)} 个文件")
                else:
                    self.finished_signal.emit(False, "导入已取消")
        
        except Exception as e:
            self.finished_signal.emit(False, f"导入出错: {str(e)}")
    
    def stop(self):
        """停止导入"""
        self.is_running = False


class DataImportPanel(QWidget):
    """数据导入面板"""
    
    status_signal = pyqtSignal(str)  # 状态信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 初始化数据存储
        # 使用绝对路径方式找到data目录
        data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        self.storage = StockDataStorage(data_dir=data_dir)
        
        # 创建界面
        self.init_ui()
        
        # 导入线程
        self.import_worker = None
    
    def init_ui(self):
        """初始化界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建按钮区域
        button_layout = QHBoxLayout()
        
        # 添加功能切换按钮
        self.single_import_btn = QPushButton("单文件导入")
        self.single_import_btn.setMinimumHeight(30)
        self.single_import_btn.setCheckable(True)
        self.single_import_btn.setChecked(True)
        self.single_import_btn.clicked.connect(lambda: self.switch_page(0))
        
        self.batch_import_btn = QPushButton("批量导入")
        self.batch_import_btn.setMinimumHeight(30)
        self.batch_import_btn.setCheckable(True)
        self.batch_import_btn.clicked.connect(lambda: self.switch_page(1))
        
        self.stock_manage_btn = QPushButton("股票管理")
        self.stock_manage_btn.setMinimumHeight(30)
        self.stock_manage_btn.setCheckable(True)
        self.stock_manage_btn.clicked.connect(lambda: self.switch_page(2))
        
        button_layout.addWidget(self.single_import_btn)
        button_layout.addWidget(self.batch_import_btn)
        button_layout.addWidget(self.stock_manage_btn)
        
        # 添加按钮区域到主布局
        main_layout.addLayout(button_layout)
        
        # 创建内容堆叠窗口部件
        self.stack_widget = QStackedWidget()
        main_layout.addWidget(self.stack_widget)
        
        # 单文件导入页面
        file_import_page = QWidget()
        self.setup_file_import_page(file_import_page)
        self.stack_widget.addWidget(file_import_page)
        
        # 批量导入页面
        batch_import_page = QWidget()
        self.setup_batch_import_page(batch_import_page)
        self.stack_widget.addWidget(batch_import_page)
        
        # 股票管理页面
        stock_manage_page = QWidget()
        self.setup_stock_manage_page(stock_manage_page)
        self.stack_widget.addWidget(stock_manage_page)
        
        # 默认显示单文件导入页面
        self.stack_widget.setCurrentIndex(0)
        self.update_button_style()
    
    def switch_page(self, index):
        """切换页面"""
        self.stack_widget.setCurrentIndex(index)
        
        # 更新按钮样式
        self.single_import_btn.setChecked(index == 0)
        self.batch_import_btn.setChecked(index == 1)
        self.stock_manage_btn.setChecked(index == 2)
        
        self.update_button_style()
    
    def update_button_style(self):
        """更新按钮样式"""
        active_style = "QPushButton { background-color: #007bff; color: white; font-weight: bold; }"
        normal_style = "QPushButton { background-color: #f0f0f0; }"
        
        self.single_import_btn.setStyleSheet(active_style if self.single_import_btn.isChecked() else normal_style)
        self.batch_import_btn.setStyleSheet(active_style if self.batch_import_btn.isChecked() else normal_style)
        self.stock_manage_btn.setStyleSheet(active_style if self.stock_manage_btn.isChecked() else normal_style)
    
    def setup_file_import_page(self, page):
        """设置单文件导入页面"""
        # 布局
        layout = QVBoxLayout(page)
        
        # 文件类型选择
        type_group = QGroupBox("文件类型")
        type_layout = QHBoxLayout()
        
        self.file_type_group = QButtonGroup()
        self.blk_radio = QRadioButton("板块文件(.blk)")
        self.day_radio = QRadioButton("日线文件(.day)")
        self.file_type_group.addButton(self.blk_radio, 1)
        self.file_type_group.addButton(self.day_radio, 2)
        self.blk_radio.setChecked(True)
        
        type_layout.addWidget(self.blk_radio)
        type_layout.addWidget(self.day_radio)
        type_group.setLayout(type_layout)
        
        layout.addWidget(type_group)
        
        # 文件选择
        file_group = QGroupBox("文件选择")
        file_layout = QHBoxLayout()
        
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setReadOnly(True)
        self.file_path_edit.setPlaceholderText("请选择文件...")
        
        self.browse_button = QPushButton("浏览...")
        self.browse_button.clicked.connect(self.on_open_file)
        
        file_layout.addWidget(self.file_path_edit, 3)
        file_layout.addWidget(self.browse_button, 1)
        file_group.setLayout(file_layout)
        
        layout.addWidget(file_group)
        
        # 导入选项
        options_group = QGroupBox("导入选项")
        options_layout = QVBoxLayout()
        
        self.update_only_check = QCheckBox("仅更新数据，不添加新股票")
        self.update_only_check.setChecked(True)
        options_layout.addWidget(self.update_only_check)
        
        options_group.setLayout(options_layout)
        layout.addWidget(options_group)
        
        # 导入按钮
        import_layout = QHBoxLayout()
        
        self.import_button = QPushButton("开始导入")
        self.import_button.clicked.connect(self.on_import_file)
        self.import_button.setMinimumHeight(40)
        
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.on_cancel_import)
        self.cancel_button.setEnabled(False)
        
        import_layout.addWidget(self.import_button)
        import_layout.addWidget(self.cancel_button)
        
        layout.addLayout(import_layout)
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # 状态文本
        self.status_label = QLabel("就绪")
        layout.addWidget(self.status_label)
        
        # 导入日志
        log_group = QGroupBox("导入日志")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        
        layout.addWidget(log_group, 1)  # 分配更多空间给日志
    
    def setup_batch_import_page(self, page):
        """设置批量导入页面"""
        # 布局
        layout = QVBoxLayout(page)
        
        # 目录选择
        dir_group = QGroupBox("日线文件目录")
        dir_layout = QHBoxLayout()
        
        self.dir_path_edit = QLineEdit()
        self.dir_path_edit.setReadOnly(True)
        self.dir_path_edit.setPlaceholderText("请选择包含日线文件的目录...")
        
        self.browse_dir_button = QPushButton("浏览...")
        self.browse_dir_button.clicked.connect(self.on_open_directory)
        
        dir_layout.addWidget(self.dir_path_edit, 3)
        dir_layout.addWidget(self.browse_dir_button, 1)
        dir_group.setLayout(dir_layout)
        
        layout.addWidget(dir_group)
        
        # 批量导入说明
        help_text = QLabel("批量导入会根据已导入的股票列表，在日线目录中查找对应的日线文件并导入。\n"
                          "股票代码后6位与日线文件名相匹配，例如：股票代码1880742会查找包含880742的日线文件。")
        help_text.setStyleSheet("color: #666; font-style: italic;")
        help_text.setWordWrap(True)
        layout.addWidget(help_text)
        
        # 导入按钮
        batch_import_layout = QHBoxLayout()
        
        self.batch_import_button = QPushButton("开始批量导入")
        self.batch_import_button.clicked.connect(self.on_batch_import)
        self.batch_import_button.setMinimumHeight(40)
        
        self.batch_cancel_button = QPushButton("取消")
        self.batch_cancel_button.clicked.connect(self.on_cancel_import)
        self.batch_cancel_button.setEnabled(False)
        
        batch_import_layout.addWidget(self.batch_import_button)
        batch_import_layout.addWidget(self.batch_cancel_button)
        
        layout.addLayout(batch_import_layout)
        
        # 进度条
        self.batch_progress_bar = QProgressBar()
        self.batch_progress_bar.setValue(0)
        layout.addWidget(self.batch_progress_bar)
        
        # 状态文本
        self.batch_status_label = QLabel("就绪")
        layout.addWidget(self.batch_status_label)
        
        # 导入日志
        batch_log_group = QGroupBox("导入日志")
        batch_log_layout = QVBoxLayout()
        
        self.batch_log_text = QTextEdit()
        self.batch_log_text.setReadOnly(True)
        
        batch_log_layout.addWidget(self.batch_log_text)
        batch_log_group.setLayout(batch_log_layout)
        
        layout.addWidget(batch_log_group, 1)  # 分配更多空间给日志
    
    def setup_stock_manage_page(self, page):
        """设置股票管理页面"""
        # 布局
        layout = QVBoxLayout(page)
        
        # 股票列表
        stock_group = QGroupBox("股票列表")
        stock_layout = QVBoxLayout()
        
        self.stock_list = QListWidget()
        self.refresh_button = QPushButton("刷新列表")
        self.refresh_button.clicked.connect(self.refresh_stock_list)
        
        stock_layout.addWidget(self.stock_list)
        stock_layout.addWidget(self.refresh_button)
        stock_group.setLayout(stock_layout)
        
        layout.addWidget(stock_group, 3)  # 分配更多空间给股票列表
        
        # 股票详情
        detail_group = QGroupBox("股票详情")
        detail_layout = QVBoxLayout()
        
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        
        detail_layout.addWidget(self.detail_text)
        detail_group.setLayout(detail_layout)
        
        layout.addWidget(detail_group, 2)
        
        # 初始化股票列表
        self.refresh_stock_list()
        
        # 连接信号
        self.stock_list.currentItemChanged.connect(self.on_stock_selected)
    
    def on_open_file(self):
        """打开文件选择对话框"""
        # 根据选择的文件类型设置过滤器
        if self.blk_radio.isChecked():
            file_filter = "板块文件 (*.blk);;所有文件 (*.*)"
        else:
            file_filter = "日线文件 (*.day);;所有文件 (*.*)"
        
        # 打开文件对话框
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择导入文件", "", file_filter
        )
        
        if file_path:
            self.file_path_edit.setText(file_path)
            
            # 根据文件类型自动选择对应的单选按钮
            if file_path.lower().endswith('.blk'):
                self.blk_radio.setChecked(True)
            elif file_path.lower().endswith('.day'):
                self.day_radio.setChecked(True)
    
    def on_open_directory(self):
        """打开目录选择对话框"""
        dir_path = QFileDialog.getExistingDirectory(
            self, "选择包含日线文件的目录", ""
        )
        
        if dir_path:
            self.dir_path_edit.setText(dir_path)
    
    def on_import_file(self):
        """导入文件"""
        file_path = self.file_path_edit.text()
        
        if not file_path:
            QMessageBox.warning(self, "导入错误", "请先选择文件")
            return
        
        if not os.path.exists(file_path):
            QMessageBox.warning(self, "导入错误", "文件不存在")
            return
        
        # 确定导入类型
        import_type = 'blk' if self.blk_radio.isChecked() else 'day'
        
        # 设置界面状态
        self.import_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("正在导入...")
        
        # 清空日志
        self.log_text.clear()
        self.add_log("开始导入文件: " + file_path)
        
        # 创建并启动工作线程
        self.import_worker = ImportWorker(import_type, file_path, self.storage)
        self.import_worker.progress_signal.connect(self.update_import_progress)
        self.import_worker.finished_signal.connect(self.on_import_finished)
        self.import_worker.start()
    
    def on_batch_import(self):
        """批量导入文件"""
        dir_path = self.dir_path_edit.text()
        
        if not dir_path:
            QMessageBox.warning(self, "导入错误", "请先选择目录")
            return
        
        if not os.path.isdir(dir_path):
            QMessageBox.warning(self, "导入错误", "目录不存在")
            return
        
        # 设置界面状态
        self.batch_import_button.setEnabled(False)
        self.batch_cancel_button.setEnabled(True)
        self.batch_progress_bar.setValue(0)
        self.batch_status_label.setText("正在导入...")
        
        # 清空日志
        self.batch_log_text.clear()
        self.add_batch_log("开始批量导入目录: " + dir_path)
        
        # 创建并启动工作线程
        self.import_worker = ImportWorker('batch', dir_path, self.storage)
        self.import_worker.progress_signal.connect(self.update_batch_import_progress)
        self.import_worker.finished_signal.connect(self.on_batch_import_finished)
        self.import_worker.start()
    
    def on_cancel_import(self):
        """取消导入"""
        if self.import_worker and self.import_worker.isRunning():
            reply = QMessageBox.question(
                self, "取消导入", "确定要取消当前导入操作吗？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.import_worker.stop()
                
                # 更新界面状态
                current_index = self.stack_widget.currentIndex()
                if current_index == 0:  # 单文件导入
                    self.status_label.setText("导入已取消")
                    self.add_log("导入操作已取消")
                elif current_index == 1:  # 批量导入
                    self.batch_status_label.setText("导入已取消")
                    self.add_batch_log("导入操作已取消")
    
    def update_import_progress(self, progress, message):
        """更新导入进度"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(message)
        self.add_log(message)
        
        # 通知父窗口更新状态栏
        self.status_signal.emit(message)
    
    def update_batch_import_progress(self, progress, message):
        """更新批量导入进度"""
        self.batch_progress_bar.setValue(progress)
        self.batch_status_label.setText(message)
        self.add_batch_log(message)
        
        # 通知父窗口更新状态栏
        self.status_signal.emit(message)
    
    def on_import_finished(self, success, message):
        """导入完成回调"""
        # 恢复界面状态
        self.import_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        
        if success:
            self.progress_bar.setValue(100)
            self.status_label.setText(message)
            self.add_log("导入成功: " + message)
            QMessageBox.information(self, "导入成功", message)
        else:
            self.progress_bar.setValue(0)
            self.status_label.setText("导入失败: " + message)
            self.add_log("导入失败: " + message)
            QMessageBox.warning(self, "导入失败", message)
        
        # 刷新股票列表
        self.refresh_stock_list()
        
        # 清理工作线程
        self.import_worker = None
    
    def on_batch_import_finished(self, success, message):
        """批量导入完成回调"""
        # 恢复界面状态
        self.batch_import_button.setEnabled(True)
        self.batch_cancel_button.setEnabled(False)
        
        if success:
            self.batch_progress_bar.setValue(100)
            self.batch_status_label.setText(message)
            self.add_batch_log("导入成功: " + message)
            QMessageBox.information(self, "导入成功", message)
        else:
            self.batch_progress_bar.setValue(0)
            self.batch_status_label.setText("导入失败: " + message)
            self.add_batch_log("导入失败: " + message)
            QMessageBox.warning(self, "导入失败", message)
        
        # 刷新股票列表
        self.refresh_stock_list()
        
        # 清理工作线程
        self.import_worker = None
    
    def add_log(self, message):
        """添加日志"""
        self.log_text.append(f"[{self.get_current_time()}] {message}")
        # 滚动到底部
        self.log_text.verticalScrollBar().setValue(self.log_text.verticalScrollBar().maximum())
    
    def add_batch_log(self, message):
        """添加批量导入日志"""
        self.batch_log_text.append(f"[{self.get_current_time()}] {message}")
        # 滚动到底部
        self.batch_log_text.verticalScrollBar().setValue(self.batch_log_text.verticalScrollBar().maximum())
    
    def get_current_time(self):
        """获取当前时间"""
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")
    
    def refresh_stock_list(self):
        """刷新股票列表"""
        # 清空列表
        self.stock_list.clear()
        
        # 获取股票列表
        stocks = self.storage.get_stock_list()
        
        # 添加到列表控件
        for stock in stocks:
            item = QListWidgetItem(stock)
            self.stock_list.addItem(item)
        
        # 更新状态
        if hasattr(self, 'status_label'):
            self.status_label.setText(f"股票列表已刷新，共 {len(stocks)} 只股票")
        
        # 如果是第一次加载，选择第一项
        if stocks and self.stock_list.currentRow() == -1:
            self.stock_list.setCurrentRow(0)
    
    def on_stock_selected(self, current, previous):
        """股票选择改变时的回调"""
        if not current:
            return
        
        # 获取选中的股票代码
        stock_code = current.text()
        
        # 获取股票详情
        self.show_stock_detail(stock_code)
    
    def show_stock_detail(self, stock_code):
        """显示股票详情"""
        # 获取最后更新时间
        last_update = self.storage.get_last_update(stock_code)
        
        # 获取数据
        data = self.storage.get_stock_data(stock_code)
        
        if data.empty:
            self.detail_text.setText(f"股票代码: {stock_code}\n没有找到数据")
            return
        
        # 显示详情
        detail = f"股票代码: {stock_code}\n"
        detail += f"最后更新: {last_update}\n"
        detail += f"数据条数: {len(data)}\n"
        detail += f"日期范围: {data['日期'].min()} 至 {data['日期'].max()}\n\n"
        
        # 价格信息
        if '收盘价' in data.columns:
            latest_price = data['收盘价'].iloc[-1]
            max_price = data['收盘价'].max()
            min_price = data['收盘价'].min()
            avg_price = data['收盘价'].mean()
            
            detail += f"最新价格: {latest_price}\n"
            detail += f"最高价格: {max_price}\n"
            detail += f"最低价格: {min_price}\n"
            detail += f"平均价格: {avg_price:.2f}\n\n"
        
        # 最近数据
        detail += "最近数据:\n"
        detail += data.tail(5).to_string()
        
        self.detail_text.setText(detail)
    
    def reset_layout(self):
        """重置布局"""
        # 切换到单文件导入页面
        self.switch_page(0)


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    panel = DataImportPanel()
    panel.show()
    sys.exit(app.exec_())
