"""
C8 Level 2 — Submission Detector (提交检测器)
自动检测文件上传+命名规范匹配，创建Submission记录
"""

import json
import re
from datetime import datetime
from typing import Optional


class SubmissionDetector:
    """检测并记录挑战提交事件"""
    
    def __init__(self, config_path: str = "config/challenges.json"):
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        self.challenges = {ch["id"]: ch for ch in config.get("challenges", [])}
    
    def detect(self, messages: list) -> dict:
        """
        从消息中检测提交事件
        返回: { submissions: [...], matrix: {...} }
        """
        submissions = []
        
        for msg in messages:
            if msg.get("intent") != "submission":
                continue
            
            sub = self._create_submission(msg)
            if sub:
                submissions.append(sub)
        
        # 构建学生×挑战矩阵
        matrix = self._build_matrix(submissions)
        
        # 检测缺失提交
        missing = self._find_missing(submissions, messages)
        
        return {
            "submissions": submissions,
            "matrix": matrix,
            "missing": missing,
            "total": len(submissions),
        }
    
    def _create_submission(self, msg: dict) -> Optional[dict]:
        content = msg.get("content", "")
        sender = msg.get("sender", {})
        challenge_ref = msg.get("challenge_ref", "")
        level = msg.get("level_claimed", "Bronze")
        
        if not challenge_ref:
            return None
        
        return {
            "student_id": sender.get("wechat_id", ""),
            "student_name": sender.get("nickname", ""),
            "challenge_id": challenge_ref,
            "level_claimed": level,
            "timestamp": msg.get("timestamp", ""),
            "msg_id": msg.get("msg_id", ""),
            "files": [
                {
                    "name": f"{challenge_ref}-{level}-{sender.get('nickname', '')}",
                    "type": msg.get("type", "file"),
                    "path": msg.get("media_ref", ""),
                }
            ],
            "status": "received",
        }
    
    def _build_matrix(self, submissions: list) -> dict:
        """构建学生×挑战的提交矩阵"""
        matrix = {}
        for sub in submissions:
            sid = sub["student_id"]
            cid = sub["challenge_id"]
            if sid not in matrix:
                matrix[sid] = {"name": sub["student_name"], "challenges": {}}
            matrix[sid]["challenges"][cid] = sub
        return matrix
    
    def _find_missing(self, submissions: list, messages: list) -> list:
        """找出应该提交但未提交的挑战"""
        # 从消息中识别出所有学生
        students = {}
        for msg in messages:
            sender = msg.get("sender", {})
            sid = sender.get("wechat_id", "")
            name = sender.get("nickname", "")
            if sid:
                students[sid] = name
        
        submitted = {(s["student_id"], s["challenge_id"]) for s in submissions}
        
        missing = []
        for sid, sname in students.items():
            for cid in self.challenges:
                if (sid, cid) not in submitted:
                    missing.append({
                        "student_id": sid,
                        "student_name": sname,
                        "challenge_id": cid,
                    })
        
        return missing


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 Submission Detector — 提交检测器")
    parser.add_argument("--input", default="data/linked.jsonl")
    parser.add_argument("--output", default="data/submissions.json")
    parser.add_argument("--config", default="config/challenges.yaml")
    
    args = parser.parse_args()
    
    messages = []
    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                messages.append(json.loads(line))
    
    detector = SubmissionDetector(args.config)
    result = detector.detect(messages)
    
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"[OK] 检测到 {result['total']} 个提交事件, "
          f"{len(result['missing'])} 个缺失提交 → {args.output}")
    print(f"     涉及学生: {len(result['matrix'])} 人")
    print(f"     涉及挑战: {len(set(s['challenge_id'] for s in result['submissions']))} 个")


if __name__ == "__main__":
    main()
