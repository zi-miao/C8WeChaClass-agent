"""
C8 Level 4 — Watcher Agent (群监控代理)
定期拉取新消息，增量处理，更新属性图状态
"""

import json
import os
import time
from datetime import datetime, timezone
from typing import Optional


class WatcherAgent:
    """群监控代理 — 增量处理新消息"""
    
    def __init__(self, checkpoint_file: str = "data/checkpoint.json"):
        self.checkpoint_file = checkpoint_file
        self.checkpoint = self._load_checkpoint()
    
    def _load_checkpoint(self) -> dict:
        if os.path.exists(self.checkpoint_file):
            with open(self.checkpoint_file, "r") as f:
                return json.load(f)
        return {"last_msg_id": "", "last_run": "", "total_processed": 0}
    
    def _save_checkpoint(self, last_msg_id: str, total: int):
        self.checkpoint["last_msg_id"] = last_msg_id
        self.checkpoint["last_run"] = datetime.now(timezone.utc).isoformat()
        self.checkpoint["total_processed"] = total
        os.makedirs(os.path.dirname(self.checkpoint_file) or ".", exist_ok=True)
        with open(self.checkpoint_file, "w") as f:
            json.dump(self.checkpoint, f, indent=2)
    
    def run_once(self, messages: list) -> dict:
        """运行一次监控检查"""
        last_id = self.checkpoint.get("last_msg_id", "")
        
        # 找到新消息
        new_messages = []
        found_last = not last_id  # 如果没有checkpoint，全部是新消息
        
        for msg in messages:
            if msg.get("msg_id", "") == last_id:
                found_last = True
                continue
            if found_last:
                new_messages.append(msg)
        
        if new_messages:
            last_msg_id = new_messages[-1].get("msg_id", "")
            total = self.checkpoint["total_processed"] + len(new_messages)
            self._save_checkpoint(last_msg_id, total)
        
        return {
            "new_count": len(new_messages),
            "total_processed": self.checkpoint["total_processed"],
            "last_run": self.checkpoint["last_run"],
            "new_messages": new_messages,
        }
    
    def status(self) -> dict:
        return {
            "last_msg_id": self.checkpoint.get("last_msg_id", "无"),
            "last_run": self.checkpoint.get("last_run", "从未运行"),
            "total_processed": self.checkpoint.get("total_processed", 0),
        }


class AlertEngine:
    """预警引擎 — 基于规则的异常检测"""
    
    def __init__(self, config: dict = None):
        self.config = config or {
            "deadline_warning_days": 3,
            "silent_days_threshold": 7,
            "submission_rate_threshold": 0.3,
        }
    
    def check(self, profiles: list, submissions: dict, challenges_cfg: list) -> list:
        """检查所有预警规则"""
        alerts = []
        
        # 规则1: 沉默学生检测
        alerts.extend(self._check_silent_students(profiles))
        
        # 规则2: 提交率预警
        alerts.extend(self._check_submission_rate(submissions, challenges_cfg))
        
        # 规则3: 活跃度下降
        alerts.extend(self._check_activity_drop(profiles))
        
        return alerts
    
    def _check_silent_students(self, profiles: list) -> list:
        alerts = []
        threshold = self.config["silent_days_threshold"]
        now = datetime.now(timezone.utc)
        
        for p in profiles:
            last_active = p.get("metrics", {}).get("last_active", "")
            if last_active:
                try:
                    last = datetime.fromisoformat(last_active)
                    days_silent = (now - last).days
                    if days_silent >= threshold:
                        alerts.append({
                            "type": "silent_student",
                            "severity": "warning",
                            "student": p["name"],
                            "message": f"{p['name']} 已沉默 {days_silent} 天",
                            "days_silent": days_silent,
                        })
                except (ValueError, TypeError):
                    pass
        
        return alerts
    
    def _check_submission_rate(self, submissions: dict, challenges_cfg: list) -> list:
        alerts = []
        matrix = submissions.get("matrix", {})
        total_students = len(matrix)
        
        if total_students == 0:
            return alerts
        
        # 统计每个挑战的提交数
        challenge_counts = {}
        for sid, data in matrix.items():
            for cid in data.get("challenges", {}):
                challenge_counts[cid] = challenge_counts.get(cid, 0) + 1
        
        threshold = self.config["submission_rate_threshold"]
        for cid, count in challenge_counts.items():
            rate = count / total_students
            if rate < threshold:
                alerts.append({
                    "type": "low_submission_rate",
                    "severity": "critical",
                    "challenge": cid,
                    "message": f"{cid} 提交率仅 {rate:.0%} ({count}/{total_students})",
                    "rate": rate,
                })
        
        return alerts
    
    def _check_activity_drop(self, profiles: list) -> list:
        alerts = []
        for p in profiles:
            m = p.get("metrics", {})
            if m.get("message_count", 0) > 5 and m.get("active_days", 0) <= 2:
                alerts.append({
                    "type": "activity_drop",
                    "severity": "info",
                    "student": p["name"],
                    "message": f"{p['name']} 活跃度下降: {m['active_days']}天/{m['message_count']}条",
                })
        return alerts


