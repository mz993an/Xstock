"""
数据存储模块
用于将通达信数据转换为Parquet格式并管理数据
"""
import os
import json
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from datetime import datetime
from typing import List, Dict, Union, Optional
from .tdx_reader import TDXDataReader


class StockDataStorage:
    """股票数据存储管理类"""
    
    def __init__(self, data_dir: str = "data"):
        """
        初始化数据存储
        
        参数:
            data_dir: 数据存储目录
        """
        self.data_dir = data_dir
        self.meta_dir = os.path.join(data_dir, "meta")
        self.stock_dir = os.path.join(data_dir, "stocks")
        
        # 创建存储目录
        os.makedirs(self.meta_dir, exist_ok=True)
        os.makedirs(self.stock_dir, exist_ok=True)
        
        # 初始化读取器
        self.reader = TDXDataReader()
        
        # 元数据文件
        self.stock_list_file = os.path.join(self.meta_dir, "stock_list.json")
        self.last_update_file = os.path.join(self.meta_dir, "last_update.json")
        
        # 初始化元数据
        self._init_metadata()
    
    def _init_metadata(self):
        """初始化元数据"""
        # 股票列表
        if not os.path.exists(self.stock_list_file):
            self._save_json(self.stock_list_file, [])
        
        # 最后更新时间
        if not os.path.exists(self.last_update_file):
            self._save_json(self.last_update_file, {})
    
    def _save_json(self, file_path: str, data: Union[List, Dict]):
        """保存JSON数据"""
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def _load_json(self, file_path: str) -> Union[List, Dict]:
        """读取JSON数据"""
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {} if file_path.endswith("last_update.json") else []
    
    def import_from_blk(self, blk_file: str) -> List[str]:
        """
        从板块文件导入股票列表
        
        参数:
            blk_file: 板块文件路径
        
        返回:
            导入的股票代码列表
        """
        stock_codes = self.reader.read_blk_file(blk_file)
        
        if stock_codes:
            # 更新股票列表
            existing_stocks = self._load_json(self.stock_list_file)
            
            # 合并并去重
            updated_stocks = list(set(existing_stocks + stock_codes))
            
            # 保存更新后的列表
            self._save_json(self.stock_list_file, updated_stocks)
            
            print(f"已从板块文件导入 {len(stock_codes)} 只股票，总计 {len(updated_stocks)} 只")
        
        return stock_codes
    
    def find_day_file(self, stock_code: str, day_dir: str) -> str:
        """
        查找对应的日线文件
        
        参数:
            stock_code: 股票代码（从板块文件读取的）
            day_dir: 日线文件目录
            
        返回:
            日线文件路径，如果未找到则返回空字符串
        """
        # 提取股票代码后6位
        code_suffix = stock_code[-6:] if len(stock_code) >= 6 else stock_code
        
        # 查找匹配的文件
        for file_name in os.listdir(day_dir):
            if file_name.endswith('.day') and code_suffix in file_name:
                return os.path.join(day_dir, file_name)
        
        print(f"未找到股票 {stock_code} (后缀:{code_suffix}) 的日线文件")
        return ""
    
    def import_from_day(self, day_file: str, update_only: bool = True) -> bool:
        """
        从日线文件导入股票数据
        
        参数:
            day_file: 日线文件路径
            update_only: 是否只更新数据，不添加新股票
        
        返回:
            是否成功导入
        """
        try:
            # 读取数据
            df = self.reader.read_day_file(day_file)
            
            if df.empty:
                print(f"无法从 {day_file} 读取有效数据")
                return False
            
            # 获取股票代码
            stock_code = df["股票代码"].iloc[0]
            
            # 确定Parquet文件路径
            parquet_file = os.path.join(self.stock_dir, f"{stock_code}.parquet")
            
            # 获取最后更新时间
            last_updates = self._load_json(self.last_update_file)
            last_update = last_updates.get(stock_code)
            
            if os.path.exists(parquet_file):
                # 读取现有数据
                existing_df = pd.read_parquet(parquet_file)
                
                if not existing_df.empty:
                    # 获取现有数据的最大日期
                    max_date = existing_df["日期"].max()
                    
                    # 只保留新增的数据
                    df = df[df["日期"] > max_date]
                    
                    if df.empty:
                        print(f"{stock_code} 没有新数据")
                        return True
                    
                    # 合并数据
                    updated_df = pd.concat([existing_df, df])
                    updated_df = updated_df.sort_values("日期")
                    
                    # 重新计算涨跌幅（确保连续性）
                    if "收盘价" in updated_df.columns:
                        updated_df = self.reader.calculate_price_change(updated_df)
                    
                    # 保存更新后的数据
                    updated_df.to_parquet(parquet_file, index=False)
                    
                    print(f"已更新 {stock_code} 数据，新增 {len(df)} 条记录")
                else:
                    # 保存数据
                    df.to_parquet(parquet_file, index=False)
                    print(f"已保存 {stock_code} 数据，共 {len(df)} 条记录")
            else:
                # 保存数据
                df.to_parquet(parquet_file, index=False)
                print(f"已保存 {stock_code} 数据，共 {len(df)} 条记录")
            
            # 更新元数据
            last_updates[stock_code] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self._save_json(self.last_update_file, last_updates)
            
            # 更新股票列表
            if not update_only:
                stock_list = self._load_json(self.stock_list_file)
                if stock_code not in stock_list:
                    stock_list.append(stock_code)
                    self._save_json(self.stock_list_file, stock_list)
            
            return True
        
        except Exception as e:
            print(f"导入日线数据时出错: {e}")
            return False
    
    def batch_import(self, day_dir: str, stock_codes: Optional[List[str]] = None) -> Dict[str, bool]:
        """
        批量导入日线数据
        
        参数:
            day_dir: 日线文件目录
            stock_codes: 要导入的股票代码列表，None表示全部导入
        
        返回:
            导入结果字典，键为股票代码，值为是否成功
        """
        results = {}
        
        try:
            # 如果没有指定股票代码，则使用股票列表中的所有代码
            if stock_codes is None:
                stock_codes = self._load_json(self.stock_list_file)
            
            # 检查目录
            if not os.path.isdir(day_dir):
                print(f"目录不存在: {day_dir}")
                return results
            
            print(f"开始批量导入，共 {len(stock_codes)} 只股票")
            
            # 去重，确保每个股票只处理一次（按后6位）
            processed_codes = set()
            success_count = 0
            fail_count = 0
            
            # 为每个股票代码查找并导入日线文件
            for code in stock_codes:
                # 提取代码后6位
                code_suffix = code[-6:] if len(code) >= 6 else code
                
                # 如果这个后缀已处理过，跳过
                if code_suffix in processed_codes:
                    print(f"跳过已处理的股票代码: {code} (后缀: {code_suffix})")
                    continue
                
                # 添加到已处理集合
                processed_codes.add(code_suffix)
                
                # 查找对应的日线文件
                day_file = self.find_day_file(code_suffix, day_dir)
                
                if day_file:
                    # 导入日线数据
                    result = self.import_from_day(day_file)
                    results[code] = result
                    
                    if result:
                        success_count += 1
                    else:
                        fail_count += 1
                else:
                    print(f"股票 {code} 的数据文件不存在")
                    results[code] = False
                    fail_count += 1
            
            print(f"批量导入完成，成功 {success_count} 个，失败 {fail_count} 个")
        
        except Exception as e:
            print(f"批量导入时出错: {e}")
        
        return results
    
    def get_stock_data(self, stock_code: str, start_date: Optional[str] = None, 
                      end_date: Optional[str] = None) -> pd.DataFrame:
        """
        获取股票数据
        
        参数:
            stock_code: 股票代码
            start_date: 开始日期，格式为'YYYY-MM-DD'
            end_date: 结束日期，格式为'YYYY-MM-DD'
        
        返回:
            过滤后的股票数据DataFrame
        """
        try:
            # 确定Parquet文件路径
            parquet_file = os.path.join(self.stock_dir, f"{stock_code}.parquet")
            
            if not os.path.exists(parquet_file):
                print(f"股票 {stock_code} 的数据文件不存在")
                return pd.DataFrame()
            
            # 读取数据
            df = pd.read_parquet(parquet_file)
            
            # 日期过滤
            if start_date:
                df = df[df["日期"] >= pd.to_datetime(start_date).date()]
            
            if end_date:
                df = df[df["日期"] <= pd.to_datetime(end_date).date()]
            
            return df
        
        except Exception as e:
            print(f"获取股票数据时出错: {e}")
            return pd.DataFrame()
    
    def get_stock_list(self) -> List[str]:
        """
        获取股票列表
        
        返回:
            股票代码列表
        """
        return self._load_json(self.stock_list_file)
    
    def get_last_update(self, stock_code: Optional[str] = None) -> Union[Dict[str, str], str]:
        """
        获取最后更新时间
        
        参数:
            stock_code: 股票代码，None表示获取所有
        
        返回:
            最后更新时间字典或字符串
        """
        last_updates = self._load_json(self.last_update_file)
        
        if stock_code:
            return last_updates.get(stock_code, "")
        
        return last_updates


if __name__ == "__main__":
    # 简单测试
    storage = StockDataStorage()
    
    # 导入测试
    blk_file = input("请输入.blk文件路径（按Enter跳过）: ")
    if blk_file and os.path.exists(blk_file):
        storage.import_from_blk(blk_file)
    
    day_dir = input("请输入.day文件目录（按Enter跳过）: ")
    if day_dir and os.path.exists(day_dir):
        stock_codes = storage.get_stock_list()
        storage.batch_import(day_dir, stock_codes)
    
    # 查询测试
    stock_code = input("请输入要查询的股票代码（按Enter跳过）: ")
    if stock_code:
        data = storage.get_stock_data(stock_code)
        print(f"读取了 {len(data)} 条记录")
        if not data.empty:
            print(data.head())
