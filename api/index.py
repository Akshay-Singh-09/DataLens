from flask import Flask, render_template, request, jsonify
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import io
import base64
import os
import json

matplotlib.use('Agg')
plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'axes.spines.top': False,
    'axes.spines.right': False,
    'axes.grid': True,
    'grid.alpha': 0.3,
    'grid.linestyle': '--',
})

CHART_COLORS = ['#4f46e5', '#0ea5e9', '#10b981', '#f59e0b', '#ef4444',
                '#8b5cf6', '#06b6d4', '#84cc16', '#f97316', '#ec4899']

app = Flask(__name__, template_folder='../templates', static_folder='../static')
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB max

ALLOWED_EXTENSIONS = {'csv'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_chart(df, x_col, y_col, chart_type):
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.patch.set_facecolor('#ffffff')
    ax.set_facecolor('#fafafa')

    x_data = df[x_col].astype(str)
    y_data = pd.to_numeric(df[y_col], errors='coerce').fillna(0)

    if chart_type == 'bar':
        bars = ax.bar(x_data, y_data, color=CHART_COLORS[0], alpha=0.85,
                      edgecolor='white', linewidth=0.8, width=0.65)
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2., h,
                    f'{h:,.1f}', ha='center', va='bottom', fontsize=8,
                    color='#374151', fontweight='bold')
        ax.set_xlabel(x_col, fontsize=11, labelpad=8, color='#374151')
        ax.set_ylabel(y_col, fontsize=11, labelpad=8, color='#374151')
        ax.tick_params(axis='x', rotation=30)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:,.0f}'))

    elif chart_type == 'line':
        ax.plot(x_data, y_data, color=CHART_COLORS[0], linewidth=2.5,
                marker='o', markersize=6, markerfacecolor='white',
                markeredgewidth=2, markeredgecolor=CHART_COLORS[0])
        ax.fill_between(range(len(x_data)), y_data, alpha=0.08, color=CHART_COLORS[0])
        ax.set_xticks(range(len(x_data)))
        ax.set_xticklabels(x_data, rotation=30, ha='right')
        ax.set_xlabel(x_col, fontsize=11, labelpad=8, color='#374151')
        ax.set_ylabel(y_col, fontsize=11, labelpad=8, color='#374151')
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:,.0f}'))

    elif chart_type == 'pie':
        fig, ax = plt.subplots(figsize=(8, 6))
        fig.patch.set_facecolor('#ffffff')
        wedges, texts, autotexts = ax.pie(
            y_data, labels=x_data, autopct='%1.1f%%',
            colors=CHART_COLORS[:len(x_data)],
            startangle=140, pctdistance=0.82,
            wedgeprops=dict(edgecolor='white', linewidth=2)
        )
        for text in texts:
            text.set_fontsize(9)
        for autotext in autotexts:
            autotext.set_fontsize(8)
            autotext.set_fontweight('bold')
        ax.axis('equal')

    elif chart_type == 'scatter':
        ax.scatter(df[x_col], y_data, color=CHART_COLORS[0], alpha=0.7,
                   edgecolors='white', linewidth=0.8, s=60)
        ax.set_xlabel(x_col, fontsize=11, labelpad=8, color='#374151')
        ax.set_ylabel(y_col, fontsize=11, labelpad=8, color='#374151')

    elif chart_type == 'area':
        ax.fill_between(range(len(x_data)), y_data, alpha=0.4, color=CHART_COLORS[0])
        ax.plot(x_data, y_data, color=CHART_COLORS[0], linewidth=2)
        ax.set_xticks(range(len(x_data)))
        ax.set_xticklabels(x_data, rotation=30, ha='right')
        ax.set_xlabel(x_col, fontsize=11, labelpad=8, color='#374151')
        ax.set_ylabel(y_col, fontsize=11, labelpad=8, color='#374151')
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:,.0f}'))

    elif chart_type == 'horizontal_bar':
        y_pos = range(len(x_data))
        ax.barh(list(y_pos), y_data, color=CHART_COLORS[0], alpha=0.85,
                edgecolor='white', height=0.6)
        ax.set_yticks(list(y_pos))
        ax.set_yticklabels(x_data)
        ax.set_xlabel(y_col, fontsize=11, labelpad=8, color='#374151')
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:,.0f}'))
        ax.grid(axis='x', alpha=0.3, linestyle='--')
        ax.grid(axis='y', alpha=0)

    ax.set_title(f'{y_col}  ×  {x_col}', fontsize=13, fontweight='bold',
                 pad=15, color='#1e293b')
    plt.tight_layout(pad=2.0)

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor=fig.get_facecolor())
    buf.seek(0)
    chart_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')
    plt.close('all')
    return chart_b64

