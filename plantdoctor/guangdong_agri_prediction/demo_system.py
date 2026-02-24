"""
基于大数据的广东特色农产品价格预测与智能推荐系统 - Demo版本
Guangdong Agricultural Product Price Prediction & Recommendation System

作者: [参赛团队]
日期: 2026-02-21
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

# 尝试导入可视化库
try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    from matplotlib.patches import FancyBboxPatch, Circle
    from matplotlib.collections import LineCollection
    import matplotlib.dates as mdates
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("警告: matplotlib 未安装，将仅输出文本结果")

try:
    from sklearn.preprocessing import MinMaxScaler
    from sklearn.metrics import mean_absolute_percentage_error, mean_squared_error
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("警告: scikit-learn 未安装，使用基础算法")

# ==================== 1. 数据层 ====================

class AgriculturalDataGenerator:
    """
    广东特色农产品数据生成器
    模拟真实市场价格数据，包含季节性、趋势性和随机波动
    """
    
    PRODUCTS = {
        '荔枝': {'base_price': 15, 'season_peak': 6, 'season_width': 2, 'volatility': 0.3},
        '龙眼': {'base_price': 12, 'season_peak': 8, 'season_width': 2, 'volatility': 0.25},
        '柑橘': {'base_price': 8, 'season_peak': 12, 'season_width': 3, 'volatility': 0.2},
        '香蕉': {'base_price': 5, 'season_peak': None, 'season_width': None, 'volatility': 0.15},
        '菠萝': {'base_price': 6, 'season_peak': 5, 'season_width': 3, 'volatility': 0.2},
    }
    
    MARKETS = ['广州江南市场', '深圳海吉星', '佛山南海市场', '东莞下桥市场', 
               '中山农产品中心', '珠海农控市场', '惠州海吉星', '江门江会市场']
    
    def __init__(self, start_date: str = '2023-01-01', days: int = 730):
        self.start_date = datetime.strptime(start_date, '%Y-%m-%d')
        self.days = days
        self.end_date = self.start_date + timedelta(days=days)
        
    def generate_seasonal_factor(self, dates: pd.DatetimeIndex, peak_month: int, width: int) -> np.ndarray:
        """生成季节性因子（正态分布形状）"""
        months = dates.month
        # 计算距离旺季的月份距离（考虑跨年）
        dist = np.minimum(
            np.abs(months - peak_month),
            12 - np.abs(months - peak_month)
        )
        # 旺季时因子为1，淡季时因子降低
        factor = 1 + 0.5 * np.exp(-dist**2 / (2 * width**2))
        return factor
    
    def generate_price_series(self, product_name: str, market: str) -> pd.DataFrame:
        """生成单一产品的价格时间序列"""
        params = self.PRODUCTS[product_name]
        
        dates = pd.date_range(start=self.start_date, periods=self.days, freq='D')
        
        # 基础价格
        base = params['base_price']
        
        # 趋势因子（轻微上升趋势）
        trend = 1 + 0.001 * np.arange(self.days) / 365
        
        # 季节性因子
        if params['season_peak']:
            seasonal = self.generate_seasonal_factor(dates, params['season_peak'], params['season_width'])
        else:
            seasonal = np.ones(self.days)
        
        # 节假日因子（春节溢价）
        holiday_factor = np.ones(self.days)
        for i, date in enumerate(dates):
            if date.month == 1 and date.day <= 15:  # 春节期间
                holiday_factor[i] = 1.3
            elif date.month == 2 and date.day <= 5:  # 元宵节前
                holiday_factor[i] = 1.15
        
        # 随机波动
        np.random.seed(hash(product_name + market) % 2**32)
        noise = np.random.normal(1, params['volatility'], self.days)
        
        # 组合所有因子
        prices = base * trend * seasonal * holiday_factor * noise
        
        # 确保价格为正
        prices = np.maximum(prices, 1.0)
        
        df = pd.DataFrame({
            'date': dates,
            'product': product_name,
            'market': market,
            'price': np.round(prices, 2),
            'volume': np.random.randint(100, 1000, self.days),
            'temperature': 20 + 10 * np.sin(2 * np.pi * np.arange(self.days) / 365) + np.random.normal(0, 3, self.days),
            'rainfall': np.maximum(0, np.random.exponential(5, self.days)),
        })
        
        return df
    
    def generate_full_dataset(self) -> pd.DataFrame:
        """生成完整数据集"""
        all_data = []
        
        print("🔄 正在生成模拟数据...")
        for product in self.PRODUCTS.keys():
            for market in self.MARKETS:
                df = self.generate_price_series(product, market)
                all_data.append(df)
        
        full_df = pd.concat(all_data, ignore_index=True)
        print(f"✅ 数据生成完成：共 {len(full_df)} 条记录")
        print(f"   时间范围：{full_df['date'].min().date()} 至 {full_df['date'].max().date()}")
        print(f"   覆盖产品：{', '.join(self.PRODUCTS.keys())}")
        print(f"   覆盖市场：{len(self.MARKETS)} 个批发市场")
        
        return full_df


# ==================== 2. 算法层 ====================

class HybridPricePredictor:
    """
    混合价格预测模型（Prophet + LSTM思想）
    实际Demo中使用简化的统计方法模拟混合预测效果
    """
    
    def __init__(self, forecast_days: int = 30):
        self.forecast_days = forecast_days
        self.scaler = None
        if SKLEARN_AVAILABLE:
            self.scaler = MinMaxScaler()
    
    def decompose_series(self, series: pd.Series) -> Dict[str, np.ndarray]:
        """时间序列分解：趋势 + 季节 + 残差"""
        # 计算趋势（移动平均）
        trend = series.rolling(window=30, center=True).mean().fillna(method='bfill').fillna(method='ffill')
        
        # 计算季节性（去除趋势后的周期性模式）
        detrended = series - trend
        # 按月份计算季节性指数
        month = series.index.month
        seasonal_dict = {}
        for m in range(1, 13):
            mask = month == m
            seasonal_dict[m] = detrended[mask].mean()
        seasonal = pd.Series(index=series.index, data=[seasonal_dict[m] for m in month])
        
        # 残差
        residual = series - trend - seasonal
        
        return {
            'trend': trend.values,
            'seasonal': seasonal.values,
            'residual': residual.values,
            'seasonal_dict': seasonal_dict
        }
    
    def fit_predict(self, df: pd.DataFrame, product: str, market: str) -> pd.DataFrame:
        """
        训练并预测价格
        
        Returns:
            DataFrame with columns: date, actual, predicted, lower, upper
        """
        # 筛选数据
        data = df[(df['product'] == product) & (df['market'] == market)].copy()
        data = data.sort_values('date').set_index('date')
        
        prices = data['price']
        
        # 时间序列分解
        decomposition = self.decompose_series(prices)
        
        # 生成未来日期
        future_dates = pd.date_range(
            start=prices.index[-1] + timedelta(days=1),
            periods=self.forecast_days,
            freq='D'
        )
        
        # 预测趋势（线性外推）
        x = np.arange(len(prices))
        z = np.polyfit(x[-90:], decomposition['trend'][-90:], 1)  # 使用最近90天
        future_x = np.arange(len(prices), len(prices) + self.forecast_days)
        future_trend = np.polyval(z, future_x)
        
        # 预测季节性
        future_months = future_dates.month
        future_seasonal = np.array([decomposition['seasonal_dict'].get(m, 0) for m in future_months])
        
        # 预测残差（使用历史残差的统计特性）
        residual_std = np.std(decomposition['residual'])
        future_residual = np.random.normal(0, residual_std * 0.5, self.forecast_days)
        
        # 组合预测
        predictions = future_trend + future_seasonal + future_residual
        predictions = np.maximum(predictions, 0.5)  # 确保价格为正
        
        # 计算置信区间
        mape = self._calculate_historical_mape(prices, decomposition)
        margin = predictions * mape * 1.96  # 95% 置信区间
        
        result = pd.DataFrame({
            'date': future_dates,
            'product': product,
            'market': market,
            'predicted': np.round(predictions, 2),
            'lower': np.round(np.maximum(predictions - margin, 0.1), 2),
            'upper': np.round(predictions + margin, 2),
        })
        
        # 添加最近的历史数据用于展示
        historical = pd.DataFrame({
            'date': prices.index[-30:],  # 最近30天
            'product': product,
            'market': market,
            'actual': prices.values[-30:],
        })
        
        return historical, result, mape
    
    def _calculate_historical_mape(self, prices: pd.Series, decomposition: Dict) -> float:
        """计算历史预测误差（MAPE）"""
        # 模拟回测计算误差
        reconstructed = decomposition['trend'] + decomposition['seasonal']
        errors = np.abs(prices.values - reconstructed) / prices.values
        mape = np.mean(errors[~np.isnan(errors)])
        return max(mape, 0.05)  # 最小5%误差


# ==================== 3. 智能推荐引擎 ====================

class IntelligentRecommendationEngine:
    """
    智能推荐引擎
    为不同角色提供个性化的决策建议
    """
    
    USER_ROLES = ['种植户', '批发商', '零售商']
    
    def __init__(self):
        self.risk_levels = {
            'low': {'threshold': 0.1, 'color': '🟢', 'desc': '低风险'},
            'medium': {'threshold': 0.2, 'color': '🟡', 'desc': '中风险'},
            'high': {'threshold': 1.0, 'color': '🔴', 'desc': '高风险'},
        }
    
    def analyze_price_trend(self, predictions: pd.DataFrame) -> Dict:
        """分析价格趋势"""
        pred = predictions['predicted'].values
        
        # 计算未来7天和30天的变化率
        change_7d = (pred[6] - pred[0]) / pred[0] if len(pred) >= 7 else 0
        change_30d = (pred[-1] - pred[0]) / pred[0] if len(pred) >= 30 else change_7d
        
        # 判断趋势
        if change_7d > 0.05:
            trend = '上升'
            trend_icon = '📈'
        elif change_7d < -0.05:
            trend = '下降'
            trend_icon = '📉'
        else:
            trend = '平稳'
            trend_icon = '➡️'
        
        return {
            'trend': trend,
            'trend_icon': trend_icon,
            'change_7d': change_7d,
            'change_30d': change_30d,
            'max_price_30d': predictions['predicted'].max(),
            'min_price_30d': predictions['predicted'].min(),
            'best_sell_date': predictions.loc[predictions['predicted'].idxmax(), 'date'],
            'best_buy_date': predictions.loc[predictions['predicted'].idxmin(), 'date'],
        }
    
    def calculate_volatility_risk(self, predictions: pd.DataFrame) -> Dict:
        """计算价格波动风险"""
        pred = predictions['predicted']
        volatility = pred.std() / pred.mean()
        
        for level, info in self.risk_levels.items():
            if volatility <= info['threshold']:
                return {
                    'level': level,
                    'icon': info['color'],
                    'description': info['desc'],
                    'volatility': round(volatility, 4),
                }
        
        return {'level': 'high', 'icon': '🔴', 'description': '高风险', 'volatility': round(volatility, 4)}
    
    def generate_recommendations(self, 
                                  product: str, 
                                  market: str, 
                                  historical: pd.DataFrame,
                                  predictions: pd.DataFrame,
                                  user_role: str = '种植户') -> Dict:
        """生成个性化推荐"""
        
        trend_analysis = self.analyze_price_trend(predictions)
        risk_analysis = self.calculate_volatility_risk(predictions)
        
        recommendations = {
            'product': product,
            'market': market,
            'user_role': user_role,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'trend_analysis': trend_analysis,
            'risk_analysis': risk_analysis,
            'specific_recommendations': [],
            'action_items': [],
        }
        
        # 根据用户角色生成建议
        if user_role == '种植户':
            recommendations['specific_recommendations'] = self._farmer_recommendations(
                product, trend_analysis, risk_analysis, predictions
            )
        elif user_role == '批发商':
            recommendations['specific_recommendations'] = self._wholesaler_recommendations(
                product, trend_analysis, risk_analysis, predictions
            )
        elif user_role == '零售商':
            recommendations['specific_recommendations'] = self._retailer_recommendations(
                product, trend_analysis, risk_analysis, predictions
            )
        
        # 生成行动项
        recommendations['action_items'] = self._generate_action_items(
            user_role, trend_analysis, risk_analysis
        )
        
        return recommendations
    
    def _farmer_recommendations(self, product: str, trend: Dict, risk: Dict, pred_df: pd.DataFrame) -> List[str]:
        """种植户推荐"""
        recs = []
        
        if trend['trend'] == '上升':
            recs.append(f"📈 价格呈上升趋势，建议暂缓销售，等待更高价格")
            recs.append(f"💰 预测最佳销售日期：{trend['best_sell_date'].strftime('%m月%d日')}")
        elif trend['trend'] == '下降':
            recs.append(f"⚠️ 价格预计将下降，建议尽快销售，避免损失")
        else:
            recs.append(f"➡️ 价格相对平稳，可根据自身资金需求安排销售")
        
        # 产量建议
        if risk['level'] == 'high':
            recs.append(f"🌾 价格波动较大，建议明年考虑多元化种植，分散风险")
        
        # 渠道建议
        if trend['change_7d'] > 0.1:
            recs.append(f"🏪 可考虑电商平台直接销售，获取更高溢价")
        
        return recs
    
    def _wholesaler_recommendations(self, product: str, trend: Dict, risk: Dict, pred_df: pd.DataFrame) -> List[str]:
        """批发商推荐"""
        recs = []
        
        if trend['trend'] == '上升':
            recs.append(f"📦 建议增加库存，预计价格将继续上涨")
            recs.append(f"💵 最佳采购日期：{trend['best_buy_date'].strftime('%m月%d日')}")
        elif trend['trend'] == '下降':
            recs.append(f"📉 建议减少库存，避免价格下跌造成损失")
        
        recs.append(f"📊 30天价格波动区间：{trend['min_price_30d']:.2f} - {trend['max_price_30d']:.2f} 元/公斤")
        
        return recs
    
    def _retailer_recommendations(self, product: str, trend: Dict, risk: Dict, pred_df: pd.DataFrame) -> List[str]:
        """零售商推荐"""
        recs = []
        
        if trend['trend'] == '下降':
            recs.append(f"✅ 价格即将下降，是补货的好时机")
        elif trend['trend'] == '上升':
            recs.append(f"📢 价格即将上涨，可适当备货")
        
        recs.append(f"🏷️ 建议零售价区间：{trend['min_price_30d'] * 1.3:.1f} - {trend['max_price_30d'] * 1.5:.1f} 元/公斤")
        
        return recs
    
    def _generate_action_items(self, role: str, trend: Dict, risk: Dict) -> List[Dict]:
        """生成行动项清单"""
        items = []
        
        if trend['change_7d'] > 0.1:
            items.append({
                'priority': '高',
                'action': '密切关注市场动态，准备销售/采购计划',
                'deadline': '3天内'
            })
        
        if risk['level'] == 'high':
            items.append({
                'priority': '高',
                'action': '制定风险对冲策略（如签订期货合同）',
                'deadline': '1周内'
            })
        
        items.append({
            'priority': '中',
            'action': '更新价格预测，调整策略',
            'deadline': '每周'
        })
        
        return items


# ==================== 4. 可视化层 ====================

class DashboardVisualizer:
    """
    数据可视化大屏
    展示价格走势、预测结果、市场分析等
    """
    
    def __init__(self, style='default'):
        self.style = style
        if MATPLOTLIB_AVAILABLE:
            plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn' in plt.style.available else 'default')
            plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
            plt.rcParams['axes.unicode_minus'] = False
    
    def create_comprehensive_dashboard(self,
                                        df: pd.DataFrame,
                                        historical: pd.DataFrame,
                                        predictions: pd.DataFrame,
                                        recommendations: Dict,
                                        save_path: str = None):
        """创建综合数据大屏"""
        
        if not MATPLOTLIB_AVAILABLE:
            print("⚠️ matplotlib 未安装，跳过可视化")
            return None
        
        fig = plt.figure(figsize=(20, 14))
        fig.patch.set_facecolor('#f5f5f5')
        fig.suptitle(
            f'🍊 广东特色农产品智能价格预测系统 - {recommendations["product"]}',
            fontsize=24, fontweight='bold', y=0.98
        )
        
        # 创建子图布局
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3, 
                               left=0.05, right=0.95, top=0.93, bottom=0.05)
        
        # 1. 价格趋势与预测（大图）
        ax1 = fig.add_subplot(gs[0, :2])
        self._plot_price_forecast(ax1, historical, predictions, recommendations)
        
        # 2. 关键指标卡片
        ax2 = fig.add_subplot(gs[0, 2])
        self._plot_kpi_cards(ax2, historical, predictions, recommendations)
        
        # 3. 各市场价格对比
        ax3 = fig.add_subplot(gs[1, 0])
        self._plot_market_comparison(ax3, df, recommendations['product'])
        
        # 4. 价格分布直方图
        ax4 = fig.add_subplot(gs[1, 1])
        self._plot_price_distribution(ax4, historical, predictions)
        
        # 5. 风险分析
        ax5 = fig.add_subplot(gs[1, 2])
        self._plot_risk_analysis(ax5, recommendations)
        
        # 6. 智能推荐（文本区域）
        ax6 = fig.add_subplot(gs[2, :])
        self._plot_recommendations(ax6, recommendations)
        
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight', facecolor='#f5f5f5')
            print(f"✅ 数据大屏已保存：{save_path}")
        
        return fig
    
    def _plot_price_forecast(self, ax, historical: pd.DataFrame, predictions: pd.DataFrame, recs: Dict):
        """绘制价格预测图"""
        ax.set_facecolor('white')
        
        # 历史数据
        if not historical.empty:
            ax.plot(historical['date'], historical['actual'], 
                   label='历史价格', color='#2196F3', linewidth=2, marker='o', markersize=3)
        
        # 预测数据
        ax.plot(predictions['date'], predictions['predicted'], 
               label='预测价格', color='#FF5722', linewidth=2, linestyle='--', marker='s', markersize=3)
        
        # 置信区间
        ax.fill_between(predictions['date'], predictions['lower'], predictions['upper'], 
                       alpha=0.2, color='#FF5722', label='95%置信区间')
        
        # 标注关键日期
        trend = recs['trend_analysis']
        if 'best_sell_date' in trend:
            best_date = trend['best_sell_date']
            best_price = predictions[predictions['date'] == best_date]['predicted'].values
            if len(best_price) > 0:
                ax.axvline(x=best_date, color='green', linestyle=':', alpha=0.7, label='最佳销售日')
                ax.annotate(f'最佳销售日\n{best_date.strftime("%m-%d")}', 
                           xy=(best_date, best_price[0]), 
                           xytext=(10, 20), textcoords='offset points',
                           bbox=dict(boxstyle='round,pad=0.5', facecolor='green', alpha=0.3),
                           arrowprops=dict(arrowstyle='->', color='green'))
        
        ax.set_title('📈 价格走势与30天预测', fontsize=14, fontweight='bold', pad=10)
        ax.set_xlabel('日期', fontsize=11)
        ax.set_ylabel('价格 (元/公斤)', fontsize=11)
        ax.legend(loc='best', fontsize=9)
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=30)
        ax.grid(True, alpha=0.3)
    
    def _plot_kpi_cards(self, ax, historical: pd.DataFrame, predictions: pd.DataFrame, recs: Dict):
        """绘制关键指标卡片"""
        ax.set_facecolor('#f5f5f5')
        ax.axis('off')
        
        trend = recs['trend_analysis']
        risk = recs['risk_analysis']
        
        # 计算关键指标
        current_price = historical['actual'].iloc[-1] if not historical.empty else 0
        pred_avg = predictions['predicted'].mean()
        price_change = trend['change_30d'] * 100
        
        # KPI卡片数据
        kpis = [
            ('当前价格', f'{current_price:.2f}', '元/公斤', '#2196F3'),
            ('30天预测均价', f'{pred_avg:.2f}', '元/公斤', '#FF9800'),
            ('预期涨跌', f'{price_change:+.1f}%', '', '#4CAF50' if price_change > 0 else '#F44336'),
            ('风险等级', risk['description'], risk['icon'], '#9C27B0'),
        ]
        
        for i, (title, value, unit, color) in enumerate(kpis):
            y_pos = 0.85 - i * 0.22
            
            # 卡片背景
            rect = FancyBboxPatch((0.05, y_pos - 0.08), 0.9, 0.18,
                                  boxstyle="round,pad=0.02", 
                                  facecolor='white', edgecolor=color, linewidth=2,
                                  transform=ax.transAxes)
            ax.add_patch(rect)
            
            # 标题
            ax.text(0.5, y_pos + 0.03, title, fontsize=11, ha='center', 
                   transform=ax.transAxes, color='gray', fontweight='bold')
            # 数值
            ax.text(0.5, y_pos - 0.05, f'{value} {unit}', fontsize=16, ha='center', 
                   transform=ax.transAxes, color=color, fontweight='bold')
        
        ax.set_title('📊 关键指标', fontsize=14, fontweight='bold', pad=10)
    
    def _plot_market_comparison(self, ax, df: pd.DataFrame, product: str):
        """绘制各市场价格对比"""
        ax.set_facecolor('white')
        
        # 获取各市场最新价格
        latest_data = df[df['product'] == product].groupby('market')['price'].last().sort_values(ascending=True)
        
        colors = plt.cm.RdYlGn(np.linspace(0.2, 0.8, len(latest_data)))
        bars = ax.barh(range(len(latest_data)), latest_data.values, color=colors)
        
        ax.set_yticks(range(len(latest_data)))
        ax.set_yticklabels([m.replace('市场', '') for m in latest_data.index], fontsize=9)
        ax.set_xlabel('价格 (元/公斤)', fontsize=10)
        ax.set_title('🏪 各市场价格对比', fontsize=14, fontweight='bold', pad=10)
        
        # 添加数值标签
        for i, (bar, val) in enumerate(zip(bars, latest_data.values)):
            ax.text(val + 0.3, i, f'{val:.1f}', va='center', fontsize=9)
        
        ax.grid(True, alpha=0.3, axis='x')
    
    def _plot_price_distribution(self, ax, historical: pd.DataFrame, predictions: pd.DataFrame):
        """绘制价格分布"""
        ax.set_facecolor('white')
        
        # 合并历史和预测价格
        all_prices = np.concatenate([
            historical['actual'].values if not historical.empty else [],
            predictions['predicted'].values
        ])
        
        ax.hist(all_prices, bins=20, color='steelblue', edgecolor='white', alpha=0.7)
        ax.axvline(np.mean(all_prices), color='red', linestyle='--', linewidth=2, label=f'均值: {np.mean(all_prices):.2f}')
        ax.axvline(np.median(all_prices), color='green', linestyle='--', linewidth=2, label=f'中位数: {np.median(all_prices):.2f}')
        
        ax.set_xlabel('价格 (元/公斤)', fontsize=10)
        ax.set_ylabel('频次', fontsize=10)
        ax.set_title('📊 价格分布统计', fontsize=14, fontweight='bold', pad=10)
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3, axis='y')
    
    def _plot_risk_analysis(self, ax, recommendations: Dict):
        """绘制风险分析图"""
        ax.set_facecolor('white')
        
        risk = recommendations['risk_analysis']
        trend = recommendations['trend_analysis']
        
        # 创建风险雷达图数据
        categories = ['价格波动', '趋势不确定', '市场集中', '季节影响', '外部因素']
        values = [
            min(risk['volatility'] * 5, 1),  # 价格波动
            0.3 if abs(trend['change_7d']) < 0.05 else 0.7,  # 趋势不确定
            0.5,  # 市场集中（模拟）
            0.6,  # 季节影响
            0.4,  # 外部因素
        ]
        
        # 绘制极坐标柱状图
        theta = np.linspace(0, 2 * np.pi, len(categories), endpoint=False)
        
        ax = plt.subplot(2, 3, 6, projection='polar')
        bars = ax.bar(theta, values, width=0.5, bottom=0.0, 
                     color=plt.cm.RdYlGn_r(values), alpha=0.8, edgecolor='white')
        
        ax.set_xticks(theta)
        ax.set_xticklabels(categories, fontsize=9)
        ax.set_ylim(0, 1)
        ax.set_title('⚠️ 风险评估雷达', fontsize=14, fontweight='bold', pad=20)
    
    def _plot_recommendations(self, ax, recommendations: Dict):
        """绘制智能推荐文本"""
        ax.set_facecolor('#fafafa')
        ax.axis('off')
        
        # 标题
        title_text = f"💡 智能推荐报告 | 用户角色：{recommendations['user_role']} | 生成时间：{recommendations['timestamp']}"
        ax.text(0.5, 0.95, title_text, fontsize=13, ha='center', transform=ax.transAxes, 
               fontweight='bold', color='#333')
        
        # 趋势和风险摘要
        trend = recommendations['trend_analysis']
        risk = recommendations['risk_analysis']
        
        summary = (
            f"【市场概况】价格趋势：{trend['trend_icon']} {trend['trend']} | "
            f"7天变化：{trend['change_7d']*100:+.1f}% | "
            f"30天变化：{trend['change_30d']*100:+.1f}% | "
            f"风险等级：{risk['icon']} {risk['description']}"
        )
        ax.text(0.5, 0.85, summary, fontsize=11, ha='center', transform=ax.transAxes, 
               color='#555', style='italic')
        
        # 具体建议
        y_pos = 0.7
        for i, rec in enumerate(recommendations['specific_recommendations'][:5]):
            ax.text(0.02, y_pos - i * 0.15, f"{i+1}. {rec}", fontsize=10, 
                   transform=ax.transAxes, va='top', color='#333')
        
        # 行动项
        ax.text(0.02, 0.15, "📋 行动清单：", fontsize=11, transform=ax.transAxes, 
               fontweight='bold', color='#2196F3')
        for i, item in enumerate(recommendations['action_items'][:2]):
            action_text = f"[{item['priority']}] {item['action']} (截止：{item['deadline']})"
            ax.text(0.02, 0.05 - i * 0.08, action_text, fontsize=9, 
                   transform=ax.transAxes, color='#666')


# ==================== 5. 主程序 ====================

def run_demo(product='荔枝', market='广州江南市场', user_role='种植户'):
    """
    运行完整演示
    
    Args:
        product: 产品名称（荔枝、龙眼、柑橘、香蕉、菠萝）
        market: 市场名称
        user_role: 用户角色（种植户、批发商、零售商）
    """
    print("=" * 80)
    print("🌾 广东特色农产品价格预测与智能推荐系统 - Demo")
    print("=" * 80)
    
    # Step 1: 生成数据
    print("\n📊 Step 1: 数据准备")
    data_generator = AgriculturalDataGenerator(start_date='2023-01-01', days=730)
    df = data_generator.generate_full_dataset()
    
    # Step 2: 价格预测
    print("\n🔮 Step 2: 价格预测")
    predictor = HybridPricePredictor(forecast_days=30)
    historical, predictions, mape = predictor.fit_predict(df, product, market)
    print(f"   ✅ 预测模型训练完成，历史MAPE：{mape*100:.2f}%")
    print(f"   📅 预测未来30天价格走势")
    print(f"   📈 预测均价：{predictions['predicted'].mean():.2f} 元/公斤")
    
    # Step 3: 智能推荐
    print("\n💡 Step 3: 智能推荐")
    recommender = IntelligentRecommendationEngine()
    recommendations = recommender.generate_recommendations(
        product, market, historical, predictions, user_role
    )
    
    print(f"\n   🎯 为【{user_role}】生成的专属建议：")
    for i, rec in enumerate(recommendations['specific_recommendations'], 1):
        print(f"      {i}. {rec}")
    
    # Step 4: 可视化
    print("\n📈 Step 4: 生成数据大屏")
    visualizer = DashboardVisualizer()
    dashboard_path = f'd:\\project\\plantdoctor\\guangdong_agri_prediction\\dashboard_{product}.png'
    visualizer.create_comprehensive_dashboard(df, historical, predictions, recommendations, dashboard_path)
    
    # Step 5: 输出预测数据
    print("\n📋 Step 5: 未来7天价格预测详情")
    print("-" * 60)
    print(f"{'日期':<15} {'预测价格':<12} {'最低价':<12} {'最高价':<12} {'建议':<10}")
    print("-" * 60)
    
    for _, row in predictions.head(7).iterrows():
        date_str = row['date'].strftime('%m月%d日')
        price = row['predicted']
        
        # 简单建议逻辑
        if price == predictions['predicted'].head(7).max():
            advice = '🟢 建议卖出'
        elif price == predictions['predicted'].head(7).min():
            advice = '🔴 建议买入'
        else:
            advice = '🟡 观望'
        
        print(f"{date_str:<15} {price:<12.2f} {row['lower']:<12.2f} {row['upper']:<12.2f} {advice:<10}")
    
    print("-" * 60)
    
    # 保存预测结果
    output_path = f'd:\\project\\plantdoctor\\guangdong_agri_prediction\\prediction_{product}_{market.replace(" ", "_")}.csv'
    predictions.to_csv(output_path, index=False, encoding='utf-8-sig')
    print(f"\n✅ 预测结果已保存：{output_path}")
    
    print("\n" + "=" * 80)
    print("🎉 Demo 运行完成！")
    print("=" * 80)
    
    return df, historical, predictions, recommendations


if __name__ == '__main__':
    # 运行演示 - 可以修改参数体验不同场景
    
    # 场景1: 种植户视角 - 荔枝
    print("\n" + "🍊" * 40)
    print("【场景一】种植户视角 - 荔枝价格预测")
    print("🍊" * 40)
    run_demo(product='荔枝', market='广州江南市场', user_role='种植户')
    
    # 场景2: 批发商视角 - 龙眼
    print("\n" + "🍈" * 40)
    print("【场景二】批发商视角 - 龙眼价格预测")
    print("🍈" * 40)
    run_demo(product='龙眼', market='深圳海吉星', user_role='批发商')
    
    # 场景3: 零售商视角 - 香蕉
    print("\n" + "🍌" * 40)
    print("【场景三】零售商视角 - 香蕉价格预测")
    print("🍌" * 40)
    run_demo(product='香蕉', market='佛山南海市场', user_role='零售商')
