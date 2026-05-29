"""
C8 — 全流程Pipeline
一键运行 Level 1 → Level 4
"""

import argparse
import json
import os
import sys

# 确保当前目录在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run_pipeline(group: str, days: int, output_dir: str, mock: bool = True):
    """运行全流程"""
    os.makedirs(output_dir, exist_ok=True)
    
    print("=" * 60)
    print("C8 微信群班级管理系统 — 全流程Pipeline")
    print("=" * 60)
    
    # ── Level 1: 数据桥接 ──
    print("\n[Level 1] 数据桥接...")
    from wechat_bridge import _generate_mock_messages
    
    messages = _generate_mock_messages(group, days)
    msg_path = os.path.join(output_dir, "messages.jsonl")
    with open(msg_path, "w", encoding="utf-8") as f:
        for msg in messages:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")
    print(f"  → {len(messages)} 条消息 → {msg_path}")
    
    # ── Level 2a: 消息分类 ──
    print("\n[Level 2a] 消息分类...")
    from classifier import classify_messages
    classified = classify_messages(messages)
    clf_path = os.path.join(output_dir, "classified.jsonl")
    with open(clf_path, "w", encoding="utf-8") as f:
        for m in classified:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    
    intents = {}
    for m in classified:
        i = m.get("intent", "unknown")
        intents[i] = intents.get(i, 0) + 1
    print(f"  → 分类结果: {intents}")
    
    # ── Level 2b: 挑战关联 ──
    print("\n[Level 2b] 挑战关联...")
    from challenge_linker import ChallengeLinker
    linker = ChallengeLinker("config/challenges.json")
    linked = linker.link(classified)
    linked = linker.link_submissions(linked)
    link_path = os.path.join(output_dir, "linked.jsonl")
    with open(link_path, "w", encoding="utf-8") as f:
        for m in linked:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    linked_count = sum(1 for m in linked if m.get("challenge_ref"))
    print(f"  → {linked_count} 条关联到挑战")
    
    # ── Level 2c: 提交检测 ──
    print("\n[Level 2c] 提交检测...")
    from submission_detector import SubmissionDetector
    detector = SubmissionDetector("config/challenges.json")
    submissions = detector.detect(linked)
    sub_path = os.path.join(output_dir, "submissions.json")
    with open(sub_path, "w", encoding="utf-8") as f:
        json.dump(submissions, f, ensure_ascii=False, indent=2)
    print(f"  → {submissions['total']} 个提交事件, {len(submissions['missing'])} 个缺失")
    
    # ── Level 2d: Q&A 提取 ──
    print("\n[Level 2d] Q&A 提取...")
    from qa_extractor import QAExtractor
    extractor = QAExtractor()
    qa_pairs = extractor.extract(linked)
    qa_path = os.path.join(output_dir, "qa_pairs.json")
    with open(qa_path, "w", encoding="utf-8") as f:
        json.dump(qa_pairs, f, ensure_ascii=False, indent=2)
    print(f"  → {len(qa_pairs)} 个问答对")
    
    # ── Level 3a: 学生画像 ──
    print("\n[Level 3a] 学生画像...")
    from student_profiler import StudentProfiler
    profiler = StudentProfiler()
    profiles = profiler.build(linked, submissions)
    prof_path = os.path.join(output_dir, "profiles.json")
    with open(prof_path, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)
    print(f"  → {len(profiles)} 个学生画像")
    
    # ── Level 3b: 属性图 ──
    print("\n[Level 3b] 属性图...")
    from property_graph import build_graph_from_data
    db_path = os.path.join(output_dir, "class_graph.db")
    graph = build_graph_from_data(linked, submissions, qa_pairs, db_path)
    print(f"  → 属性图已构建: {db_path}")
    
    # 测试自然语言查询
    test_queries = [
        "谁最活跃",
        "常见问题",
    ]
    for q in test_queries:
        result = graph.query(q)
        print(f"    查询「{q}」: {result}")
    graph.close()
    
    # ── Level 4: 预警与报告 ──
    print("\n[Level 4] 预警与报告...")
    from class_engine import AlertEngine, ReportEngine
    engine = AlertEngine()
    alerts = engine.check(profiles, submissions, [])
    print(f"  → 预警: {len(alerts)} 条")
    for a in alerts:
        print(f"    [{a['severity']}] {a['message']}")
    
    reporter = ReportEngine()
    report = reporter.generate_weekly(profiles, submissions, qa_pairs, alerts)
    report_path = os.path.join(output_dir, "weekly_report.md")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"  → 周报已生成: {report_path}")
    
    # ── 汇总 ──
    print("\n" + "=" * 60)
    print("全流程完成！")
    print("=" * 60)
    print(f"\n输出目录: {output_dir}/")
    print(f"  messages.jsonl    — {len(messages)} 条原始消息")
    print(f"  classified.jsonl  — 分类后消息")
    print(f"  linked.jsonl      — 关联挑战后消息")
    print(f"  submissions.json  — {submissions['total']} 个提交记录")
    print(f"  qa_pairs.json     — {len(qa_pairs)} 个问答对")
    print(f"  profiles.json     — {len(profiles)} 个学生画像")
    print(f"  class_graph.db    — 属性图数据库")
    print(f"  weekly_report.md  — 周报")
    
    return {
        "messages": len(messages),
        "submissions": submissions["total"],
        "qa_pairs": len(qa_pairs),
        "profiles": len(profiles),
        "alerts": len(alerts),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="C8 全流程Pipeline")
    parser.add_argument("--group", default="AI+X Elite Class", help="群名称")
    parser.add_argument("--days", type=int, default=14, help="提取天数")
    parser.add_argument("--output-dir", default="data", help="输出目录")
    parser.add_argument("--real", action="store_true", help="使用真实微信数据")
    
    args = parser.parse_args()
    run_pipeline(args.group, args.days, args.output_dir, mock=not args.real)