class ReportEngine:
    """报告引擎 — 自动生成周报/月报"""
    
    def generate_weekly(self, profiles: list, submissions: dict, qa_pairs: list, alerts: list) -> str:
        """生成周报 Markdown"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        report = f"# 班级周报\n\n生成时间: {now}\n\n"
        
        # 提交统计
        sub_list = submissions.get("submissions", [])
        report += f"## 提交统计\n\n本周新增提交 **{len(sub_list)}** 件\n\n"
        
        # 挑战完成率
        challenge_stats = {}
        for sub in sub_list:
            cid = sub["challenge_id"]
            challenge_stats[cid] = challenge_stats.get(cid, 0) + 1
        
        if challenge_stats:
            report += "| 挑战 | 提交数 |\n|------|--------|\n"
            for cid, count in sorted(challenge_stats.items()):
                bar = "█" * min(count, 10)
                report += f"| {cid} | {count} {bar}|\n"
            report += "\n"
        
        # 活跃学生
        sorted_profiles = sorted(profiles, key=lambda p: -p["metrics"]["message_count"])
        report += f"## 最活跃学生 Top 5\n\n"
        for i, p in enumerate(sorted_profiles[:5], 1):
            m = p["metrics"]
            report += f"{i}. **{p['name']}** — {m['message_count']}条消息, "
            report += f"{m['question_count']}问, {m['answer_count']}答, {m['submission_count']}提交\n"
        
        # Q&A
        if qa_pairs:
            report += f"\n## 最佳问答\n\n"
            sorted_qa = sorted(qa_pairs, key=lambda q: q.get("quality_score", 0), reverse=True)
            for qa in sorted_qa[:3]:
                report += f"- Q: {qa['question'][:50]}...\n"
                report += f"  A: {qa['answers'][0]['answer_text'][:50]}...\n"
        
        # 预警
        if alerts:
            report += f"\n## 预警信息\n\n"
            for a in alerts:
                emoji = {"critical": "🚨", "warning": "⚠️", "info": "ℹ️"}.get(a["severity"], "📌")
                report += f"- {emoji} {a['message']}\n"
        
        return report


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 Level 4 — 闭环系统")
    parser.add_argument("--action", choices=["watch", "check", "report"], default="check",
                        help="watch: 增量监控 | check: 预警检查 | report: 生成周报")
    parser.add_argument("--messages", default="data/linked.jsonl")
    parser.add_argument("--submissions", default="data/submissions.json")
    parser.add_argument("--qa-pairs", default="data/qa_pairs.json")
    parser.add_argument("--profiles", default="data/profiles.json")
    parser.add_argument("--output", default="data/weekly_report.md")
    
    args = parser.parse_args()
    
    # 加载数据
    messages = []
    with open(args.messages, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                messages.append(json.loads(line))
    
    with open(args.submissions, "r", encoding="utf-8") as f:
        submissions = json.load(f)
    
    with open(args.qa_pairs, "r", encoding="utf-8") as f:
        qa_pairs = json.load(f)
    
    with open(args.profiles, "r", encoding="utf-8") as f:
        profiles = json.load(f)
    
    if args.action == "watch":
        watcher = WatcherAgent()
        result = watcher.run_once(messages)
        print(f"[INFO] Watcher: 新增 {result['new_count']} 条, "
              f"总计处理 {result['total_processed']} 条")
    
    elif args.action == "check":
        engine = AlertEngine()
        alerts = engine.check(profiles, submissions, [])
        print(f"[INFO] 预警检查: 发现 {len(alerts)} 个预警")
        for a in alerts:
            emoji = {"critical": "🚨", "warning": "⚠️", "info": "ℹ️"}.get(a["severity"], "📌")
            print(f"  {emoji} [{a['type']}] {a['message']}")
    
    elif args.action == "report":
        engine = AlertEngine()
        alerts = engine.check(profiles, submissions, [])
        reporter = ReportEngine()
        report = reporter.generate_weekly(profiles, submissions, qa_pairs, alerts)
        
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        
        print(f"[OK] 周报已生成 → {args.output}")
        print(report[:500] + "...")


if __name__ == "__main__":
    main()
