# File: web/app.py
# Flask Backend cho Website Dự báo kỹ năng CNTT Việt Nam
from flask import Flask, jsonify, render_template, request
import sqlite3
import os
import json
from collections import Counter

app = Flask(__name__)

# Đường dẫn đến database đã chuẩn hóa
DB_PATH = '../db/all_jobs_normalized.db'
PREDICTIONS_PATH = '../models/outputs/predictions.json'

def get_db_connection():
    """Kết nối đến database chuẩn hóa"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(base_dir, DB_PATH)
    conn = sqlite3.connect(full_path)
    conn.row_factory = sqlite3.Row
    return conn

def get_all_jobs():
    """Lấy tất cả jobs từ database chuẩn hóa"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT JobID, Title, Company, City, ITRoleType, SalaryMin, SalaryMax,
               ProgrammingLanguages, Technologies, Source, Location, ScrapeDate
        FROM jobs
    """)
    jobs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jobs

def parse_skills(skill_str):
    """Parse skills string thành list"""
    if not skill_str:
        return []
    return [s.strip() for s in skill_str.split(',') if s.strip()]

def load_predictions():
    """Load predictions từ file JSON"""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(base_dir, PREDICTIONS_PATH)
    if os.path.exists(full_path):
        with open(full_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return None

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/stats')
def get_stats():
    """Thống kê tổng quan"""
    jobs = get_all_jobs()
    
    source_counts = Counter(job['Source'] for job in jobs if job.get('Source'))
    role_counts = Counter(job['ITRoleType'] for job in jobs if job.get('ITRoleType'))
    city_counts = Counter(job['City'] for job in jobs if job.get('City'))
    
    return jsonify({
        'total_jobs': len(jobs),
        'by_source': dict(source_counts),
        'by_category': dict(role_counts.most_common(10)),
        'by_location': dict(city_counts.most_common(10))
    })

@app.route('/api/skills')
def get_skills():
    """Top skills được yêu cầu nhiều nhất"""
    jobs = get_all_jobs()
    
    all_skills = []
    for job in jobs:
        skills = parse_skills(job.get('ProgrammingLanguages'))
        skills += parse_skills(job.get('Technologies'))
        all_skills.extend(skills)
    
    skill_counts = Counter(all_skills)
    top_skills = skill_counts.most_common(20)
    
    return jsonify({
        'top_skills': [{'skill': s, 'count': c} for s, c in top_skills],
        'total_unique_skills': len(skill_counts)
    })


@app.route('/api/skills-by-category')
def get_skills_by_category():
    """Skills phổ biến theo từng role"""
    jobs = get_all_jobs()
    
    category_skills = {}
    for job in jobs:
        role = job.get('ITRoleType')
        if not role:
            continue
        if role not in category_skills:
            category_skills[role] = []
        skills = parse_skills(job.get('ProgrammingLanguages'))
        skills += parse_skills(job.get('Technologies'))
        category_skills[role].extend(skills)
    
    result = {}
    for role, skills in category_skills.items():
        skill_counts = Counter(skills)
        result[role] = [{'skill': s, 'count': c} for s, c in skill_counts.most_common(10)]
    
    return jsonify(result)

@app.route('/api/subcategory')
def get_subcategory():
    """Phân bố ITRoleType"""
    jobs = get_all_jobs()
    role_counts = Counter(job['ITRoleType'] for job in jobs if job.get('ITRoleType'))
    
    return jsonify({
        'subcategories': [{'name': s, 'count': c} for s, c in role_counts.most_common(20)]
    })

@app.route('/api/salary-analysis')
def get_salary_analysis():
    """Phân tích salary chi tiết (triệu VND)"""
    jobs = get_all_jobs()
    
    salary_ranges = {
        'Chưa có thông tin': 0,
        'Dưới 10 triệu': 0,
        '10-20 triệu': 0,
        '20-30 triệu': 0,
        '30-50 triệu': 0,
        'Trên 50 triệu': 0
    }
    
    for job in jobs:
        salary_min = job.get('SalaryMin')
        salary_max = job.get('SalaryMax')
        
        if not salary_min and not salary_max:
            salary_ranges['Chưa có thông tin'] += 1
            continue
        
        avg_sal = ((salary_min or 0) + (salary_max or salary_min or 0)) / 2
        
        if avg_sal < 10:
            salary_ranges['Dưới 10 triệu'] += 1
        elif avg_sal < 20:
            salary_ranges['10-20 triệu'] += 1
        elif avg_sal < 30:
            salary_ranges['20-30 triệu'] += 1
        elif avg_sal < 50:
            salary_ranges['30-50 triệu'] += 1
        else:
            salary_ranges['Trên 50 triệu'] += 1
    
    return jsonify(salary_ranges)

@app.route('/api/salary-by-category')
def get_salary_by_category():
    """Salary trung bình theo role (triệu VND)"""
    jobs = get_all_jobs()
    
    role_salaries = {}
    
    for job in jobs:
        role = job.get('ITRoleType')
        salary_min = job.get('SalaryMin')
        salary_max = job.get('SalaryMax')
        
        if not role or (not salary_min and not salary_max):
            continue
        
        avg_sal = ((salary_min or 0) + (salary_max or salary_min or 0)) / 2
        if avg_sal > 0:
            if role not in role_salaries:
                role_salaries[role] = []
            role_salaries[role].append(avg_sal)
    
    result = []
    for role, salaries in role_salaries.items():
        if len(salaries) >= 5:
            result.append({
                'category': role,
                'avg_salary': round(sum(salaries) / len(salaries), 1),
                'min_salary': round(min(salaries), 1),
                'max_salary': round(max(salaries), 1),
                'count': len(salaries)
            })
    
    result.sort(key=lambda x: x['avg_salary'], reverse=True)
    return jsonify(result)

@app.route('/api/skills-trend')
def get_skills_trend():
    """Top skills theo từng nguồn"""
    jobs = get_all_jobs()
    
    source_skills = {}
    for job in jobs:
        source = job.get('Source', 'Unknown')
        skills = parse_skills(job.get('ProgrammingLanguages'))
        skills += parse_skills(job.get('Technologies'))
        
        if source not in source_skills:
            source_skills[source] = []
        source_skills[source].extend(skills)
    
    result = {}
    for source, skills in source_skills.items():
        skill_counts = Counter(skills)
        result[source] = [{'skill': s, 'count': c} for s, c in skill_counts.most_common(10)]
    
    return jsonify(result)


@app.route('/api/jobs')
def get_jobs():
    """Lấy danh sách jobs với filter"""
    jobs = get_all_jobs()
    
    category = request.args.get('category', '')
    location = request.args.get('location', '')
    skill = request.args.get('skill', '')
    source = request.args.get('source', '')
    search = request.args.get('search', '').lower()
    page = int(request.args.get('page', 1))
    per_page = int(request.args.get('per_page', 20))
    
    filtered = jobs
    
    if category:
        filtered = [j for j in filtered if j.get('ITRoleType') == category]
    if location:
        filtered = [j for j in filtered if location.lower() in (j.get('City') or '').lower()]
    if skill:
        skill_lower = skill.lower()
        filtered = [j for j in filtered if skill_lower in (j.get('ProgrammingLanguages') or '').lower() 
                    or skill_lower in (j.get('Technologies') or '').lower()]
    if source:
        filtered = [j for j in filtered if j.get('Source') == source]
    if search:
        filtered = [j for j in filtered if search in (j.get('Title') or '').lower() 
                    or search in (j.get('Company') or '').lower()]
    
    total = len(filtered)
    start = (page - 1) * per_page
    end = start + per_page
    
    return jsonify({
        'jobs': filtered[start:end],
        'total': total,
        'page': page,
        'per_page': per_page,
        'total_pages': (total + per_page - 1) // per_page
    })

@app.route('/api/filters')
def get_filters():
    """Lấy danh sách filter options"""
    jobs = get_all_jobs()
    
    categories = sorted(set(j['ITRoleType'] for j in jobs if j.get('ITRoleType')))
    locations = sorted(set(j['City'] for j in jobs if j.get('City')))
    sources = sorted(set(j['Source'] for j in jobs if j.get('Source')))
    
    all_skills = []
    for job in jobs:
        skills = parse_skills(job.get('ProgrammingLanguages'))
        skills += parse_skills(job.get('Technologies'))
        all_skills.extend(skills)
    skills = sorted(set(all_skills))
    
    return jsonify({
        'categories': categories,
        'locations': locations,
        'sources': sources,
        'skills': skills
    })

@app.route('/api/export')
def export_data():
    """Export data dạng JSON"""
    jobs = get_all_jobs()
    return jsonify(jobs)

@app.route('/api/city-distribution')
def get_city_distribution():
    """Phân bố theo thành phố"""
    jobs = get_all_jobs()
    city_counts = Counter(job['City'] for job in jobs if job.get('City'))
    return jsonify(dict(city_counts.most_common(15)))


# ============================================================================
# ML PREDICTIONS API ENDPOINTS
# ============================================================================

@app.route('/api/predictions')
def get_predictions():
    """Lấy toàn bộ predictions từ ML model"""
    predictions = load_predictions()
    if not predictions:
        return jsonify({'error': 'Predictions not found'}), 404
    return jsonify(predictions)

@app.route('/api/predictions/summary')
def get_predictions_summary():
    """Tóm tắt predictions"""
    predictions = load_predictions()
    if not predictions:
        return jsonify({'error': 'Predictions not found'}), 404
    
    return jsonify({
        'generated_at': predictions.get('generated_at'),
        'total_jobs_analyzed': predictions.get('total_jobs_analyzed'),
        'date_range': predictions.get('date_range'),
        'top_languages': predictions.get('skill_demand', {}).get('top_languages', [])[:10],
        'top_technologies': predictions.get('skill_demand', {}).get('top_technologies', [])[:10],
        'role_demand': predictions.get('role_demand', [])[:10]
    })

@app.route('/api/predictions/trends')
def get_trend_predictions():
    """Lấy dự báo xu hướng theo role"""
    predictions = load_predictions()
    if not predictions:
        return jsonify({'error': 'Predictions not found'}), 404
    
    trends = predictions.get('trend_predictions', {})
    result = []
    
    for role, data in trends.items():
        result.append({
            'role': role,
            'earlier_market_share': data.get('earlier_market_share', 0),
            'recent_market_share': data.get('recent_market_share', 0),
            'change_pp': round(data.get('change_pp', 0), 2),
            'trend': data.get('trend', '➡️ Ổn định'),
            'earlier_count': data.get('earlier_count', 0),
            'recent_count': data.get('recent_count', 0)
        })
    
    # Sắp xếp theo change_pp giảm dần
    result.sort(key=lambda x: x['change_pp'], reverse=True)
    return jsonify(result)

@app.route('/api/predictions/salary')
def get_salary_predictions():
    """Lấy dự báo lương theo role và city"""
    predictions = load_predictions()
    if not predictions:
        return jsonify({'error': 'Predictions not found'}), 404
    
    salary_pred = predictions.get('salary_predictions', {})
    preds = salary_pred.get('predictions', [])
    
    # Group by role
    by_role = {}
    for p in preds:
        role = p.get('role')
        if role not in by_role:
            by_role[role] = []
        by_role[role].append(p.get('predicted_salary', 0))
    
    role_avg = [{'role': role, 'avg_salary': round(sum(sals)/len(sals), 1)} 
                for role, sals in by_role.items() if sals]
    role_avg.sort(key=lambda x: x['avg_salary'], reverse=True)
    
    # Group by city
    by_city = {}
    for p in preds:
        city = p.get('city')
        if city not in by_city:
            by_city[city] = []
        by_city[city].append(p.get('predicted_salary', 0))
    
    city_avg = [{'city': city, 'avg_salary': round(sum(sals)/len(sals), 1)} 
                for city, sals in by_city.items() if sals]
    city_avg.sort(key=lambda x: x['avg_salary'], reverse=True)
    
    return jsonify({
        'model_performance': salary_pred.get('metrics', {}),
        'by_role': role_avg,
        'by_city': city_avg,
        'predictions': preds  # Raw predictions
    })

@app.route('/api/predictions/skills')
def get_skill_predictions():
    """Lấy thống kê skills từ predictions"""
    predictions = load_predictions()
    if not predictions:
        return jsonify({'error': 'Predictions not found'}), 404
    
    skill_demand = predictions.get('skill_demand', {})
    
    return jsonify({
        'top_languages': skill_demand.get('top_languages', []),
        'top_technologies': skill_demand.get('top_technologies', [])
    })


@app.route('/api/skill-insights')
def get_skill_insights():
    """Phân tích và insights về skills"""
    jobs = get_all_jobs()
    
    all_skills = []
    skill_by_role = {}
    
    for job in jobs:
        skills = parse_skills(job.get('ProgrammingLanguages'))
        skills += parse_skills(job.get('Technologies'))
        all_skills.extend(skills)
        
        role = job.get('ITRoleType', '')
        if role:
            if role not in skill_by_role:
                skill_by_role[role] = []
            skill_by_role[role].extend(skills)
    
    skill_counts = Counter(all_skills)
    total_jobs = len(jobs)
    
    # Phân loại skills
    hot_skills = []
    emerging_skills = []
    stable_skills = []
    
    ai_related = ['Python', 'TensorFlow', 'PyTorch', 'Machine Learning', 'AI', 'Data Science']
    cloud_devops = ['AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'CI/CD', 'Terraform']
    modern_frontend = ['React', 'Vue', 'Next.js', 'TypeScript', 'Tailwind']
    
    for skill, count in skill_counts.most_common(50):
        percentage = (count / total_jobs) * 100
        
        if percentage > 3:
            hot_skills.append({'skill': skill, 'count': count, 'percentage': round(percentage, 1), 'trend': 'hot'})
        elif skill in ai_related or skill in cloud_devops or skill in modern_frontend:
            emerging_skills.append({'skill': skill, 'count': count, 'percentage': round(percentage, 1), 'trend': 'emerging'})
        else:
            stable_skills.append({'skill': skill, 'count': count, 'percentage': round(percentage, 1), 'trend': 'stable'})
    
    # Skills theo experience level (dựa trên role)
    junior_roles = ['Frontend Developer', 'Backend Developer', 'Mobile Developer']
    mid_roles = ['Fullstack Developer', 'Software Engineer', 'QA/Tester']
    senior_roles = ['DevOps Engineer', 'Data Scientist', 'Solution Architect', 'Security Engineer']
    
    junior_skills = []
    mid_skills = []
    senior_skills = []
    
    for role, skills in skill_by_role.items():
        if role in junior_roles:
            junior_skills.extend(skills)
        elif role in mid_roles:
            mid_skills.extend(skills)
        elif role in senior_roles:
            senior_skills.extend(skills)
    
    return jsonify({
        'hot_skills': hot_skills[:10],
        'emerging_skills': emerging_skills[:10],
        'stable_skills': stable_skills[:10],
        'by_experience': {
            'junior': [{'skill': s, 'count': c} for s, c in Counter(junior_skills).most_common(10)],
            'mid': [{'skill': s, 'count': c} for s, c in Counter(mid_skills).most_common(10)],
            'senior': [{'skill': s, 'count': c} for s, c in Counter(senior_skills).most_common(10)]
        },
        'total_unique_skills': len(skill_counts),
        'total_jobs_analyzed': total_jobs
    })

@app.route('/api/career-recommendations')
def get_career_recommendations():
    """Gợi ý career path dựa trên data"""
    jobs = get_all_jobs()
    
    skill_salaries = {}
    skill_demand = Counter()
    
    for job in jobs:
        skills = parse_skills(job.get('ProgrammingLanguages'))
        skills += parse_skills(job.get('Technologies'))
        salary_min = job.get('SalaryMin')
        salary_max = job.get('SalaryMax')
        
        for skill in skills:
            skill_demand[skill] += 1
            
            if salary_min or salary_max:
                avg_sal = ((salary_min or 0) + (salary_max or salary_min or 0)) / 2
                if avg_sal > 0:
                    if skill not in skill_salaries:
                        skill_salaries[skill] = []
                    skill_salaries[skill].append(avg_sal)
    
    recommendations = []
    for skill, salaries in skill_salaries.items():
        if len(salaries) >= 5:
            avg_salary = sum(salaries) / len(salaries)
            demand = skill_demand[skill]
            score = (demand / max(skill_demand.values())) * 0.5 + (avg_salary / 100) * 0.5
            
            recommendations.append({
                'skill': skill,
                'avg_salary': round(avg_salary, 1),
                'demand': demand,
                'score': round(score, 2),
                'recommendation': 'Highly Recommended' if score > 0.3 else 'Recommended' if score > 0.15 else 'Consider'
            })
    
    recommendations.sort(key=lambda x: x['score'], reverse=True)
    
    career_paths = [
        {
            'path': 'AI/ML Engineer',
            'skills': ['Python', 'TensorFlow', 'PyTorch', 'Machine Learning'],
            'avg_salary': 35,
            'growth': 'Very High',
            'description': 'Phát triển các hệ thống AI, ML models. Nhu cầu tăng mạnh trong kỷ nguyên AI.'
        },
        {
            'path': 'Full-Stack Developer',
            'skills': ['JavaScript', 'React', 'Node.js', 'TypeScript'],
            'avg_salary': 25,
            'growth': 'High',
            'description': 'Phát triển cả frontend và backend. Linh hoạt và có nhiều cơ hội việc làm.'
        },
        {
            'path': 'DevOps Engineer',
            'skills': ['Docker', 'Kubernetes', 'AWS', 'CI/CD'],
            'avg_salary': 30,
            'growth': 'High',
            'description': 'Tự động hóa deployment, quản lý infrastructure. Salary cao và ổn định.'
        },
        {
            'path': 'Mobile Developer',
            'skills': ['React Native', 'Flutter', 'Swift', 'Kotlin'],
            'avg_salary': 22,
            'growth': 'Medium',
            'description': 'Phát triển ứng dụng mobile. Cross-platform đang là xu hướng.'
        }
    ]
    
    return jsonify({
        'top_recommendations': recommendations[:15],
        'career_paths': career_paths
    })

@app.route('/api/market-forecast')
def get_market_forecast():
    """Dự báo thị trường IT Việt Nam"""
    jobs = get_all_jobs()
    predictions = load_predictions()
    
    role_counts = Counter(job['ITRoleType'] for job in jobs if job.get('ITRoleType'))
    total = len(jobs)
    
    # Lấy trend predictions nếu có
    trend_data = predictions.get('trend_predictions', {}) if predictions else {}
    
    forecasts = []
    for role, count in role_counts.most_common(15):
        trend_info = trend_data.get(role, {})
        change = trend_info.get('change_pp', 0)
        
        forecasts.append({
            'category': role,
            'current_share': round((count / total) * 100, 1),
            'job_count': count,
            'trend': 'up' if change > 0.5 else 'down' if change < -0.5 else 'stable',
            'change_pp': round(change, 2),
            'earlier_share': trend_info.get('earlier_market_share', 0),
            'recent_share': trend_info.get('recent_market_share', 0),
            'insight': trend_info.get('trend', '➡️ Ổn định')
        })
    
    return jsonify({
        'market_forecasts': forecasts,
        'summary': {
            'total_jobs_analyzed': total,
            'top_growing_areas': ['Data Analyst', 'Data Scientist', 'DevOps Engineer', 'QA/Tester'],
            'advice': 'Học Python + React/React Native + Cloud để tăng cơ hội việc làm 2025-2026'
        }
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
