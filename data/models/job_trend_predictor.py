# File: models/job_trend_predictor.py
# Dự đoán xu hướng việc làm IT sử dụng Prophet + Random Forest
import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import json
import warnings
warnings.filterwarnings('ignore')

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, 'db', 'all_jobs_normalized.db')
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'models', 'outputs')

os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_data():
    """Load dữ liệu từ DB đã chuẩn hóa"""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM jobs", conn)
    conn.close()
    
    # Convert dates
    df['PostDate'] = pd.to_datetime(df['PostDate'], errors='coerce')
    df['ScrapeDate'] = pd.to_datetime(df['ScrapeDate'], errors='coerce')
    
    # Dùng PostDate nếu có, không thì dùng ScrapeDate
    df['Date'] = df['PostDate'].fillna(df['ScrapeDate'])
    df = df.dropna(subset=['Date'])
    
    print(f"Loaded {len(df)} jobs")
    print(f"Date range: {df['Date'].min()} to {df['Date'].max()}")
    return df

# ============================================================
# PHẦN 1: DỰ ĐOÁN TREND THEO SKILL/ROLE (Prophet)
# ============================================================
def prepare_trend_data(df, group_by='ITRoleType', min_count=50):
    """Chuẩn bị data cho Prophet - đếm tỷ lệ % job theo tuần (normalized)"""
    # Group by date và category
    df['Week'] = df['Date'].dt.to_period('W').dt.start_time
    
    # Tính tổng jobs mỗi tuần để normalize
    weekly_total = df.groupby('Week').size()
    
    # Lọc bỏ các tuần có quá ít data (< 10 jobs)
    valid_weeks = weekly_total[weekly_total >= 10].index
    df_filtered = df[df['Week'].isin(valid_weeks)]
    weekly_total = weekly_total[valid_weeks]
    
    print(f"  Using {len(valid_weeks)} weeks with sufficient data")
    
    trend_data = {}
    for category in df_filtered[group_by].unique():
        cat_df = df_filtered[df_filtered[group_by] == category]
        if len(cat_df) < min_count:
            continue
        
        # Đếm số job theo tuần
        weekly = cat_df.groupby('Week').size().reset_index()
        weekly.columns = ['ds', 'count']
        
        # Normalize: tính % của category trong tổng số jobs tuần đó
        weekly['y'] = weekly.apply(
            lambda row: (row['count'] / weekly_total[row['ds']] * 100) if row['ds'] in weekly_total.index else 0, 
            axis=1
        )
        weekly['ds'] = pd.to_datetime(weekly['ds'])
        weekly = weekly[['ds', 'y']]
        
        if len(weekly) >= 4:  # Cần ít nhất 4 data points
            trend_data[category] = weekly
    
    return trend_data

def predict_trend_simple(df, group_by='ITRoleType', min_count=30):
    """Dự đoán trend đơn giản: so sánh market share gần đây vs trước đó"""
    df['Week'] = df['Date'].dt.to_period('W').dt.start_time
    
    # Lấy các tuần có đủ data
    weekly_total = df.groupby('Week').size()
    valid_weeks = weekly_total[weekly_total >= 10].index.tolist()
    valid_weeks.sort()
    
    if len(valid_weeks) < 4:
        print("  Not enough weeks for trend analysis")
        return {}
    
    # Chia thành 2 giai đoạn: recent (50% cuối) vs earlier (50% đầu)
    mid_point = len(valid_weeks) // 2
    earlier_weeks = valid_weeks[:mid_point]
    recent_weeks = valid_weeks[mid_point:]
    
    df_earlier = df[df['Week'].isin(earlier_weeks)]
    df_recent = df[df['Week'].isin(recent_weeks)]
    
    predictions = {}
    
    for category in df[group_by].unique():
        cat_earlier = len(df_earlier[df_earlier[group_by] == category])
        cat_recent = len(df_recent[df_recent[group_by] == category])
        
        if cat_earlier + cat_recent < min_count:
            continue
        
        # Tính market share
        share_earlier = (cat_earlier / len(df_earlier) * 100) if len(df_earlier) > 0 else 0
        share_recent = (cat_recent / len(df_recent) * 100) if len(df_recent) > 0 else 0
        
        change_pp = share_recent - share_earlier
        
        if change_pp > 1:
            trend = "📈 Tăng mạnh"
        elif change_pp > 0.3:
            trend = "📈 Tăng nhẹ"
        elif change_pp < -1:
            trend = "📉 Giảm mạnh"
        elif change_pp < -0.3:
            trend = "📉 Giảm nhẹ"
        else:
            trend = "➡️ Ổn định"
        
        predictions[category] = {
            'earlier_market_share': round(share_earlier, 2),
            'recent_market_share': round(share_recent, 2),
            'change_pp': round(change_pp, 2),
            'trend': trend,
            'earlier_count': cat_earlier,
            'recent_count': cat_recent
        }
    
    return predictions


