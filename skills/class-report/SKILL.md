---
name: class-report
description: Generate weekly reports and alerts for class management
category: class-management
---

# Class Report Skill

自动生成班级周报和预警通知。

## 使用方式

```bash
# 检查预警
python class_engine.py --action check

# 生成周报
python class_engine.py --action report --output data/weekly_report.md

# 增量监控
python class_engine.py --action watch

# 启动Dashboard
python dashboard.py --port 8080
```

## 预警规则

| 规则 | 触发条件 | 级别 |
|------|----------|------|
| 沉默学生 | 7天无消息 | ⚠️ Warning |
| 提交率低 | <30% 学生提交 | 🚨 Critical |
| 活跃度下降 | 消息多但活跃天数少 | ℹ️ Info |

## Dashboard

启动后访问 http://localhost:8080 查看班级仪表盘。
