"""
C8 Level 3 — Property Graph (属性图存储)
基于SQLite+JSON的属性图实现
支持节点/边的CRUD、关系查询、状态更新
"""

import json
import sqlite3
import os
from datetime import datetime
from typing import Optional


class PropertyGraph:
    """轻量级属性图存储（SQLite + JSON）"""
    
    def __init__(self, db_path: str = "data/class_graph.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()
    
    def _init_schema(self):
        cursor = self.conn.cursor()
        
        # 节点表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS nodes (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                label TEXT,
                properties TEXT DEFAULT '{}',
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            )
        """)
        
        # 边表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS edges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT NOT NULL,
                target_id TEXT NOT NULL,
                type TEXT NOT NULL,
                properties TEXT DEFAULT '{}',
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (source_id) REFERENCES nodes(id),
                FOREIGN KEY (target_id) REFERENCES nodes(id)
            )
        """)
        
        # 索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_nodes_type ON nodes(type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_nodes_label ON nodes(label)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_edges_type ON edges(type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_edges_source ON edges(source_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_edges_target ON edges(target_id)")
        
        self.conn.commit()
    
    # ── 节点操作 ────────────────────────────────────────
    
    def add_node(self, node_id: str, node_type: str, label: str = "", properties: dict = None) -> bool:
        cursor = self.conn.cursor()
        try:
            cursor.execute(
                "INSERT OR REPLACE INTO nodes (id, type, label, properties, updated_at) VALUES (?, ?, ?, ?, datetime('now'))",
                (node_id, node_type, label, json.dumps(properties or {}, ensure_ascii=False))
            )
            self.conn.commit()
            return True
        except Exception as e:
            print(f"[ERROR] 添加节点失败: {e}")
            return False
    
    def get_node(self, node_id: str) -> Optional[dict]:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM nodes WHERE id = ?", (node_id,))
        row = cursor.fetchone()
        if row:
            result = dict(row)
            result["properties"] = json.loads(result["properties"])
            return result
        return None
    
    def get_nodes_by_type(self, node_type: str) -> list:
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM nodes WHERE type = ?", (node_type,))
        results = []
        for row in cursor.fetchall():
            r = dict(row)
            r["properties"] = json.loads(r["properties"])
            results.append(r)
        return results
    
    def update_node(self, node_id: str, properties: dict = None, label: str = None) -> bool:
        cursor = self.conn.cursor()
        node = self.get_node(node_id)
        if not node:
            return False
        
        if properties:
            merged = {**node["properties"], **properties}
            cursor.execute(
                "UPDATE nodes SET properties = ?, updated_at = datetime('now') WHERE id = ?",
                (json.dumps(merged, ensure_ascii=False), node_id)
            )
        if label:
            cursor.execute("UPDATE nodes SET label = ?, updated_at = datetime('now') WHERE id = ?", (label, node_id))
        
        self.conn.commit()
        return True
    
    def delete_node(self, node_id: str) -> bool:
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM edges WHERE source_id = ? OR target_id = ?", (node_id, node_id))
        cursor.execute("DELETE FROM nodes WHERE id = ?", (node_id,))
        self.conn.commit()
        return True
    
    # ── 边操作 ──────────────────────────────────────────
    
    def add_edge(self, source_id: str, target_id: str, edge_type: str, properties: dict = None) -> bool:
        cursor = self.conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO edges (source_id, target_id, type, properties) VALUES (?, ?, ?, ?)",
                (source_id, target_id, edge_type, json.dumps(properties or {}, ensure_ascii=False))
            )
            self.conn.commit()
            return True
        except Exception as e:
            print(f"[ERROR] 添加边失败: {e}")
            return False
    
    def get_edges(self, source_id: str = None, target_id: str = None, edge_type: str = None) -> list:
        query = "SELECT * FROM edges WHERE 1=1"
        params = []
        if source_id:
            query += " AND source_id = ?"
            params.append(source_id)
        if target_id:
            query += " AND target_id = ?"
            params.append(target_id)
        if edge_type:
            query += " AND type = ?"
            params.append(edge_type)
        
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        results = []
        for row in cursor.fetchall():
            r = dict(row)
            r["properties"] = json.loads(r["properties"])
            results.append(r)
        return results
    
    # ── 查询 ────────────────────────────────────────────
    
    def query(self, natural_query: str) -> str:
        """
        自然语言查询接口
        支持：张三提交了哪些挑战？/ C4B还有谁没交？/ 最近一周谁最活跃？
        """
        q = natural_query.lower()
        
        # 查询某个学生的提交
        if "提交" in q and "哪些" in q:
            # 提取学生名
            for node in self.get_nodes_by_type("student"):
                name = node.get("label", "")
                if name in q:
                    edges = self.get_edges(source_id=node["id"], edge_type="SUBMITTED")
                    challenges = []
                    for e in edges:
                        target = self.get_node(e["target_id"])
                        if target:
                            challenges.append(target.get("label", ""))
                    if challenges:
                        return f"{name} 提交了: {', '.join(challenges)}"
                    else:
                        return f"{name} 还没有提交记录"
        
        # 查询谁还没提交某个挑战
        if "谁还没" in q and "交" in q:
            for node in self.get_nodes_by_type("challenge"):
                cid = node.get("label", "")
                if cid.lower() in q:
                    all_students = self.get_nodes_by_type("student")
                    submitted = set()
                    for e in self.get_edges(edge_type="SUBMITTED"):
                        if e["target_id"] == node["id"]:
                            submitted.add(e["source_id"])
                    missing = [s["label"] for s in all_students if s["id"] not in submitted]
                    if missing:
                        return f"{cid} 还没交的同学: {', '.join(missing)}"
                    else:
                        return f"{cid} 所有人都交了！"
        
        # 查询活跃度
        if "活跃" in q:
            # 统计消息数量
            students = self.get_nodes_by_type("student")
            msg_counts = []
            for s in students:
                edges = self.get_edges(source_id=s["id"], edge_type="SENT")
                msg_counts.append((s["label"], len(edges)))
            msg_counts.sort(key=lambda x: -x[1])
            top5 = [f"{name}({n}条)" for name, n in msg_counts[:5]]
            return f"最活跃的同学: {', '.join(top5)}"
        
        # 查询常见问题
        if "常见问题" in q or "FAQ" in q:
            qa_nodes = self.get_nodes_by_type("qa_pair")
            if qa_nodes:
                topics = []
                for qa in qa_nodes:
                    props = qa.get("properties", {})
                    topics.append(props.get("question", "")[:30])
                return f"常见问题: {'; '.join(topics[:5])}"
        
        return f"无法理解查询: {natural_query}。支持: 提交查询、缺失查询、活跃度、FAQ"
    
    def close(self):
        self.conn.close()


