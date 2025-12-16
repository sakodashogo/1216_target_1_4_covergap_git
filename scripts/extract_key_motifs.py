#!/usr/bin/env python3
"""
scripts/extract_key_motifs.py

【修正版】
「カバーギャップ条件」のみに基づいてキーモチーフを抽出するスクリプト。
分析ステップ (analyze_coverage_gaps.py) で特定された RDF/ADF のギャップ（テストデータで頻出だが訓練データに不足している領域）
を読み込み、その不足量 (difference) をスコアとして `key_motifs.json` を生成する。

変更点:
- 外挿原子 (outliers.csv) との照合プロセスを削除しました。
- キーモチーフのスコアは、カバーギャップの大きさ (difference) そのものとなります。
"""
import sys
import json
from pathlib import Path
import argparse

# --- ANSIカラーコード ---
RESET = "\033[0m"
BOLD = "\033[1m"
GREEN = "\033[32m"
CYAN = "\033[36m"
YELLOW = "\033[33m"
RED = "\033[31m"

def log(message, level="INFO"):
    colors = {"INFO": GREEN, "DEBUG": CYAN, "WARN": YELLOW, "ERROR": RED}
    print(f"{colors.get(level, RESET)}[{level}]{RESET} {message}", file=sys.stderr)

def main():
    parser = argparse.ArgumentParser(description="Extract key structural motifs based on coverage gaps.")
    parser.add_argument('--checkpoint-dir', '-c', type=Path, required=True,
                        help="Path to the experiment's checkpoint directory.")
    args = parser.parse_args()
    
    log("=== Extracting Key Motifs (Coverage Gap Only Mode) ===")
    log("Criteria: Motifs are selected based on RDF/ADF coverage gaps identified in the analysis step.")
    log("Score Definition: Score = Difference (Test density - Train density)")

    # --- パスの設定 ---
    coverage_summary_path = args.checkpoint_dir / "coverage_gap_analysis" / "coverage_gap_summary.json"
    output_json_path = args.checkpoint_dir / "key_motifs.json"

    # --- 必須ファイルの存在チェック ---
    if not coverage_summary_path.exists():
        sys.exit(log(f"Error: coverage_gap_summary.json not found at '{coverage_summary_path}'. Please run analyze_coverage_gaps.py first.", level="ERROR"))

    # --- データの読み込み ---
    log(f"Loading coverage gap summary from: {coverage_summary_path}")
    with open(coverage_summary_path, 'r', encoding='utf-8') as f:
        coverage_data = json.load(f)

    # --- キーモチーフの抽出と整形 ---
    
    # 1. 距離モチーフ (RDF Gaps)
    # coverage_gap_summary.json の 'rdf_gaps' リストを使用
    # 形式: {"key": "Al-Fe", "range": [2.5, 2.6], "difference": 0.05}
    rdf_gaps = coverage_data.get('rdf_gaps', [])
    final_distances = []
    
    for gap in rdf_gaps:
        score = gap.get('difference', 0.0)
        if score <= 0: continue # 念のため正のギャップのみ

        final_distances.append({
            "type": "distance",
            "pair": gap['key'],      # 例: "Al-Fe"
            "range": gap['range'],   # 例: [2.5, 2.6]
            "score": round(score, 4) # 不足量をそのままスコアとする
        })

    # スコア（不足量）が大きい順にソート
    final_distances.sort(key=lambda x: x['score'], reverse=True)


    # 2. 角度モチーフ (ADF Gaps)
    # coverage_gap_summary.json の 'adf_gaps' リストを使用
    # 形式: {"key": "Al-Fe-(Pt)", "range": [90.0, 95.0], "difference": 0.02}
    adf_gaps = coverage_data.get('adf_gaps', [])
    final_angles = []

    for gap in adf_gaps:
        score = gap.get('difference', 0.0)
        if score <= 0: continue

        final_angles.append({
            "type": "angle",
            "triplet": gap['key'],   # 例: "Al-Fe-(Pt)"
            "range": gap['range'],   # 例: [90.0, 95.0]
            "score": round(score, 4) # 不足量をそのままスコアとする
        })

    # スコア（不足量）が大きい順にソート
    final_angles.sort(key=lambda x: x['score'], reverse=True)


    # --- 結果の保存 ---
    key_motifs = {
        "target_distances": final_distances,
        "target_angles": final_angles
    }

    with open(output_json_path, 'w', encoding='utf-8') as f:
        json.dump(key_motifs, f, indent=2)

    log(f"Key motifs saved to: {output_json_path}")
    log(f"  -> Extracted {len(final_distances)} distance motifs")
    log(f"  -> Extracted {len(final_angles)} angle motifs")

    print("\n--- Top 10 Key Motifs (Distances: based on RDF Gap) ---")
    if final_distances:
        for item in final_distances[:10]:
            print(f"  - Pair: {item['pair']}, Range: {item['range']}, Score (Diff): {item['score']:.4f}")
    else:
        print("  - No significant distance gaps found.")
    
    print("\n--- Top 10 Key Motifs (Angles: based on ADF Gap) ---")
    if final_angles:
        for item in final_angles[:10]:
            print(f"  - Triplet: {item['triplet']}, Range: {item['range']}, Score (Diff): {item['score']:.4f}")
    else:
        print("  - No significant angle gaps found.")

if __name__ == '__main__':
    main()