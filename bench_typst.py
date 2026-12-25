import json
import os
import sys
import time
import typst

mode = sys.argv[1] if len(sys.argv) > 1 else "warm10"
with open("/work/data/invoices.json", "r", encoding="utf-8") as f:
    data = json.load(f)

os.makedirs("/work/out/typst", exist_ok=True)

TYPST_TEMPLATE = r"""
#let data = json(bytes(sys.inputs.invoice))

#let yen(n) = {
  let s = str(n)
  let chars = s.clusters().rev()
  let parts = ()
  for (i, c) in chars.enumerate() {
    if i > 0 and calc.rem(i, 3) == 0 {
      parts.push(",")
    }
    parts.push(c)
  }
  "¥" + parts.rev().join()
}

#set page(
  paper: "a4",
  margin: (top: 15mm, right: 14mm, bottom: 18mm, left: 14mm),
  footer: context [
    #set text(size: 8.5pt, fill: rgb("#555555"))
    #align(right)[#counter(page).display("1 / 1", both: true)]
  ]
)

#set text(
  font: "Noto Sans CJK JP",
  lang: "ja",
  size: 9.2pt,
  fill: rgb("#1f2937"),
)

#grid(
  columns: (1fr, auto),
  align: (left + top, right + top),
  text(size: 20pt, weight: "bold", fill: rgb("#1e3a5f"), tracking: 0.2em)[請求書],
  text(size: 8.5pt, fill: rgb("#4b5563"))[
    請求書番号: #data.invoice_no \
    発行日: #data.issue_date \
    お支払期限: #data.due_date
  ]
)
#v(-6pt)
#line(length: 100%, stroke: 2pt + rgb("#1e3a5f"))
#v(10pt)

#grid(
  columns: (54%, 1fr),
  gutter: 14pt,
  [
    #text(size: 12pt, weight: "bold")[#data.client_name]
    #v(-4pt)
    #line(length: 100%, stroke: 0.8pt + rgb("#374151"))
    #v(4pt)
    #data.client_zip #data.client_addr \
    #v(4pt)
    件名: #data.subject
  ],
  box(
    fill: rgb("#f8fafc"),
    stroke: 0.8pt + rgb("#e2e8f0"),
    inset: 8pt,
    width: 100%,
  )[
    #set text(size: 8.5pt)
    #text(weight: "bold")[#data.issuer_name] \
    登録番号: #data.issuer_reg \
    #data.issuer_addr
  ]
)

#v(10pt)
#box(
  fill: rgb("#f1f5f9"),
  stroke: (left: 4pt + rgb("#1e3a5f")),
  inset: (x: 12pt, y: 8pt),
  width: 100%,
)[
  #grid(
    columns: (1fr, auto),
    align: (left + horizon, right + horizon),
    [ご請求金額（税込）],
    text(size: 15pt, weight: "bold", fill: rgb("#1e3a5f"))[#yen(data.total)]
  )
]

#v(8pt)
#table(
  columns: (7%, 1fr, 12%, 14%, 8%, 14%),
  align: (right, left, right, right, right, right),
  stroke: 0.6pt + rgb("#cbd5e1"),
  inset: 5pt,
  fill: (x, y) => if y == 0 { rgb("#1e3a5f") } else { none },
  table.header(
    text(fill: white, weight: "bold", size: 8.5pt)[No],
    text(fill: white, weight: "bold", size: 8.5pt)[品目・作業内容],
    text(fill: white, weight: "bold", size: 8.5pt)[数量],
    text(fill: white, weight: "bold", size: 8.5pt)[単価],
    text(fill: white, weight: "bold", size: 8.5pt)[税率],
    text(fill: white, weight: "bold", size: 8.5pt)[金額],
  ),
  ..for it in data.items {
    (
      [#it.no],
      [#it.name],
      [#it.qty #it.unit],
      [#yen(it.unit_price)],
      [#it.tax_rate%],
      [#yen(it.amount)],
    )
  }
)

#v(8pt)
#block(breakable: false)[
  #align(right)[
    #table(
      columns: (28%, 24%),
      align: (left, right),
      stroke: 0.6pt + rgb("#cbd5e1"),
      inset: 5pt,
      [10%対象小計], [#yen(data.sub_10)],
      [消費税（10%）], [#yen(data.tax_10)],
      [8%対象小計], [#yen(data.sub_8)],
      [消費税（8%）], [#yen(data.tax_8)],
      [*合計（税込）*], [*#yen(data.total)*],
    )
  ]
  #v(6pt)
  #box(
    stroke: 0.6pt + rgb("#cbd5e1"),
    inset: 8pt,
    width: 100%,
  )[
    #set text(size: 8.2pt, fill: rgb("#475569"))
    *備考:* #data.notes
  ]
]
"""

