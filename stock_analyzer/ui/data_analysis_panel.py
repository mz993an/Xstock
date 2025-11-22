"""
数据分析面板
用于分析和展示股票数据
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
from core.indicators import TechnicalIndicators


class AnalysisWorker(QThread):
    """分析数据的工作线程"""
    progress_signal = pyqtSignal(int, str)  # 参数: 进度值, 消息
    result_signal = pyqtSignal(object, str)  # 参数: 结果数据, 消息
    
    def __init__(self, storage, params):
        super().__init__()
        self.storage = storage
        self.params = params
    
    def run(self):
        try:
            self.progress_signal.emit(10, "开始加载数据...")
            
            # 解析参数
            stock_code = self.params.get('stock_code', '')
            start_date = self.params.get('start_date')
            end_date = self.params.get('end_date')
            sort_by = self.params.get('sort_by', '日期')
            sort_order = self.params.get('sort_order', 'asc')
            indicators = self.params.get('indicators', [])
            limit = self.params.get('limit', 0)
            
            # 参数验证
            if not stock_code:
                self.result_signal.emit(None, "请输入股票代码")
                return
            
            # 获取数据
            self.progress_signal.emit(30, "正在获取股票数据...")
            data = self.storage.get_stock_data(stock_code, start_date, end_date)
            
            if data.empty:
                self.result_signal.emit(None, "没有找到数据")
                return
            
            self.progress_signal.emit(50, "正在计算技术指标...")
            
            # 计算技术指标
            if indicators:
                for indicator in indicators:
                    if indicator == 'MA':
                        data = TechnicalIndicators.calculate_ma(data)
                    elif indicator == 'EMA':
                        data = TechnicalIndicators.calculate_ema(data)
                    elif indicator == 'MACD':
                        data = TechnicalIndicators.calculate_macd(data)
                    elif indicator == 'KDJ':
                        data = TechnicalIndicators.calculate_kdj(data)
                    elif indicator == 'RSI':
                        data = TechnicalIndicators.calculate_rsi(data)
                    elif indicator == 'BOLL':
                        data = TechnicalIndicators.calculate_bollinger_bands(data)
                    elif indicator == 'VOL_MA':
                        data = TechnicalIndicators.calculate_volume_ma(data)
            
            self.progress_signal.emit(70, "正在排序数据...")
            
            # 数据转换（在排序前进行）
            # 处理成交额，转换为亿
            if '成交额' in data.columns:
                data['成交额（亿）'] = (data['成交额'] / 100000000).round(2)
                data = data.drop(columns=['成交额'])
            
            # 处理成交量，显示为手
            if '成交量' in data.columns:
                # 成交量已经是手为单位，保持不变
                data.rename(columns={'成交量': '成交量（手）'}, inplace=True)
            
            # 处理排序字段名称映射
            sort_column = sort_by
            if sort_by == '成交量（手）' and '成交量（手）' not in data.columns and '成交量' in data.columns:
                sort_column = '成交量'
            elif sort_by == '成交额（亿）' and '成交额（亿）' not in data.columns and '成交额' in data.columns:
                sort_column = '成交额'
            
            # 排序
            if sort_column in data.columns:
                ascending = sort_order == 'asc'
                data = data.sort_values(by=sort_column, ascending=ascending)
            
            # 限制记录数
            if limit > 0 and len(data) > limit:
                data = data.head(limit)
            
            self.progress_signal.emit(100, "数据分析完成")
            
            # 返回结果
            self.result_signal.emit(data, "数据分析完成")
            
        except Exception as e:
            self.result_signal.emit(None, f"分析出错: {str(e)}")


class DataAnalysisPanel(QWidget):
    """数据分析面板"""
    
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
        self.main_splitter.setSizes([200, 600])
        
        # 设置上部分布局
        self.setup_top_panel(top_widget)
        
        # 设置下部分布局
        self.setup_bottom_panel(bottom_widget)
        
        # 加载股票列表
        self.refresh_stock_list()
    
    def setup_top_panel(self, widget):
        """设置上部分面板"""
        # 上部分布局
        top_layout = QVBoxLayout(widget)
        
        # 参数区域
        param_group = QGroupBox("查询参数")
        param_layout = QGridLayout()
        
        # 股票代码
        param_layout.addWidget(QLabel("股票代码:"), 0, 0)
        self.stock_code_combo = QComboBox()
        self.stock_code_combo.setEditable(True)
        self.stock_code_combo.setMinimumWidth(150)
        param_layout.addWidget(self.stock_code_combo, 0, 1)
        
        # 时间范围
        param_layout.addWidget(QLabel("开始日期:"), 0, 2)
        self.start_date_edit = QDateEdit()
        self.start_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.start_date_edit.setCalendarPopup(True)
        self.start_date_edit.setDate(QDate.currentDate().addMonths(-3))
        param_layout.addWidget(self.start_date_edit, 0, 3)
        
        param_layout.addWidget(QLabel("结束日期:"), 0, 4)
        self.end_date_edit = QDateEdit()
        self.end_date_edit.setDisplayFormat("yyyy-MM-dd")
        self.end_date_edit.setCalendarPopup(True)
        self.end_date_edit.setDate(QDate.currentDate())
        param_layout.addWidget(self.end_date_edit, 0, 5)
        
        # 排序设置
        param_layout.addWidget(QLabel("排序字段:"), 1, 0)
        self.sort_field_combo = QComboBox()
        # 默认排序字段
        self.sort_field_combo.addItems(["日期", "开盘价", "最高价", "最低价", "收盘价", "涨跌幅", "成交量（手）", "成交额（亿）"])
        param_layout.addWidget(self.sort_field_combo, 1, 1)
        
        param_layout.addWidget(QLabel("排序方式:"), 1, 2)
        self.sort_order_combo = QComboBox()
        self.sort_order_combo.addItems(["升序", "降序"])
        param_layout.addWidget(self.sort_order_combo, 1, 3)
        
        param_layout.addWidget(QLabel("显示数量:"), 1, 4)
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(0, 10000)
        self.limit_spin.setValue(100)
        self.limit_spin.setSpecialValueText("全部")
        param_layout.addWidget(self.limit_spin, 1, 5)
        
        # 技术指标选择
        indicators_group = QGroupBox("技术指标")
        indicators_layout = QHBoxLayout()
        
        self.ma_check = QCheckBox("MA")
        self.ema_check = QCheckBox("EMA")
        self.macd_check = QCheckBox("MACD")
        self.kdj_check = QCheckBox("KDJ")
        self.rsi_check = QCheckBox("RSI")
        self.boll_check = QCheckBox("BOLL")
        self.vol_ma_check = QCheckBox("VOL_MA")
        
        indicators_layout.addWidget(self.ma_check)
        indicators_layout.addWidget(self.ema_check)
        indicators_layout.addWidget(self.macd_check)
        indicators_layout.addWidget(self.kdj_check)
        indicators_layout.addWidget(self.rsi_check)
        indicators_layout.addWidget(self.boll_check)
        indicators_layout.addWidget(self.vol_ma_check)
        
        indicators_group.setLayout(indicators_layout)
        
        # 按钮区域
        button_layout = QHBoxLayout()
        
        self.query_button = QPushButton("查询")
        self.query_button.clicked.connect(self.on_query)
        self.query_button.setMinimumHeight(30)
        
        self.export_button = QPushButton("导出")
        self.export_button.clicked.connect(self.on_export_data)
        
        self.refresh_button = QPushButton("刷新股票列表")
        self.refresh_button.clicked.connect(self.refresh_stock_list)
        
        button_layout.addWidget(self.query_button)
        button_layout.addWidget(self.export_button)
        button_layout.addWidget(self.refresh_button)
        
        # 组装参数区域
        param_group.setLayout(param_layout)
        top_layout.addWidget(param_group)
        top_layout.addWidget(indicators_group)
        top_layout.addLayout(button_layout)
    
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
    
    def on_query(self):
        """查询股票数据"""
        # 获取查询参数
        stock_code = self.stock_code_combo.currentText().strip()
        
        if not stock_code:
            QMessageBox.warning(self, "查询错误", "请输入股票代码")
            return
        
        # 获取日期范围
        start_date = self.start_date_edit.date().toString("yyyy-MM-dd")
        end_date = self.end_date_edit.date().toString("yyyy-MM-dd")
        
        # 检查日期范围
        if QDate.fromString(start_date, "yyyy-MM-dd") > QDate.fromString(end_date, "yyyy-MM-dd"):
            QMessageBox.warning(self, "查询错误", "开始日期不能大于结束日期")
            return
        
        # 获取排序设置
        sort_field = self.sort_field_combo.currentText()
        sort_order = 'asc' if self.sort_order_combo.currentText() == "升序" else 'desc'
        
        # 获取限制数量
        limit = self.limit_spin.value()
        
        # 获取选中的技术指标
        indicators = []
        if self.ma_check.isChecked(): indicators.append('MA')
        if self.ema_check.isChecked(): indicators.append('EMA')
        if self.macd_check.isChecked(): indicators.append('MACD')
        if self.kdj_check.isChecked(): indicators.append('KDJ')
        if self.rsi_check.isChecked(): indicators.append('RSI')
        if self.boll_check.isChecked(): indicators.append('BOLL')
        if self.vol_ma_check.isChecked(): indicators.append('VOL_MA')
        
        # 设置界面状态
        self.query_button.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("正在查询...")
        
        # 构建参数
        params = {
            'stock_code': stock_code,
            'start_date': start_date,
            'end_date': end_date,
            'sort_by': sort_field,
            'sort_order': sort_order,
            'indicators': indicators,
            'limit': limit
        }
        
        # 创建并启动工作线程
        self.analysis_worker = AnalysisWorker(self.storage, params)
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
        
        # 直接根据列名设置对应的排序项，无需映射
        sort_idx = self.sort_field_combo.findText(column_name)
        if sort_idx >= 0:
            # 更新排序下拉框
            self.sort_field_combo.setCurrentIndex(sort_idx)
            
            # 切换排序顺序
            current_order = self.sort_order_combo.currentText()
            if current_order == "升序":
                self.sort_order_combo.setCurrentText("降序")
            else:
                self.sort_order_combo.setCurrentText("升序")
            
            # 重新查询
            self.on_query()
        else:
            # 如果列名在下拉框中找不到，这可能是技术指标列，打印调试信息
            print(f"列 '{column_name}' 不在排序字段下拉框中")
    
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
        
        # 获取股票代码
        stock_code = self.stock_code_combo.currentText().strip()
        
        # 获取当前日期
        current_date = QDate.currentDate().toString("yyyyMMdd")
        
        # 默认文件名
        default_filename = f"{stock_code}_{current_date}"
        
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
        self.main_splitter.setSizes([200, 600])


if __name__ == "__main__":
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    panel = DataAnalysisPanel()
    panel.show()
    sys.exit(app.exec_())
