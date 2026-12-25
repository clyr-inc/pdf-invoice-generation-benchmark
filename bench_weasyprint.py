import html
import json
import os
import sys
import time
import weasyprint

mode = sys.argv[1] if len(sys.argv) > 1 else "warm10"
with open("/work/data/invoices.json", "r", encoding="utf-8") as f:
    data = json.load(f)

os.makedirs("/work/out/weasyprint", exist_ok=True)


def yen(n: int) -> str:
    return f"¥{n:,}"


def build_html(inv: dict) -> str:
    rows = "\n".join(
        f"""
      <tr>
        <td class="num">{it['no']}</td>
        <td>{html.escape(it['name'])}</td>
        <td class="num">{it['qty']} {html.escape(it['unit'])}</td>
        <td class="num">{yen(it['unit_price'])}</td>
        <td class="num">{it['tax_rate']}%</td>
        <td class="num">{yen(it['amount'])}</td>
      </tr>"""
        for it in inv["items"]
    )
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<style>
  @page {{
    size: A4 portrait;
    margin: 15mm 14mm 18mm 14mm;
    @bottom-right {{
      content: counter(page) " / " counter(pages);
      font-family: "Noto Sans CJK JP", sans-serif;
      font-size: 8.5pt;
      color: #555;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Noto Sans CJK JP", sans-serif;
    font-size: 9.2pt;
    line-height: 1.45;
    color: #1f2937;
    margin: 0;
  }}
  .header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 2px solid #1e3a5f;
    padding-bottom: 8px;
    margin-bottom: 14px;
  }}
  h1 {{
    font-size: 20pt;
    letter-spacing: 0.2em;
    margin: 0;
    color: #1e3a5f;
  }}
  .meta {{
    text-align: right;
    font-size: 8.5pt;
    color: #4b5563;
  }}
  .parties {{
    display: flex;
    justify-content: space-between;
    gap: 16px;
    margin-bottom: 14px;
  }}
  .client {{ width: 54%; }}
  .client-name {{
    font-size: 12pt;
    font-weight: 700;
    border-bottom: 1px solid #374151;
    padding-bottom: 4px;
    margin-bottom: 6px;
  }}
  .issuer {{
    width: 42%;
    font-size: 8.5pt;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    padding: 8px 10px;
  }}
  .total-box {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f1f5f9;
    border-left: 4px solid #1e3a5f;
    padding: 8px 12px;
    margin-bottom: 12px;
  }}
  .total-amount {{
    font-size: 15pt;
    font-weight: 700;
    color: #1e3a5f;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 12px;
  }}
  thead {{ display: table-header-group; }}
  tr {{ break-inside: avoid; }}
  th {{
    background: #1e3a5f;
    color: #fff;
    font-weight: 700;
    font-size: 8.5pt;
    padding: 5px 6px;
    text-align: left;
    border: 1px solid #1e3a5f;
  }}
  td {{
    padding: 4.5px 6px;
    border: 1px solid #cbd5e1;
    font-size: 8.6pt;
  }}
  td.num, th.num {{
    text-align: right;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }}
  .summary-wrap {{
    display: flex;
    justify-content: flex-end;
    margin-bottom: 10px;
    break-inside: avoid;
  }}
  .summary {{
    width: 52%;
    margin-bottom: 0;
  }}
  .summary td {{ padding: 4px 8px; }}
  .notes {{
    border: 1px solid #cbd5e1;
    padding: 8px 10px;
    font-size: 8.2pt;
    color: #475569;
    break-inside: avoid;
  }}
