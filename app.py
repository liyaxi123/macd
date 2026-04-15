from flask import Flask, request, jsonify
import pandas as pd
from datetime import datetime, timedelta
import time
import tushare as ts
from concurrent.futures import ThreadPoolExecutor, as_completed

app = Flask(__name__)

# 日志完全关闭
def print_both(message):
    pass

# Tushare
TS_TOKEN = '2a941f2bbc6bd058ebb2df7797639b8e11ae54e'
pro = ts.pro_api()

# 智能限流（防止接口被封）
_last_call = 0
def throttle():
    global _last_call
    now = time.time()
    wait = 0.12 - (now - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.time()

# 根据 months 获取真实交易日
def get_trade_days_by_months(months):
    trade_days = int(months * 30)
    end_date = datetime.now().strftime('%Y%m%d')
    start_cal = (datetime.strptime(end_date, '%Y%m%d') - timedelta(days=trade_days + 150)).strftime('%Y%m%d')
    
    df_cal = pro.trade_cal(exchange='', is_open='1', start_date=start_cal, end_date=end_date)
    trade_list = sorted(df_cal['cal_date'].tolist())
    
    end_day = trade_list[-1]
    start_day = trade_list[-(trade_days + 1)]
    fetch_start = trade_list[-(trade_days + 70)]
    return fetch_start, start_day, end_day

# 获取全量A股
def get_stock_list():
    try:
        df1 = pro.stock_basic(exchange='SSE', fields='ts_code,symbol,name,list_date')
        df2 = pro.stock_basic(exchange='SZSE', fields='ts_code,symbol,name,list_date')
        df = pd.concat([df1, df2], ignore_index=True)
        df = df[~df['name'].str.contains('ST')]
        df = df[df['ts_code'].str.match(r'^\d{6}\.(SH|SZ)$')]
        return df.to_dict('records')
    except:
        return []

# K线
def get_kline(ts_code, s, e):
    throttle()
    try:
        df = pro.daily(ts_code=ts_code, start_date=s, end_date=e)
        if df.empty:
            return None
        df = df.sort_values('trade_date').reset_index(drop=True)
        return df.to_dict('records')
    except:
        return None

# 查找交易日位置
def find_idx(kline_data, target):
    for i in reversed(range(len(kline_data))):
        if kline_data[i]['trade_date'] <= target:
            return i
    return None

# 单只股票计算
def process_one(stock, fetch_s, range_s, range_e, volatility):
    try:
        ts_code = stock['ts_code']
        name = stock['name']
        kdata = get_kline(ts_code, fetch_s, range_e)
        if not kdata:
            return None
        
        s_idx = find_idx(kdata, range_s)
        e_idx = find_idx(kdata, range_e)
        if s_idx is None or e_idx is None or s_idx < 60 or e_idx < 60:
            return None
        
        ma_s = sum([kdata[i]['close'] for i in range(s_idx-59, s_idx+1)]) / 60
        ma_e = sum([kdata[i]['close'] for i in range(e_idx-59, e_idx+1)]) / 60
        diff = ma_e - ma_s
        
        if abs(diff) > volatility:
            return None
        
        return {
            "stock_code": ts_code,
            "stock_name": name,
            "start_date": kdata[s_idx]['trade_date'],
            "end_date": kdata[e_idx]['trade_date'],
            "ma60_start": round(ma_s, 4),
            "ma60_end": round(ma_e, 4),
            "ma60_diff": round(diff, 4),
            "latest_price": round(kdata[-1]['close'], 2),
            "update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    except:
        return None

# 接口
@app.route('/api/stocks', methods=['GET'])
def stocks():
    try:
        months = request.args.get('months', 0.5, type=float)
        volatility = request.args.get('volatility', 0.07, type=float)
        
        fetch_s, range_s, range_e = get_trade_days_by_months(months)
        stock_list = get_stock_list()
        result = []
        
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = {executor.submit(process_one, s, fetch_s, range_s, range_e, volatility): s for s in stock_list}
            for fut in as_completed(futures):
                res = fut.result()
                if res:
                    result.append(res)
        
        return jsonify(result)
    except:
        return jsonify([])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, threaded=True)