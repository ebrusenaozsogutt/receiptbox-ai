"""Tables (Markdown) and figures (PNG) with Turkish captions for the report, from the LATEST run
of each experiment, into docs/report_assets/. Only real runs are used; an experiment without a
run gets no asset. E2 uses synthetic pairs and every caption says so (P-132).

    cd ai/experiments && uv run python make_report_assets.py
"""

import csv
import json
from datetime import date
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
from rbx_eval import REPORT_ASSETS, e3  # noqa: E402
from rbx_eval.runs import latest_run  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402

E3_TODAY = date(2026, 11, 26)  # assistant_benchmark.yaml
GROUP_TR = {
    "category_period": "Kategori + dönem",
    "merchant": "Tek mağaza",
    "relative_period": "Göreli dönem (geçen yıl, son 3 ay)",
    "comparison": "Karşılaştırma",
    "ranking": "En pahalı / sayım",
    "products": "Ürün, garanti, iade, belge",
    "installments": "Taksit",
    "no_data": "Kayıtta olmayan",
    "out_of_scope": "Kapsam dışı",
}


def complete_e3_runs() -> list[Path]:
    """The E3 runs that asked every question, newest first: a rerun spread over several quota days
    (D-016) must not replace the report's numbers with a half-finished one."""
    folder = latest_run("e3")
    if folder is None:
        return []
    runs = []
    for run in sorted((p for p in folder.parent.iterdir() if p.is_dir()), reverse=True):
        summary = run / "summary.json"
        if summary.is_file() and json.loads(summary.read_text("utf-8")).get("complete"):
            runs.append(run)
    return runs


def e3_prompt(run: Path) -> str:
    """Runs before the prompt version was recorded are assistant.v1."""
    return json.loads((run / "summary.json").read_text("utf-8")).get(
        "prompt_version", "assistant.v1"
    )


def e3_versions(new: Path, old: Path) -> list[str]:
    """Tablo E3-4: the same questions with the previous prompt version (D-024)."""

    def counts(run: Path) -> dict[str, tuple[int, int]]:
        rows = list(csv.DictReader((run / "questions.csv").open(encoding="utf-8")))
        months = [
            e3.last_month_ok(r["question"], E3_TODAY, json.loads(r["tool_args"]))
            for r in rows
            if r.get("refused_calls", "0") == "0"
        ]
        asked = [m for m in months if m is not None]
        return {
            "Doğru cevap": (sum(r["correct"] == "True" for r in rows), len(rows)),
            "'Geçen ay' için doğru yıl ve ay": (sum(asked), len(asked)),
        }

    before, after = counts(old), counts(new)
    lines = [
        "",
        f"**Tablo E3-4. İstem sürümlerinin karşılaştırması** ({e3_prompt(old)} → {e3_prompt(new)}, "
        "aynı sorular, her sürüm bir kez çalıştırıldı).",
        "",
        f"| Ölçüt | {e3_prompt(old)} | {e3_prompt(new)} |",
        "|---|---:|---:|",
    ]
    lines += [f"| {k} | {b}/{n} | {after[k][0]}/{after[k][1]} |" for k, (b, n) in before.items()]

    def answers(run: Path) -> dict[str, dict[str, str]]:
        rows = csv.DictReader((run / "questions.csv").open(encoding="utf-8"))
        return {r["id"]: r for r in rows}

    was, now = answers(old), answers(new)
    fixed = [i for i in now if now[i]["correct"] == "True" != was[i]["correct"]]
    broken = [i for i in now if was[i]["correct"] == "True" != now[i]["correct"]]
    # A template without a hallucination: the model did not finish the turn (20 s limit, 503).
    unfinished = [
        i
        for i, r in now.items()
        if r["outcome"] == "TEMPLATE" and r["first_answer_hallucinated"] != "True"
    ]
    lines += [
        "",
        f"Düzelen sorular: {', '.join(fixed) or '-'}. Bozulan: {', '.join(broken) or '-'}.",
    ]
    if unfinished:
        lines.append(
            f"Modelin cevabı tamamlayamadığı (süre sınırı ya da servis hatası) sorular: "
            f"{', '.join(unfinished)}; cevap son araç sonucundan şablonla verildi."
        )
    lines.append(
        "Ölçüm birkaç güne yayıldı; önceki günlerde tamamlanamayan bir soru, kalan sorularla "
        "birlikte yeniden sorulur (gelen cevaplar önbellektedir)."
    )
    return lines


