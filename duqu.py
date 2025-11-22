import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
import struct
import os
import datetime
import pandas as pd

class TDXFileReader(tk.Tk):
    def __init__(self):
        super().__init__()
        
        # 设置窗口
        self.title("通达信文件读取器")
        self.geometry("900x700")
        
        # 创建界面组件
        self.create_widgets()
        
    def create_widgets(self):
        # 顶部框架 - 文件选择
        top_frame = tk.Frame(self)
        top_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(top_frame, text="文件路径:").pack(side=tk.LEFT)
        
        self.file_path_var = tk.StringVar()
        tk.Entry(top_frame, textvariable=self.file_path_var, width=60).pack(side=tk.LEFT, padx=5)
        
        tk.Button(top_frame, text="浏览...", command=self.browse_file).pack(side=tk.LEFT, padx=5)
        
        # 文件类型选择
        self.file_type_var = tk.StringVar(value="day")
        file_type_frame = tk.Frame(top_frame)
        file_type_frame.pack(side=tk.LEFT, padx=10)
        
        tk.Radiobutton(file_type_frame, text="日线数据(.day)", variable=self.file_type_var, 
                       value="day").pack(side=tk.LEFT)
        tk.Radiobutton(file_type_frame, text="板块文件(.blk)", variable=self.file_type_var, 
                       value="blk").pack(side=tk.LEFT)
        
        tk.Button(top_frame, text="读取", command=self.read_file).pack(side=tk.LEFT, padx=5)
        
        # 数据显示区域
        main_frame = tk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 创建表格显示
        self.tree_frame = tk.Frame(main_frame)
        self.tree_frame.pack(fill=tk.BOTH, expand=True)
        
        # 设置表格列
        columns = ("日期", "开盘价", "最高价", "最低价", "收盘价", "涨跌幅", "成交量", "成交额(亿)")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings")
        
        # 设置列标题
        for col in columns:
            self.tree.heading(col, text=col)
            # 设置列宽
            width = 80 if col != "日期" else 100
            self.tree.column(col, width=width, anchor=tk.CENTER)
        
        # 添加滚动条
        vsb = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 文本显示区域（用于板块文件）
        self.code_display = scrolledtext.ScrolledText(main_frame, width=40, height=25)
        
        # 添加右侧操作区
        action_frame = tk.Frame(self)
        action_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # 操作按钮
        self.copy_btn = tk.Button(action_frame, text="复制数据", command=self.copy_data)
        self.copy_btn.pack(side=tk.LEFT, padx=5)
        
        self.export_btn = tk.Button(action_frame, text="导出到CSV", command=self.export_to_csv)
        self.export_btn.pack(side=tk.LEFT, padx=5)
        
        self.export_excel_btn = tk.Button(action_frame, text="导出到Excel", command=self.export_to_excel)
        self.export_excel_btn.pack(side=tk.LEFT, padx=5)
        
        # 数据解析选项
        option_frame = tk.LabelFrame(action_frame, text="数据格式")
        option_frame.pack(side=tk.RIGHT, padx=10)
        
        self.price_format_var = tk.StringVar(value="auto")
        formats = [("自动检测", "auto"), ("浮点格式", "float"), ("整数/1000", "int1000"), ("整数/100", "int100")]
        
        for text, value in formats:
            tk.Radiobutton(option_frame, text=text, variable=self.price_format_var, value=value).pack(side=tk.LEFT)
        
        # 计算涨跌幅选项
        self.calc_change_var = tk.BooleanVar(value=True)
        tk.Checkbutton(action_frame, text="计算涨跌幅", variable=self.calc_change_var).pack(side=tk.LEFT, padx=10)
        
        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = tk.Label(self, textvariable=self.status_var, bd=1, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 当前数据
        self.current_data = None
    
    def browse_file(self):
        """打开文件选择对话框"""
        file_type = self.file_type_var.get()
        filetypes = []
        
        if file_type == "day":
            filetypes = [("DAY Files", "*.day"), ("All Files", "*.*")]
        elif file_type == "blk":
            filetypes = [("BLK Files", "*.blk"), ("All Files", "*.*")]
        
        file_path = filedialog.askopenfilename(
            title="选择通达信文件",
            filetypes=filetypes
        )
        if file_path:
            self.file_path_var.set(file_path)
    
    def read_file(self):
        """读取选定类型的文件"""
        file_path = self.file_path_var.get()
        file_type = self.file_type_var.get()
        
        if not file_path:
            messagebox.showwarning("警告", "请先选择文件")
            return
        
        if not os.path.exists(file_path):
            messagebox.showerror("错误", "文件不存在")
            return
        
        try:
            self.status_var.set("正在读取数据...")
            self.update_idletasks()
            
            if file_type == "day":
                # 隐藏文本框，显示表格
                self.code_display.pack_forget()
                self.tree.pack(fill=tk.BOTH, expand=True)
                
                # 读取日线数据
                df = self.parse_day_file(file_path)
                
                # 计算涨跌幅
                if self.calc_change_var.get() and len(df) > 1:
                    df = self.calculate_change(df)
                
                # 保存数据
                self.current_data = df
                
                # 更新表格
                self.update_tree(df)
                
                # 更新状态
                self.status_var.set(f"已读取 {len(df)} 条日线数据")
                
            elif file_type == "blk":
                # 隐藏表格，显示文本框
                self.tree.pack_forget()
                self.code_display.pack(fill=tk.BOTH, expand=True)
                
                # 清空文本
                self.code_display.delete(1.0, tk.END)
                
                # 读取板块文件
                stock_codes = self.parse_blk_file(file_path)
                
                # 显示股票代码
                for i, code in enumerate(stock_codes, 1):
                    self.code_display.insert(tk.END, f"{i}. {code}\n")
                
                # 保存数据
                self.current_data = stock_codes
                
                # 更新状态
                self.status_var.set(f"已读取 {len(stock_codes)} 只股票")
            
        except Exception as e:
            messagebox.showerror("错误", f"读取文件时出错: {str(e)}")
            self.status_var.set("读取失败")
            # 显示详细错误信息
            import traceback
            print("详细错误信息:")
            print(traceback.format_exc())
    
    def parse_day_file(self, file_path):
        """解析通达信日线数据文件"""
        data_list = []
        format_mode = self.price_format_var.get()
        
        with open(file_path, 'rb') as f:
            content = f.read()
        
        # 每条记录32字节
        record_size = 32
        record_count = len(content) // record_size
        
        # 自动检测最佳格式
        if format_mode == "auto":
            format_mode = self.detect_format(content)
            print(f"自动检测格式结果: {format_mode}")
        
        # 设置价格转换函数
        price_converter = {
            "float": lambda data, offset: struct.unpack('<f', data[offset:offset+4])[0],
            "int1000": lambda data, offset: struct.unpack('<I', data[offset:offset+4])[0] / 1000.0,
            "int100": lambda data, offset: struct.unpack('<I', data[offset:offset+4])[0] / 100.0
        }
        
        # 根据文件名获取股票代码
        stock_code = os.path.splitext(os.path.basename(file_path))[0]
        
        for i in range(record_count):
            offset = i * record_size
            
            try:
                # 读取日期
                date_int = struct.unpack('<I', content[offset:offset+4])[0]
                year = date_int // 10000
                month = (date_int % 10000) // 100
                day = date_int % 100
                
                # 检查日期有效性
                if not (1990 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
                    continue
                
                date_obj = datetime.date(year, month, day)
                
                # 解析价格数据
                converter = price_converter.get(format_mode, price_converter["float"])
                open_price = converter(content, offset + 4)
                high_price = converter(content, offset + 8)
                low_price = converter(content, offset + 12)
                close_price = converter(content, offset + 16)
                
                # 解析成交量和成交额
                amount = struct.unpack('<f', content[offset+20:offset+24])[0]
                volume = struct.unpack('<I', content[offset+24:offset+28])[0]
                
                # 对所有记录的价格都乘以10
                data_list.append({
                    '股票代码': stock_code,
                    '日期': date_obj,
                    '开盘价': round(open_price * 10, 2),  # 价格乘以10
                    '最高价': round(high_price * 10, 2),  # 价格乘以10
                    '最低价': round(low_price * 10, 2),   # 价格乘以10
                    '收盘价': round(close_price * 10, 2), # 价格乘以10
                    '成交额(亿)': round(amount / 100000000, 2),  # 转为亿元
                    '成交量': f"{volume:,}手"  # 添加“手”单位并格式化数字
                })
                
            except Exception as e:
                print(f"解析记录 {i+1} 时出错: {e}")
                continue
        
        # 转换为DataFrame并按日期排序
        df = pd.DataFrame(data_list)
        
        if len(df) > 0:
            df = df.sort_values('日期')
            print(f"共读取 {len(df)} 条记录")
        else:
            print("未读取到有效数据")
        
        return df
    
    def detect_format(self, content):
        """检测价格数据格式"""
        record_size = 32
        test_count = min(10, len(content) // record_size)
        
        # 格式评分
        scores = {"float": 0, "int1000": 0, "int100": 0}
        
        print("正在检测价格数据格式...")
        
        for i in range(test_count):
            offset = i * record_size
            
            # 检查日期有效性
            date_int = struct.unpack('<I', content[offset:offset+4])[0]
            year = date_int // 10000
            month = (date_int % 10000) // 100
            day = date_int % 100
            
            if not (1990 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
                continue
            
            # 尝试不同的解析方式
            price_float = struct.unpack('<f', content[offset+4:offset+8])[0]
            price_int1000 = struct.unpack('<I', content[offset+4:offset+8])[0] / 1000.0
            price_int100 = struct.unpack('<I', content[offset+4:offset+8])[0] / 100.0
            
            # 判断哪种格式更合理（股票价格通常在0.1到10000之间）
            if 0.1 <= price_float <= 10000:
                scores["float"] += 1
            if 0.1 <= price_int1000 <= 10000:
                scores["int1000"] += 1
            if 0.1 <= price_int100 <= 10000:
                scores["int100"] += 1
        
        # 选择得分最高的格式
        best_format = max(scores, key=scores.get)
        
        # 如果得分都是0，默认使用int1000
        if scores[best_format] == 0:
            best_format = "int1000"
        
        print(f"格式评分: float={scores['float']}, int1000={scores['int1000']}, int100={scores['int100']}")
        return best_format
    
    def calculate_change(self, df):
        """计算涨跌幅"""
        if '收盘价' in df.columns and len(df) > 1:
            # 计算前收盘价
            df['前收盘'] = df['收盘价'].shift(1)
            
            # 计算涨跌幅 (%)
            df['涨跌幅'] = ((df['收盘价'] - df['前收盘']) / df['前收盘'] * 100).round(2)
            
            # 第一条记录没有涨跌幅
            df.loc[df.index[0], '涨跌幅'] = 0.0
            
            # 删除辅助列
            df = df.drop(columns=['前收盘'])
        
        return df
    
    def parse_blk_file(self, file_path):
        """解析通达信板块文件"""
        stock_codes = []
        
        try:
            # 尝试按文本文件读取
            with open(file_path, 'r', encoding='gbk', errors='ignore') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        parts = line.split()
                        if parts:
                            code = parts[-1]  # 股票代码
                            stock_codes.append(code)
        except UnicodeDecodeError:
            # 尝试按二进制文件读取
            with open(file_path, 'rb') as f:
                content = f.read()
                
                i = 0
                while i + 7 <= len(content):
                    market = content[i]
                    code = content[i+1:i+7].decode('ascii', errors='ignore')
                    
                    # 过滤无效字符
                    code = ''.join(c for c in code if c.isalnum())
                    
                    if code and len(code) == 6:
                        # 添加市场前缀
                        if market == 0:
                            stock_codes.append(f"sz{code}")
                        elif market == 1:
                            stock_codes.append(f"sh{code}")
                        else:
                            stock_codes.append(code)
                    
                    i += 7  # 每条记录7字节
        
        return stock_codes
    
    def update_tree(self, df):
        """更新表格显示"""
        # 清空现有数据
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 如果数据中有'成交额'列但没有'成交额(亿)'列，重命名
        if '成交额' in df.columns and '成交额(亿)' not in df.columns:
            df = df.rename(columns={'成交额': '成交额(亿)'})
        
        # 确认列设置
        columns = ["日期", "开盘价", "最高价", "最低价", "收盘价"]
        if "涨跌幅" in df.columns:
            columns.append("涨跌幅")
        columns.extend(["成交量", "成交额(亿)"])
        
        # 更新表格列
        self.tree["columns"] = columns
        
        # 设置列标题
        for col in columns:
            self.tree.heading(col, text=col)
        
        # 添加数据
        for _, row in df.iterrows():
            values = []
            for col in columns:
                if col == "日期":
                    values.append(row[col].strftime("%Y-%m-%d"))
                elif col in row:
                    values.append(row[col])
                else:
                    values.append("")
            
            self.tree.insert("", "end", values=values)
    
    def copy_data(self):
        """复制数据到剪贴板"""
        if self.file_type_var.get() == "day" and isinstance(self.current_data, pd.DataFrame):
            # 将DataFrame转为字符串
            df_str = self.current_data.to_string(index=False)
            
            # 复制到剪贴板
            self.clipboard_clear()
            self.clipboard_append(df_str)
            
            self.status_var.set("数据已复制到剪贴板")
        elif self.file_type_var.get() == "blk" and isinstance(self.current_data, list):
            # 复制股票代码
            self.clipboard_clear()
            self.clipboard_append("\n".join(self.current_data))
            
            self.status_var.set("股票代码已复制到剪贴板")
        else:
            self.status_var.set("没有可复制的数据")
    
    def export_to_csv(self):
        """导出数据到CSV文件"""
        if not self.current_data:
            messagebox.showwarning("警告", "没有可导出的数据")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存CSV文件",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            if isinstance(self.current_data, pd.DataFrame):
                # 导出DataFrame
                self.current_data.to_csv(file_path, index=False, encoding="utf-8-sig")
            elif isinstance(self.current_data, list):
                # 导出股票代码列表
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write("\n".join(self.current_data))
            
            self.status_var.set(f"数据已导出到 {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出数据时出错: {str(e)}")
    
    def export_to_excel(self):
        """导出数据到Excel文件"""
        if not isinstance(self.current_data, pd.DataFrame):
            messagebox.showwarning("警告", "只有日线数据可以导出为Excel")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存Excel文件",
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx"), ("All Files", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            self.current_data.to_excel(file_path, index=False)
            self.status_var.set(f"数据已导出到 {file_path}")
        except Exception as e:
            messagebox.showerror("错误", f"导出数据时出错: {str(e)}")


if __name__ == "__main__":
    app = TDXFileReader()
    app.mainloop()