with open("/work/invoice.typ", "w", encoding="utf-8") as f:
    f.write(TYPST_TEMPLATE)


def peak_mem_mb() -> float:
    with open("/sys/fs/cgroup/memory.peak", "r") as f:
        return int(f.read().strip()) / (1024 * 1024)


FONT_PATHS = ["/usr/share/fonts/opentype/noto"]

t0 = time.perf_counter()

if mode == "cold1":
    out = "/work/out/typst/cold1.pdf"
    typst.compile("/work/invoice.typ", output=out, font_paths=FONT_PATHS, sys_inputs={"invoice": json.dumps(data["standard"][0], ensure_ascii=False)})
    elapsed = (time.perf_counter() - t0) * 1000
    print(json.dumps({
        "engine": "typst",
        "mode": mode,
        "elapsed_ms": round(elapsed, 1),
        "size_kb": round(os.path.getsize(out) / 1024, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
elif mode == "warm10":
    compiler = typst.Compiler("/work/invoice.typ", font_paths=FONT_PATHS)
    compiler.compile(output="/work/out/typst/warmup.pdf", sys_inputs={"invoice": json.dumps(data["standard"][0], ensure_ascii=False)})
    times = []
    for i in range(10):
        s = time.perf_counter()
        compiler.compile(output=f"/work/out/typst/warm_{i}.pdf", sys_inputs={"invoice": json.dumps(data["standard"][i], ensure_ascii=False)})
        times.append((time.perf_counter() - s) * 1000)
    times.sort()
    print(json.dumps({
        "engine": "typst",
        "mode": mode,
        "median_ms": round(times[len(times) // 2], 1),
        "p95_ms": round(times[min(len(times) - 1, int(len(times) * 0.95))], 1),
        "min_ms": round(times[0], 1),
        "max_ms": round(times[-1], 1),
        "size_kb": round(os.path.getsize("/work/out/typst/warm_0.pdf") / 1024, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
elif mode == "batch50":
    compiler = typst.Compiler("/work/invoice.typ", font_paths=FONT_PATHS)
    compiler.compile(output="/work/out/typst/warmup_b.pdf", sys_inputs={"invoice": json.dumps(data["standard"][0], ensure_ascii=False)})
    s = time.perf_counter()
    for i in range(50):
        compiler.compile(output=f"/work/out/typst/batch_{i}.pdf", sys_inputs={"invoice": json.dumps(data["standard"][i], ensure_ascii=False)})
    elapsed = (time.perf_counter() - s) * 1000
    print(json.dumps({
        "engine": "typst",
        "mode": mode,
        "total_ms": round(elapsed, 1),
        "per_doc_ms": round(elapsed / 50, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
elif mode == "multipage":
    out = "/work/out/typst/multipage.pdf"
    s = time.perf_counter()
    typst.compile("/work/invoice.typ", output=out, font_paths=FONT_PATHS, sys_inputs={"invoice": json.dumps(data["multipage"], ensure_ascii=False)})
    elapsed = (time.perf_counter() - s) * 1000
    print(json.dumps({
        "engine": "typst",
        "mode": mode,
        "elapsed_ms": round(elapsed, 1),
        "size_kb": round(os.path.getsize(out) / 1024, 1),
        "peak_mem_mb": round(peak_mem_mb(), 1),
    }))
