import os
import shutil

# 可能的数据目录路径
data_paths = [
    "data",  # 相对程序运行位置
    "../data",  # 上级目录
    "F:/Claude/fenxi/stock_analyzer/data",  # 绝对路径
    "F:/Claude/fenxi/data"  # 上级目录绝对路径
]

for data_path in data_paths:
    if os.path.exists(data_path):
        print(f"找到数据目录: {data_path}")
        
        # 清除stocks目录
        stocks_dir = os.path.join(data_path, "stocks")
        if os.path.exists(stocks_dir):
            print(f"清除stocks目录: {stocks_dir}")
            shutil.rmtree(stocks_dir)
            os.makedirs(stocks_dir)  # 重新创建空目录
        
        # 清除meta目录下的文件
        meta_dir = os.path.join(data_path, "meta")
        if os.path.exists(meta_dir):
            print(f"清除meta目录中的文件: {meta_dir}")
            for file in os.listdir(meta_dir):
                file_path = os.path.join(meta_dir, file)
                if os.path.isfile(file_path):
                    os.remove(file_path)
        
        # 清除cache目录
        cache_dir = os.path.join(data_path, "cache")
        if os.path.exists(cache_dir):
            print(f"清除cache目录: {cache_dir}")
            shutil.rmtree(cache_dir)
            os.makedirs(cache_dir)  # 重新创建空目录
        
        print(f"已清除所有数据")

print("清理完成！")