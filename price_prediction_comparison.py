"""
农产品价格预测算法对比实验
包含：STL、Prophet、LSTM三种算法 + MAE/RMSE/MAPE评估指标
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
import warnings
warnings.filterwarnings('ignore')

# 导入STL（已有）
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.holtwinters import ExponentialSmoothing

# 尝试导入Prophet
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    print("[警告] Prophet未安装，使用模拟实现。运行: pip install prophet")

# 尝试导入TensorFlow用于LSTM
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    from tensorflow.keras.callbacks import EarlyStopping
    TF_AVAILABLE = True
    # 设置TensorFlow日志级别
    tf.get_logger().setLevel('ERROR')
except ImportError:
    TF_AVAILABLE = False
    print("[警告] TensorFlow未安装，使用模拟实现。运行: pip install tensorflow")


@dataclass
class PredictionResult:
    """预测结果数据类"""
    predictions: List[float]
    method: str
    mae: Optional[float] = None
    rmse: Optional[float] = None
    mape: Optional[float] = None
    training_time: Optional[float] = None
    details: Optional[Dict] = None


class MetricsCalculator:
    """评估指标计算器"""
    
    @staticmethod
    def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """平均绝对误差 (Mean Absolute Error)"""
        return np.mean(np.abs(y_true - y_pred))
    
    @staticmethod
    def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """均方根误差 (Root Mean Square Error)"""
        return np.sqrt(np.mean((y_true - y_pred) ** 2))
    
    @staticmethod
    def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """平均绝对百分比误差 (Mean Absolute Percentage Error)"""
        # 避免除以0
        mask = y_true != 0
        return np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100
    
    @staticmethod
    def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
        """R²决定系数"""
        ss_res = np.sum((y_true - y_pred) ** 2)
        ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
        return 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
    
    @staticmethod
    def calculate_all(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
        """计算所有指标"""
        return {
            'MAE': MetricsCalculator.mae(y_true, y_pred),
            'RMSE': MetricsCalculator.rmse(y_true, y_pred),
            'MAPE': MetricsCalculator.mape(y_true, y_pred),
            'R²': MetricsCalculator.r2_score(y_true, y_pred)
        }


class STLAdvancedPredictor:
    """增强版STL预测器（已有算法优化）"""
    
    def __init__(self, seasonal_period: int = 7):
        self.seasonal_period = seasonal_period
        
    def predict(self, df: pd.DataFrame, periods: int = 5) -> np.ndarray:
        """STL预测主函数"""
        prices = df['价格'].values
        
        # 如果数据不足，使用简单预测
        if len(prices) < self.seasonal_period * 2:
            return self._simple_predict(prices, periods)
        
        # STL分解
        series = pd.Series(prices)
        stl = STL(series, period=self.seasonal_period, robust=True)
        result = stl.fit()
        
        # 趋势预测 - Holt-Winters
        trend = result.trend.dropna()
        if len(trend) >= 3:
            try:
                hw = ExponentialSmoothing(trend, trend='add', damped_trend=True).fit()
                trend_pred = hw.forecast(periods).values
            except:
                trend_pred = self._linear_extrapolate(trend.values, periods)
        else:
            trend_pred = self._linear_extrapolate(trend.values, periods)
        
        # 季节项周期性延拓
        seasonal = result.seasonal.values[-self.seasonal_period:]
        seasonal_pred = np.array([seasonal[i % self.seasonal_period] for i in range(periods)])
        
        # 残差均值回归
        resid_std = np.std(result.resid.dropna())
        resid_pred = np.random.normal(0, resid_std * 0.3, periods)
        
        # 重组
        forecast = trend_pred + seasonal_pred + resid_pred
        return np.maximum(forecast, 0.1)
    
    def _simple_predict(self, prices: np.ndarray, periods: int) -> np.ndarray:
        """简单预测（降级）"""
        last = prices[-1]
        trend = np.mean(np.diff(prices[-7:])) if len(prices) >= 7 else 0
        return np.array([max(last + trend * (i + 1), 0.1) for i in range(periods)])
    
    def _linear_extrapolate(self, values: np.ndarray, periods: int) -> np.ndarray:
        """线性外推"""
        if len(values) < 2:
            return np.array([values[-1]] * periods)
        slope = (values[-1] - values[0]) / (len(values) - 1)
        return np.array([values[-1] + slope * (i + 1) * 0.5 for i in range(periods)])


class ProphetPredictor:
    """Prophet预测器"""
    
    def __init__(self):
        self.model = None
        self.is_available = PROPHET_AVAILABLE
        
    def _get_holidays(self, year: int) -> pd.DataFrame:
        """定义中国农产品相关节假日（影响需求）"""
        holidays = pd.DataFrame({
            'holiday': [
                'spring_festival', 'spring_festival', 'spring_festival',
                'mid_autumn', 'mid_autumn',
                'national_day', 'national_day', 'national_day',
                'dragon_boat', 'dragon_boat',
                'labor_day', 'labor_day'
            ],
            'ds': pd.to_datetime([
                f'{year}-02-10', f'{year}-02-11', f'{year}-02-12',
                f'{year}-09-17', f'{year}-09-18',
                f'{year}-10-01', f'{year}-10-02', f'{year}-10-03',
                f'{year}-06-10', f'{year}-06-11',
                f'{year}-05-01', f'{year}-05-02'
            ]),
            'lower_window': -1,
            'upper_window': 1,
        })
        return holidays
    
    def predict(self, df: pd.DataFrame, periods: int = 5) -> np.ndarray:
        """Prophet预测"""
        if not self.is_available:
            # 模拟Prophet行为
            return self._mock_predict(df, periods)
        
        # 准备数据
        prophet_df = df.rename(columns={'日期': 'ds', '价格': 'y'})
        
        # 获取年份
        year = pd.to_datetime(prophet_df['ds']).dt.year.iloc[0]
        
        # 创建模型
        self.model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=False,
            seasonality_mode='multiplicative',
            changepoint_prior_scale=0.05,
            holidays=self._get_holidays(year)
        )
        
        # 添加月度季节性
        self.model.add_seasonality(
            name='monthly',
            period=30.5,
            fourier_order=5
        )
        
        # 训练
        self.model.fit(prophet_df)
        
        # 预测
        future = self.model.make_future_dataframe(periods=periods)
        forecast = self.model.predict(future)
        
        # 返回未来periods天的预测
        return forecast['yhat'].tail(periods).values
    
    def _mock_predict(self, df: pd.DataFrame, periods: int) -> np.ndarray:
        """Prophet模拟（未安装时）"""
        prices = df['价格'].values
        trend = np.polyfit(range(len(prices)), prices, 1)
        predictions = []
        for i in range(periods):
            pred = trend[0] * (len(prices) + i) + trend[1]
            # 添加季节性波动
            seasonal = 0.1 * prices.mean() * np.sin(2 * np.pi * i / 7)
            predictions.append(max(pred + seasonal, 0.1))
        return np.array(predictions)


class LSTMPredictor:
    """LSTM深度学习预测器"""
    
    def __init__(self, sequence_length: int = 14, epochs: int = 50):
        self.sequence_length = sequence_length
        self.epochs = epochs
        self.model = None
        self.scaler_params = None
        self.is_available = TF_AVAILABLE
        
    def _normalize(self, data: np.ndarray) -> np.ndarray:
        """Min-Max归一化"""
        self.scaler_params = {
            'min': np.min(data),
            'max': np.max(data)
        }
        return (data - self.scaler_params['min']) / (self.scaler_params['max'] - self.scaler_params['min'])
    
    def _denormalize(self, data: np.ndarray) -> np.ndarray:
        """反归一化"""
        return data * (self.scaler_params['max'] - self.scaler_params['min']) + self.scaler_params['min']
    
    def _create_sequences(self, data: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """创建时间序列样本"""
        X, y = [], []
        for i in range(len(data) - self.sequence_length):
            X.append(data[i:(i + self.sequence_length)])
            y.append(data[i + self.sequence_length])
        return np.array(X), np.array(y)
    
    def _build_model(self) -> Sequential:
        """构建LSTM模型"""
        model = Sequential([
            LSTM(64, return_sequences=True, input_shape=(self.sequence_length, 1)),
            Dropout(0.2),
            LSTM(32, return_sequences=False),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1)
        ])
        model.compile(optimizer='adam', loss='mse')
        return model
    
    def predict(self, df: pd.DataFrame, periods: int = 5) -> np.ndarray:
        """LSTM预测"""
        if not self.is_available or len(df) < self.sequence_length + 5:
            # 模拟LSTM行为
            return self._mock_predict(df, periods)
        
        prices = df['价格'].values
        
        # 数据归一化
        normalized = self._normalize(prices)
        
        # 创建序列
        X, y = self._create_sequences(normalized)
        X = X.reshape((X.shape[0], X.shape[1], 1))
        
        # 划分训练集（80%训练，20%验证）
        split = int(0.8 * len(X))
        X_train, X_val = X[:split], X[split:]
        y_train, y_val = y[:split], y[split:]
        
        # 构建和训练模型
        self.model = self._build_model()
        early_stop = EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
        
        self.model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            epochs=self.epochs,
            batch_size=8,
            callbacks=[early_stop],
            verbose=0
        )
        
        # 多步预测
        predictions = []
        current_sequence = normalized[-self.sequence_length:].copy()
        
        for _ in range(periods):
            # 预测下一步
            X_pred = current_sequence.reshape((1, self.sequence_length, 1))
            pred = self.model.predict(X_pred, verbose=0)[0][0]
            predictions.append(pred)
            
            # 滑动窗口更新
            current_sequence = np.append(current_sequence[1:], pred)
        
        # 反归一化
        predictions = self._denormalize(np.array(predictions))
        return np.maximum(predictions, 0.1)
    
    def _mock_predict(self, df: pd.DataFrame, periods: int) -> np.ndarray:
        """LSTM模拟（未安装或数据不足时）"""
        prices = df['价格'].values
        
        # 使用指数加权移动平均模拟深度学习效果
        alpha = 0.3
        ewma = prices[0]
        for p in prices[1:]:
            ewma = alpha * p + (1 - alpha) * ewma
        
        # 基于最近趋势预测
        recent_trend = np.mean(np.diff(prices[-7:])) if len(prices) >= 7 else 0
        predictions = []
        for i in range(periods):
            pred = ewma + recent_trend * (i + 1)
            predictions.append(max(pred, 0.1))
        
        return np.array(predictions)


class PredictionComparisonExperiment:
    """预测算法对比实验框架"""
    
    def __init__(self):
        self.models = {
            'STL': STLAdvancedPredictor(seasonal_period=7),
            'Prophet': ProphetPredictor(),
            'LSTM': LSTMPredictor(sequence_length=14)
        }
        self.metrics_calc = MetricsCalculator()
        
    def run_experiment(self, df: pd.DataFrame, test_days: int = 5) -> Dict:
        """
        运行对比实验
        
        Args:
            df: 包含'日期'和'价格'的DataFrame
            test_days: 用于测试的最后几天
            
        Returns:
            包含各模型预测结果和评估指标的字典
        """
        # 划分训练集和测试集
        train_df = df[:-test_days].copy()
        test_df = df[-test_days:].copy()
        y_true = test_df['价格'].values
        
        results = {}
        all_predictions = {}
        
        print("=" * 60)
        print("Agricultural Price Prediction Comparison")
        print("=" * 60)
        print(f"Train: {len(train_df)} days | Test: {test_days} days")
        print(f"Price range: {df['价格'].min():.2f} ~ {df['价格'].max():.2f}")
        print("-" * 60)
        
        for name, model in self.models.items():
            print(f"\nRunning {name} model...")
            
            try:
                import time
                start_time = time.time()
                
                # 训练并预测
                predictions = model.predict(train_df, periods=test_days)
                training_time = time.time() - start_time
                
                # 计算指标
                metrics = self.metrics_calc.calculate_all(y_true, predictions)
                
                # 创建结果对象
                result = PredictionResult(
                    predictions=predictions.tolist(),
                    method=name,
                    mae=metrics['MAE'],
                    rmse=metrics['RMSE'],
                    mape=metrics['MAPE'],
                    training_time=training_time,
                    details={
                        'R2': metrics['R²'],
                        'availability': getattr(model, 'is_available', True)
                    }
                )
                
                results[name] = result
                all_predictions[name] = predictions
                
                # 打印结果
                status = "OK" if result.details.get('availability', True) else "MOCK"
                print(f"  [{status}] MAE: {result.mae:.4f} | RMSE: {result.rmse:.4f} | MAPE: {result.mape:.2f}% | Time: {training_time:.3f}s")
                
            except Exception as e:
                print(f"  [ERROR] {e}")
                results[name] = None
        
        # 确定最优模型
        valid_results = {k: v for k, v in results.items() if v is not None}
        if valid_results:
            best_model = min(valid_results.items(), key=lambda x: x[1].mae)
            print(f"\n{'='*60}")
            print(f"Best Model: {best_model[0]} (MAE={best_model[1].mae:.4f})")
            print(f"{'='*60}")
        
        return {
            'results': results,
            'predictions': all_predictions,
            'y_true': y_true,
            'train_df': train_df,
            'test_df': test_df
        }
    
    def generate_comparison_table(self, experiment_result: Dict) -> pd.DataFrame:
        """生成对比表格"""
        rows = []
        for name, result in experiment_result['results'].items():
            if result is not None:
                rows.append({
                    '模型': name,
                    'MAE': f"{result.mae:.4f}",
                    'RMSE': f"{result.rmse:.4f}",
                    'MAPE(%)': f"{result.mape:.2f}",
                    'R²': f"{result.details.get('R2', 0):.4f}",
                    '训练时间(s)': f"{result.training_time:.3f}",
                    'Status': 'OK' if result.details.get('availability', True) else 'Mock'
                })
        
        return pd.DataFrame(rows)


def generate_mock_data(product: str, days: int = 60) -> pd.DataFrame:
    """生成模拟农产品价格数据（用于测试）"""
    base_price = {"徐闻菠萝 🍍": 3.0, "茂名荔枝 🍒": 20.0, "新会陈皮 🍊": 150.0}.get(product, 10.0)
    
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    prices = []
    
    for i in range(days):
        # 趋势
        trend = 0.02 * i
        # 季节性（周周期+月周期）
        weekly = 0.3 * np.sin(2 * np.pi * i / 7)
        monthly = 0.5 * np.sin(2 * np.pi * i / 30)
        # 噪声
        noise = np.random.normal(0, 0.15)
        # 节假日效应（模拟）
        holiday_effect = 0.5 if i % 30 < 3 else 0
        
        price = base_price + trend + weekly + monthly + noise + holiday_effect
        prices.append(max(price, base_price * 0.5))
    
    return pd.DataFrame({
        '日期': dates,
        '价格': prices
    })


def plot_comparison(experiment_result: Dict, save_path: str = None):
    """绘制对比图（使用Plotly）"""
    try:
        import plotly.graph_objects as go
        from plotly.subplots import make_subplots
        
        train_df = experiment_result['train_df']
        test_df = experiment_result['test_df']
        y_true = experiment_result['y_true']
        
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('预测结果对比', '误差分析'),
            vertical_spacing=0.15,
            row_heights=[0.7, 0.3]
        )
        
        colors = {'STL': '#1976d2', 'Prophet': '#388e3c', 'LSTM': '#d32f2f', '真实值': '#f57c00'}
        
        # 历史数据
        fig.add_trace(go.Scatter(
            x=train_df['日期'], y=train_df['价格'],
            name='历史数据', line=dict(color='gray', width=1),
            mode='lines', legendgroup='history'
        ), row=1, col=1)
        
        # 真实值
        fig.add_trace(go.Scatter(
            x=test_df['日期'], y=y_true,
            name='真实值', line=dict(color=colors['真实值'], width=3),
            mode='lines+markers', marker=dict(size=8)
        ), row=1, col=1)
        
        # 各模型预测
        for name, preds in experiment_result['predictions'].items():
            fig.add_trace(go.Scatter(
                x=test_df['日期'], y=preds,
                name=f'{name}预测', line=dict(color=colors.get(name, 'blue'), width=2, dash='dash'),
                mode='lines+markers', marker=dict(size=6)
            ), row=1, col=1)
            
            # 误差
            errors = np.array(preds) - y_true
            fig.add_trace(go.Bar(
                x=test_df['日期'], y=errors,
                name=f'{name}误差', marker_color=colors.get(name, 'blue'),
                opacity=0.6, showlegend=False
            ), row=2, col=1)
        
        # 添加零线
        fig.add_hline(y=0, line_dash="dash", line_color="black", row=2, col=1)
        
        fig.update_layout(
            height=700,
            title_text="农产品价格预测算法对比实验结果",
            hovermode='x unified'
        )
        
        if save_path:
            fig.write_html(save_path)
            print(f"对比图已保存: {save_path}")
        
        return fig
        
    except ImportError:
        print("[提示] 安装plotly以生成可视化图表: pip install plotly")
        return None


# ==================== 演示运行 ====================
if __name__ == '__main__':
    print("\n" + "="*60)
    print("Agricultural Price Prediction Comparison")
    print("="*60)
    
    # 生成测试数据
    print("\n[1] Generating mock data...")
    df = generate_mock_data("XuWen Pineapple", days=60)
    print(f"  Data points: {len(df)} days")
    print(f"  Mean price: {df['价格'].mean():.2f}")
    print(f"  Price std: {df['价格'].std():.2f}")
    
    # 运行对比实验
    print("\n[2] Running comparison experiment...")
    experiment = PredictionComparisonExperiment()
    result = experiment.run_experiment(df, test_days=5)
    
    # 生成对比表格
    print("\n[3] Generating comparison table...")
    comparison_table = experiment.generate_comparison_table(result)
    
    # 保存结果
    print("\n[4] Saving results...")
    comparison_table.to_csv('prediction_comparison_results.csv', index=False, encoding='utf-8-sig')
    print("  Saved: prediction_comparison_results.csv")
    
    # 生成可视化
    print("\n[5] Generating visualization...")
    fig = plot_comparison(result, save_path='prediction_comparison.html')
    
    print("\n" + "="*60)
    print("Experiment completed!")
    print("="*60)
