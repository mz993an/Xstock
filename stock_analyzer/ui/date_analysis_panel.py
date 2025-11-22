"""
日期分析面板
用于按日期查看所有股票数据
"""
import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
                            QPushButton, QLabel, QLineEdit, QComboBox, QFileDialog,
                            QTableWidget, QTableWidgetItem, QProgressBar, QMessageBox, 
                            QGroupBox, QCheckBox, QDateEdit, QSpinBox, QSplitter,
                            QHeaderView, QTabWidget, QRadioButton, QButtonGroup)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QDate, QVariant
from PyQt5.QtGui import QColor, QBrush

# 导入数据存储和技术指标
import sys
import os
# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.data_storage import StockDataStorage


class DateAnalysisWorker(QThread):
    """日期分析工作线程"""
    progress_signal = pyqtSignal(int, str)  # 参数: 进度值, 消息
    result_signal = pyqtSignal(object, str)  # 参数: 结果数据, 消息
    
    def __init__(self, storage, date, sort_by='涨跌幅', sort_order='desc'):
        super().__init__()
        self.storage = storage
        self.date = date
        self.sort_by = sort_by
        self.sort_order = sort_order
    
    def run(self):
        try:
            self.progress_signal.emit(10, "开始加载股票列表...")
            
            # 获取所有股票
            stock_codes = self.storage.get_stock_list()
            
            if not stock_codes:
                self.result_signal.emit(None, "没有股票列表，请先导入股票数据")
                return
            
            self.progress_signal.emit(20, f"找到 {len(stock_codes)} 只股票，开始查询日期数据...")
            
            # 选择的日期
            target_date = pd.to_datetime(self.date).date()
            
            # 结果列表
            result_data = []
            total_stocks = len(stock_codes)
            
            # 遍历所有股票
            for idx, code in enumerate(stock_codes):
                # 更新进度
                progress = 20 + int(70 * (idx + 1) / total_stocks)  # 20%-90%的进度范围
                self.progress_signal.emit(progress, f"处理第 {idx+1}/{total_stocks} 只股票: {code}")
                
                # 获取股票数据
                stock_data = self.storage.get_stock_data(code)
                
                if not stock_data.empty:
                    # 查找目标日期的记录
                    date_data = stock_data[stock_data['日期'] == target_date]
                    
                    if not date_data.empty:
                        # 提取数据
                        row_data = date_data.iloc[0].to_dict()
                        result_data.append(row_data)
            
            if not result_data:
                self.result_signal.emit(None, f"没有找到{self.date}的股票数据")
                return
            
            # 转换为DataFrame
            df = pd.DataFrame(result_data)
            
            # 如果DataFrame有成交额列，转换为"成交额（亿）"
            if '成交额' in df.columns:
                df['成交额（亿）'] = (df['成交额'] / 100000000).round(2)
                df = df.drop(columns=['成交额'])
            
            # 处理成交量，显示为手
            if '成交量' in df.columns:
                df.rename(columns={'成交量': '成交量（手）'}, inplace=True)
            
            # 排序数据
            if self.sort_by in df.columns:
                ascending = self.sort_order == 'asc'
                df = df.sort_values(by=self.sort_by, ascending=ascending)
            
            self.progress_signal.emit(100, "数据分析完成")
            
            # 返回结果
            self.result_signal.emit(df, "数据分析完成")
            
        except Exception as e:
            self.result_signal.emit(None, f"分析出错: {str(e)}")


