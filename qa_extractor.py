"""
C8 Level 2 — QA Extractor (Q&A 提取器)
从消息流中提取问答对
"""

import json
import re
from datetime import datetime, timedelta
from typing import Optional


class QAExtractor:
    """从消息流中提取问答对"""
    
    def __init__(self, time_window_minutes: int = 30):
        self.time_window = timedelta(minutes=time_window_minutes)
    
    def extract(self, messages: list) -> list:
        """提取问答对"""
        qa_pairs = []
        
        # 先找出所有question和answer消息
        questions = [m for m in messages if m.get("intent") == "question"]
        answers = [m for m in messages if m.get("intent") == "answer"]
        
        # 匹配问题→答案
        used_answers = set()
        
        for q in questions:
            q_time = self._parse_time(q.get("timestamp", ""))
            q_sender = q.get("sender", {}).get("wechat_id", "")
            
            # 查找此问题后的答案
            matched_answers = []
            for a in answers:
                a_id = a.get("msg_id", "")
                if a_id in used_answers:
                    continue
                
                a_time = self._parse_time(a.get("timestamp", ""))
                a_sender = a.get("sender", {}).get("wechat_id", "")
                
                # 答案必须在问题之后、时间窗口内，且不是提问者自己
                if a_time and q_time and q_time <= a_time <= q_time + self.time_window:
                    if a_sender != q_sender:
                        # 检查是否有回复链
                        reply_to = a.get("reply_to", "")
                        is_reply = reply_to == q.get("msg_id", "")
                        
                        matched_answers.append({
                            "answer_text": a.get("content", ""),
                            "answerer": a.get("sender", {}).get("nickname", ""),
                            "msg_id": a_id,
                            "is_direct_reply": is_reply,
                        })
                        used_answers.add(a_id)
            
            if matched_answers:
                qa_pairs.append({
                    "question": q.get("content", ""),
                    "questioner": q.get("sender", {}).get("nickname", ""),
                    "timestamp": q.get("timestamp", ""),
                    "challenge_ref": q.get("challenge_ref", ""),
                    "answers": matched_answers,
                    "quality_score": self._score_quality(q, matched_answers),
                })
        
        return qa_pairs
    
    def _parse_time(self, ts: str) -> Optional[datetime]:
        try:
            return datetime.fromisoformat(ts)
        except (ValueError, TypeError):
            return None
    
    def _score_quality(self, question: dict, answers: list) -> float:
        """评估问答质量 0-1"""
        score = 0.3  # 基础分
        
        # 有回复链加分
        if any(a["is_direct_reply"] for a in answers):
            score += 0.2
        
        # 答案数量加分
        score += min(len(answers) * 0.1, 0.3)
        
        # 关联到挑战加分
        if question.get("challenge_ref"):
            score += 0.2
        
        return min(score, 1.0)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 QA Extractor — Q&A 提取器")
    parser.add_argument("--input", default="data/linked.jsonl")
    parser.add_argument("--output", default="data/qa_pairs.json")
    parser.add_argument("--window", type=int, default=30, help="问答时间窗口（分钟）")
    
    args = parser.parse_args()
    
    messages = []
    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                messages.append(json.loads(line))
    
    extractor = QAExtractor(time_window_minutes=args.window)
    qa_pairs = extractor.extract(messages)
    
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(qa_pairs, f, ensure_ascii=False, indent=2)
    
    print(f"[OK] 提取 {len(qa_pairs)} 个问答对 → {args.output}")
    
    # 展示示例
    for qa in qa_pairs[:3]:
        print(f"  Q: {qa['question'][:40]}...")
        print(f"  A: {qa['answers'][0]['answer_text'][:40]}...")
        print()


if __name__ == "__main__":
    main()
