"""
C8 Level 3 — Student Profile (学生画像构建器)
从群互动中自动构建学生能力画像
"""

import json
from collections import defaultdict


class StudentProfiler:
    """从群消息和提交数据构建学生画像"""
    
    def __init__(self):
        self.profiles = {}
    
    def build(self, messages: list, submissions: dict) -> list:
        """构建所有学生的画像"""
        # 初始化
        for msg in messages:
            sender = msg.get("sender", {})
            sid = sender.get("wechat_id", "")
            name = sender.get("nickname", "")
            if sid and sid not in self.profiles:
                self.profiles[sid] = {
                    "name": name,
                    "wechat_id": sid,
                    "major": "",
                    "enrollment_date": "",
                    "skill_tags": [],
                    "metrics": {
                        "message_count": 0,
                        "submission_count": 0,
                        "question_count": 0,
                        "answer_count": 0,
                        "discussion_count": 0,
                        "active_days": set(),
                        "last_active": "",
                    },
                    "challenge_progress": {},
                }
        
        # 统计消息
        for msg in messages:
            sender = msg.get("sender", {})
            sid = sender.get("wechat_id", "")
            if sid not in self.profiles:
                continue
            
            p = self.profiles[sid]
            p["metrics"]["message_count"] += 1
            
            intent = msg.get("intent", "")
            if intent == "question":
                p["metrics"]["question_count"] += 1
            elif intent == "answer":
                p["metrics"]["answer_count"] += 1
            elif intent == "discussion":
                p["metrics"]["discussion_count"] += 1
            
            # 活跃天数
            ts = msg.get("timestamp", "")
            day = ts[:10] if ts else ""
            if day:
                p["metrics"]["active_days"].add(day)
            
            if ts > p["metrics"]["last_active"]:
                p["metrics"]["last_active"] = ts
        
        # 统计提交
        for sub in submissions.get("submissions", []):
            sid = sub.get("student_id", "")
            cid = sub.get("challenge_id", "")
            if sid in self.profiles:
                self.profiles[sid]["metrics"]["submission_count"] += 1
                self.profiles[sid]["challenge_progress"][cid] = sub.get("level_claimed", "Bronze")
        
        # 推断技能标签（先转换set为长度）
        for sid, profile in self.profiles.items():
            profile["metrics"]["active_days"] = len(profile["metrics"]["active_days"])
            profile["skill_tags"] = self._infer_skills(profile)
        
        return list(self.profiles.values())
    
    def _infer_skills(self, profile: dict) -> list:
        """从互动模式推断技能"""
        tags = []
        m = profile["metrics"]
        
        if m["answer_count"] >= 3:
            tags.append("乐于助人")
        if m["question_count"] >= 3:
            tags.append("善于提问")
        if m["submission_count"] >= 5:
            tags.append("高效提交")
        if m["discussion_count"] >= 3:
            tags.append("积极参与讨论")
        if m["active_days"] >= 5:
            tags.append("持续活跃")
        
        return tags


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 Student Profiler — 学生画像")
    parser.add_argument("--messages", default="data/linked.jsonl")
    parser.add_argument("--submissions", default="data/submissions.json")
    parser.add_argument("--output", default="data/profiles.json")
    
    args = parser.parse_args()
    
    messages = []
    with open(args.messages, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                messages.append(json.loads(line))
    
    with open(args.submissions, "r", encoding="utf-8") as f:
        submissions = json.load(f)
    
    profiler = StudentProfiler()
    profiles = profiler.build(messages, submissions)
    
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(profiles, f, ensure_ascii=False, indent=2)
    
    print(f"[OK] 构建了 {len(profiles)} 个学生画像 → {args.output}")
    
    # Top 5 活跃
    sorted_profiles = sorted(profiles, key=lambda p: -p["metrics"]["message_count"])
    print(f"\n最活跃学生 Top 5:")
    for p in sorted_profiles[:5]:
        print(f"  {p['name']}: {p['metrics']['message_count']}条消息, "
              f"{p['metrics']['submission_count']}次提交, "
              f"标签: {', '.join(p['skill_tags'])}")


if __name__ == "__main__":
    main()
