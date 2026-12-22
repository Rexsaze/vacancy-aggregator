import re
import time
import xml.etree.ElementTree as ET
import requests
import config

def clean_html(raw_text: str) -> str:
    if not raw_text:
        return ""
    clean_text = re.sub(r"<script[^>]*>.*?</script>", " ", raw_text, flags=re.DOTALL | re.IGNORECASE)
    clean_text = re.sub(r"<style[^>]*>.*?</style>", " ", clean_text, flags=re.DOTALL | re.IGNORECASE)
    clean_text = re.sub(r"<[^>]+>", " ", clean_text)
    return re.sub(r"\s+", " ", clean_text).strip()

def is_blocked(text: str) -> bool:
    text_lower = text.lower()
    if any(word.lower() in text_lower for word in config.TITLE_STOP_WORDS):
        return True
    if any(comp.lower() in text_lower for comp in config.BLOCKED_COMPANIES):
        return True
    return False

def get_warnings(text: str) -> list:
    text_lower = text.lower()
    return [w for w in config.DESC_WARNING_WORDS if w.lower() in text_lower]

def fetch_hh() -> list:
    print("\n[1/3] Собираю вакансии с HeadHunter (hh.ru)...")
    candidates = []
    seen = set()

    for page in range(config.HH_MAX_PAGES):
        print(f"  hh.ru: страница {page + 1}/{config.HH_MAX_PAGES}...", end="\r")
        params = {
            "area": config.HH_AREA_ID,
            "schedule": "remote",
            "experience": "noExperience",
            "search_period": config.HH_SEARCH_PERIOD,
            "page": page,
        }
        try:
            resp = requests.get(config.HH_RSS_URL, params=params, headers=config.HEADERS, timeout=(5, 8))
            if resp.status_code != 200:
                print(f"\n  [!] hh.ru вернул код {resp.status_code} на странице {page + 1}")
                break
            root = ET.fromstring(resp.content)
            items = root.findall(".//item")
            if not items:
                break

            for item in items:
                link = (item.findtext("link") or "").split("?")[0]
                if not link or link in seen:
                    continue
                seen.add(link)

                title = clean_html(item.findtext("title") or "")
                desc = clean_html(item.findtext("description") or "")
                pub_date = (item.findtext("pubDate") or "")[:16]

                if not is_blocked(f"{title} {desc}"):
                    candidates.append({
                        "source": "hh.ru",
                        "source_cls": "src-hh",
                        "title": title,
                        "pub_date": pub_date,
                        "url": link,
                        "description": desc,
                        "warnings": [],
                    })
            time.sleep(config.REQUEST_DELAY)
        except Exception as e:
            print(f"\n  [!] Ошибка hh.ru на странице {page + 1}: {e}")
            break

    print(f"\n  -> Отобрано кандидатов: {len(candidates)}. Проверяю полные описания...")
    for idx, cand in enumerate(candidates, 1):
        print(f"  Проверка текста {idx}/{len(candidates)}...", end="\r")
        try:
            resp = requests.get(cand["url"], headers=config.HEADERS, timeout=(5, 8))
            if resp.status_code == 200:
                cand["warnings"] = get_warnings(clean_html(resp.text))
            time.sleep(config.REQUEST_DELAY)
        except requests.RequestException:
            pass

    print()
    return candidates

def fetch_habr() -> list:
    print("[2/3] Собираю стажировки и джун-вакансии с Хабр Карьеры...")
    results = []
    seen = set()

    for qid in (1, 3):
        for page in range(1, config.HABR_MAX_PAGES + 1):
            print(f"  Хабр: уровень {qid}, страница {page}/{config.HABR_MAX_PAGES}...", end="\r")
            params = {
                "qid": qid,
                "remote": "true",
                "page": page,
            }
            try:
                resp = requests.get(config.HABR_RSS_URL, params=params, headers=config.HEADERS, timeout=(5, 8))
                if resp.status_code != 200:
                    break
                root = ET.fromstring(resp.content)
                items = root.findall(".//item")
                if not items:
                    break

                for item in items:
                    link = (item.findtext("link") or "").split("?")[0]
                    if not link or link in seen:
                        continue
                    seen.add(link)

                    title = clean_html(item.findtext("title") or "")
                    desc = clean_html(item.findtext("description") or "")
                    pub_date = (item.findtext("pubDate") or "")[:16]

                    if not is_blocked(f"{title} {desc}"):
                        results.append({
                            "source": "Хабр Карьера",
                            "source_cls": "src-habr",
                            "title": title,
                            "pub_date": pub_date,
                            "url": link,
                            "description": desc[:450] + ("..." if len(desc) > 450 else ""),
                            "warnings": get_warnings(desc),
                        })
                time.sleep(config.REQUEST_DELAY)
            except Exception as e:
                print(f"\n  [!] Ошибка Хабр Карьеры: {e}")
                break

    print(f"\n  -> Отобрано с Хабр Карьеры: {len(results)}")
    return results

def fetch_trudvsem() -> list:
    print("\n[3/3] Собираю вакансии с Работы России (trudvsem.ru)...")
    results = []
    try:
        params = {"limit": config.TRUDVSEM_LIMIT, "offset": 0}
        resp = requests.get(config.TRUDVSEM_API_URL, params=params, headers=config.HEADERS, timeout=(5, 10))
        if resp.status_code != 200:
            print(f"  [!] Ошибка API Работа России ({resp.status_code})")
            return results

        data = resp.json()
        vacancies = (data.get("results") or {}).get("vacancies") or []

        for entry in vacancies:
            v = entry.get("vacancy") or {}
            schedule = (v.get("schedule") or "").lower()
            if "удален" not in schedule and "дистанц" not in schedule:
                continue

            req = v.get("requirement") or {}
            exp = str(req.get("experience", 0))
            if exp not in ("0", "None", ""):
                continue

            title = clean_html(v.get("job-name") or "")
            company = clean_html((v.get("company") or {}).get("name") or "Не указана")
            duty = clean_html(v.get("duty") or "")
            salary = v.get("salary") or "Не указана"
            url = v.get("vac_url") or ""
            pub_date = (v.get("creation-date") or "")[:10]

            full_text = f"{title} {company} {duty}"
            if not is_blocked(full_text):
                desc_preview = f"Компания: {company} • Зарплата: {salary}. {duty}"
                results.append({
                    "source": "Работа России",
                    "source_cls": "src-trud",
                    "title": title,
                    "pub_date": pub_date,
                    "url": url,
                    "description": desc_preview[:450] + ("..." if len(desc_preview) > 450 else ""),
                    "warnings": get_warnings(full_text),
                })

    except Exception as e:
        print(f"  [!] Ошибка при разборе Работа России: {e}")

    print(f"  -> Отобрано с Работы России: {len(results)}")
    return results