# ============================================================
# PHẦN 2: DỰ ĐOÁN SALARY (Random Forest + Feature Engineering)
# ============================================================

# Top skills để tạo features
TOP_LANGUAGES = ['Python', 'Java', 'JavaScript', 'C#', 'PHP', 'Go', 'TypeScript', 'C++', 'Ruby', 'Swift', 'Kotlin']
TOP_TECHNOLOGIES = ['React', 'Node.js', 'AWS', 'Docker', 'Kubernetes', 'Angular', 'Vue.js', 'Spring', '.NET', 'Django', 'MongoDB', 'PostgreSQL', 'Redis', 'Elasticsearch']

def prepare_salary_data(df):
    """Chuẩn bị data cho salary prediction - với outlier removal tốt hơn"""
    # Chỉ lấy jobs có salary
    salary_df = df[df['SalaryMin'].notna() & df['SalaryMax'].notna()].copy()
    salary_df['SalaryAvg'] = (salary_df['SalaryMin'] + salary_df['SalaryMax']) / 2
    
    # Loại bỏ outliers nghiêm ngặt hơn
    # - Salary < 3 triệu: không hợp lý cho IT
    # - Salary > 150 triệu: outliers cực đoan
    before_count = len(salary_df)
    salary_df = salary_df[(salary_df['SalaryAvg'] >= 3) & (salary_df['SalaryAvg'] <= 150)]
    
    # Loại bỏ thêm outliers bằng IQR method theo từng role
    cleaned_dfs = []
    for role in salary_df['ITRoleType'].unique():
        role_df = salary_df[salary_df['ITRoleType'] == role].copy()
        if len(role_df) >= 10:
            Q1 = role_df['SalaryAvg'].quantile(0.1)
            Q3 = role_df['SalaryAvg'].quantile(0.9)
            IQR = Q3 - Q1
            lower = Q1 - 1.5 * IQR
            upper = Q3 + 1.5 * IQR
            role_df = role_df[(role_df['SalaryAvg'] >= lower) & (role_df['SalaryAvg'] <= upper)]
        cleaned_dfs.append(role_df)
    
    salary_df = pd.concat(cleaned_dfs, ignore_index=True)
    
    print(f"Salary data: {len(salary_df)} jobs (removed {before_count - len(salary_df)} outliers)")
    print(f"  Salary range: {salary_df['SalaryAvg'].min():.1f} - {salary_df['SalaryAvg'].max():.1f} triệu")
    return salary_df