def pct(value: float) -> str:
    return f"%{value * 100:.1f}".replace(".", ",")


def ci(entry: dict[str, float]) -> str:
    return f"{pct(entry['value'])} [{pct(entry['ci_low'])} – {pct(entry['ci_high'])}]"


def write(name: str, text: str) -> Path:
    REPORT_ASSETS.mkdir(parents=True, exist_ok=True)
    path = REPORT_ASSETS / name
    path.write_text(text.rstrip() + "\n", encoding="utf-8")
    return path


# ---- E4 -----------------------------------------------------------------------------------------


def e4_assets() -> list[str]:
    run = latest_run("e4")
    if run is None:
        return []
    summary = json.loads((run / "summary.json").read_text("utf-8"))
    rows = summary["per_type"]
    pii = [r for r in rows if r["pii"]]
    look = [r for r in rows if not r["pii"]]
    lines = [
        "**Tablo E4-1. Kişisel veri maskeleme başarısı (recall), türe göre.** "
        f"{summary['samples']} sentetik fiş / banka metni, {summary['pii_values']} kişisel değer; "
        "maskeleyici: uygulamanın kendi Dart kodu (cihazda çalışan). Köşeli parantez: %95 bootstrap "
        "güven aralığı.",
        "",
        "| Tür | n | Maskelenen | Recall [%95 GA] |",
        "|---|---:|---:|---|",
    ]
    lines += [f"| {r['label']} | {r['n']} | {r['removed']} | {ci(r)} |" for r in pii]
    lines += [
        f"| **Tümü** | {summary['pii_values']} | | {ci(summary['recall_all'])} |",
        f"| Tümü, anahtar kelimesiz isimler hariç | | | {ci(summary['recall_without_free_names'])} |",
        "",
        "**Tablo E4-2. Kişisel olmayan benzer değerlerde yanlış maskeleme oranı.** "
        f"{summary['look_alike_values']} değer.",
        "",
        "| Tür | n | Yanlışlıkla maskelenen | Yanlış pozitif oranı [%95 GA] |",
        "|---|---:|---:|---|",
    ]
    lines += [f"| {r['label']} | {r['n']} | {r['removed']} | {ci(r)} |" for r in look]
    lines += [
        f"| **Tümü** | {summary['look_alike_values']} | | {ci(summary['false_positive_rate'])} |"
    ]
    noise = summary.get("noise", [])
    if noise:
        lines += [
            "",
            "**Tablo E4-3. OCR hatası olan ve olmayan değerlerde maskeleme başarısı.** OCR hatası: "
            "0 yerine O, rakam grubunun içinde fazladan boşluk ya da ayraçların kaybolması "
            f"(değerlerin %{summary['config']['noise_share'] * 100:.0f}'si).",
            "",
            "| Tür | Değer | n | Recall [%95 GA] |",
            "|---|---|---:|---|",
        ]
        variant = {"clean": "temiz", "ocr_noise": "OCR hatalı"}
        lines += [f"| {r['label']} | {variant[r['variant']]} | {r['n']} | {ci(r)} |" for r in noise]
    lines += [
        "",
        "Not: Metinler sentetiktir ve değer biçimleri maskeleyicinin kurallarını bilen biri "
        "tarafından üretilmiştir; temiz değerlerde %100'e yakın sonuçlar bu yüzden iyimserdir. "
        "OCR hatalı satırlar gerçek hayattaki zayıflığı gösterir. Anahtar kelimesiz isimler "
        "(ör. 'Kasiyer: …') tasarım gereği maskelenmez (spec 15.1: isimler yalnızca 'Sayın', "
        "'Ad Soyad', 'Kart Sahibi', 'Müşteri' sonrasında).",
    ]
    write("e4_privacy.md", "\n".join(lines))

    figure, axis = plt.subplots(figsize=(7, 4))
    labels = [r["label"] for r in pii]
    values = [r["value"] * 100 for r in pii]
    errors = [
        [(r["value"] - r["ci_low"]) * 100 for r in pii],
        [(r["ci_high"] - r["value"]) * 100 for r in pii],
    ]
    axis.barh(labels, values, xerr=errors, color="#0E5E57")
    axis.set_xlim(0, 105)
    axis.set_xlabel("Maskelenen kişisel değer (%)")
    axis.set_title("E4: türe göre maskeleme başarısı (%95 GA)")
    axis.invert_yaxis()
    figure.tight_layout()
    figure.savefig(REPORT_ASSETS / "e4_recall_by_type.png", dpi=150)
    plt.close(figure)
    return ["e4_privacy.md", "e4_recall_by_type.png"]


