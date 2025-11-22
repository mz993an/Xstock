import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
import struct
import os
import datetime
import pandas as pd
import numpy as np

class TDXDataReader(tk.Tk):
    def __init__(self):
        super().__init__()
        
        # 设置窗口
        self.title("通达信数据文件读取器")
        self.geometry("1200x700")
        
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
        
        # 中间数据选项区域
        option_frame = tk.Frame(self)
        option_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.calculate_change_var = tk.BooleanVar(value=True)
        tk.Checkbutton(option_frame, text="计算涨跌幅", variable=self.calculate_change_var).pack(side=tk.LEFT, padx=5)
        
        # 添加数据格式选择选项
        format_frame = tk.LabelFrame(option_frame, text="数据格式")
        format_frame.pack(side=tk.LEFT, padx=10)
        
        self.price_format_var = tk.StringVar(value="auto")
        formats = [("自动检测", "auto"), ("标准浮点", "float"), ("整数/1000", "int1000"), ("整数/100", "int100")]
        for text, value in formats:
            tk.Radiobutton(format_frame, text=text, variable=self.price_format_var, value=value).pack(anchor=tk.W)
        
        # 主数据显示区域
        main_frame = tk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 表格
        table_frame = tk.Frame(main_frame)
        table_frame.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        
        # 创建表格
        self.tree_frame = tk.Frame(table_frame)
        self.tree_frame.pack(fill=tk.BOTH, expand=True)
        
        columns = ("日期", "开盘价", "最高价", "最低价", "收盘价", "涨跌幅", "成交量", "成交额", "换手率")
        self.tree = ttk.Treeview(self.tree_frame, columns=columns, show="headings")
        
        for col in columns:
            self.tree.heading(col, text=col)
            width = 80 if col != "日期" else 100
            self.tree.column(col, width=width, anchor=tk.CENTER)
        
        # 滚动条
        vsb = ttk.Scrollbar(self.tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(self.tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 数据摘要区域
        summary_frame = tk.LabelFrame(main_frame, text="数据摘要", width=300)
        summary_frame.pack(fill=tk.Y, side=tk.RIGHT, padx=10)
        
        self.summary_text = scrolledtext.ScrolledText(summary_frame, width=40, height=20)
        self.summary_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 右侧操作区
        action_frame = tk.Frame(summary_frame)
        action_frame.pack(fill=tk.X, pady=5)
        
        tk.Button(action_frame, text="导出CSV", command=self.export_csv).pack(side=tk.LEFT, padx=5)
        tk.Button(action_frame, text="导出Excel", command=self.export_excel).pack(side=tk.LEFT, padx=5)
        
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
        """读取文件"""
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
                df = self.parse_day_file(file_path)
                
                # 计算涨跌幅
                if self.calculate_change_var.get() and len(df) > 1:
                    df = self.calculate_price_change(df)
                
                self.current_data = df
                self.update_tree(df)
                self.show_summary(df)
                
                # 更新状态
                self.status_var.set(f"已读取 {len(df)} 条日线数据")
                
            elif file_type == "blk":
                stock_codes = self.parse_blk_file(file_path)
                df = pd.DataFrame({"股票代码": stock_codes})
                self.current_data = df
                
                # 更新表格
                self.update_tree_blk(df)
                
                # 更新状态
                self.status_var.set(f"已读取 {len(stock_codes)} 只股票")
                
        except Exception as e:
            messagebox.showerror("错误", f"读取文件时出错: {str(e)}")
            self.status_var.set("读取失败")
            import traceback
            print("错误详情:", traceback.format_exc())
    
    def parse_day_file(self, file_path):
        """解析通达信日线数据文件"""
        data_list = []
        format_mode = self.price_format_var.get()
        
        with open(file_path, 'rb') as f:
            content = f.read()
            
        # 每条记录32字节
        record_size = 32
        record_count = len(content) // record_size
        
        # 如果是自动检测模式，先测试不同的格式
        if format_mode == "auto":
            format_mode = self.detect_best_format(content)
            print(f"自动检测的最佳格式: {format_mode}")
        
        # 根据文件名确定股票代码
        stock_code = os.path.splitext(os.path.basename(file_path))[0]
        
        # 设置价格转换函数
        price_converter = {
            "float": lambda data, offset: struct.unpack('<f', data[offset:offset+4])[0],
            "int1000": lambda data, offset: struct.unpack('<I', data[offset:offset+4])[0] / 1000.0,
            "int100": lambda data, offset: struct.unpack('<I', data[offset:offset+4])[0] / 100.0
        }
        
        for i in range(record_count):
            offset = i * record_size
            
            # 读取日期
            date_int = struct.unpack('<I', content[offset:offset+4])[0]
            
            try:
                # 转换日期
                year = date_int // 10000
                month = (date_int % 10000) // 100
                day = date_int % 100
                
                # 检查日期有效性
                if not (1990 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
                    continue
                
                date_obj = datetime.date(year, month, day)
                
                # 根据选择的格式解析价格
                convert_price = price_converter.get(format_mode, price_converter["float"])
                
                # 读取价格和成交数据
                open_price = convert_price(content, offset + 4)
                high_price = convert_price(content, offset + 8)
                low_price = convert_price(content, offset + 12)
                close_price = convert_price(content, offset + 16)
                amount = struct.unpack('<f', content[offset+20:offset+24])[0]
                volume = struct.unpack('<I', content[offset+24:offset+28])[0]
                
                # 计算换手率（如果没有总股本数据则无法计算，设为0）
                turnover_rate = 0
                
                # 添加记录
                # 将价格值转换为字符串检查是否为最后一条记录
                last_record = (i == record_count - 1)
                
                # 最后一条记录使用不同的显示方式
                if last_record:
                    data_list.append({
                        "股票代码": stock_code,
                        "日期": date_obj,
                        "开盘价": round(open_price, 2),  # 最后一条记录不移动小数点
                        "最高价": round(high_price, 2),  # 最后一条记录不移动小数点
                        "最低价": round(low_price, 2),   # 最后一条记录不移动小数点
                        "收盘价": round(close_price, 2), # 最后一条记录不移动小数点
                        "成交额": round(amount / 10000, 2),  # 最后一条记录转为万元
                        "成交量": volume,
                        "换手率": turnover_rate
                    })
                    print(f"最后一条记录 ({date_obj}) - 使用原始价格格式")
                else:
                    data_list.append({
                        "股票代码": stock_code,
                        "日期": date_obj,
                        "开盘价": round(open_price / 10, 2),  # 小数点往后移一位
                        "最高价": round(high_price / 10, 2),  # 小数点往后移一位
                        "最低价": round(low_price / 10, 2),   # 小数点往后移一位
                        "收盘价": round(close_price / 10, 2), # 小数点往后移一位
                        "成交额": round(amount / 1000000, 2),  # 转为万元并小数点往后移两位
                        "成交量": volume,
                        "换手率": turnover_rate
                    })
                
            except Exception as e:
                print(f"解析记录 {i+1} 时出错: {e}")
                continue
        
        # 转换为DataFrame并按日期排序
        df = pd.DataFrame(data_list)
        
        if len(df) > 0:
            df = df.sort_values("日期")
        
        return df
    
    def detect_best_format(self, content):
        """自动检测最佳价格格式"""
        # 读取前10条记录进行测试
        record_size = 32
        test_count = min(10, len(content) // record_size)
        
        # 用于评估不同格式合理性的分数
        scores = {"float": 0, "int1000": 0, "int100": 0}
        
        print("正在自动检测最佳数据格式...")
        
        for i in range(test_count):
            offset = i * record_size
            
            # 检查日期合理性
            date_int = struct.unpack('<I', content[offset:offset+4])[0]
            year = date_int // 10000
            month = (date_int % 10000) // 100
            day = date_int % 100
            
            if not (1990 <= year <= 2100 and 1 <= month <= 12 and 1 <= day <= 31):
                continue
            
            # 测试不同格式
            price_float = [
                struct.unpack('<f', content[offset+4:offset+8])[0],
                struct.unpack('<f', content[offset+8:offset+12])[0],
                struct.unpack('<f', content[offset+12:offset+16])[0],
                struct.unpack('<f', content[offset+16:offset+20])[0]
            ]
            
            price_int1000 = [
                struct.unpack('<I', content[offset+4:offset+8])[0] / 1000.0,
                struct.unpack('<I', content[offset+8:offset+12])[0] / 1000.0,
                struct.unpack('<I', content[offset+12:offset+16])[0] / 1000.0,
                struct.unpack('<I', content[offset+16:offset+20])[0] / 1000.0
            ]
            
            price_int100 = [
                struct.unpack('<I', content[offset+4:offset+8])[0] / 100.0,
                struct.unpack('<I', content[offset+8:offset+12])[0] / 100.0,
                struct.unpack('<I', content[offset+12:offset+16])[0] / 100.0,
                struct.unpack('<I', content[offset+16:offset+20])[0] / 100.0
            ]
            
            # 评估各种价格格式的合理性
            # 股票价格通常在0.001到10000之间
            # 考虑到我们要将价格的小数点往后移一位，因此这里的范围稍大一些
            def is_valid_price(p):
                return 0.001 <= p <= 100000.0
            
            valid_float = sum(1 for p in price_float if is_valid_price(p))
            valid_int1000 = sum(1 for p in price_int1000 if is_valid_price(p))
            valid_int100 = sum(1 for p in price_int100 if is_valid_price(p))
            
            scores["float"] += valid_float
            scores["int1000"] += valid_int1000
            scores["int100"] += valid_int100
        
        # 选择得分最高的格式
        best_format = max(scores, key=scores.get)
        
        # 如果最高分也是0，回退到int1000格式(最常见)
        if scores[best_format] == 0:
            best_format = "int1000"
            
        print(f"格式评分: float={scores['float']}, int1000={scores['int1000']}, int100={scores['int100']}")
        print(f"选择的格式: {best_format}")
        
        return best_format
    
    def parse_blk_file(self, file_path):
        """解析板块文件"""
        stock_codes = []
        
        try:
            # 尝试作为文本文件读取
            with open(file_path, 'r', encoding='gbk', errors='ignore') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        parts = line.split()
                        if parts:
                            code = parts[-1]  # 最后一部分是股票代码
                            stock_codes.append(code)
        except UnicodeDecodeError:
            # 如果不是文本文件，尝试二进制读取
            with open(file_path, 'rb') as f:
                content = f.read()
                
                i = 0
                while i + 7 <= len(content):
                    # 通达信板块文件格式: 市场代码(1字节) + 股票代码(6字节)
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
                    
                    i += 7  # 下一条记录
        
        return stock_codes
    
    def calculate_price_change(self, df):
        """计算涨跌幅"""
        if "收盘价" in df.columns and len(df) > 1:
            # 计算前一天收盘价
            df["前收盘"] = df["收盘价"].shift(1)
            
            # 计算涨跌幅 (%)
            # 注意：我们已经将价格的小数点往后移了一位，但这不影响涨跌幅的计算结果
            df["涨跌幅"] = ((df["收盘价"] - df["前收盘"]) / df["前收盘"] * 100).round(2)
            
            # 第一条记录没有前收盘，涨跌幅设为0
            df.loc[df.index[0], "涨跌幅"] = 0.0
            
            # 删除辅助列
            df = df.drop(columns=["前收盘"])
        else:
            df["涨跌幅"] = 0.0
        
        return df
    
    def update_tree(self, df):
        """更新表格显示"""
        # 清空现有数据
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 确保列头与数据匹配
        columns = ["日期", "开盘价", "最高价", "最低价", "收盘价", "涨跌幅", "成交量", "成交额", "换手率"]
        self.tree["columns"] = columns
        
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
    
    def update_tree_blk(self, df):
        """更新板块文件表格显示"""
        # 清空现有数据
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 设置列
        self.tree["columns"] = ["股票代码"]
        self.tree.heading("股票代码", text="股票代码")
        self.tree.column("股票代码", width=100, anchor=tk.CENTER)
        
        # 添加数据
        for _, row in df.iterrows():
            self.tree.insert("", "end", values=[row["股票代码"]])
    
    def show_summary(self, df):
        """显示数据摘要"""
        if len(df) == 0:
            self.summary_text.delete(1.0, tk.END)
            self.summary_text.insert(tk.END, "没有可用数据")
            return
        
        # 清空现有内容
        self.summary_text.delete(1.0, tk.END)
        
        # 基本信息
        file_name = os.path.basename(self.file_path_var.get())
        stock_code = os.path.splitext(file_name)[0]
        
        start_date = df["日期"].min().strftime("%Y-%m-%d")
        end_date = df["日期"].max().strftime("%Y-%m-%d")
        days = len(df)
        
        summary = f"股票代码: {stock_code}\n"
        summary += f"数据区间: {start_date} 至 {end_date}\n"
        summary += f"交易日数: {days} 天\n\n"
        
        # 价格统计
        if "收盘价" in df.columns:
            price_mean = df["收盘价"].mean().round(2)
            price_min = df["收盘价"].min()
            price_max = df["收盘价"].max()
            price_std = df["收盘价"].std().round(2)
            
            summary += f"收盘价均值: {price_mean}\n"
            summary += f"最低收盘价: {price_min} ({df.loc[df['收盘价'].idxmin(), '日期'].strftime('%Y-%m-%d')})\n"
            summary += f"最高收盘价: {price_max} ({df.loc[df['收盘价'].idxmax(), '日期'].strftime('%Y-%m-%d')})\n"
            summary += f"收盘价标准差: {price_std}\n\n"
        
        # 涨跌幅统计
        if "涨跌幅" in df.columns:
            change_mean = df["涨跌幅"].mean().round(2)
            change_min = df["涨跌幅"].min().round(2)
            change_max = df["涨跌幅"].max().round(2)
            change_up = (df["涨跌幅"] > 0).sum()
            change_down = (df["涨跌幅"] < 0).sum()
            change_flat = (df["涨跌幅"] == 0).sum()
            
            summary += f"平均涨跌幅: {change_mean}%\n"
            summary += f"最大涨幅: {change_max}% ({df.loc[df['涨跌幅'].idxmax(), '日期'].strftime('%Y-%m-%d')})\n"
            summary += f"最大跌幅: {change_min}% ({df.loc[df['涨跌幅'].idxmin(), '日期'].strftime('%Y-%m-%d')})\n"
            summary += f"上涨天数: {change_up} ({(change_up/days*100).round(2)}%)\n"
            summary += f"下跌天数: {change_down} ({(change_down/days*100).round(2)}%)\n"
            summary += f"平盘天数: {change_flat} ({(change_flat/days*100).round(2)}%)\n\n"
        
        # 成交量统计
        if "成交量" in df.columns:
            volume_mean = int(df["成交量"].mean())
            volume_min = df["成交量"].min()
            volume_max = df["成交量"].max()
            
            summary += f"平均成交量: {volume_mean}\n"
            summary += f"最小成交量: {volume_min} ({df.loc[df['成交量'].idxmin(), '日期'].strftime('%Y-%m-%d')})\n"
            summary += f"最大成交量: {volume_max} ({df.loc[df['成交量'].idxmax(), '日期'].strftime('%Y-%m-%d')})\n"
        
        self.summary_text.insert(tk.END, summary)
    
    def export_csv(self):
        """导出数据为CSV文件"""
        if self.current_data is None or len(self.current_data) == 0:
            messagebox.showwarning("警告", "没有可导出的数据")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存CSV文件",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                self.current_data.to_csv(file_path, index=False, encoding="utf-8-sig")
                self.status_var.set(f"数据已导出至: {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"导出CSV文件时出错: {str(e)}")
    
    def export_excel(self):
        """导出数据为Excel文件"""
        if self.current_data is None or len(self.current_data) == 0:
            messagebox.showwarning("警告", "没有可导出的数据")
            return
        
        file_path = filedialog.asksaveasfilename(
            title="保存Excel文件",
            defaultextension=".xlsx",
            filetypes=[("Excel Files", "*.xlsx"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                self.current_data.to_excel(file_path, index=False)
                self.status_var.set(f"数据已导出至: {file_path}")
            except Exception as e:
                messagebox.showerror("错误", f"导出Excel文件时出错: {str(e)}")


if __name__ == "__main__":
    app = TDXDataReader()
    app.mainloop()
