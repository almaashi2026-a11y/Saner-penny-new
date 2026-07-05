# app.py - فلتر شامل لكل الأسهم الأمريكية (0.20$ - 10$)
import yfinance as yf
import pandas as pd
from flask import Flask, jsonify
import time

app = Flask(__name__)

# قائمة بجميع رموز الأسهم الأمريكية (أكثر من 7000 سهم)
# مصدرها من NASDAQ و NYSE
def get_all_us_stocks():
    # تحميل قائمة الأسهم من NASDAQ
    nasdaq = pd.read_csv('https://raw.githubusercontent.com/datasets/nasdaq-list/main/data/nasdaq-listed.csv')
    # تحميل قائمة الأسهم من NYSE
    nyse = pd.read_csv('https://raw.githubusercontent.com/datasets/nyse-list/main/data/nyse-listed.csv')
    
    # استخراج الرموز
    symbols = list(nasdaq['Symbol']) + list(nyse['Symbol'])
    # تنظيف الرموز (إزالة الأحرف غير المرغوب فيها)
    symbols = [s.replace('/', '-') for s in symbols if isinstance(s, str)]
    return symbols[:100]  # نبدأ بـ 100 سهم فقط للاختبار (عشان السرعة)

def scan_all_stocks():
    """مسح جميع الأسهم وتصفية المطابقين للشروط"""
    print("🔄 جارٍ مسح الأسهم...")
    symbols = get_all_us_stocks()
    results = []
    
    for i, symbol in enumerate(symbols):
        try:
            # تحميل بيانات السهم
            stock = yf.Ticker(symbol)
            hist = stock.history(period="90d")
            
            # التأكد من وجود بيانات كافية
            if len(hist) < 50:
                continue
                
            # حساب المؤشرات
            current_price = hist['Close'].iloc[-1]
            volume = hist['Volume'].iloc[-1]
            avg_volume = hist['Volume'].rolling(20).mean().iloc[-1]
            high_90d = hist['High'].max()
            low_90d = hist['Low'].min()
            
            # حساب نسبة التذبذب (ATR %)
            atr_percent = (high_90d - low_90d) / high_90d * 100
            
            # شروط الفلتر 🔥
            if (0.20 <= current_price <= 10 and  # نطاق السعر
                volume > avg_volume * 1.8 and      # تضاعف الحجم (دخول سيولة)
                current_price >= high_90d * 0.97 and # قريب من القمة
                atr_percent < 4):                  # تذبذب منخفض
                
                results.append({
                    'symbol': symbol,
                    'price': round(current_price, 2),
                    'volume_spike': round(volume / avg_volume, 1),
                    'near_high_percent': f"{round(current_price / high_90d * 100, 1)}%",
                    'atr': round(atr_percent, 2)
                })
                
            # تأخير بسيط عشان ما يعلق النظام
            if i % 10 == 0:
                print(f"✅ تم فحص {i+1}/{len(symbols)} سهم...")
            time.sleep(0.1)
            
        except Exception as e:
            continue
    
    # ترتيب النتائج حسب حجم التضاعف
    results.sort(key=lambda x: x['volume_spike'], reverse=True)
    return results

@app.route('/')
def home():
    """الصفحة الرئيسية - تعرض نتيجة الفلتر"""
    stocks = scan_all_stocks()
    return jsonify({
        "status": "🚀 فلتر الأسهم البيني يعمل!",
        "total_filtered": len(stocks),
        "stocks": stocks,
        "message": "✅ تم العثور على أسهم مطابقة للشروط"
    })

if __name__ == '__main__':
    print("🔥 جارٍ تشغيل فلتر الأسهم البيني...")
    app.run(host='0.0.0.0', port=10000)
