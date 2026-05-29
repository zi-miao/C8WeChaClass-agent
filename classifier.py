"""
C8 Level 2 — Message Classifier (消息分类器)
为每条消息打上意图标签：submission, question, answer, discussion, etc.
"""

import json
import re
from typing import Optional


# ── 意图标签 ────────────────────────────────────────────

INTENT_LABELS = [
    "submission",     # 挑战提交 — 包含文件+匹配挑战命名规范
    "question",       # 提问
    "answer",         # 回答
    "discussion",     # 讨论
    "announcement",   # 通知/公告
    "resource",       # 分享资源
    "social",         # 日常闲聊
]


# ── 规则引擎 ────────────────────────────────────────────

class RuleClassifier:
    """基于关键词+正则+消息结构的分类器（Bronze级）"""
    
    def __init__(self):
        self._compile_patterns()
    
    def _compile_patterns(self):
        # 提交检测
        self.submission_patterns = [
            re.compile(r'提交.*(?:C\d[A-Za-z]?|挑战\d)', re.I),
            re.compile(r'(?:C\d[A-Za-z]?|挑战\d).*(?:提交|完成|done|finish)', re.I),
            re.compile(r'提交.*(?:Bronze|Silver|Gold|Platinum)', re.I),
        ]
        
        # 提问检测
        self.question_patterns = [
            re.compile(r'[？?]'),
            re.compile(r'^(?:请问|怎么|如何|为什么|有没有|谁能|哪个)'),
            re.compile(r'(?:怎么做|怎么搞|怎么弄|什么意思|是什么|怎么办|在哪)'),
            re.compile(r'(?:求教|求助|请教|不懂|不会|不明白)'),
            re.compile(r'(?:有没有人|有谁|谁知道|有人会|求)'),
        ]
        
        # 回答检测
        self.answer_patterns = [
            re.compile(r'^(?:参考|看|试试|可以|是的|对|应该|这个)'),
            re.compile(r'(?:这样做|这样搞|这么写|用这个方法|可以参考)'),
            re.compile(r'(?:我做了|我试过|我写过|我用过|我遇到的|我做.*时候)'),
            re.compile(r'(?:答案是|解决方法是|办法是|思路是|步骤大概是|大概是这样)'),
            re.compile(r'分享.*经验|说一下|讲一下'),
        ]
        
        # 讨论检测
        self.discussion_patterns = [
            re.compile(r'(?:讨论|分享一下|有没有人聊|大家觉得|各位觉得)'),
            re.compile(r'(?:我来说|我分享|说说我的|讲一下)'),
        ]
        
        # 通知/公告检测
        self.announcement_patterns = [
            re.compile(r'(?:通知|公告|@all|@全体|deadline|截止日期|DDL)'),
            re.compile(r'(?:请同学们|各位同学|请大家|所有人)'),
        ]
        
        # 资源分享检测
        self.resource_patterns = [
            re.compile(r'https?://'),
            re.compile(r'(?:推荐|分享.*(?:链接|文章|教程|视频|资料|工具))'),
            re.compile(r'(?:github\.com|gitlab\.com)'),
            re.compile(r'(?:pdf|ppt|doc|zip|rar)$', re.I),
        ]
    
    def classify(self, msg: dict) -> dict:
        """对单条消息进行分类，返回带标签的消息"""
        content = msg.get("content", "")
        msg_type = msg.get("type", "")
        media_ref = msg.get("media_ref", "")
        
        result = {**msg, "intent": "social", "confidence": 0.5, "challenge_ref": ""}
        
        # 1. 文件上传 → submission
        if msg_type == "file" or (media_ref and self._is_file_upload(content)):
            result["intent"] = "submission"
            result["confidence"] = 0.9
            challenge = self._extract_challenge(content)
            if challenge:
                result["challenge_ref"] = challenge
            return result
        
        # 2. 含链接 → resource
        if self._matches_any(content, self.resource_patterns):
            result["intent"] = "resource"
            result["confidence"] = 0.8
            return result
        
        # 3. 通知检测
        if self._matches_any(content, self.announcement_patterns):
            result["intent"] = "announcement"
            result["confidence"] = 0.85
            return result
        
        # 4. 提问检测
        if self._matches_any(content, self.question_patterns):
            result["intent"] = "question"
            result["confidence"] = 0.8
            return result
        
        # 5. 回答检测
        if self._matches_any(content, self.answer_patterns):
            result["intent"] = "answer"
            result["confidence"] = 0.7
            return result
        
        # 6. 讨论检测
        if self._matches_any(content, self.discussion_patterns):
            result["intent"] = "discussion"
            result["confidence"] = 0.7
            return result
        
        # 7. 挑战关联检测
        challenge = self._extract_challenge(content)
        if challenge:
            result["challenge_ref"] = challenge
        
        return result
    
    def _matches_any(self, text: str, patterns: list) -> bool:
        return any(p.search(text) for p in patterns)
    
    def _is_file_upload(self, content: str) -> bool:
        return bool(re.search(r'(?:提交|上传|文件|作业|assignment)', content, re.I))
    
    def _extract_challenge(self, content: str) -> str:
        """从内容中提取挑战ID"""
        patterns = [
            r'(C\d[A-Za-z]?)',
            r'挑战(\d[A-Za-z]?)',
            r'Challenge\s*(\d[A-Za-z]?)',
        ]
        for p in patterns:
            m = re.search(p, content, re.I)
            if m:
                ref = m.group(1).upper()
                if not ref.startswith("C"):
                    ref = "C" + ref
                return ref
        return ""


# ── LLM 分类器（可选） ──────────────────────────────────

class LLMClassifier:
    """使用LLM API做意图分类（Silver级）"""
    
    def __init__(self, api_key: str = "", model: str = "deepseek-chat"):
        import os
        self.api_key = api_key or os.environ.get("DEEPSEEK_API_KEY", "")
        self.model = model
    
    def classify(self, msg: dict) -> dict:
        """使用LLM分类（简单实现，可通过API扩展）"""
        # 当前使用规则引擎作为后备
        classifier = RuleClassifier()
        return classifier.classify(msg)


# ── Pipeline ────────────────────────────────────────────

def classify_messages(messages: list, use_llm: bool = False) -> list:
    """对消息列表进行分类"""
    if use_llm:
        classifier = LLMClassifier()
    else:
        classifier = RuleClassifier()
    
    results = []
    for msg in messages:
        classified = classifier.classify(msg)
        results.append(classified)
    
    return results


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 Message Classifier — 消息分类器")
    parser.add_argument("--input", default="data/messages.jsonl", help="输入消息文件")
    parser.add_argument("--output", default="data/classified.jsonl", help="输出分类结果")
    parser.add_argument("--use-llm", action="store_true", help="使用LLM分类（需配置API密钥）")
    
    args = parser.parse_args()
    
    messages = []
    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                messages.append(json.loads(line))
    
    print(f"[INFO] 加载 {len(messages)} 条消息")
    
    results = classify_messages(messages, use_llm=args.use_llm)
    
    with open(args.output, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    
    # 统计
    intents = {}
    for r in results:
        intent = r.get("intent", "unknown")
        intents[intent] = intents.get(intent, 0) + 1
    
    print(f"[OK] 分类完成 → {args.output}")
    for intent, count in sorted(intents.items()):
        print(f"     {intent}: {count}")


if __name__ == "__main__":
    main()
