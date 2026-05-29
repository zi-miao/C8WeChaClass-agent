"""
C8 Level 1 — WeChat Bridge (数据桥接)
从本地微信数据库提取群消息，输出标准JSON格式。

支持两种模式：
  1. 真实模式：从macOS微信SQLCipher数据库解密提取（需要密钥）
  2. 模拟模式：生成模拟数据用于测试和开发
"""

import json
import sqlite3
import hashlib
import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional


# ── 模拟数据生成器 ──────────────────────────────────────────

STUDENTS = [
    {"name": "张三", "wechat_id": "zhangsan_wx"},
    {"name": "李四", "wechat_id": "lisi_wx"},
    {"name": "王五", "wechat_id": "wangwu_wx"},
    {"name": "赵六", "wechat_id": "zhaoliu_wx"},
    {"name": "孙七", "wechat_id": "sunqi_wx"},
    {"name": "周八", "wechat_id": "zhouba_wx"},
    {"name": "吴九", "wechat_id": "wujiu_wx"},
    {"name": "郑十", "wechat_id": "zhengshi_wx"},
    {"name": "陈一", "wechat_id": "chenyi_wx"},
    {"name": "林二", "wechat_id": "liner_wx"},
    {"name": "黄三", "wechat_id": "huangsan_wx"},
    {"name": "刘四", "wechat_id": "liusi_wx"},
    {"name": "杨五", "wechat_id": "yangwu_wx"},
    {"name": "朱六", "wechat_id": "zhuliu_wx"},
    {"name": "何七", "wechat_id": "heqi_wx"},
    {"name": "马八", "wechat_id": "maba_wx"},
    {"name": "高九", "wechat_id": "gaojiu_wx"},
    {"name": "罗十", "wechat_id": "luoshi_wx"},
    {"name": "梁一", "wechat_id": "liangyi_wx"},
    {"name": "宋二", "wechat_id": "songer_wx"},
]

CHALLENGES = ["C1", "C2A", "C3", "C3C", "C4", "C4B", "C4C", "C5", "C5A", "C6A", "C8"]
LEVELS = ["Bronze", "Silver", "Gold", "Platinum"]

QUESTION_TEMPLATES = [
    "请问{challenge}怎么做？",
    "{challenge}的提交要求是什么？",
    "有人做了{challenge}吗？求经验",
    "怎么用Python实现{challenge}？",
    "{challenge}的截止日期是什么时候？",
]

ANSWER_TEMPLATES = [
    "{challenge}可以参考这个文档...",
    "我做{challenge}的时候遇到的问题是...",
    "{challenge}的步骤大概是这样的...",
]

DISCUSSION_TEMPLATES = [
    "我觉得{challenge}的关键在于理解...",
    "分享一下{challenge}的经验...",
    "有人讨论一下{challenge}吗？",
]

MESSAGE_TYPES = ["text", "text", "text", "text", "file", "image", "link"]


def _generate_mock_messages(group_name: str, days: int) -> list:
    """生成模拟群消息数据"""
    messages = []
    now = datetime.now(timezone.utc)
    msg_counter = 0
    
    for day_offset in range(days, 0, -1):
        date = now - timedelta(days=day_offset)
        
        # 每天消息数量：5-20条
        daily_count = hash(f"{group_name}_{day_offset}") % 16 + 5
        
        for _ in range(daily_count):
            msg_counter += 1
            student = STUDENTS[msg_counter % len(STUDENTS)]
            msg_type = MESSAGE_TYPES[msg_counter % len(MESSAGE_TYPES)]
            
            hour = (msg_counter * 7) % 14 + 8  # 8:00 - 22:00
            minute = (msg_counter * 13) % 60
            ts = date.replace(hour=hour, minute=minute)
            
            # 生成内容
            challenge = CHALLENGES[msg_counter % len(CHALLENGES)]
            
            if msg_type == "file":
                # 模拟提交文件
                level = LEVELS[msg_counter % len(LEVELS)]
                content = f"提交{challenge}-{level}-{student['name']}"
                msg_type = "file"
            elif msg_type == "image":
                content = f"[图片] {challenge}相关截图"
            elif msg_type == "link":
                content = f"https://github.com/student{msg_counter}/{challenge.lower()}"
            else:
                # 文本消息
                pattern = msg_counter % 10
                if pattern < 3:
                    content = QUESTION_TEMPLATES[msg_counter % len(QUESTION_TEMPLATES)].format(challenge=challenge)
                elif pattern < 6:
                    content = ANSWER_TEMPLATES[msg_counter % len(ANSWER_TEMPLATES)].format(challenge=challenge)
                elif pattern < 8:
                    content = DISCUSSION_TEMPLATES[msg_counter % len(DISCUSSION_TEMPLATES)].format(challenge=challenge)
                elif pattern == 8:
                    content = f"收到，谢谢！"
                else:
                    content = f"早上好！"
            
            msg = {
                "msg_id": f"mock_{msg_counter:06d}",
                "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%S+08:00"),
                "sender": {
                    "wechat_id": student["wechat_id"],
                    "nickname": student["name"],
                },
                "type": msg_type,
                "content": content,
                "media_ref": f"/mock/files/{challenge}_{student['name']}.pdf" if msg_type == "file" else "",
                "reply_to": f"mock_{msg_counter-1:06d}" if msg_counter > 1 and msg_counter % 5 == 0 else "",
            }
            messages.append(msg)
    
    messages.sort(key=lambda m: m["timestamp"])
    return messages