def extract_skill_features(row):
    """Trích xuất features từ skills và title"""
    features = {}
    
    # Programming languages
    langs = str(row.get('ProgrammingLanguages', '') or '')
    for lang in TOP_LANGUAGES:
        features[f'lang_{lang}'] = 1 if lang.lower() in langs.lower() else 0
    features['lang_count'] = sum(1 for lang in TOP_LANGUAGES if lang.lower() in langs.lower())
    
    # Technologies
    techs = str(row.get('Technologies', '') or '')
    for tech in TOP_TECHNOLOGIES:
        features[f'tech_{tech.replace(".", "_").replace(" ", "_")}'] = 1 if tech.lower() in techs.lower() else 0
    features['tech_count'] = sum(1 for tech in TOP_TECHNOLOGIES if tech.lower() in techs.lower())
    
    # Cloud/DevOps indicator (thường lương cao hơn)
    cloud_keywords = ['aws', 'azure', 'gcp', 'cloud', 'kubernetes', 'docker', 'devops', 'ci/cd']
    features['has_cloud_devops'] = 1 if any(kw in techs.lower() or kw in langs.lower() for kw in cloud_keywords) else 0
    
    # Experience level từ title (feature quan trọng!)
    title = str(row.get('Title', '') or '').lower()
    desc = str(row.get('Description', '') or '').lower()
    combined = title + ' ' + desc
    
    # Senior/Lead indicators
    senior_keywords = ['senior', 'sr.', 'sr ', 'lead', 'principal', 'staff', 'architect', 'manager', 'head of', 'director', 'chief', 'expert']
    features['is_senior'] = 1 if any(kw in combined for kw in senior_keywords) else 0
    
    # Junior indicators
    junior_keywords = ['junior', 'jr.', 'jr ', 'fresher', 'intern', 'trainee', 'entry', 'graduate', 'thực tập', 'mới ra trường']
    features['is_junior'] = 1 if any(kw in combined for kw in junior_keywords) else 0
    
    # Mid-level (không junior, không senior)
    features['is_mid'] = 1 if not features['is_senior'] and not features['is_junior'] else 0
    
    # Team lead/management
    features['is_management'] = 1 if any(kw in combined for kw in ['team lead', 'tech lead', 'manager', 'head', 'director']) else 0
    
    return features

def train_salary_model(salary_df):
    """Train Random Forest với feature engineering tốt hơn"""
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.preprocessing import LabelEncoder
    from sklearn.metrics import mean_absolute_error, r2_score
    
    # Base categorical features
    cat_features = ['ITRoleType', 'City', 'Source']
    
    # Encode categorical
    encoders = {}
    X = pd.DataFrame()
    
    for col in cat_features:
        le = LabelEncoder()
        X[col] = le.fit_transform(salary_df[col].fillna('Unknown'))
        encoders[col] = le
    
    # Extract skill features
    print("  Extracting skill features...")
    skill_features = salary_df.apply(extract_skill_features, axis=1)
    skill_df = pd.DataFrame(skill_features.tolist())
    X = pd.concat([X.reset_index(drop=True), skill_df.reset_index(drop=True)], axis=1)
    
    # Target với log transform để xử lý skewed distribution
    y = np.log1p(salary_df['SalaryAvg'].values)  # log(1 + x) để tránh log(0)
    
    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Train với Gradient Boosting (thường tốt hơn RF cho regression)
    model = GradientBoostingRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        min_samples_split=10,
        min_samples_leaf=5,
        subsample=0.8,
        random_state=42
    )
    model.fit(X_train, y_train)
    
    # Evaluate (convert back từ log scale)
    y_pred_log = model.predict(X_test)
    y_pred = np.expm1(y_pred_log)  # inverse of log1p
    y_test_actual = np.expm1(y_test)
    
    mae = mean_absolute_error(y_test_actual, y_pred)
    r2 = r2_score(y_test_actual, y_pred)
    
    # Cross validation
    cv_scores = cross_val_score(model, X, y, cv=5, scoring='r2')
    
    print(f"Salary Model - MAE: {mae:.2f} triệu, R2: {r2:.3f}")
    print(f"  Cross-validation R2: {cv_scores.mean():.3f} (+/- {cv_scores.std()*2:.3f})")
    
    # Feature importance (top 10)
    all_features = list(X.columns)
    importance = dict(zip(all_features, model.feature_importances_))
    top_importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True)[:10])
    
    return model, encoders, {
        'mae': mae, 
        'r2': r2, 
        'cv_r2_mean': cv_scores.mean(),
        'cv_r2_std': cv_scores.std(),
        'feature_importance': top_importance,
        'use_log_transform': True
    }