# ---- E3 -----------------------------------------------------------------------------------------


def e3_assets() -> list[str]:
    runs = complete_e3_runs()
    if not runs:
        return []
    run = runs[0]
    previous = next((r for r in runs if e3_prompt(r) != e3_prompt(run)), None)
    summary = json.loads((run / "summary.json").read_text("utf-8"))
    rows = list(csv.DictReader((run / "questions.csv").open(encoding="utf-8")))
    partial = (
        ""
        if summary["complete"]
        else f" **Ara sonuç: {summary['asked']}/{summary['planned_questions']} soru** "
        "(ücretsiz kotanın günlük sınırı; kalan sorular sonraki günlerde aynı önbellekle "
        "tamamlanır)."
    )
    lat = summary["latency_ms"]
    metrics = [
        ("Araç seçimi doğruluğu", summary["tool_selection_accuracy"]),
        ("Cevap doğruluğu (tüm sorular)", summary["answer_correct"]),
        ("Sayısal doğruluk (sayı içeren altın cevaplar)", summary["numeric_correctness"]),
        ("Doğru 'kayıt yok' cevabı", summary["no_data_correct"]),
        ("Kapsam dışı soruyu doğru geri çevirme", summary["out_of_scope_correct"]),
        ("Halüsinasyon: modelin İLK cevabında araçta olmayan sayı", summary["first_answer_hallucination_rate"]),
        ("Son cevapta araçta olmayan sayı", summary["final_answer_unsupported_rate"]),
    ]  # fmt: skip
    if "last_month_period_correct" in summary:  # measured since assistant.v2 (D-024)
        metrics.insert(1, ("'Geçen ay' için doğru yıl ve ay", summary["last_month_period_correct"]))
    prompt = summary.get("prompt_version", "assistant.v1")
    lines = [
        "**Tablo E3-1. Asistan değerlendirmesi.** Model: "
        f"{summary['config']['model']} (ücretsiz plan), istem {prompt}, tohumlanmış değerlendirme veritabanı, "
        "bugün = 26.11.2026; altın cevaplar uygulamadan bağımsız SQL ile hesaplandı. "
        f"Köşeli parantez: %95 bootstrap güven aralığı.{partial}",
        "",
        "| Ölçüt | n | Değer [%95 GA] |",
        "|---|---:|---|",
    ]
    for name, entry in metrics:
        if entry["n"]:
            lines.append(f"| {name} | {entry['n']} | {ci(entry)} |")
        else:
            lines.append(f"| {name} | 0 | (henüz soru yok) |")
    lines += [
        f"| Cevap süresi (canlı istekler) | {lat['n']} | medyan {lat['median'] / 1000:.1f} sn, "
        f"p95 {lat['p95'] / 1000:.1f} sn |".replace(".", ","),
        "",
        "**Tablo E3-2. Soru gruplarına göre sonuç.**",
        "",
        "| Grup | n | Doğru araç | Doğru cevap |",
        "|---|---:|---:|---:|",
    ]
    for g in summary["by_group"]:
        lines.append(
            f"| {GROUP_TR.get(g['group'], g['group'])} | {g['n']} | {g['tool_ok']} | {g['correct']} |"
        )
    wrong = [r for r in rows if r["correct"] != "True"]
    if wrong:
        lines += [
            "",
            "**Tablo E3-3. Yanlış cevaplar (hata analizi).**",
            "",
            "| No | Soru | Çağrılan araç ve argümanlar | Cevap |",
            "|---|---|---|---|",
        ]
        for r in wrong:
            args = r["tool_args"].replace("|", "/")
            lines.append(
                f"| {r['id']} | {r['question']} | {r['tools_called']} `{args}` | "
                + " ".join(r["answer"].split())
                + " |"
            )
    if previous is not None:
        lines += e3_versions(run, previous)
    write("e3_assistant.md", "\n".join(lines))

    figure, axis = plt.subplots(figsize=(7, 4))
    groups = summary["by_group"]
    names = [GROUP_TR.get(g["group"], g["group"]) for g in groups]
    axis.barh(names, [g["correct"] / g["n"] * 100 for g in groups], color="#0E5E57")
    axis.set_xlim(0, 105)
    axis.set_xlabel("Doğru cevap (%)")
    axis.set_title(f"E3: gruplara göre doğru cevap ({summary['asked']} soru)")
    axis.invert_yaxis()
    figure.tight_layout()
    figure.savefig(REPORT_ASSETS / "e3_correct_by_group.png", dpi=150)
    plt.close(figure)
    return ["e3_assistant.md", "e3_correct_by_group.png"]