def get_dataframe_summary(df):
    """Return key stats about the dataframe."""
    numeric_cols = df.select_dtypes(include='number').columns.tolist()
    summary = {
        'rows': len(df),
        'cols': len(df.columns),
        'numeric_cols': numeric_cols,
        'all_cols': df.columns.tolist(),
    }
    if numeric_cols:
        desc = df[numeric_cols].describe().round(2)
        summary['stats'] = desc.to_dict()
    return summary

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

# ── API: upload CSV and return columns + preview ──────────────────────────────
@app.route('/api/upload', methods=['POST'])
def api_upload():
    if 'csv_file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['csv_file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not allowed_file(file.filename):
        return jsonify({'error': 'Only .csv files are supported'}), 400

    try:
        df = pd.read_csv(file)
        df.columns = df.columns.str.strip()

        if df.empty:
            return jsonify({'error': 'The CSV file is empty'}), 400

        summary = get_dataframe_summary(df)
        preview = df.head(5).fillna('').to_dict(orient='records')

        # Store CSV as base64 so the browser can send it back for chart generation
        # (stateless serverless approach - no session/disk)
        file.seek(0)
        csv_b64 = base64.b64encode(file.read()).decode('utf-8')

        return jsonify({
            'success': True,
            'columns': summary['all_cols'],
            'numeric_cols': summary['numeric_cols'],
            'rows': summary['rows'],
            'cols': summary['cols'],
            'preview': preview,
            'csv_data': csv_b64,
        })
    except Exception as e:
        return jsonify({'error': f'Could not parse file: {str(e)}'}), 400

# ── API: generate chart ───────────────────────────────────────────────────────
@app.route('/api/chart', methods=['POST'])
def api_chart():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data received'}), 400

    csv_b64   = data.get('csv_data')
    x_col     = data.get('x_col')
    y_col     = data.get('y_col')
    chart_type = data.get('chart_type', 'bar')

    if not all([csv_b64, x_col, y_col]):
        return jsonify({'error': 'Missing required parameters'}), 400

    try:
        csv_bytes = base64.b64decode(csv_b64)
        df = pd.read_csv(io.BytesIO(csv_bytes))
        df.columns = df.columns.str.strip()

        if x_col not in df.columns or y_col not in df.columns:
            return jsonify({'error': 'Selected columns not found in CSV'}), 400

        chart_b64 = generate_chart(df, x_col, y_col, chart_type)
        return jsonify({'success': True, 'chart': chart_b64})

    except Exception as e:
        return jsonify({'error': f'Chart generation failed: {str(e)}'}), 500

# ── API: data summary stats ───────────────────────────────────────────────────
@app.route('/api/summary', methods=['POST'])
def api_summary():
    data = request.get_json()
    csv_b64 = data.get('csv_data')
    if not csv_b64:
        return jsonify({'error': 'No CSV data'}), 400
    try:
        csv_bytes = base64.b64decode(csv_b64)
        df = pd.read_csv(io.BytesIO(csv_bytes))
        df.columns = df.columns.str.strip()
        numeric_cols = df.select_dtypes(include='number').columns.tolist()
        stats = []
        for col in numeric_cols:
            stats.append({
                'col': col,
                'min': round(float(df[col].min()), 2),
                'max': round(float(df[col].max()), 2),
                'mean': round(float(df[col].mean()), 2),
                'sum': round(float(df[col].sum()), 2),
            })
        return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)