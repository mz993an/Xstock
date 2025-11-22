"""
清理 API 设置文件
确保 API 配置正确
"""
import os
import sys

def main():
    # 确定 API 密钥文件路径
    api_key_file = os.path.join("data", "meta", "api_key.enc")
    
    # 检查文件是否存在
    if os.path.exists(api_key_file):
        try:
            # 删除文件
            os.remove(api_key_file)
            print(f"成功删除 API 设置文件: {api_key_file}")
            print("您需要在下次运行程序时重新配置 DeepSeek API。")
        except Exception as e:
            print(f"删除文件时出错: {e}")
    else:
        print(f"API 设置文件不存在: {api_key_file}")

if __name__ == "__main__":
    main()
