import json
import os

os.makedirs("data", exist_ok=True)

ITEMS_CATALOG = [
    ("業務システム保守・運用サポート（月額基本料）", "式", 150000, 10),
    ("クラウドサーバー環境監視・障害一次対応", "月", 85000, 10),
    ("WebAPI連携モジュール改修作業", "人日", 75000, 10),
    ("データベース性能調査・インデックス調整", "式", 120000, 10),
    ("セキュリティアップデート適用・脆弱性診断", "回", 65000, 10),
    ("社内利用者向け操作マニュアル改訂", "式", 40000, 10),
    ("検証環境コンテナ構築および負荷試験", "式", 95000, 10),
    ("定期定例会・改善提案レポート作成", "回", 30000, 10),
    ("SSL証明書更新・ドメイン設定確認", "件", 15000, 10),
    ("バックアップ復元訓練（四半期分）", "回", 55000, 10),
    ("会議用お茶・飲料セット（軽減税率対象）", "箱", 3200, 8),
    ("来客用菓子折セット（軽減税率対象）", "箱", 4500, 8),
]


def make_invoice(idx: int, item_count: int) -> dict:
    items = []
    sub_10 = 0
    sub_8 = 0
    for i in range(item_count):
        name, unit, price, rate = ITEMS_CATALOG[(idx + i) % len(ITEMS_CATALOG)]
        qty = (i % 3) + 1
        amount = price * qty
        if rate == 10:
            sub_10 += amount
        else:
            sub_8 += amount
        items.append({
            "no": i + 1,
            "name": f"{name} #{i + 1:02d}",
            "qty": qty,
            "unit": unit,
            "unit_price": price,
            "tax_rate": rate,
            "amount": amount,
        })
    tax_10 = (sub_10 * 10) // 100
    tax_8 = (sub_8 * 8) // 100
    total = sub_10 + tax_10 + sub_8 + tax_8
    return {
        "invoice_no": f"INV-202612-{idx + 1:04d}",
        "issue_date": "2026年12月25日",
        "due_date": "2027年01月31日",
        "client_name": f"株式会社サンプル商事 第{idx + 1}事業部 御中",
        "client_zip": "〒150-0001",
        "client_addr": f"東京都渋谷区神宮前1-2-{10 + idx} サンプルビル{idx % 5 + 2}F",
        "subject": f"2026年12月分 システム開発・保守運用費（案件No.{idx + 1:03d}）",
        "issuer_name": "株式会社クリアテック（検証用架空企業）",
        "issuer_reg": "T1234567890123",
        "issuer_addr": "東京都港区虎ノ門1-1-1 検証ビル4F",
        "sub_10": sub_10,
        "tax_10": tax_10,
        "sub_8": sub_8,
        "tax_8": tax_8,
        "total": total,
        "notes": "お振込手数料は貴社ご負担にてお願いいたします。記載内容にご不明点がございましたら担当窓口までご連絡ください。",
        "items": items,
    }


standard_invoices = [make_invoice(i, 12) for i in range(50)]
multipage_invoice = make_invoice(99, 60)

with open("data/invoices.json", "w", encoding="utf-8") as f:
    json.dump({"standard": standard_invoices, "multipage": multipage_invoice}, f, ensure_ascii=False, indent=2)

print(f"Generated {len(standard_invoices)} standard invoices (12 items) and 1 multipage invoice (60 items).")
