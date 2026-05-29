"""
C8 Level 4 — Dashboard (可视化面板)
本地Web仪表盘，展示班级状态
"""

import json
import os
import http.server
import socketserver
import urllib.parse
from datetime import datetime


PORT = 8080
DATA_DIR = "data"


def load_data():
    """加载所有数据"""
    data = {}
    
    files = {
        "submissions": "submissions.json",
        "qa_pairs": "qa_pairs.json",
        "profiles": "profiles.json",
    }
    
    for key, filename in files.items():
        path = os.path.join(DATA_DIR, filename)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data[key] = json.load(f)
        else:
            data[key] = []
    
    # 加载消息统计
    msg_path = os.path.join(DATA_DIR, "messages.jsonl")
    if os.path.exists(msg_path):
        messages = []
        with open(msg_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    messages.append(json.loads(line))
        data["messages"] = messages
    else:
        data["messages"] = []
    
    return data


def generate_html(data: dict) -> str:
    """生成Dashboard HTML"""
    submissions = data.get("submissions", {})
    if isinstance(submissions, dict):
        sub_list = submissions.get("submissions", [])
    else:
        sub_list = submissions
    
    qa_pairs = data.get("qa_pairs", [])
    profiles = data.get("profiles", [])
    messages = data.get("messages", [])
    
    # 统计
    total_students = len(profiles)
    total_submissions = len(sub_list)
    total_qa = len(qa_pairs)
    total_messages = len(messages)
    
    # 挑战完成率
    challenge_stats = {}
    for sub in sub_list:
        cid = sub.get("challenge_id", "")
        challenge_stats[cid] = challenge_stats.get(cid, 0) + 1
    
    # 排行榜
    sorted_profiles = sorted(profiles, key=lambda p: -p.get("metrics", {}).get("message_count", 0))
    
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>C8 班级管理仪表盘</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               background: #f0f2f5; color: #333; }}
        .header {{ background: linear-gradient(135deg, #2b6cb0, #1a365d); color: white;
                  padding: 24px 32px; }}
        .header h1 {{ font-size: 24px; }}
        .header p {{ opacity: 0.8; margin-top: 4px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                 gap: 16px; padding: 24px 32px; }}
        .stat-card {{ background: white; border-radius: 12px; padding: 20px;
                     box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
        .stat-card .number {{ font-size: 32px; font-weight: bold; color: #2b6cb0; }}
        .stat-card .label {{ font-size: 14px; color: #666; margin-top: 4px; }}
        .section {{ padding: 0 32px 24px; }}
        .section h2 {{ font-size: 18px; margin-bottom: 12px; color: #2d3748; }}
        .card {{ background: white; border-radius: 12px; padding: 20px;
                box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 16px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ padding: 10px 12px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ font-size: 12px; text-transform: uppercase; color: #666; }}
        .bar {{ height: 20px; background: #ebf4ff; border-radius: 10px; overflow: hidden; }}
        .bar-fill {{ height: 100%; background: linear-gradient(90deg, #4299e1, #2b6cb0);
                    border-radius: 10px; transition: width 0.5s; }}
        .tag {{ display: inline-block; padding: 2px 8px; border-radius: 12px;
               font-size: 12px; background: #ebf8ff; color: #2b6cb0; margin: 2px; }}
        .alert {{ padding: 12px; border-radius: 8px; margin-bottom: 8px; }}
        .alert-critical {{ background: #fff5f5; border-left: 4px solid #e53e3e; }}
        .alert-warning {{ background: #fffaf0; border-left: 4px solid #dd6b20; }}
        .alert-info {{ background: #ebf8ff; border-left: 4px solid #3182ce; }}
        .footer {{ text-align: center; padding: 24px; color: #a0aec0; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 AI+X Elite Class 班级管理仪表盘</h1>
        <p>更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
    </div>
    
    <div class="stats">
        <div class="stat-card">
            <div class="number">{total_students}</div>
            <div class="label">👥 学生</div>
        </div>
        <div class="stat-card">
            <div class="number">{total_messages}</div>
            <div class="label">💬 消息</div>
        </div>
        <div class="stat-card">
            <div class="number">{total_submissions}</div>
            <div class="label">📝 提交</div>
        </div>
        <div class="stat-card">
            <div class="number">{total_qa}</div>
            <div class="label">❓ 问答</div>
        </div>
    </div>
    
    <div class="section">
        <h2>📈 挑战提交进度</h2>
        <div class="card">
            <table>
                <tr><th>挑战</th><th>提交数</th><th>进度</th></tr>
    """
    
    for cid, count in sorted(challenge_stats.items()):
        pct = min(count / max(total_students, 1) * 100, 100)
        html += f"""
                <tr>
                    <td><strong>{cid}</strong></td>
                    <td>{count}</td>
                    <td><div class="bar"><div class="bar-fill" style="width:{pct:.0f}%"></div></div></td>
                </tr>
        """
    
    html += """
            </table>
        </div>
    </div>
    
    <div class="section">
        <h2>🏆 学生活跃榜</h2>
        <div class="card">
            <table>
                <tr><th>#</th><th>姓名</th><th>消息</th><th>提问</th><th>回答</th><th>提交</th><th>标签</th></tr>
    """
    
    for i, p in enumerate(sorted_profiles[:10], 1):
        m = p.get("metrics", {})
        tags = p.get("skill_tags", [])
        tags_html = "".join(f'<span class="tag">{t}</span>' for t in tags)
        html += f"""
                <tr>
                    <td>{i}</td>
                    <td><strong>{p.get('name', '')}</strong></td>
                    <td>{m.get('message_count', 0)}</td>
                    <td>{m.get('question_count', 0)}</td>
                    <td>{m.get('answer_count', 0)}</td>
                    <td>{m.get('submission_count', 0)}</td>
                    <td>{tags_html}</td>
                </tr>
        """
    
    html += """
            </table>
        </div>
    </div>
    """
    
    if qa_pairs:
        html += """
        <div class="section">
            <h2>💡 热门问答</h2>
            <div class="card">
        """
        for qa in qa_pairs[:5]:
            html += f"""
                <div style="margin-bottom:12px; padding:12px; background:#f7fafc; border-radius:8px;">
                    <div style="font-weight:bold; color:#2b6cb0;">Q: {qa.get('question', '')}</div>
                    <div style="margin-top:4px; color:#4a5568;">A: {qa.get('answers', [{}])[0].get('answer_text', '')[:80]}</div>
                    <div style="margin-top:4px; font-size:12px; color:#a0aec0;">
                        {qa.get('questioner', '')} · 评分: {qa.get('quality_score', 0):.2f}
                    </div>
                </div>
            """
        html += """
            </div>
        </div>
        """
    
    html += """
    <div class="footer">
        C8 WeChat Class Management Agent · Powered by AI+X Elite Program
    </div>
</body>
</html>
"""
    return html


class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        
        if parsed.path == "/" or parsed.path == "/dashboard":
            data = load_data()
            html = generate_html(data)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
        else:
            super().do_GET()


def main():
    global DATA_DIR
    import argparse
    
    parser = argparse.ArgumentParser(description="C8 Dashboard — 班级管理可视化面板")
    parser.add_argument("--port", type=int, default=PORT, help="端口号")
    parser.add_argument("--data-dir", default="data", help="数据目录")
    
    args = parser.parse_args()
    
    DATA_DIR = args.data_dir
    
    print(f"[INFO] Dashboard 启动: http://localhost:{args.port}")
    print(f"[INFO] 数据目录: {args.data_dir}")
    print("[INFO] 按 Ctrl+C 停止")
    
    handler = DashboardHandler
    with socketserver.TCPServer(("", args.port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[INFO] Dashboard 已停止")


if __name__ == "__main__":
    main()