# ---- E1 -----------------------------------------------------------------------------------------

E1_SYSTEMS = {
    "S1": "S1: kurallar (regex)",
    "S2": "S2: dil modeli",
    "S3": "S3: model + doğrulama",
    "S4": "S4: QR önce + S3 (uygulama)",
    "S5": "S5: fotoğraf → çok kipli model",
}
E1_FIELDS = {
    "merchant": "Mağaza",
    "date": "Tarih",
    "total_minor": "Toplam",
    "category": "Kategori",
}
LIVE_MS = 1000  # below this the answer came from the cache, not from the model


def e1_assets() -> list[str]:
    run = latest_run("e1_receipts_real")
    if run is None:
        return []
    summary = json.loads((run / "summary.json").read_text("utf-8"))
    rows = list(csv.DictReader((run / "per_receipt.csv").open(encoding="utf-8")))
    systems = summary["systems"]
    n = summary["evaluated"]
    partial = "" if summary["stopped_at"] is None else " **Ara sonuç** (günlük sınır)."
    lines = [
        f"**Tablo E1-1. Fiş okuma: alan doğruluğu.** {n} gerçek fiş (test bölümü; toplam "
        f"{summary['labelled']} etiketli fişin mağazaya göre ayrılmış kısmı, geliştirme "
        "bölümündeki mağazalar burada yok). Model "
        f"{summary['config']['model']} (ücretsiz plan). Yalnızca sahibinin doğruladığı alanlar "
        "sayıldı; n her alan için ayrıdır. Köşeli parantez: %95 bootstrap güven aralığı."
        f"{partial}",
        "",
        "| Sistem | " + " | ".join(E1_FIELDS.values()) + " | Ürün kalemleri F1 |",
        "|---|" + "---|" * (len(E1_FIELDS) + 1),
    ]
    for key, label in E1_SYSTEMS.items():
        if key not in systems:
            continue
        s = systems[key]
        cells = [f"{ci(s['fields'][f])} (n={s['fields'][f]['n']})" for f in E1_FIELDS]
        items = s["items"]
        cells.append(f"{ci(items['f1_ci'])} (n={items['n_receipts']} fiş)")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "**Tablo E1-2. Ürün kalemleri: kesinlik ve duyarlılık** (ad benzerliği ≥ 85 ve fiyat "
        "aynı).",
        "",
        "| Sistem | Kesinlik | Duyarlılık | F1 |",
        "|---|---:|---:|---:|",
    ]
    for key, label in E1_SYSTEMS.items():
        if key in systems:
            i = systems[key]["items"]
            lines.append(
                f"| {label} | {pct(i['precision'])} | {pct(i['recall'])} | {pct(i['f1'])} |"
            )
    # A rerun from the cache has no live request: the times come from every run of the dataset.
    by_receipt: dict[str, float] = {}
    for folder in sorted(p for p in run.parent.iterdir() if p.is_dir()):
        table = folder / "per_receipt.csv"
        if not table.is_file():
            continue
        for r in csv.DictReader(table.open(encoding="utf-8")):
            if r["system"] == "S2" and r["latency_ms"] and float(r["latency_ms"]) >= LIVE_MS:
                by_receipt[r["rid"]] = float(r["latency_ms"])
    live = sorted(by_receipt.values())
    rejected = sum(1 for r in rows if r["system"] == "S3" and r["error"])
    lines += [
        "",
        "Notlar:",
        "- S2, S3 ve S4 aynı model cevabını kullanır (fiş başına bir istek); farkları doğrulama "
        "ve QR'dır. S1 kategori üretmez, bu yüzden kategoride %0'dır.",
        f"- S3'ün doğrulaması {rejected} fişin cevabını tutarsız bulup reddetti "
        "(uygulamada bu fişler boş form ve uyarıyla açılır).",
    ]
    if live:
        median = live[len(live) // 2] / 1000
        lines.append(
            f"- Süre: önbellekten gelmeyen {len(live)} istekte (tüm çalışmalar) medyan {median:.1f} sn ".replace(
                ".", ","
            )
            + "(ölçüm birkaç güne yayıldığı için çoğu cevap önbellekten okundu). Token sayısı "
            "kaydedilmedi."
        )
    if "S5" not in systems:
        lines.append(
            "- S5 (fotoğrafı doğrudan modele gönderme) çalıştırılmadı: uygulama fotoğrafı "
            "sunucuya göndermez, S5 yalnızca karşılaştırma içindir."
        )
    write("e1_extraction.md", "\n".join(lines))

    figure, axis = plt.subplots(figsize=(8, 4))
    shown = [k for k in E1_SYSTEMS if k in systems]
    width = 0.8 / len(shown)
    colors = ["#9AA5A3", "#C8702A", "#5B8C85", "#0E5E57", "#2F4858"]
    for index, key in enumerate(shown):
        values = [systems[key]["fields"][f]["value"] * 100 for f in E1_FIELDS]
        positions = [x + (index - (len(shown) - 1) / 2) * width for x in range(len(E1_FIELDS))]
        axis.bar(positions, values, width, label=key, color=colors[index % len(colors)])
    axis.set_xticks(range(len(E1_FIELDS)), list(E1_FIELDS.values()))
    axis.set_ylim(0, 105)
    axis.set_ylabel("Doğru (%)")
    axis.set_title(f"E1: alan doğruluğu ({n} gerçek fiş)")
    axis.legend(fontsize=8, ncol=len(shown))
    figure.tight_layout()
    figure.savefig(REPORT_ASSETS / "e1_fields.png", dpi=150)
    plt.close(figure)
    return ["e1_extraction.md", "e1_fields.png"]


# ---- E2 -----------------------------------------------------------------------------------------

KIND_TR = {"1:1": "Aynı alışveriş (1:1)", "1:N": "Taksit satırı (1:N)"}
SYSTEM_TR = {"deterministic": "Uygulamanın puanlaması", "logistic_regression": "Lojistik regresyon"}


def e2_assets() -> list[str]:
    run = latest_run("e2_real") or latest_run("e2_synthetic")
    if run is None:
        return []
    summary = json.loads((run / "summary.json").read_text("utf-8"))
    synthetic = summary["pairs"] == "synthetic"
    kinds = summary["kinds"]
    data = "SENTETİK (uydurma) fiş–banka çiftleri" if synthetic else "gerçek fiş–banka çiftleri"
    counts = "; ".join(f"{k}: {v['n']} çift, {v['positives']} eşleşme" for k, v in kinds.items())
    lines = [
        f"**Tablo E2-1. Fiş–banka eşleştirme başarısı.** Veri: {data}. {counts}. Lojistik "
        "regresyon aynı özelliklerle, 5 katlı çapraz doğrulama ile. F1, en iyi eşikte; köşeli "
        "parantez: %95 bootstrap güven aralığı.",
        "",
        "| Tür | Sistem | Ortalama kesinlik (AP) | En iyi eşik | Kesinlik | Duyarlılık | F1 [%95 GA] |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for kind, result in kinds.items():
        for system, label in SYSTEM_TR.items():
            s = result[system]
            best = s["best_f1_threshold"]
            threshold = f"{best['threshold']:.1f}".replace(".", ",")
            lines.append(
                f"| {KIND_TR[kind]} | {label} | {pct(s['average_precision'])} | {threshold} | "
                f"{pct(best['precision'])} | {pct(best['recall'])} | {ci(s['best_f1_ci'])} |"
            )
    lines += [
        "",
        f"**Tablo E2-2. Uygulamadaki eşiklerin davranışı (1:1).** Veri: {data}.",
        "",
        "| Eşik | Uygulama ne yapar | Kesinlik | Duyarlılık | F1 |",
        "|---|---|---:|---:|---:|",
    ]
    det = kinds["1:1"]["deterministic"]
    for key, label, action in (
        ("at_auto_95", "≥ 95", "Kendisi birleştirir (geri alınabilir)"),
        ("at_suggest_70", "≥ 70", "Birleştirir ya da kullanıcıya sorar"),
    ):
        m = det[key]
        lines.append(
            f"| {label} | {action} | {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1'])} |"
        )
    if synthetic:
        lines += [
            "",
            "Not: Çiftler sentetiktir: 8 mağaza, bankaların yazdığı ad biçimleri, 0-3 gün geç "
            "işlenen satırlar, eksik saatler ve zor olumsuz örnekler (aynı mağaza farklı tutar, "
            "aynı tutar farklı mağaza, yakın tutar) elle yazılmış kurallarla üretilmiştir. Kuralları "
            "yazan, puanlamayı da bildiği için sonuçlar gerçek hayattaki başarıyı göstermez; "
            "sistemlerin karşılaştırmasını ve eşiklerin davranışını gösterir. Lojistik regresyon "
            "bu üretim kurallarını öğrenebildiği için avantajlıdır. Gerçek veriyle ölçüm "
            "yapılamadı: eldeki fişler, hareketlerine erişilebilen kartlarla ödenmemişti.",
        ]
    write("e2_matching.md", "\n".join(lines))

    figure, axes = plt.subplots(1, len(kinds), figsize=(4.5 * len(kinds), 4), squeeze=False)
    colors = {"deterministic": "#0E5E57", "logistic_regression": "#C8702A"}
    for axis, (kind, result) in zip(axes[0], kinds.items(), strict=True):
        rows = list(
            csv.DictReader((run / f"pr_{kind.replace(':', '')}.csv").open(encoding="utf-8"))
        )
        for system, label in SYSTEM_TR.items():
            points = [r for r in rows if r["system"] == system]
            axis.plot(
                [float(r["recall"]) * 100 for r in points],
                [float(r["precision"]) * 100 for r in points],
                label=label,
                color=colors[system],
            )
        axis.set_xlim(0, 102)
        axis.set_ylim(0, 102)
        axis.set_xlabel("Duyarlılık (%)")
        axis.set_ylabel("Kesinlik (%)")
        axis.set_title(f"{KIND_TR[kind]}, n={result['n']}")
        axis.legend(loc="lower left", fontsize=8)
    figure.suptitle("E2: kesinlik-duyarlılık" + (" (sentetik çiftler)" if synthetic else ""))
    figure.tight_layout()
    figure.savefig(REPORT_ASSETS / "e2_pr_curves.png", dpi=150)
    plt.close(figure)
    return ["e2_matching.md", "e2_pr_curves.png"]


def index(made: list[str]) -> None:
    captions: dict[str, Any] = {
        "e1_extraction.md": "E1 fiş okuma, gerçek fişler: alan doğruluğu, ürün kalemleri (Tablo E1-1, E1-2)",
        "e1_fields.png": "E1 fiş okuma: sistemlere göre alan doğruluğu",
        "e2_matching.md": "E2 eşleştirme, sentetik çiftler: sistemler ve eşikler (Tablo E2-1, E2-2)",
        "e2_pr_curves.png": "E2 eşleştirme, sentetik çiftler: kesinlik-duyarlılık eğrileri",
        "e3_assistant.md": "E3 asistan: ölçütler, gruplar, hata analizi (Tablo E3-1 – E3-4)",
        "e3_correct_by_group.png": "E3 asistan: gruplara göre doğru cevap oranı",
        "e4_privacy.md": "E4 gizlilik: türe göre recall, yanlış pozitif, OCR hatası (Tablo E4-1 – E4-3)",
        "e4_recall_by_type.png": "E4 gizlilik: türe göre maskeleme başarısı ve %95 GA",
    }
    lines = [
        "# Rapor tabloları ve şekilleri (P15)",
        "",
        "`ai/experiments/make_report_assets.py` ile her deneyin son gerçek çalışmasından üretilir. "
        "Elle yazılmış sayı yoktur. E1 gerçek fişlerle, E2 (eşleştirme) sentetik çiftlerle "
        "ölçüldü. E3 için son TAMAMLANMIŞ çalışma kullanılır.",
        "",
    ]
    lines += [f"- `{name}`: {captions.get(name, '')}" for name in made]
    write("README.md", "\n".join(lines))


def main() -> None:
    made = e1_assets() + e2_assets() + e3_assets() + e4_assets()
    index(made)
    print("written:", ", ".join(made))


if __name__ == "__main__":
    main()
