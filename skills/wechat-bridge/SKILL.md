---
name: wechat-bridge
description: Extract and standardize WeChat group messages for class management
category: class-management
---

# WeChat Bridge Skill

从微信群提取消息，标准化为Agent可处理的JSON格式。

## 使用方式

```bash
# 模拟模式（开发测试用）
python wechat_bridge.py --group "AI+X Elite Class" --days 7 --output data/messages.jsonl --mock

# 真实模式（需要微信数据库密钥）
python wechat_bridge.py --group "AI+X Elite Class" --days 7 --output data/messages.jsonl --db-key <KEY>
```

## 消息格式

每条消息格式为 JSON Line：
```json
{
  "msg_id": "mock_000001",
  "timestamp": "2026-05-20T09:30:00+08:00",
  "sender": {
    "wechat_id": "zhangsan_wx",
    "nickname": "张三"
  },
  "type": "text|file|image|link",
  "content": "消息内容",
  "media_ref": "/mock/files/...",
  "reply_to": "parent_msg_id"
}
```

## 注意事项

- 真实微信数据库使用SQLCipher加密，需要密钥才能解密
- macOS默认数据库路径: `~/Library/Containers/com.tencent.xinWeChat/.../message_0.db`
- 使用 `--mock` 参数生成模拟数据，适合开发测试
