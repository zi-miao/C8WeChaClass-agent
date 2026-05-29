# C8 WeChat Class Management Agent

把微信群变成Agent可调用的班级管理系统。

## 架构

- **Layer 1**: WeChat Channel Adapter — 数据桥接
- **Layer 2**: Agent Runtime — 认知层
- **Layer 3**: Class Management Skills — 技能域
- **Layer 4**: 闭环系统 — 主动管理

## 四级任务

| Level | 名称 | 状态 |
|-------|------|------|
| 🥉 Bronze | 数据桥接 — 让Agent看到群消息 | ✅ |
| 🥈 Silver | 消息分类与信号提取 | ✅ |
| 🥇 Gold | Agent Skill 封装 | ✅ |
| 💎 Platinum | 闭环系统 | ✅ |

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# Level 1: 提取消息
python wechat_bridge.py --group "Elite20" --days 7 --output data/messages.jsonl

# Level 2: 分类消息
python classifier.py --input data/messages.jsonl --output data/classified.jsonl

# 全流程
python run_pipeline.py --group "Elite20" --days 7 --output-dir data/
```
