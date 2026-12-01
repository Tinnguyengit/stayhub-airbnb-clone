"""Vẽ biểu đồ kết quả thực nghiệm từ tools/ket_qua_thuc_nghiem.json → docs/charts/*.png"""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(ROOT, "tools", "ket_qua_thuc_nghiem.json"), encoding="utf-8"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12})
ss, sq = d["targets"]["SQL Server"], d["targets"]["SQLite"]
cases = [b["case"] for b in ss["bench"] if "Đăng nhập" not in b["case"]]
v1 = [b["avg_ms"] for b in ss["bench"] if b["case"] in cases]
v2 = [b["avg_ms"] for b in sq["bench"] if b["case"] in cases]
fig, ax = plt.subplots(figsize=(9, 5.6), dpi=170)
y = range(len(cases))
ax.barh([i - 0.2 for i in y], v1, 0.38, color="#257de0", label="SQL Server")
ax.barh([i + 0.2 for i in y], v2, 0.38, color="#f47230", label="SQLite")
for i, (a, b) in enumerate(zip(v1, v2)):
    ax.text(a + 0.6, i - 0.2, f"{a:g}", va="center", fontsize=10)
    ax.text(b + 0.6, i + 0.2, f"{b:g}", va="center", fontsize=10)
ax.set_yticks(list(y)); ax.set_yticklabels(cases); ax.invert_yaxis()
ax.set_xlabel("Thời gian phản hồi trung bình (ms) – 30 yêu cầu/ca")
ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="x", alpha=.25)
ax.legend(loc="lower right", frameon=False)
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "docs/charts/bench_api.png")); plt.close(fig)

labels = ["SQL Server\n1 phòng", "SQL Server\n4 phòng", "SQLite\n1 phòng", "SQLite\n4 phòng"]
rows = [ss["concurrency"], ss["concurrency_category"], sq["concurrency"], sq["concurrency_category"]]
fig, ax = plt.subplots(figsize=(9, 4.2), dpi=170)
left = [0] * 4
for code, color, name in [("201", "#2e9e5b", "201 – đặt thành công"), ("409", "#8a99ad", "409 – hết phòng (đúng nghiệp vụ)"), ("500", "#d64545", "500 – lỗi khóa CSDL")]:
    vals = [r["status_counts"].get(code, 0) for r in rows]
    ax.barh(labels, vals, left=left, color=color, label=name, edgecolor="white", linewidth=2)
    for i, v in enumerate(vals):
        if v:
            ax.text(left[i] + v / 2, i, str(v), ha="center", va="center", color="white", fontsize=11, fontweight="bold")
    left = [a + b for a, b in zip(left, vals)]
ax.invert_yaxis(); ax.set_xlim(0, 20); ax.set_xlabel("Số yêu cầu (20 yêu cầu đặt cùng lúc, cùng ngày)")
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, frameon=False, fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(ROOT, "docs/charts/concurrency.png")); plt.close(fig)
print("ok")
