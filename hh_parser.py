import html
import os
import webbrowser
from datetime import datetime
import sources

def save_to_html(vacancies: list):
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"vacancies_all_{today}.html"

    lines = [
        "<!DOCTYPE html>",
        '<html lang="ru">',
        "<head>",
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"<title>Агрегатор чистых вакансий — {today}</title>",
        "<style>",
        "* { box-sizing: border-box; margin: 0; padding: 0; }",
        "body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #121212; color: #e4e4e7; line-height: 1.5; padding: 32px 16px; }",
        ".container { max-width: 920px; margin: 0 auto; }",
        "header { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px; margin-bottom: 20px; padding-bottom: 16px; border-bottom: 1px solid #27272a; }",
        "h1 { font-size: 22px; font-weight: 600; color: #fafafa; }",
        ".badge { background: #27272a; color: #a1a1aa; padding: 6px 12px; border-radius: 8px; font-size: 14px; }",
        ".controls { display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 24px; align-items: center; }",
        ".search-box { flex: 1; min-width: 240px; padding: 11px 16px; background: #18181b; border: 1px solid #3f3f46; border-radius: 10px; color: #fafafa; font-size: 15px; outline: none; }",
        ".search-box:focus { border-color: #3b82f6; }",
        ".filter-select, .toggle-label { background: #18181b; border: 1px solid #3f3f46; color: #e4e4e7; padding: 11px 14px; border-radius: 10px; font-size: 14px; cursor: pointer; }",
        ".toggle-label { display: flex; align-items: center; gap: 8px; user-select: none; }",
        ".card { background: #18181b; border: 1px solid #27272a; border-radius: 12px; padding: 20px; margin-bottom: 16px; }",
        ".card:hover { border-color: #3f3f46; }",
        ".card-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 10px; }",
        ".title-wrap { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }",
        ".src-tag { font-size: 12px; font-weight: 600; padding: 3px 8px; border-radius: 6px; }",
        ".src-hh { background: #450a0a; color: #fca5a5; border: 1px solid #7f1d1d; }",
        ".src-habr { background: #172554; color: #93c5fd; border: 1px solid #1e3a8a; }",
        ".src-trud { background: #052e16; color: #86efac; border: 1px solid #14532d; }",
        ".title { font-size: 18px; font-weight: 600; color: #60a5fa; text-decoration: none; }",
        ".title:hover { text-decoration: underline; }",
        ".date { font-size: 13px; color: #71717a; white-space: nowrap; }",
        ".warn { display: inline-block; background: #422006; color: #fbbf24; border: 1px solid #78350f; font-size: 12px; padding: 4px 10px; border-radius: 6px; margin-bottom: 12px; }",
        ".desc { font-size: 14px; color: #a1a1aa; margin-bottom: 16px; }",
        ".btn { display: inline-block; background: #2563eb; color: #ffffff; text-decoration: none; font-size: 14px; font-weight: 500; padding: 8px 16px; border-radius: 8px; }",
        ".btn:hover { background: #1d4ed8; }",
        ".empty { text-align: center; padding: 40px; background: #18181b; border-radius: 12px; color: #a1a1aa; }",
        "</style>",
        "</head>",
        "<body>",
        '<div class="container">',
        "<header>",
        "<h1>Мульти-поиск вакансий (Удалёнка • Без опыта)</h1>",
        f'<span class="badge">Показано: <span id="count">{len(vacancies)}</span> • {today}</span>',
        "</header>",
        '<div class="controls">',
        '<input type="text" id="searchInput" class="search-box" placeholder="Поиск по названию или стеку..." onkeyup="filterCards()">',
        '<select id="sourceFilter" class="filter-select" onchange="filterCards()">',
        '<option value="all">Все площадки</option>',
        '<option value="hh.ru">Только hh.ru</option>',
        '<option value="Хабр Карьера">Только Хабр Карьера</option>',
        '<option value="Работа России">Только Работа России</option>',
        "</select>",
        '<label class="toggle-label"><input type="checkbox" id="hideWarn" onchange="filterCards()"> Скрыть с предупреждениями</label>',
        "</div>",
        '<div id="cardsList">'
    ]

    if not vacancies:
        lines.append('<div class="empty">Подходящих вакансий не найдено.</div>')
    else:
        for v in vacancies:
            src = html.escape(v["source"])
            src_cls = html.escape(v["source_cls"])
            t = html.escape(v["title"])
            d = html.escape(v["pub_date"])
            desc = html.escape(v["description"])
            u = html.escape(v["url"])
            has_warn = "1" if v["warnings"] else "0"
            warn_html = ""
            if v["warnings"]:
                w_text = html.escape(", ".join(v["warnings"]))
                warn_html = f'<div class="warn">⚠️ В описании найдено: {w_text}</div>'
            lines.append(
                f'<div class="card" data-source="{src}" data-warn="{has_warn}">'
                f'<div class="card-header"><div class="title-wrap"><span class="src-tag {src_cls}">{src}</span>'
                f'<a href="{u}" target="_blank" rel="noopener noreferrer" class="title">{t}</a></div>'
                f'<span class="date">{d}</span></div>{warn_html}<p class="desc">{desc}</p>'
                f'<div class="card-footer"><a href="{u}" target="_blank" rel="noopener noreferrer" class="btn">Открыть вакансию ↗</a></div></div>'
            )

    lines.extend([
        "</div>",
        "</div>",
        "<scr" + "ipt>",
        "function filterCards() {",
        "  const q = document.getElementById('searchInput').value.toLowerCase();",
        "  const src = document.getElementById('sourceFilter').value;",
        "  const hideW = document.getElementById('hideWarn').checked;",
        "  const cards = document.querySelectorAll('.card');",
        "  let visible = 0;",
        "  cards.forEach(c => {",
        "    const matchText = c.innerText.toLowerCase().includes(q);",
        "    const matchSrc = (src === 'all') || (c.getAttribute('data-source') === src);",
        "    const matchWarn = !hideW || c.getAttribute('data-warn') === '0';",
        "    if (matchText && matchSrc && matchWarn) { c.style.display = ''; visible++; }",
        "    else { c.style.display = 'none'; }",
        "  });",
        "  document.getElementById('count').innerText = visible;",
        "}",
        "</scr" + "ipt>",
        "</body>",
        "</html>"
    ])

    with open(filename, mode="w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    abs_path = os.path.abspath(filename)
    print(f"\nГотово! Всего собрано чистых вакансий: {len(vacancies)}")
    print(f"Открываю страницу в браузере: {abs_path}")
    webbrowser.open(f"file:///{abs_path}")

if __name__ == "__main__":
    all_vacancies = []
    all_vacancies.extend(sources.fetch_hh())
    all_vacancies.extend(sources.fetch_habr())
    all_vacancies.extend(sources.fetch_trudvsem())

    # Дедупликация по названию (на случай если компания выложила одну и ту же вакансию везде)
    unique_vacancies = []
    seen_titles = set()
    for vac in all_vacancies:
        norm_title = vac["title"].lower().strip()
        if norm_title not in seen_titles:
            seen_titles.add(norm_title)
            unique_vacancies.append(vac)

    save_to_html(unique_vacancies)
