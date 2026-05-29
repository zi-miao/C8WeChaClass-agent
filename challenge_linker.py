"""
C8 Level 2 — Challenge Linker (挑战关联器)
将消息关联到具体挑战（C1-C8）
"""

import json
import re
from typing import Optional


class ChallengeLinker:
    """将消息关联到具体挑战"""
    
    def __init__(self, config_path: str = "config/challenges.json"):
        self.challenges = self._load_challenges(config_path)
    
    def _load_challenges(self, config_path: str) -> list:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
        return config.get("challenges", [])
    
    def link(self, messages: list) -> list:
        """为消息添加挑战关联"""
        for msg in messages:
            content = msg.get("content", "")
            challenge_ref = self._find_challenge(content)
            msg["challenge_ref"] = challenge_ref or msg.get("challenge_ref", "")
        return messages
    
    def _find_challenge(self, text: str) -> Optional[str]:
        """查找文本关联的挑战"""
        for ch in self.challenges:
            for kw in ch.get("signal_keywords", []):
                if kw.lower() in text.lower():
                    return ch["id"]
        return None
    
    def link_submissions(self, classified: list) -> list:
        """为提交类消息添加详细的挑战和级别信息"""
        for msg in classified:
            if msg.get("intent") != "submission":
                continue
            content = msg.get("content", "")
            level = self._extract_level(content)
            msg["level_claimed"] = level
        return classified
    
    def _extract_level(self, text: str) -> str:
        levels = ["Platinum", "Gold", "Silver", "Bronze"]
        for level in levels:
            if level.lower() in text.lower():
                return level
        return "Bronze"


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 Challenge Linker — 挑战关联器")
    parser.add_argument("--input", default="data/classified.jsonl")
    parser.add_argument("--output", default="data/linked.jsonl")
    parser.add_argument("--config", default="config/challenges.yaml")
    
    args = parser.parse_args()
    
    messages = []
    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                messages.append(json.loads(line))
    
    linker = ChallengeLinker(args.config)
    messages = linker.link(messages)
    messages = linker.link_submissions(messages)
    
    with open(args.output, "w", encoding="utf-8") as f:
        for m in messages:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")
    
    linked = sum(1 for m in messages if m.get("challenge_ref"))
    submissions = sum(1 for m in messages if m.get("intent") == "submission")
    print(f"[OK] 关联完成: {linked} 条关联到挑战, {submissions} 个提交事件 → {args.output}")


if __name__ == "__main__":
    main()