</style>
</head>
<body>
  <div class="header">
    <h1>請求書</h1>
    <div class="meta">
      <div>請求書番号: {html.escape(inv['invoice_no'])}</div>
      <div>発行日: {html.escape(inv['issue_date'])}</div>
      <div>お支払期限: {html.escape(inv['due_date'])}</div>
    </div>
  </div>
  <div class="parties">
    <div class="client">
      <div class="client-name">{html.escape(inv['client_name'])}</div>
      <div>{html.escape(inv['client_zip'])} {html.escape(inv['client_addr'])}</div>
      <div style="margin-top:6px;">件名: {html.escape(inv['subject'])}</div>
    </div>
    <div class="issuer">
      <div style="font-weight:700;margin-bottom:3px;">{html.escape(inv['issuer_name'])}</div>
      <div>登録番号: {html.escape(inv['issuer_reg'])}</div>
      <div>{html.escape(inv['issuer_addr'])}</div>
    </div>
  </div>
  <div class="total-box">
    <div>ご請求金額（税込）</div>
    <div class="total-amount">{yen(inv['total'])}</div>
  </div>
  <table>
    <thead>
      <tr>
        <th class="num" style="width:7%;">No</th>
        <th style="width:45%;">品目・作業内容</th>
        <th class="num" style="width:12%;">数量</th>
        <th class="num" style="width:14%;">単価</th>
        <th class="num" style="width:8%;">税率</th>
        <th class="num" style="width:14%;">金額</th>
      </tr>
    </thead>
    <tbody>
      {rows}
    </tbody>
  </table>
  <div class="summary-wrap">
    <table class="summary">
      <tr><td>10%対象小計</td><td class="num">{yen(inv['sub_10'])}</td></tr>
      <tr><td>消費税（10%）</td><td class="num">{yen(inv['tax_10'])}</td></tr>
      <tr><td>8%対象小計</td><td class="num">{yen(inv['sub_8'])}</td></tr>
      <tr><td>消費税（8%）</td><td class="num">{yen(inv['tax_8'])}</td></tr>
      <tr><td><strong>合計（税込）</strong></td><td class="num"><strong>{yen(inv['total'])}</strong></td></tr>
    </table>
  </div>
  <div class="notes">
    <strong>備考:</strong> {html.escape(inv['notes'])}
  </div>
</body>
</html>"""


def peak_mem_mb() -> float:
    with open("/sys/fs/cgroup/memory.peak", "r") as f:
        return int(f.read().strip()) / (1024 * 1024)


t0 = time.perf_counter()

if mode == "cold1":
    out = "/work/out/weasyprint/cold1.pdf"
    weasyprint.HTML(string=build_html(data["standard"][0])).write_pdf(out)
    elapsed = (time.perf_counter() - t0) * 1000
    print(json.dumps({
        "engine": "weasyprint",
        "mode": mode,
        "elapsed_ms": round(elapsed, 1),
        "size_kb": round(os.path.getsize(out) / 1024, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
elif mode == "warm10":
    font_config = weasyprint.text.fonts.FontConfiguration()
    weasyprint.HTML(string=build_html(data["standard"][0])).write_pdf("/work/out/weasyprint/warmup.pdf", font_config=font_config)
    times = []
    for i in range(10):
        s = time.perf_counter()
        weasyprint.HTML(string=build_html(data["standard"][i])).write_pdf(f"/work/out/weasyprint/warm_{i}.pdf", font_config=font_config)
        times.append((time.perf_counter() - s) * 1000)
    times.sort()
    print(json.dumps({
        "engine": "weasyprint",
        "mode": mode,
        "median_ms": round(times[len(times) // 2], 1),
        "p95_ms": round(times[min(len(times) - 1, int(len(times) * 0.95))], 1),
        "min_ms": round(times[0], 1),
        "max_ms": round(times[-1], 1),
        "size_kb": round(os.path.getsize("/work/out/weasyprint/warm_0.pdf") / 1024, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
elif mode == "batch50":
    font_config = weasyprint.text.fonts.FontConfiguration()
    weasyprint.HTML(string=build_html(data["standard"][0])).write_pdf("/work/out/weasyprint/warmup_b.pdf", font_config=font_config)
    s = time.perf_counter()
    for i in range(50):
        weasyprint.HTML(string=build_html(data["standard"][i])).write_pdf(f"/work/out/weasyprint/batch_{i}.pdf", font_config=font_config)
    elapsed = (time.perf_counter() - s) * 1000
    print(json.dumps({
        "engine": "weasyprint",
        "mode": mode,
        "total_ms": round(elapsed, 1),
        "per_doc_ms": round(elapsed / 50, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
elif mode == "multipage":
    out = "/work/out/weasyprint/multipage.pdf"
    s = time.perf_counter()
    weasyprint.HTML(string=build_html(data["multipage"])).write_pdf(out)
    elapsed = (time.perf_counter() - s) * 1000
    print(json.dumps({
        "engine": "weasyprint",
        "mode": mode,
        "elapsed_ms": round(elapsed, 1),
        "size_kb": round(os.path.getsize(out) / 1024, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
