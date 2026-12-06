from datetime import datetime
import json
import os
from google import genai
import requests

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
DB_FILE = "haberler.json"


def load_news():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_news(news_list):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(news_list, f, ensure_ascii=False, indent=2)


def fetch_popular_anime_initial():
    # Başlangıçta son dönemin en popüler 20 animesini Jikan (MyAnimeList) API üzerinden çeker
    url = "https://jikan.moe"
    response = requests.get(url, timeout=15)
    data = response.json().get("data", [])
    items = []
    for anime in data:
        items.append({
            "title": anime.get("title_english") or anime.get("title"),
            "synopsis": anime.get("synopsis", ""),
            "url": anime.get("url"),
            "score": anime.get("members", 10000),
            "date": datetime.now().strftime("%Y-%m-%d"),
        })
    return items


def fetch_daily_anime_news():
    # Günlük en güncel anime haberlerini Anime News Network RSS üzerinden çeker
    import xml.etree.ElementTree as ET

    rss_url = "https://animenewsnetwork.com"
    response = requests.get(rss_url, timeout=15)
    root = ET.fromstring(response.content)
    items = []
    for item in root.findall("./channel/item")[:10]:
        title = item.find("title").text if item.find("title") is not None else ""
        desc = (
            item.find("description").text
            if item.find("description") is not None
            else ""
        )
        link = item.find("link").text if item.find("link") is not None else ""
        items.append({
            "title": title,
            "synopsis": desc,
            "url": link,
            "score": 1000,
            "date": datetime.now().strftime("%Y-%m-%d"),
        })
    return items


def analyze_and_summarize(title, synopsis, is_initial=False):
    context_type = (
        "popüler anime serisi tanıtımı ve gündem özeti"
        if is_initial
        else "güncel anime haberi"
    )
    prompt = f"""
    Aşağıdaki {context_type} bilgisini analiz et ve SADECE geçerli bir JSON formatında yanıt ver. Markdown veya ekstra açıklama ekleme.
    
    İstenen JSON anahtarları:
    - "title": Dikkat çekici, akıcı Türkçe başlık
    - "summary": 3-4 cümlelik ilgi çekici Türkçe özet
    - "anime_name": Geçen animenin İngilizce/Japonca orijinal kısa adı (Playasia araması için. Örn: "Jujutsu Kaisen", "One Piece". Genel bir haberse sadece "Anime" yaz)

    Orijinal Başlık: {title}
    Detay: {synopsis[:600]}
    """
    response = client.models.generate_content(
        model="gemini-2.5-flash", contents=prompt
    )
    clean_text = (
        response.text.strip().replace("```json", "").replace("```", "").strip()
    )
    return json.loads(clean_text)


def run_update():
    existing_news = load_news()
    existing_urls = {item["url"] for item in existing_news}

    if len(existing_news) == 0:
        print("Arşiv boş. En popüler 20 anime gündemi çekiliyor...")
        initial_items = fetch_popular_anime_initial()
        added_count = 0

        for item in initial_items:
            if added_count >= 20:
                break
            url = item["url"]
            if url in existing_urls:
                continue

            try:
                data = analyze_and_summarize(
                    item["title"], item["synopsis"], is_initial=True
                )
                existing_news.append({
                    "date": item["date"],
                    "title": data["title"],
                    "summary": data["summary"],
                    "anime_name": data["anime_name"],
                    "url": url,
                    "score": item["score"],
                })
                existing_urls.add(url)
                added_count += 1
                print(f"{added_count}/20 eklendi: {data['anime_name']}")
            except Exception as e:
                print(f"Hata atlandı: {e}")

        save_news(existing_news)

    else:
        print("Günün en yeni anime haberi taranıyor...")
        daily_items = fetch_daily_anime_news()

        for item in daily_items:
            url = item["url"]
            if url not in existing_urls:
                try:
                    data = analyze_and_summarize(
                        item["title"], item["synopsis"], is_initial=False
                    )
                    new_item = {
                        "date": item["date"],
                        "title": data["title"],
                        "summary": data["summary"],
                        "anime_name": data["anime_name"],
                        "url": url,
                        "score": item["score"],
                    }
                    existing_news.insert(0, new_item)
                    save_news(existing_news)
                    print(f"Yeni haber eklendi: {data['title']}")
                    break
                except Exception as e:
                    print(f"Hata atlandı: {e}")


if __name__ == "__main__":
    run_update()
