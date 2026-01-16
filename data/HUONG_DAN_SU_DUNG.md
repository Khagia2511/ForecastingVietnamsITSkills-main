# Hướng Dẫn Crawl Dữ Liệu và Train Model Dự Báo Việc Làm IT

## Mục Lục
1. [Tổng Quan Dự Án](#1-tổng-quan-dự-án)
2. [Cài Đặt Môi Trường](#2-cài-đặt-môi-trường)
3. [Quy Trình Crawl Dữ Liệu](#3-quy-trình-crawl-dữ-liệu)
4. [Chuẩn Hóa Dữ Liệu](#4-chuẩn-hóa-dữ-liệu)
5. [Train Model Dự Báo](#5-train-model-dự-báo)
6. [Chạy Web Application](#6-chạy-web-application)
7. [Giải Thích Các Model](#7-giải-thích-các-model)

---

## 1. Tổng Quan Dự Án

### Mục tiêu
- Thu thập dữ liệu việc làm IT từ các trang tuyển dụng Việt Nam
- Phân tích xu hướng kỹ năng, công nghệ được yêu cầu
- Dự báo xu hướng việc làm và mức lương trong tương lai

### Cấu trúc thư mục
```
project/
├── crawler/                    # Các script crawl dữ liệu
│   ├── vietnamworks_crawler.py
│   ├── careerviet_fast.py
│   ├── topcv_crawler.py
│   └── vlance_crawler.py
├── db/                         # Database SQLite
│   ├── vietnamworks/it_jobs.db
│   ├── careerviet/it_jobs.db
│   ├── topcv/it_jobs.db
│   ├── vlance/it_jobs.db
│   └── all_jobs_normalized.db  # DB đã chuẩn hóa
├── tools/                      # Công cụ xử lý dữ liệu
│   └── normalize_v2.py
├── models/                     # Model ML
│   ├── job_trend_predictor.py
│   └── outputs/
│       └── predictions.json
├── web/                        # Web application
│   ├── app.py
│   └── templates/index.html
└── venv/                       # Virtual environment
```

### Nguồn dữ liệu
| Nguồn | Loại | Số lượng (ước tính) |
|-------|------|---------------------|
| Vietnamworks | Tuyển dụng | ~1,500 jobs |
| Careerviet | Tuyển dụng | ~1,500 jobs |
| TopCV | Tuyển dụng | ~4,000 jobs |
| VLance | Freelance | ~20,000 jobs (sau filter) |

---

## 2. Cài Đặt Môi Trường

### Bước 1: Tạo Virtual Environment
```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### Bước 2: Cài đặt thư viện
```bash
pip install -r requirements.txt
```

Các thư viện chính:
- `selenium` - Crawl web động (JavaScript)
- `requests` + `beautifulsoup4` - Crawl web tĩnh
- `pandas` - Xử lý dữ liệu
- `prophet` - Dự báo time series
- `scikit-learn` - Machine Learning
- `flask` - Web framework

---

## 3. Quy Trình Crawl Dữ Liệu

### 3.1. Crawl Vietnamworks (Selenium)

Vietnamworks sử dụng JavaScript render, cần dùng Selenium:

```bash
python crawler/vietnamworks_crawler.py
```

**Cách hoạt động:**
1. Mở trình duyệt Chrome headless
2. Truy cập trang danh sách việc làm IT
3. Scroll để load thêm jobs
4. Parse HTML lấy thông tin: Title, Company, Salary, Location, Tags
5. Lưu vào SQLite database

**Lưu ý:**
- Cần cài Chrome và ChromeDriver
- Tốc độ chậm (~2-3 giây/trang) do phải chờ JavaScript render

### 3.2. Crawl Careerviet (Requests - Nhanh)

```bash
python crawler/careerviet_fast.py
```

**Cách hoạt động:**
1. Gửi HTTP request đến từng trang
2. Parse HTML với BeautifulSoup
3. Sử dụng ThreadPoolExecutor để crawl song song (15 workers)
4. Tốc độ: ~1,500 jobs trong 30 giây

### 3.3. Crawl TopCV

```bash
python crawler/topcv_crawler.py
```

### 3.4. Crawl VLance (Freelance)

```bash
python crawler/vlance_crawler.py
```

**Lưu ý với VLance:**
- Là platform freelance, không phải tuyển dụng truyền thống
- Nhiều jobs không phải IT (marketing, content, design...)
- Cần filter khi normalize

---

## 4. Chuẩn Hóa Dữ Liệu

### Tại sao cần chuẩn hóa?
- Mỗi nguồn có schema khác nhau
- Tên thành phố không thống nhất (HCM, Hồ Chí Minh, TPHCM...)
- Cần extract programming languages từ text
- Cần phân loại IT Role

### Chạy script chuẩn hóa
```bash
python tools/normalize_v2.py
```

### Các bước chuẩn hóa

#### 4.1. Chuẩn hóa thành phố
```python
CITY_MAPPING = {
    "Hồ Chí Minh": ["hồ chí minh", "hcm", "tphcm", "sài gòn"],
    "Hà Nội": ["hà nội", "ha noi", "hanoi"],
    "Đà Nẵng": ["đà nẵng", "da nang"],
    # ...
}
```

#### 4.2. Extract Programming Languages
```python
# Sử dụng regex để match chính xác
PROGRAMMING_LANGUAGES = {
    'Python': [r'\bpython\b'],
    'Java': [r'\bjava\b(?!script)'],  # Java nhưng không phải JavaScript
    'JavaScript': [r'\bjavascript\b', r'\bjs\b'],
    # ...
}
```

**Lưu ý quan trọng:**
- Phải match whole word để tránh sai (ví dụ: "R" trong "Sre" → sai)
- Java và JavaScript phải phân biệt rõ

#### 4.3. Phân loại IT Role
```python
ROLE_KEYWORDS = {
    "Backend Developer": ["backend", "back-end", "server-side"],
    "Frontend Developer": ["frontend", "front-end", "react", "vue"],
    "Mobile Developer": ["mobile", "ios", "android", "flutter"],
    "DevOps Engineer": ["devops", "sre", "infrastructure"],
    # ...
}
```

#### 4.4. Filter VLance (chỉ giữ IT jobs)
```python
# Keywords để xác định job IT
VLANCE_IT_KEYWORDS = ['python', 'java', 'developer', 'lập trình', ...]

# Keywords để loại bỏ
VLANCE_NON_IT_KEYWORDS = ['review', 'seeding', 'content', 'marketing', ...]
```

### Output
- File: `db/all_jobs_normalized.db`
- Schema thống nhất với các cột: JobID, Title, Company, City, ITRoleType, ProgrammingLanguages, Technologies, SalaryMin, SalaryMax, Source...

---

## 5. Train Model Dự Báo

### Chạy training
```bash
python models/job_trend_predictor.py
```

### 5.1. Prophet - Dự báo xu hướng

**Prophet là gì?**
- Thư viện của Facebook/Meta cho time series forecasting
- Phù hợp với dữ liệu có trend và seasonality
- Dễ sử dụng, không cần nhiều hyperparameter tuning

**Cách hoạt động:**
1. Group jobs theo tuần và IT Role
2. Tạo time series cho mỗi role
3. Train Prophet model
4. Dự báo 12 tuần tiếp theo

```python
from prophet import Prophet

# Chuẩn bị data
df = pd.DataFrame({
    'ds': dates,      # Ngày
    'y': job_counts   # Số lượng jobs
})

# Train
model = Prophet()
model.fit(df)

# Predict
future = model.make_future_dataframe(periods=12, freq='W')
forecast = model.predict(future)
```

**Output:**
- Dự báo số lượng jobs/tuần cho mỗi role
- Trend: tăng/giảm/ổn định
- Confidence interval (yhat_lower, yhat_upper)

### 5.2. Random Forest - Dự báo lương

**Random Forest là gì?**
- Ensemble learning method
- Kết hợp nhiều Decision Trees
- Robust với outliers và missing data

**Features sử dụng:**
- ITRoleType (encoded)
- City (encoded)
- Source (encoded)

**Target:**
- Salary trung bình (triệu VND/tháng)

```python
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder

# Encode categorical features
le_role = LabelEncoder()
X['ITRoleType_encoded'] = le_role.fit_transform(X['ITRoleType'])

# Train
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Evaluate
y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)
```

**Metrics:**
- MAE (Mean Absolute Error): Sai số trung bình (triệu VND)
- R² Score: Độ chính xác (0-1, càng cao càng tốt)

**Output:**
- Dự báo lương theo Role + City
- Feature importance (role quan trọng hơn city)

### 5.3. Output file
```
models/outputs/predictions.json
```

Cấu trúc:
```json
{
  "generated_at": "2026-01-14T...",
  "total_jobs_analyzed": 25133,
  "skill_demand": {
    "top_languages": [...],
    "top_technologies": [...]
  },
  "role_demand": [...],
  "trend_predictions": {...},
  "salary_predictions": {
    "metrics": {"mae": 11.15, "r2": 0.375},
    "predictions": [...]
  }
}
```

---

## 6. Chạy Web Application

### Start server
```bash
cd web
python app.py
```

### Truy cập
Mở browser: http://127.0.0.1:5000

### Các trang
1. **Dashboard** - Thống kê tổng quan
2. **ML Predictions** - Kết quả dự báo
3. **Dự báo** - Hot skills, career paths
4. **Việc làm** - Tìm kiếm jobs

---

## 7. Giải Thích Các Model

### 7.1. Tại sao chọn Prophet?

| Ưu điểm | Nhược điểm |
|---------|------------|
| Dễ sử dụng | Cần data theo thời gian |
| Xử lý tốt missing data | Không phù hợp data ngắn |
| Tự động detect seasonality | Chậm với data lớn |
| Interpretable | |

**Phù hợp cho dự án này vì:**
- Data có tính chất time series (jobs theo tuần)
- Cần dự báo trend tương lai
- Không cần quá chính xác, chỉ cần hướng đi

### 7.2. Tại sao chọn Random Forest?

| Ưu điểm | Nhược điểm |
|---------|------------|
| Robust với outliers | Không interpretable như Linear |
| Không cần feature scaling | Chậm với data rất lớn |
| Xử lý tốt categorical | Có thể overfit |
| Feature importance | |

**Phù hợp cho dự án này vì:**
- Salary data có nhiều outliers
- Features chủ yếu là categorical (Role, City)
- Cần biết feature nào quan trọng

### 7.3. Các model khác có thể thử

1. **ARIMA** - Time series truyền thống
2. **XGBoost** - Gradient boosting, thường tốt hơn RF
3. **Neural Network** - Nếu có nhiều data hơn
4. **Linear Regression** - Baseline đơn giản

---

## Troubleshooting

### Lỗi thường gặp

1. **ChromeDriver version mismatch**
   ```
   Cập nhật ChromeDriver phù hợp với Chrome version
   ```

2. **Timeout khi crawl**
   ```
   Tăng timeout hoặc thêm retry logic
   ```

3. **Memory error với Prophet**
   ```
   Giảm số lượng categories hoặc tăng RAM
   ```

4. **R language bị match sai**
   ```
   Sử dụng regex: r'\br\s+programming\b' thay vì r'\br\b'
   ```

---

## Tài Liệu Tham Khảo

- [Prophet Documentation](https://facebook.github.io/prophet/)
- [Scikit-learn User Guide](https://scikit-learn.org/stable/user_guide.html)
- [BeautifulSoup Documentation](https://www.crummy.com/software/BeautifulSoup/bs4/doc/)
- [Selenium with Python](https://selenium-python.readthedocs.io/)

---

*Cập nhật: Tháng 1/2026*
