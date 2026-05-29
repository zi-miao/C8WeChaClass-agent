---
name: submission-tracker
description: Track challenge submissions from WeChat group
category: class-management
---

# Submission Tracker Skill

跟踪学生挑战提交状态，自动检测提交事件。

## 使用方式

```python
from submission_detector import SubmissionDetector

detector = SubmissionDetector("config/challenges.yaml")
result = detector.detect(classified_messages)

# 查看提交矩阵
for sid, data in result["matrix"].items():
    print(f"{data['name']}: {list(data['challenges'].keys())}")

# 查看缺失提交
for m in result["missing"]:
    print(f"{m['student_name']} 未提交 {m['challenge_id']}")
```

## 输出结构

```json
{
  "submissions": [...],
  "matrix": {
    "zhangsan_wx": {
      "name": "张三",
      "challenges": {
        "C1": { "level_claimed": "Bronze", "status": "received", ... }
      }
    }
  },
  "missing": [{ "student_id": "...", "challenge_id": "C8" }]
}
```