class DateAnalysisPanel(QWidget):
    """日期分析面板"""
    
    status_signal = pyqtSignal(str)  # 状态信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # 初始化数据存储
        # 使用绝对路径方式找到data目录
        data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
        self.storage = StockDataStorage(data_dir=data_dir)
        
        # 分析结果
        self.result_data = None
        
        # 状态标签 - 提前初始化
        self.status_label = QLabel("就绪")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        
        # 创建界面
        self.init_ui()
        
        # 分析线程
        self.analysis_worker = None
    
    def init_ui(self):
        """初始化界面"""
        # 主布局
        main_layout = QVBoxLayout(self)
        
        # 创建上下分割器
        self.main_splitter = QSplitter(Qt.Vertical)
        main_layout.addWidget(self.main_splitter)
        
        # 上部分 - 查询参数
        top_widget = QWidget()
        self.main_splitter.addWidget(top_widget)
        
        # 下部分 - 结果显示
        bottom_widget = QWidget()
        self.main_splitter.addWidget(bottom_widget)
        
        # 设置比例
        self.main_splitter.setSizes([150, 650])
        
        # 设置上部分布局
        self.setup_top_panel(top_widget)
        
        # 设置下部分布局
        self.setup_bottom_panel(bottom_widget)
    
    def setup_top_panel(self, widget):
        """设置上部分面板"""
        # 上部分布局
        top_layout = QVBoxLayout(widget)
        
        # 参数区域
        param_group = QGroupBox("日期选择")
        param_layout = QGridLayout()
        
        # 选择日期
        param_layout.addWidget(QLabel("选择日期:"), 0, 0)
        self.date_edit = QDateEdit()
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(QDate.currentDate())
        param_layout.addWidget(self.date_edit, 0, 1)
        
        # 排序设置
        param_layout.addWidget(QLabel("排序字段:"), 0, 2)
        self.sort_field_combo = QComboBox()
        # 默认排序字段
        self.sort_field_combo.addItems(["涨跌幅", "开盘价", "最高价", "最低价", "收盘价", "成交量（手）", "成交额（亿）"])
        param_layout.addWidget(self.sort_field_combo, 0, 3)
        
        param_layout.addWidget(QLabel("排序方式:"), 0, 4)
        self.sort_order_combo = QComboBox()
        self.sort_order_combo.addItems(["降序", "升序"])
        param_layout.addWidget(self.sort_order_combo, 0, 5)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        self.query_button = QPushButton("查询")
        self.query_button.clicked.connect(self.on_query)
        self.query_button.setMinimumHeight(30)
        
        self.export_button = QPushButton("导出")
        self.export_button.clicked.connect(self.on_export_data)
        
        button_layout.addWidget(self.query_button)
        button_layout.addWidget(self.export_button)
        
        # 组装参数区域
        param_group.setLayout(param_layout)
        top_layout.addWidget(param_group)
        top_layout.addLayout(button_layout)
        
        # 添加说明
        help_text = QLabel("此功能可查询特定日期的所有股票数据，按选定字段排序显示。")
        help_text.setStyleSheet("color: #666; font-style: italic;")
        help_text.setWordWrap(True)
        top_layout.addWidget(help_text)
    
    def setup_bottom_panel(self, widget):
        """设置下部分面板"""
        # 下部分布局
        bottom_layout = QVBoxLayout(widget)
        
        # 结果表格
        self.result_table = QTableWidget()
        self.result_table.setAlternatingRowColors(True)
        self.result_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.result_table.setSortingEnabled(False)  # 禁用点击表头排序
        
        # 表格表头点击事件
        self.result_table.horizontalHeader().sectionClicked.connect(self.on_header_clicked)
        
        # 状态栏
        status_layout = QHBoxLayout()
        
        # 状态标签和进度条已在__init__中创建
        status_layout.addWidget(self.status_label, 3)
        status_layout.addWidget(self.progress_bar, 1)
        
        # 组装下部分
        bottom_layout.addWidget(self.result_table)
        bottom_layout.addLayout(status_layout)
    
    def on_query(self):
        """查询特定日期的股票数据"""
        # 获取日期
        date_str = self.date_edit.date().toString("yyyy-MM-dd")
        
        # 获取排序设置
        sort_field = self.sort_field_combo.currentText()
        sort_order = 'asc' if self.sort_order_combo.currentText() == "升序" else 'desc'
        
        # 处理特殊排序字段
        if self.result_data is not None and not self.result_data.empty:
            # 处理成交量和成交额的特殊情况
            if sort_field == "成交量（手）" and "成交量（手）" not in self.result_data.columns and "成交量" in self.result_data.columns:
                sort_field = "成交量"
            elif sort_field == "成交额（亿）" and "成交额（亿）" not in self.result_data.columns and "成交额" in self.result_data.columns:
                sort_field = "成交额"
        
        # 设置界面状态
        self.query_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("正在查询...")
        
        # 创建并启动工作线程
        self.analysis_worker = DateAnalysisWorker(
            self.storage, date_str, sort_field, sort_order
        )
        self.analysis_worker.progress_signal.connect(self.update_analysis_progress)
        self.analysis_worker.result_signal.connect(self.on_analysis_finished)
        self.analysis_worker.start()
    
    def update_analysis_progress(self, progress, message):
        """更新分析进度"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(message)
        
        # 通知父窗口更新状态栏
        self.status_signal.emit(message)
    
    def on_analysis_finished(self, data, message):
        """分析完成回调"""
        # 恢复界面状态
        self.query_button.setEnabled(True)
        
        if data is not None:
            self.progress_bar.setValue(100)
            self.status_label.setText(message)
            
            # 保存结果
            self.result_data = data
            
            # 显示结果
            self.display_result(data)
        else:
            self.progress_bar.setValue(0)
            self.status_label.setText("查询失败: " + message)
            QMessageBox.warning(self, "查询失败", message)
        
        # 清理工作线程
        self.analysis_worker = None
    
    def display_result(self, data):
        """显示查询结果"""
        if data.empty:
            self.status_label.setText("没有找到符合条件的数据")
            return
        
        # 清空表格
        self.result_table.clear()
        self.result_table.setRowCount(0)
        
        # 设置列数
        columns = data.columns.tolist()
        self.result_table.setColumnCount(len(columns))
        
        # 设置表头
        self.result_table.setHorizontalHeaderLabels(columns)
        
        # 填充数据
        for row_idx, (_, row_data) in enumerate(data.iterrows()):
            self.result_table.insertRow(row_idx)
            
            for col_idx, col_name in enumerate(columns):
                value = row_data[col_name]
                display_value = value
                
                # 格式化日期
                if col_name == '日期' and isinstance(value, (datetime, pd.Timestamp)):
                    display_value = value.strftime('%Y-%m-%d')
                
                # 创建单元格
                item = QTableWidgetItem(str(display_value))
                
                # 设置数值对齐方式
                if isinstance(value, (int, float, np.number)):
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                
                # 设置涨跌幅颜色
                if col_name == '涨跌幅' and isinstance(value, (float, np.number)):
                    if value > 0:
                        item.setForeground(QBrush(QColor(255, 0, 0)))  # 红色
                    elif value < 0:
                        item.setForeground(QBrush(QColor(0, 128, 0)))  # 绿色
                
                self.result_table.setItem(row_idx, col_idx, item)
        
        # 调整列宽
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.result_table.resizeColumnsToContents()
        
        # 更新状态
        self.status_label.setText(f"共 {len(data)} 条记录")
    
    def on_header_clicked(self, column_index):
        """表头点击事件"""
        if self.result_data is None or self.result_data.empty:
            return
        
        # 获取列名
        columns = self.result_data.columns.tolist()
        if column_index >= len(columns):
            return
        
        column_name = columns[column_index]
        
        # 匹配排序字段
        sort_field = column_name
        
        # 对排序字段名进行映射
        # 支持点击"成交量（手）"列进行排序
        if column_name == "成交量（手）":
            sort_idx = self.sort_field_combo.findText("成交量（手）")
            if sort_idx >= 0:
                self.sort_field_combo.setCurrentIndex(sort_idx)
        # 支持点击"成交额（亿）"列进行排序
        elif column_name == "成交额（亿）":
            sort_idx = self.sort_field_combo.findText("成交额（亿）")
            if sort_idx >= 0:
                self.sort_field_combo.setCurrentIndex(sort_idx)
        else:
            # 其他列直接设置
            sort_idx = self.sort_field_combo.findText(column_name)
            if sort_idx >= 0:
                self.sort_field_combo.setCurrentIndex(sort_idx)
        
        # 切换排序顺序
        current_order = self.sort_order_combo.currentText()
        if current_order == "升序":
            self.sort_order_combo.setCurrentText("降序")
        else:
            self.sort_order_combo.setCurrentText("升序")
        
        # 重新查询
        self.on_query()
    
    def on_export_data(self):
        """导出数据"""
        if self.result_data is None or self.result_data.empty:
            QMessageBox.warning(self, "导出错误", "没有可导出的数据")
            return
        
        # 检查Excel导出依赖
        excel_available = True
        try:
            import openpyxl
        except ImportError:
            try:
                import xlwt
            except ImportError:
                excel_available = False
        
        # 获取当前日期
        date_str = self.date_edit.date().toString("yyyyMMdd")
        
        # 默认文件名
        default_filename = f"日期分析_{date_str}"
        
        # 选择文件格式
        if excel_available:
            formats = ["CSV (*.csv)", "Excel (*.xlsx)", "Excel 97-2003 (*.xls)"]
        else:
            formats = ["CSV (*.csv)"]
            QMessageBox.warning(self, "导出提示", 
                               "未检测到Excel导出库(openpyxl或xlwt)，只能导出为CSV格式。\n"
                               "如需导出为Excel格式，请安装相关库: pip install openpyxl xlwt")
        
        selected_format, _ = QFileDialog.getSaveFileName(
            self, "导出数据", default_filename, ";;".join(formats)
        )
        
        if not selected_format:
            return
        
        try:
            # 根据文件扩展名导出
            if selected_format.endswith('.csv'):
                self.result_data.to_csv(selected_format, index=False, encoding='utf-8-sig')
            elif selected_format.endswith('.xlsx'):
                self.result_data.to_excel(selected_format, index=False)
            elif selected_format.endswith('.xls'):
                self.result_data.to_excel(selected_format, index=False, engine='xlwt')
            
            QMessageBox.information(self, "导出成功", f"数据已成功导出至:\n{selected_format}")
            
        except Exception as e:
            QMessageBox.critical(self, "导出错误", f"导出数据时出错:\n{str(e)}")
    
    def reset_layout(self):
        """重置布局"""
        # 重置分割器大小
        self.main_splitter.setSizes([150, 650])


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    panel = DateAnalysisPanel()
    panel.show()
    sys.exit(app.exec_())