def predict_salary(model, encoders, role, city, source='Vietnamworks', langs='', techs=''):
    """Dự đoán salary cho một job cụ thể"""
    X = pd.DataFrame()
    
    # Categorical features
    for col, le in encoders.items():
        if col == 'ITRoleType':
            val = role
        elif col == 'City':
            val = city
        else:
            val = source
        
        # Handle unseen labels
        if val in le.classes_:
            X[col] = le.transform([val])
        else:
            X[col] = [0]  # Default
    
    # Skill features
    row = {'ProgrammingLanguages': langs, 'Technologies': techs}
    skill_features = extract_skill_features(row)
    for k, v in skill_features.items():
        X[k] = [v]
    
    # Predict (model outputs log scale)
    pred_log = model.predict(X)[0]
    pred = np.expm1(pred_log)  # Convert back from log scale
    return round(pred, 1)

def get_salary_by_role_city(model, encoders, roles, cities):
    """Tạo bảng salary theo role và city"""
    results = []
    for role in roles:
        for city in cities:
            # Base prediction (không có skills cụ thể)
            salary_base = predict_salary(model, encoders, role, city)
            # Prediction với cloud/devops skills
            salary_cloud = predict_salary(model, encoders, role, city, 
                                         langs='Python, Go', techs='AWS, Docker, Kubernetes')
            results.append({
                'role': role,
                'city': city,
                'predicted_salary': salary_base,
                'predicted_salary_with_cloud': salary_cloud
            })
    return pd.DataFrame(results)


# ============================================================
# PHẦN 3: PHÂN TÍCH SKILL DEMAND
# ============================================================
def analyze_skill_demand(df):
    """Phân tích demand của các programming languages và technologies"""
    
    # Đếm programming languages
    lang_counts = {}
    for langs in df['ProgrammingLanguages'].dropna():
        if langs:
            for lang in langs.split(', '):
                lang = lang.strip()
                if lang:
                    lang_counts[lang] = lang_counts.get(lang, 0) + 1
    
    # Đếm technologies
    tech_counts = {}
    for techs in df['Technologies'].dropna():
        if techs:
            for tech in techs.split(', '):
                tech = tech.strip()
                if tech:
                    tech_counts[tech] = tech_counts.get(tech, 0) + 1
    
    # Sort và lấy top
    top_languages = sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)[:15]
    top_technologies = sorted(tech_counts.items(), key=lambda x: x[1], reverse=True)[:15]
    
    return {
        'top_languages': top_languages,
        'top_technologies': top_technologies,
        'total_jobs': len(df)
    }

def analyze_city_demand(df):
    """Phân tích demand theo thành phố"""
    city_stats = df.groupby('City').agg({
        'JobID': 'count',
        'SalaryAvg': 'mean' if 'SalaryAvg' in df.columns else 'count'
    }).reset_index()
    city_stats.columns = ['City', 'JobCount', 'AvgSalary']
    city_stats = city_stats.sort_values('JobCount', ascending=False)
    return city_stats.head(10).to_dict('records')

def analyze_role_demand(df):
    """Phân tích demand theo IT Role"""
    role_stats = df.groupby('ITRoleType').agg({
        'JobID': 'count'
    }).reset_index()
    role_stats.columns = ['Role', 'JobCount']
    role_stats = role_stats.sort_values('JobCount', ascending=False)
    role_stats['Percentage'] = (role_stats['JobCount'] / role_stats['JobCount'].sum() * 100).round(1)
    return role_stats.head(15).to_dict('records')

