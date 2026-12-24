# DBChat Community — v0.1.0 preview

A small, local-first bilingual data exploration application inspired by DBChat's Arabic/English retail evaluation workflow. Ask a supported business question and receive a read-only result, table or chart with an inspectable SQL template. It runs with Python alone, without API keys or external services.

> **Preview:** DBChat Community is an independently runnable, MIT-licensed local analytics application, not a feature-complete enterprise Text-to-SQL system. See [LICENSE](LICENSE).

## Quick start

Python 3.12+; no required third-party packages.

```bash
python -m dbchat_community init
python -m dbchat_community serve
```

Open http://127.0.0.1:8765 and select Arabic or English. The app uses a fictional SQLite database, with a fixed reference date of December 1, 2026 so that relative dates are reproducible.

CLI example:

```bash
python -m dbchat_community ask "ما إجمالي المبيعات في نوفمبر 2026؟"
python -m dbchat_community ask "Sales by branch in 2025"
python -m unittest discover -s tests -v
```

For a compatible local SQLite database, pass `--db path/to/database.sqlite` before the subcommand. It must contain branches(id, name_ar) and orders(id, branch_id, created_at, status, total_amount) using calendar ISO dates and the documented paid/cancelled/refunded statuses. Currency units are those in the database; no currency conversion occurs. Supply `--today YYYY-MM-DD` if you want a different reference date. Do not use the preview for production sensitive data.

### Optional local intent classification

The offline catalog handles a small set of explicit bilingual questions. A separate opt-in mode can classify additional phrasing using a local Ollama instance serving `qwen2.5:3b`. Only the question and descriptions of supported intents are sent to the loopback service; no row values are sent, and no model-generated SQL is executed. The rule-based mode does not contact a model.

```bash
python -m dbchat_community --ollama serve
```

Before enabling this mode, configure the local model yourself. Its live availability and inference quality are not verified by the offline tests. Results may be incorrect for ambiguous natural-language questions; inspect the query, dates and result.

## Supported questions

| العربية | English |
|---|---|
| كم عدد الفروع؟ | How many branches? |
| ما إجمالي المبيعات في نوفمبر 2026؟ | What were total sales in November 2026? |
| كم طلبا تم في الشهر الماضي؟ | How many orders were placed last month? |
| ما المبيعات لكل فرع في 2025؟ | Sales by branch in 2025 |
| كم عدد الطلبات المستردة في نوفمبر 2026؟ | How many refunded orders in November 2026? |
| ما متوسط قيمة الطلب المدفوع في نوفمبر 2026؟ | Average paid order value in November 2026 |

All figures in the demo database are fictional. Unsupported questions ask the user to select a supported question; questions requiring a date ask for a period. No arbitrary SQL input.

## العربية

هذه النسخة المجتمعية التجريبية تقدم واجهة عربية وإنجليزية لتحليل قاعدة SQLite محلية للبيانات التجريبية. توفر نتائج نصية وجداول ورسومًا وتعرض قالب SQL ومعاملاته بشفافية. تستخدم مجموعة استعلامات معتمدة مسبقًا؛ لا تتصل بقواعد البيانات المؤسسية ولا تنفذ استعلامات مولدة من النموذج. النسخة الخاصة بالمؤسسات تبقى منفصلة.

## Community vs Enterprise

| | Community preview | Enterprise repository |
|---|---|---|
| Arabic/English local exploration | Yes | Enterprise scope (not part of this repository) |
| SQLite sample and compatible retail schema | Yes | PostgreSQL, MySQL, SQL Server architecture |
| Flexible catalog queries | Limited, six read-only intents | Broader agent workflow |
| Remote connectors, SSO, tenant policies, audit, enterprise deployment | Not included | Retained privately |
| Production security guarantees | Not claimed | Independently evaluated before production |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and [SECURITY.md](SECURITY.md). See [docs/ROADMAP.md](docs/ROADMAP.md) for future work.

No program benefits, adoption figures, or sponsorships are implied by this preview.
