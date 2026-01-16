# File: models/visualize_predictions.py
# Tạo biểu đồ visualization cho predictions
import json
import os
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import numpy as np

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, 'models', 'outputs')
PREDICTIONS_FILE = os.path.join(OUTPUT_DIR, 'predictions.json')

# Set font để hiển thị tiếng Việt
plt.rcParams['font.family'] = ['DejaVu Sans', 'Arial Unicode MS', 'sans-serif']

def load_predictions():
    with open(PREDICTIONS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def plot_top_languages(data, output_path):
    """Biểu đồ top programming languages"""
    langs = data['skill_demand']['top_languages'][:10]
    names = [x['name'] for x in langs]
    counts = [x['count'] for x in langs]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = plt.cm.Blues(np.linspace(0.4, 0.9, len(names)))
    bars = ax.barh(names[::-1], counts[::-1], color=colors[::-1])
    
    ax.set_xlabel('So luong Jobs')
    ax.set_title('Top 10 Programming Languages - IT Vietnam', fontsize=14, fontweight='bold')
    
    # Add value labels
    for bar, count in zip(bars, counts[::-1]):
        ax.text(bar.get_width() + 50, bar.get_y() + bar.get_height()/2, 
                f'{count:,}', va='center', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {output_path}")

def plot_top_technologies(data, output_path):
    """Biểu đồ top technologies"""
    techs = data['skill_demand']['top_technologies'][:10]
    names = [x['name'] for x in techs]
    counts = [x['count'] for x in techs]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = plt.cm.Greens(np.linspace(0.4, 0.9, len(names)))
    bars = ax.barh(names[::-1], counts[::-1], color=colors[::-1])
    
    ax.set_xlabel('So luong Jobs')
    ax.set_title('Top 10 Technologies/Frameworks - IT Vietnam', fontsize=14, fontweight='bold')
    
    for bar, count in zip(bars, counts[::-1]):
        ax.text(bar.get_width() + 20, bar.get_y() + bar.get_height()/2, 
                f'{count:,}', va='center', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {output_path}")

def plot_role_distribution(data, output_path):
    """Biểu đồ phân bố IT roles"""
    roles = data['role_demand'][:10]
    names = [x['Role'] for x in roles]
    counts = [x['JobCount'] for x in roles]
    
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = plt.cm.Oranges(np.linspace(0.4, 0.9, len(names)))
    bars = ax.barh(names[::-1], counts[::-1], color=colors[::-1])
    
    ax.set_xlabel('So luong Jobs')
    ax.set_title('Top 10 IT Roles - Vietnam Job Market', fontsize=14, fontweight='bold')
    
    for bar, count in zip(bars, counts[::-1]):
        ax.text(bar.get_width() + 100, bar.get_y() + bar.get_height()/2, 
                f'{count:,}', va='center', fontsize=9)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {output_path}")

def plot_salary_heatmap(data, output_path):
    """Heatmap salary theo role và city"""
    preds = data.get('salary_predictions', {}).get('predictions', [])
    if not preds:
        print("  No salary data to plot")
        return
    
    # Organize data
    roles = list(set(p['role'] for p in preds))
    cities = list(set(p['city'] for p in preds))
    
    matrix = np.zeros((len(roles), len(cities)))
    for p in preds:
        i = roles.index(p['role'])
        j = cities.index(p['city'])
        matrix[i, j] = p['predicted_salary']
    
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(matrix, cmap='YlOrRd', aspect='auto')
    
    ax.set_xticks(range(len(cities)))
    ax.set_yticks(range(len(roles)))
    ax.set_xticklabels(cities)
    ax.set_yticklabels(roles)
    
    # Add values
    for i in range(len(roles)):
        for j in range(len(cities)):
            text = ax.text(j, i, f'{matrix[i, j]:.0f}', ha='center', va='center', 
                          color='white' if matrix[i, j] > 30 else 'black', fontsize=10)
    
    ax.set_title('Du doan Luong theo Role va Thanh pho (trieu VND/thang)', 
                 fontsize=14, fontweight='bold')
    
    cbar = ax.figure.colorbar(im, ax=ax)
    cbar.ax.set_ylabel('Luong (trieu VND)', rotation=-90, va='bottom')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {output_path}")

def plot_pie_roles(data, output_path):
    """Pie chart phân bố roles"""
    roles = data['role_demand'][:8]
    names = [x['Role'] for x in roles]
    counts = [x['JobCount'] for x in roles]
    
    # Add "Others"
    total = sum(x['JobCount'] for x in data['role_demand'])
    others = total - sum(counts)
    names.append('Others')
    counts.append(others)
    
    fig, ax = plt.subplots(figsize=(10, 8))
    colors = plt.cm.Set3(np.linspace(0, 1, len(names)))
    
    wedges, texts, autotexts = ax.pie(counts, labels=names, autopct='%1.1f%%',
                                       colors=colors, startangle=90)
    
    ax.set_title('Phan bo IT Roles - Vietnam Job Market', fontsize=14, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  Saved: {output_path}")

def main():
    print("=" * 50)
    print("GENERATING VISUALIZATIONS")
    print("=" * 50)
    
    data = load_predictions()
    
    print("\nCreating charts...")
    plot_top_languages(data, os.path.join(OUTPUT_DIR, 'chart_languages.png'))
    plot_top_technologies(data, os.path.join(OUTPUT_DIR, 'chart_technologies.png'))
    plot_role_distribution(data, os.path.join(OUTPUT_DIR, 'chart_roles.png'))
    plot_salary_heatmap(data, os.path.join(OUTPUT_DIR, 'chart_salary_heatmap.png'))
    plot_pie_roles(data, os.path.join(OUTPUT_DIR, 'chart_roles_pie.png'))
    
    print(f"\n✓ All charts saved to: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
