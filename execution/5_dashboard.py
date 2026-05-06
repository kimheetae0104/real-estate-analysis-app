import os
import subprocess
import sys
import pandas as pd
from flask import Flask, render_template_string, send_from_directory, jsonify

RESULTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.tmp/results"))
EXECUTION_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>상권 가치 분석 대시보드</title>
  <link href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css" rel="stylesheet">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    body { font-family: 'Inter', sans-serif; background: #0f172a; color: #e2e8f0; }
    .glass { background: rgba(30,41,59,0.8); border: 1px solid rgba(255,255,255,0.08); border-radius: 12px; }
    .gradient-text { background: linear-gradient(90deg, #60a5fa, #a78bfa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
    .kpi-card { background: linear-gradient(135deg, rgba(30,41,59,0.9), rgba(15,23,42,0.9)); border: 1px solid rgba(255,255,255,0.1); border-radius: 10px; }
    .badge-hot { background: rgba(239,68,68,0.2); color: #fca5a5; border: 1px solid rgba(239,68,68,0.3); }
    .badge-ok { background: rgba(34,197,94,0.15); color: #86efac; border: 1px solid rgba(34,197,94,0.3); }
    .badge-over { background: rgba(59,130,246,0.15); color: #93c5fd; border: 1px solid rgba(59,130,246,0.3); }
    .step-btn { transition: all 0.2s; }
    .step-btn:hover { transform: translateY(-1px); box-shadow: 0 4px 20px rgba(99,102,241,0.4); }
    .step-btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
    #log-area { font-family: monospace; font-size: 12px; background: #020617; border: 1px solid #1e293b; border-radius: 8px; padding: 12px; height: 160px; overflow-y: auto; color: #94a3b8; }
    iframe { border: none; border-radius: 8px; }
    .tab-btn.active { background: #4f46e5; color: white; }
    .tab-btn { background: rgba(255,255,255,0.05); color: #94a3b8; border-radius: 6px; padding: 6px 14px; font-size: 13px; cursor: pointer; transition: all 0.2s; }
    .tab-btn:hover { background: rgba(255,255,255,0.1); color: #e2e8f0; }
  </style>
</head>
<body class="min-h-screen p-6">

  <!-- Header -->
  <div class="flex items-center justify-between mb-6">
    <div>
      <h1 class="text-2xl font-bold gradient-text">🏙️ 상권 가치 분석 대시보드</h1>
      <p class="text-sm text-gray-400 mt-1">AI 기반 저평가 우량 상권 발굴 시스템</p>
    </div>
    <div class="text-xs text-gray-500">XGBoost + SHAP | 실거래가 기반</div>
  </div>

  <!-- KPI Cards -->
  <div class="grid grid-cols-4 gap-4 mb-6" id="kpi-section">
    {% if metrics %}
    <div class="kpi-card p-4">
      <div class="text-xs text-gray-400 mb-1">R² Score</div>
      <div class="text-2xl font-bold text-blue-400">{{ metrics.r2 }}</div>
      <div class="text-xs text-gray-500 mt-1">모델 설명력</div>
    </div>
    <div class="kpi-card p-4">
      <div class="text-xs text-gray-400 mb-1">MAE</div>
      <div class="text-2xl font-bold text-purple-400">{{ metrics.mae }}</div>
      <div class="text-xs text-gray-500 mt-1">평균절대오차</div>
    </div>
    {% endif %}
    <div class="kpi-card p-4">
      <div class="text-xs text-gray-400 mb-1">분석 격자 수</div>
      <div class="text-2xl font-bold text-green-400">{{ grid_count }}</div>
      <div class="text-xs text-gray-500 mt-1">500m × 500m</div>
    </div>
    <div class="kpi-card p-4">
      <div class="text-xs text-gray-400 mb-1">저평가 추천 지역</div>
      <div class="text-2xl font-bold text-red-400">{{ undervalued_count }}</div>
      <div class="text-xs text-gray-500 mt-1">갭 +10% 이상</div>
    </div>
  </div>

  <div class="grid grid-cols-3 gap-4">

    <!-- 파이프라인 실행 패널 -->
    <div class="glass p-4 col-span-1">
      <h2 class="font-semibold text-sm text-gray-300 mb-3">⚙️ 파이프라인 실행</h2>
      <div class="space-y-2">
        {% for step in steps %}
        <button class="step-btn w-full text-left px-3 py-2 rounded-lg text-sm
          {% if step.done %}bg-green-900 border border-green-700 text-green-300
          {% else %}bg-indigo-900 border border-indigo-700 text-indigo-200{% endif %}"
          onclick="runStep('{{ step.script }}')"
          {% if step.running %}disabled{% endif %}>
          {% if step.done %}✅{% else %}▶{% endif %}
          {{ step.name }}
        </button>
        {% endfor %}
      </div>
      <div class="mt-3">
        <div class="text-xs text-gray-500 mb-1">실행 로그</div>
        <div id="log-area">파이프라인을 실행하면 여기에 로그가 표시됩니다...</div>
      </div>
    </div>

    <!-- 메인 분석 영역 -->
    <div class="col-span-2">
      <!-- 탭 -->
      <div class="flex gap-2 mb-3">
        <button class="tab-btn active" onclick="showTab('map')">🗺️ 저평가 지도</button>
        <button class="tab-btn" onclick="showTab('importance')">📊 브랜드 영향력</button>
        <button class="tab-btn" onclick="showTab('shap')">🔬 SHAP 분석</button>
        <button class="tab-btn" onclick="showTab('scatter')">📈 예측 정확도</button>
      </div>

      <div id="tab-map" class="tab-content">
        {% if map_ready %}
        <iframe src="/map" width="100%" height="480px"></iframe>
        {% else %}
        <div class="glass flex items-center justify-center h-64 text-gray-500 text-sm">
          지도가 없습니다. 파이프라인 1~4단계를 실행해주세요.
        </div>
        {% endif %}
      </div>

      <div id="tab-importance" class="tab-content hidden">
        {% if charts.importance %}
        <img src="/chart/feature_importance.png" class="w-full rounded-lg" alt="Feature Importance">
        {% else %}
        <div class="glass flex items-center justify-center h-64 text-gray-500 text-sm">
          3단계 모델 학습 후 생성됩니다.
        </div>
        {% endif %}
      </div>

      <div id="tab-shap" class="tab-content hidden">
        {% if charts.shap %}
        <img src="/chart/shap_summary.png" class="w-full rounded-lg" alt="SHAP Summary">
        {% else %}
        <div class="glass flex items-center justify-center h-64 text-gray-500 text-sm">
          3단계 모델 학습 후 생성됩니다.
        </div>
        {% endif %}
      </div>

      <div id="tab-scatter" class="tab-content hidden">
        {% if charts.scatter %}
        <img src="/chart/scatter_plot.png" class="w-full rounded-lg" alt="Scatter Plot">
        {% else %}
        <div class="glass flex items-center justify-center h-64 text-gray-500 text-sm">
          3단계 모델 학습 후 생성됩니다.
        </div>
        {% endif %}
      </div>
    </div>
  </div>

  <!-- 저평가 상권 테이블 -->
  {% if opportunities %}
  <div class="glass mt-4 p-4">
    <div class="flex items-center justify-between mb-3">
      <h2 class="font-semibold text-sm text-gray-300">🏆 저평가 추천 상권 TOP {{ opportunities|length }}</h2>
      <a href="/download/top_opportunities.csv"
         class="text-xs bg-indigo-900 border border-indigo-700 text-indigo-300 px-3 py-1 rounded-lg hover:bg-indigo-800 transition">
        ⬇ CSV 다운로드
      </a>
    </div>
    <div class="overflow-x-auto">
      <table class="w-full text-xs">
        <thead>
          <tr class="text-gray-400 border-b border-gray-700">
            <th class="text-left py-2 px-2">순위</th>
            <th class="text-left py-2 px-2">지역</th>
            <th class="text-right py-2 px-2">실제 공시지가</th>
            <th class="text-right py-2 px-2">예측 가치</th>
            <th class="text-right py-2 px-2">갭(저평가율)</th>
            <th class="text-left py-2 px-2">평가</th>
          </tr>
        </thead>
        <tbody>
        {% for i, row in opportunities %}
          <tr class="border-b border-gray-800 hover:bg-gray-800 transition">
            <td class="py-2 px-2 text-gray-400">{{ i + 1 }}</td>
            <td class="py-2 px-2 font-medium">{{ row.get('region', '알수없음') }}</td>
            <td class="py-2 px-2 text-right text-gray-300">{{ "{:,.0f}".format(row.get('actual_price', 0)) }}원</td>
            <td class="py-2 px-2 text-right text-blue-300">{{ "{:,.0f}".format(row.get('predicted_value', 0)) }}원</td>
            <td class="py-2 px-2 text-right font-bold
              {% if row.get('gap_pct', 0) > 20 %}text-red-400
              {% elif row.get('gap_pct', 0) > 10 %}text-orange-400
              {% else %}text-green-400{% endif %}">
              {{ "{:+.1f}".format(row.get('gap_pct', 0)) }}%
            </td>
            <td class="py-2 px-2">
              {% if row.get('gap_pct', 0) > 20 %}
              <span class="badge-hot text-xs px-2 py-0.5 rounded-full">강력 저평가</span>
              {% elif row.get('gap_pct', 0) > 10 %}
              <span class="badge-ok text-xs px-2 py-0.5 rounded-full">저평가</span>
              {% else %}
              <span class="badge-over text-xs px-2 py-0.5 rounded-full">적정</span>
              {% endif %}
            </td>
          </tr>
        {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
  {% endif %}

</body>
<script>
function showTab(name) {
  document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
  document.querySelectorAll('.tab-btn').forEach(el => el.classList.remove('active'));
  document.getElementById('tab-' + name).classList.remove('hidden');
  event.target.classList.add('active');
}

function runStep(script) {
  const log = document.getElementById('log-area');
  log.innerHTML += `\\n▶ ${script} 실행 중...\\n`;
  log.scrollTop = log.scrollHeight;

  fetch('/run/' + script)
    .then(r => r.json())
    .then(data => {
      log.innerHTML += data.output || '';
      log.innerHTML += data.error ? `\\n오류: ${data.error}` : '\\n✅ 완료\\n';
      log.scrollTop = log.scrollHeight;
      setTimeout(() => location.reload(), 1500);
    })
    .catch(e => {
      log.innerHTML += `\\n네트워크 오류: ${e}\\n`;
    });
}
</script>
</html>
"""


def parse_metrics():
    path = os.path.join(RESULTS_DIR, "metrics.txt")
    if not os.path.exists(path):
        return None
    metrics = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if ":" in line:
                key, val = line.strip().split(":", 1)
                metrics[key.strip()] = val.strip()
    return {
        "r2": metrics.get("R2 Score", "—"),
        "mae": metrics.get("MAE", "—"),
        "rmse": metrics.get("RMSE", "—"),
    }


def load_opportunities():
    path = os.path.join(RESULTS_DIR, "top_opportunities.csv")
    if not os.path.exists(path):
        return []
    df = pd.read_csv(path)
    if "region" not in df.columns and "행정구" in df.columns:
        df["region"] = df["행정구"]
    return list(enumerate(df.to_dict("records")))


PIPELINE_STEPS = [
    {"name": "1. 데이터 수집", "script": "1_data_acquisition"},
    {"name": "2. 전처리 & 격자화", "script": "2_data_preprocessing"},
    {"name": "3. 모델 학습 (XGBoost+SHAP)", "script": "3_model_training"},
    {"name": "4. 분석 & 시각화", "script": "4_analysis_visualization"},
]


def check_step_done(script: str) -> bool:
    done_markers = {
        "1_data_acquisition": os.path.join(".tmp/raw", "nrg_trade_raw.csv"),
        "2_data_preprocessing": os.path.join(".tmp/processed", "merged_grid_data.csv"),
        "3_model_training": os.path.join(".tmp/models", "xgb_model.pkl"),
        "4_analysis_visualization": os.path.join(RESULTS_DIR, "undervalued_3d_map.html"),
    }
    marker = done_markers.get(script, "")
    return bool(marker and os.path.exists(marker))


@app.route("/")
def index():
    metrics = parse_metrics()
    opportunities = load_opportunities()

    preds_path = os.path.join(RESULTS_DIR, "predictions.csv")
    grid_count = 0
    undervalued_count = 0
    if os.path.exists(preds_path):
        df = pd.read_csv(preds_path)
        grid_count = len(df)
        undervalued_count = int((df.get("gap_pct", pd.Series(dtype=float)) > 10).sum())

    steps = [
        {**s, "done": check_step_done(s["script"]), "running": False}
        for s in PIPELINE_STEPS
    ]

    charts = {
        "importance": os.path.exists(os.path.join(RESULTS_DIR, "feature_importance.png")),
        "shap": os.path.exists(os.path.join(RESULTS_DIR, "shap_summary.png")),
        "scatter": os.path.exists(os.path.join(RESULTS_DIR, "scatter_plot.png")),
    }
    map_ready = os.path.exists(os.path.join(RESULTS_DIR, "undervalued_3d_map.html"))

    return render_template_string(
        DASHBOARD_HTML,
        metrics=metrics,
        opportunities=opportunities,
        grid_count=grid_count,
        undervalued_count=undervalued_count,
        steps=steps,
        charts=charts,
        map_ready=map_ready,
    )


@app.route("/map")
def serve_map():
    # 3D 지도 우선, 없으면 기본 지도
    for name in ["undervalued_3d_map.html", "undervalued_map.html"]:
        if os.path.exists(os.path.join(RESULTS_DIR, name)):
            return send_from_directory(RESULTS_DIR, name)
    return "지도 파일이 없습니다. 4단계를 실행해주세요.", 404


@app.route("/chart/<filename>")
def serve_chart(filename):
    return send_from_directory(RESULTS_DIR, filename)


@app.route("/download/<filename>")
def download_file(filename):
    return send_from_directory(RESULTS_DIR, filename, as_attachment=True)


@app.route("/run/<script_name>")
def run_script(script_name):
    allowed = {s["script"] for s in PIPELINE_STEPS}
    if script_name not in allowed:
        return jsonify({"error": "허용되지 않은 스크립트"}), 403

    script_path = os.path.join(EXECUTION_DIR, f"{script_name}.py")
    project_root = os.path.abspath(os.path.join(EXECUTION_DIR, ".."))

    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            timeout=300,
            cwd=project_root,
        )
        output = result.stdout[-3000:] if result.stdout else ""
        error = result.stderr[-1000:] if result.returncode != 0 else ""
        return jsonify({"output": output, "error": error, "returncode": result.returncode})
    except subprocess.TimeoutExpired:
        return jsonify({"error": "시간 초과 (5분). 직접 터미널에서 실행해주세요."})
    except Exception as e:
        return jsonify({"error": str(e)})


def main():
    print("=== [Layer 3] Starting Web Dashboard ===")
    port = int(os.environ.get("DASHBOARD_PORT", 5050))
    print(f"대시보드: http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)


if __name__ == "__main__":
    main()
