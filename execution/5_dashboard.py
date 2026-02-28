import os
import pandas as pd
from flask import Flask, render_template, send_from_directory

app = Flask(__name__, template_folder='../.tmp/results/templates')
RESULTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '../.tmp/results'))

@app.route('/')
def index():
    report_file = os.path.join(RESULTS_DIR, "top_opportunities.csv")
    map_file = os.path.join(RESULTS_DIR, "undervalued_map.html")
    
    # Check if prior pipeline ran
    if not os.path.exists(map_file):
        return "<h2>데이터 파이프라인(1~4단계)을 먼저 실행해주세요.</h2><p>지도 파일(undervalued_map.html)을 찾을 수 없습니다.</p>"
        
    opportunities = []
    if os.path.exists(report_file):
        df = pd.read_csv(report_file)
        # Convert to dictionary records for the template
        opportunities = df.to_dict('records')
        
    return render_template('index.html', opportunities=opportunities)

@app.route('/google_3d')
def google_3d():
    return render_template('google_3d.html')

@app.route('/map')
def serve_map():
    # 기본은 Pydeck 지도를 넘겨주지만, google_3d에서 iframe으로 사용됨
    return send_from_directory(RESULTS_DIR, 'undervalued_3d_map.html')

@app.route('/chart')
def serve_chart():
    return send_from_directory(RESULTS_DIR, 'feature_importance.png')

@app.route('/scatter')
def serve_scatter():
    return send_from_directory(RESULTS_DIR, 'scatter_plot.png')

@app.route('/radar')
def serve_radar():
    return send_from_directory(RESULTS_DIR, 'radar_chart.png')

def main():
    print("=== [Layer 3] Starting Web Dashboard ===")
    print("서버 구동 준비 중...")
    
    if not os.path.exists(RESULTS_DIR):
        print(f"Error: Results directory {RESULTS_DIR} not found.")
        print("Run pipeline scripts (1 through 4) first.")
        return
        
    print("대시보드가 http://localhost:5050 에서 실행됩니다. (Ctrl+C 종료)")
    # Run the Flask app
    app.run(host='0.0.0.0', port=5050, debug=False)

if __name__ == '__main__':
    main()