# ── 快捷操作 ──────────────────────────────────────────

def build_graph_from_data(messages: list, submissions: dict, qa_pairs: list, 
                           db_path: str = "data/class_graph.db") -> PropertyGraph:
    """从提取的数据构建属性图"""
    graph = PropertyGraph(db_path)
    
    # 添加学生节点
    students = {}
    for msg in messages:
        sender = msg.get("sender", {})
        sid = sender.get("wechat_id", "")
        name = sender.get("nickname", "")
        if sid and sid not in students:
            students[sid] = name
            graph.add_node(sid, "student", name, {"name": name, "message_count": 0})
    
    # 添加挑战节点
    all_challenges = set()
    for sub in submissions.get("submissions", []):
        cid = sub["challenge_id"]
        if cid not in all_challenges:
            all_challenges.add(cid)
            graph.add_node(cid, "challenge", cid, {})
    
    # 添加消息边
    for msg in messages:
        sender = msg.get("sender", {}).get("wechat_id", "")
        if sender:
            graph.add_edge(sender, f"msg_{msg['msg_id']}", "SENT", {
                "type": msg.get("type", ""),
                "intent": msg.get("intent", ""),
                "timestamp": msg.get("timestamp", ""),
            })
            # 更新消息计数
            node = graph.get_node(sender)
            if node:
                count = node["properties"].get("message_count", 0) + 1
                graph.update_node(sender, {"message_count": count})
    
    # 添加提交边
    for sub in submissions.get("submissions", []):
        graph.add_edge(sub["student_id"], sub["challenge_id"], "SUBMITTED", {
            "level": sub.get("level_claimed", ""),
            "status": sub.get("status", ""),
            "timestamp": sub.get("timestamp", ""),
        })
    
    # 添加问答对节点
    for i, qa in enumerate(qa_pairs):
        qa_id = f"qa_{i}"
        graph.add_node(qa_id, "qa_pair", f"Q&A #{i+1}", {
            "question": qa.get("question", ""),
            "questioner": qa.get("questioner", ""),
        })
    
    return graph


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 Property Graph — 属性图")
    parser.add_argument("--rebuild", action="store_true", help="从数据文件重建图")
    parser.add_argument("--messages", default="data/linked.jsonl")
    parser.add_argument("--submissions", default="data/submissions.json")
    parser.add_argument("--qa-pairs", default="data/qa_pairs.json")
    parser.add_argument("--db", default="data/class_graph.db")
    parser.add_argument("--query", help="自然语言查询")
    
    args = parser.parse_args()
    
    if args.rebuild:
        messages = []
        with open(args.messages, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    messages.append(json.loads(line))
        
        with open(args.submissions, "r", encoding="utf-8") as f:
            submissions = json.load(f)
        
        with open(args.qa_pairs, "r", encoding="utf-8") as f:
            qa_pairs = json.load(f)
        
        graph = build_graph_from_data(messages, submissions, qa_pairs, args.db)
        
        stats = {
            "students": len(graph.get_nodes_by_type("student")),
            "challenges": len(graph.get_nodes_by_type("challenge")),
            "qa_pairs": len(graph.get_nodes_by_type("qa_pair")),
        }
        print(f"[OK] 属性图已重建: {stats}")
        graph.close()
    
    if args.query:
        graph = PropertyGraph(args.db)
        result = graph.query(args.query)
        print(f"Q: {args.query}")
        print(f"A: {result}")
        graph.close()


if __name__ == "__main__":
    main()