# ============================================================
# PHẦN 4: MAIN - CHẠY TẤT CẢ VÀ EXPORT KẾT QUẢ
# ============================================================
def run_all_predictions():
    """Chạy tất cả predictions và lưu kết quả"""
    print("=" * 60)
    print("JOB TREND PREDICTION - IT VIETNAM")
    print("=" * 60)
    
    # Load data
    print("\n[1/5] Loading data...")
    df = load_data()
    
    # Skill demand analysis
    print("\n[2/5] Analyzing skill demand...")
    skill_demand = analyze_skill_demand(df)
    print(f"  Top Languages: {[x[0] for x in skill_demand['top_languages'][:5]]}")
    print(f"  Top Technologies: {[x[0] for x in skill_demand['top_technologies'][:5]]}")
    
    # Role demand
    print("\n[3/5] Analyzing role demand...")
    role_demand = analyze_role_demand(df)
    
    # Trend prediction đơn giản (so sánh giai đoạn)
    print("\n[4/5] Analyzing trends...")
    trend_predictions = predict_trend_simple(df, 'ITRoleType', min_count=30)
    print(f"  Analyzed trends for {len(trend_predictions)} categories")
    
    # Salary prediction
    print("\n[5/5] Training salary prediction model...")
    salary_df = prepare_salary_data(df)
    
    salary_model = None
    salary_predictions = {}
    if len(salary_df) > 100:
        model, encoders, metrics = train_salary_model(salary_df)
        salary_model = (model, encoders)
        
        # Predict salary cho các role và city phổ biến
        top_roles = ['Backend Developer', 'Frontend Developer', 'Fullstack Developer', 
                     'Mobile Developer', 'Data Scientist', 'DevOps Engineer', 'QA/Tester']
        top_cities = ['Hồ Chí Minh', 'Hà Nội', 'Đà Nẵng']
        
        salary_table = get_salary_by_role_city(model, encoders, top_roles, top_cities)
        salary_predictions = {
            'metrics': metrics,
            'predictions': salary_table.to_dict('records')
        }
    
    # Compile results
    results = {
        'generated_at': datetime.now().isoformat(),
        'total_jobs_analyzed': len(df),
        'date_range': {
            'from': str(df['Date'].min().date()),
            'to': str(df['Date'].max().date())
        },
        'skill_demand': {
            'top_languages': [{'name': x[0], 'count': x[1]} for x in skill_demand['top_languages']],
            'top_technologies': [{'name': x[0], 'count': x[1]} for x in skill_demand['top_technologies']]
        },
        'role_demand': role_demand,
        'trend_predictions': trend_predictions,
        'salary_predictions': salary_predictions
    }
    
    # Save results
    output_file = os.path.join(OUTPUT_DIR, 'predictions.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2, default=str)
    
    print("\n" + "=" * 60)
    print("KẾT QUẢ DỰ ĐOÁN")
    print("=" * 60)
    
    print("\n📊 TOP PROGRAMMING LANGUAGES:")
    for item in results['skill_demand']['top_languages'][:10]:
        print(f"  {item['name']}: {item['count']} jobs")
    
    print("\n🔧 TOP TECHNOLOGIES:")
    for item in results['skill_demand']['top_technologies'][:10]:
        print(f"  {item['name']}: {item['count']} jobs")
    
    print("\n👔 TOP IT ROLES:")
    for item in results['role_demand'][:10]:
        print(f"  {item['Role']}: {item['JobCount']} jobs ({item['Percentage']}%)")
    
    if trend_predictions:
        print("\n📈 TREND ANALYSIS - Market Share (gần đây vs trước đó):")
        sorted_trends = sorted(trend_predictions.items(), 
                              key=lambda x: x[1]['change_pp'], reverse=True)
        for role, pred in sorted_trends[:12]:
            print(f"  {role}: {pred['trend']} {pred['change_pp']:+.2f}pp ({pred['earlier_market_share']:.1f}% → {pred['recent_market_share']:.1f}%)")
    
    if salary_predictions.get('predictions'):
        print("\n💰 SALARY PREDICTIONS (triệu VND/tháng):")
        for pred in salary_predictions['predictions'][:10]:
            print(f"  {pred['role']} @ {pred['city']}: {pred['predicted_salary']} triệu")
    
    print(f"\n✓ Kết quả đã lưu vào: {output_file}")
    return results

if __name__ == "__main__":
    run_all_predictions()
