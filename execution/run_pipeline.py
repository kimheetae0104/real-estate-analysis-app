"""
파이프라인 전체 실행기
실행: python execution/run_pipeline.py [--from STEP] [--only STEP]

예시:
  python execution/run_pipeline.py              # 전체 실행 (1→2→3→4)
  python execution/run_pipeline.py --from 3     # 3단계부터 실행
  python execution/run_pipeline.py --only 2     # 2단계만 실행
"""
import argparse
import importlib.util
import os
import sys
import time

STEPS = [
    (1, "1_data_acquisition",    "데이터 수집"),
    (2, "2_data_preprocessing",  "전처리 & 격자화"),
    (3, "3_model_training",      "모델 학습 (XGBoost+SHAP)"),
    (4, "4_analysis_visualization", "분석 & 시각화"),
]

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))


def run_step(num: int, script_name: str, label: str) -> bool:
    script_path = os.path.join(SCRIPT_DIR, f"{script_name}.py")
    print(f"\n{'='*60}")
    print(f"  Step {num}: {label}")
    print(f"{'='*60}")

    spec = importlib.util.spec_from_file_location(script_name, script_path)
    mod = importlib.util.module_from_spec(spec)
    # 프로젝트 루트 기준으로 상대경로가 작동하도록
    orig_cwd = os.getcwd()
    os.chdir(PROJECT_ROOT)
    try:
        spec.loader.exec_module(mod)
        mod.main()
        print(f"\n✅ Step {num} 완료")
        return True
    except Exception as e:
        print(f"\n❌ Step {num} 실패: {e}")
        return False
    finally:
        os.chdir(orig_cwd)


def main():
    parser = argparse.ArgumentParser(description="상권분석 파이프라인 실행기")
    parser.add_argument("--from", dest="from_step", type=int, default=1,
                        help="시작 단계 (기본: 1)")
    parser.add_argument("--only", dest="only_step", type=int, default=None,
                        help="특정 단계만 실행")
    args = parser.parse_args()

    start_time = time.time()
    results = []

    for num, script, label in STEPS:
        if args.only_step is not None:
            if num != args.only_step:
                continue
        else:
            if num < args.from_step:
                print(f"  [건너뜀] Step {num}: {label}")
                continue

        ok = run_step(num, script, label)
        results.append((num, label, ok))
        if not ok:
            print(f"\n⚠️  Step {num} 실패로 파이프라인이 중단되었습니다.")
            print("   오류를 수정한 뒤 --from", num, "옵션으로 재시작할 수 있습니다.")
            break

    elapsed = time.time() - start_time
    print(f"\n{'='*60}")
    print(f"  파이프라인 실행 요약 ({elapsed:.1f}초)")
    print(f"{'='*60}")
    for num, label, ok in results:
        status = "✅" if ok else "❌"
        print(f"  {status} Step {num}: {label}")

    if all(ok for _, _, ok in results) and results:
        print("\n🎉 전체 파이프라인 성공! 대시보드를 실행하세요:")
        print("   python execution/5_dashboard.py")


if __name__ == "__main__":
    main()
