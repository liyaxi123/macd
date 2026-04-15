# 股票MA60浮动率筛选工具

## 功能介绍

本工具用于筛选最近两个月日线级别MA60浮动小于0.07的股票。

## 依赖安装

1. 确保已安装Python 3.6+
2. 安装依赖包：

```bash
pip install -r requirements.txt
```

## 使用方法

1. **获取Tushare API Token**：
   - 注册并登录 [Tushare Pro](https://tushare.pro/)
   - 进入个人中心获取API Token

2. **配置API Token**：
   - 打开 `stock_filter.py` 文件
   - 将 `TS_TOKEN` 变量的值替换为你的API Token

3. **运行脚本**：

```bash
python stock_filter.py
```

## 输出结果

- 控制台会显示筛选结果
- 结果会保存到 `ma60_volatility_filter_result.csv` 文件中

## 技术说明

- **MA60**：60日均线
- **浮动率计算**：(最近60天MA60最大值 - 最近60天MA60最小值) / 最近60天MA60最小值
- **筛选条件**：浮动率 < 0.07

## 注意事项

- Tushare Pro有API调用次数限制，免费用户可能需要分批运行
- 网络不稳定时可能会出现数据获取失败的情况
- 建议在非交易时间运行，避免API调用高峰期

## 示例结果

| 股票代码   | MA60浮动率 |
|------------|------------|
| 600000.SH  | 0.0321     |
| 000001.SZ  | 0.0456     |
| ...        | ...        |