# ── 真实微信数据库提取（macOS） ─────────────────────────────

def _decrypt_db_key() -> Optional[str]:
    """从macOS钥匙串或本地文件中获取微信数据库密钥"""
    # 方法1: 从钥匙串读取
    try:
        import subprocess
        result = subprocess.run(
            ["security", "find-generic-password", "-s", "WeChat", "-w"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except Exception:
        pass
    
    # 方法2: 检查常见的密钥文件位置
    key_paths = [
        os.path.expanduser("~/.wechat_key"),
        "/tmp/wechat_key.txt",
    ]
    for kp in key_paths:
        if os.path.exists(kp):
            with open(kp) as f:
                key = f.read().strip()
                if key:
                    return key
    
    return None


def _open_wechat_db(db_path: str, key: str) -> Optional[sqlite3.Connection]:
    """使用SQLCipher打开加密的微信数据库"""
    try:
        conn = sqlite3.connect(db_path)
        conn.execute(f"PRAGMA key='{key}'")
        # 验证密钥是否正确
        conn.execute("SELECT count(*) FROM sqlite_master")
        return conn
    except Exception:
        return None


def extract_real_messages(
    group_name: str,
    days: int,
    wechat_db_path: str = None,
    db_key: str = None
) -> list:
    """从真实的微信数据库提取消息"""
    if not db_key:
        db_key = _decrypt_db_key()
    
    if not db_key:
        print("[WARN] 无法获取微信数据库密钥，请通过 --db-key 参数提供")
        return []
    
    if not wechat_db_path:
        # macOS 默认微信数据库路径
        home = os.path.expanduser("~")
        base = f"{home}/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files"
        # 自动查找用户ID
        for item in os.listdir(base):
            if item.startswith("wxid_"):
                wechat_db_path = f"{base}/{item}/db_storage/message/message_0.db"
                break
    
    if not wechat_db_path or not os.path.exists(wechat_db_path):
        print(f"[ERROR] 微信数据库不存在: {wechat_db_path}")
        return []
    
    conn = _open_wechat_db(wechat_db_path, db_key)
    if not conn:
        print("[ERROR] 无法解密微信数据库，密钥错误")
        return []
    
    # 查询消息
    cursor = conn.cursor()
    cutoff = (datetime.now() - timedelta(days=days)).timestamp()
    
    # 表结构因微信版本而异，需要适配
    try:
        cursor.execute("""
            SELECT msgId, createTime, des, content, type, status, imgPath
            FROM message
            WHERE createTime > ?
            ORDER BY createTime ASC
        """, (int(cutoff),))
    except sqlite3.OperationalError:
        try:
            cursor.execute("""
                SELECT localId, createTime, talker, content, type, status, imgPath
                FROM message
                WHERE createTime > ?
                ORDER BY createTime ASC
            """, (int(cutoff),))
        except sqlite3.OperationalError:
            print("[ERROR] 不支持的数据库格式")
            conn.close()
            return []
    
    messages = []
    for row in cursor.fetchall():
        msg = {
            "msg_id": str(row[0]),
            "timestamp": datetime.fromtimestamp(row[1], tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+08:00"),
            "sender": {"wechat_id": row[2], "nickname": row[2]},
            "type": _wechat_type_map(row[4]),
            "content": str(row[3] or ""),
            "media_ref": str(row[6] or ""),
            "reply_to": "",
        }
        messages.append(msg)
    
    conn.close()
    return messages


def _wechat_type_map(wx_type: int) -> str:
    """映射微信消息类型到标准类型"""
    mapping = {
        1: "text",
        3: "image",
        34: "voice",
        43: "video",
        47: "emoji",
        49: "file",
        10000: "system",
    }
    return mapping.get(wx_type, "text")


# ── CLI 入口 ──────────────────────────────────────────────

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 WeChat Bridge — 群消息提取")
    parser.add_argument("--group", required=True, help="群名称或ID")
    parser.add_argument("--days", type=int, default=7, help="提取最近N天的消息")
    parser.add_argument("--output", default="data/messages.jsonl", help="输出文件路径")
    parser.add_argument("--mock", action="store_true", help="使用模拟数据（无需真实微信数据库）")
    parser.add_argument("--db-key", help="微信数据库解密密钥")
    parser.add_argument("--db-path", help="微信数据库路径")
    
    args = parser.parse_args()
    
    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    
    if args.mock:
        print(f"[INFO] 使用模拟数据 — 群: {args.group}, 天数: {args.days}")
        messages = _generate_mock_messages(args.group, args.days)
    else:
        print(f"[INFO] 尝试从真实微信数据库提取 — 群: {args.group}")
        messages = extract_real_messages(args.group, args.days, args.db_path, args.db_key)
        if not messages:
            print("[INFO] 真实数据库提取失败，回退到模拟数据")
            messages = _generate_mock_messages(args.group, args.days)
    
    with open(args.output, "w", encoding="utf-8") as f:
        for msg in messages:
            f.write(json.dumps(msg, ensure_ascii=False) + "\n")
    
    print(f"[OK] 共提取 {len(messages)} 条消息 → {args.output}")
    print(f"     文本: {sum(1 for m in messages if m['type']=='text')}  "
          f"文件: {sum(1 for m in messages if m['type']=='file')}  "
          f"图片: {sum(1 for m in messages if m['type']=='image')}")


if __name__ == "__main__":
    main()
