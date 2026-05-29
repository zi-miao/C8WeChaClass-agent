---
name: msg-classifier
description: Classify WeChat messages by intent and link to challenges
category: class-management
---

# Message Classifier Skill

自动分类微信群消息：提交检测、问答提取、讨论识别。

## 使用方式

```bash
# 分类消息
python classifier.py --input data/messages.jsonl --output data/classified.jsonl

# 关联挑战
python challenge_linker.py --input data/classified.jsonl --output data/linked.jsonl

# 检测提交
python submission_detector.py --input data/linked.jsonl --output data/submissions.json

# 提取问答对
python qa_extractor.py --input data/linked.jsonl --output data/qa_pairs.json
```

## 分类标签

| 标签 | 说明 | 识别方式 |
|------|------|----------|
| submission | 挑战提交 | 文件上传 + 命名规范匹配 |
| question | 提问 | 问句模式匹配 |
| answer | 回答 | 回复模式匹配 |
| discussion | 讨论 | 话题开启 |
| resource | 资源分享 | 链接/文件分享 |
| social | 日常闲聊 | 默认分类 |

## 挑战列表

C1(C1) → C2A(C2A) → C3(C3) → C3C(C3C) → C4(C4) → C4B(C4B) → C4C(C4C) → C5(C5) → C5A(C5A) → C6A(C6A) → C8(C8)
