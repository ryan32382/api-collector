#!/usr/bin/env python3
import time
import requests
import json
import psycopg2
from datetime import datetime
import os
import logging

# 创建logs目录
if not os.path.exists('logs'):
    os.makedirs('logs')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/collector.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# 数据库连接信息（从环境变量读取）
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', '192.168.1.2'),
    'port': int(os.environ.get('DB_PORT', 9918)),
    'database': os.environ.get('DB_NAME', 'test_db'),
    'user': os.environ.get('DB_USER', 'noney'),
    'password': os.environ.get('DB_PASSWORD', 'jiegede3')
}

# API基础URL（从环境变量读取）
API_BASE_URL = os.environ.get('API_BASE_URL', 'http://192.168.1.2:6688')

# 获取所有API接口列表
def get_api_list():
    try:
        response = requests.get(f'{API_BASE_URL}/all', timeout=10)
        if response.status_code == 200:
            data = response.json()
            return [route['path'][1:] for route in data.get('routes', [])]
        return []
    except Exception as e:
        logger.error(f"获取API列表失败: {e}")
        return []

# 采集单个API接口数据
def collect_api_data(platform):
    try:
        start_time = time.time()
        response = requests.get(f'{API_BASE_URL}/{platform}', timeout=20)
        end_time = time.time()
        response_time = int((end_time - start_time) * 1000)
        
        if response.status_code == 200:
            try:
                data = response.json()
            except json.JSONDecodeError:
                # 如果返回的不是JSON格式，存储原始内容
                data = {'raw': response.text}
            return {
                'platform': platform,
                'data': data,
                'status': response.status_code,
                'response_time': response_time
            }
        else:
            return {
                'platform': platform,
                'data': {'error': f'请求失败，状态码: {response.status_code}'},
                'status': response.status_code,
                'response_time': response_time
            }
    except Exception as e:
        return {
            'platform': platform,
            'data': {'error': str(e)},
            'status': 500,
            'response_time': 0
        }

# 存储采集数据到数据库
def store_data(data):
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        sql = """
        INSERT INTO api_collections (platform, collection_time, data, status, response_time)
        VALUES (%s, %s, %s, %s, %s)
        """
        
        cursor.execute(sql, (
            data['platform'],
            datetime.now(),
            json.dumps(data['data']),
            data['status'],
            data['response_time']
        ))
        
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"存储数据失败: {e}")
        return False

# 执行采集任务
def run_collection():
    logger.info(f"开始采集任务: {datetime.now()}")
    
    # 获取所有API接口
    platforms = get_api_list()
    logger.info(f"发现 {len(platforms)} 个API接口")
    
    # 采集每个接口的数据
    for platform in platforms:
        logger.info(f"采集 {platform}...")
        data = collect_api_data(platform)
        if store_data(data):
            logger.info(f"{platform} 采集成功")
        else:
            logger.error(f"{platform} 采集失败")
        # 避免请求过于频繁
        time.sleep(1)
    
    logger.info(f"采集任务完成: {datetime.now()}")

if __name__ == "__main__":
    # 立即执行一次采集
    run_collection()
    
    # 设置30分钟定时执行
    while True:
        logger.info("等待30分钟后执行下一次采集...")
        time.sleep(30 * 60)
        run_collection()
