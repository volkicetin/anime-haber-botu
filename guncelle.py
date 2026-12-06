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


def fetch_reddit_anime_news(timeframe="day", limit=15):
    url = f"https://reddit.com{timeframe}&limit={limit}"
    headers = {"User-Agent": "AnimeHaberBot/1.0"}
    response = requests.get(url, headers=headers)
    posts = response.json().get("data", {}).get("children", [])
    return [p["data"] for p in posts]


def analyze_and_summarize(title, url):
    prompt = f"""
    Aşağıdaki popüler anime haberini analiz et ve SADECE geçerli bir JSON formatında yanıt ver. Markdown veya ekstra açıklama ekleme.
    
    İstenen JSON anahtarları:
    - "title": Dikkat çekici, akıcı Türkçe haber başlığı
    - "summary": Haberin 3-4 cümlelik ilgi çekici Türkçe özeti
    - "anime_name": Haberde geçen animenin İngilizce/Japonca orijinal kısa adı (E-ticaret araması için. Örn: "Jujutsu Kaisen", "One Piece", "Chainsaw Man". Genel bir haberse sadece "Anime" yaz)

    Orijinal Başlık: {title}
    Kaynak Link: {url}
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
        print("Arşiv boş. Son 1 yılın en popüler 20 haberi çekiliyor...")
        top_posts = fetch_reddit_anime_news(timeframe="year", limit=30)
        added_count = 0

        for post in top_posts:
            if added_count >= 20:
                break
            url = post.get("url")
            if url in existing_urls:
                continue

            try:
                data = analyze_and_summarize(post["title"], url)
                date_str = datetime.fromtimestamp(post["created_utc"]).strftime(
                    "%Y-%m-%d"
                )
                existing_news.append({
                    "date": date_str,
                    "title": data["title"],
                    "summary": data["summary"],
                    "anime_name": data["anime_name"],
                    "url": url,
                    "score": post["score"],
                })
                existing_urls.add(url)
                added_count += 1
                print(f"{added_count}/20 eklendi: {data['anime_name']}")
            except Exception as e:
                print(f"Hata atlandı: {e}")

        save_news(existing_news)

    else:
        print("Günün en popüler haberi taranıyor...")
        daily_posts = fetch_reddit_anime_news(timeframe="day", limit=10)

        for post in daily_posts:
            url = post.get("url")
            if url not in existing_urls:
                try:
                    data = analyze_and_summarize(post["title"], url)
                    today_str = datetime.now().strftime("%Y-%m-%d")
                    new_item = {
                        "date": today_str,
                        "title": data["title"],
                        "summary": data["summary"],
                        "anime_name": data["anime_name"],
                        "url": url,
                        "score": post["score"],
                    }
                    existing_news.insert(0, new_item)
                    save_news(existing_news)
                    print(f"Yeni haber eklendi: {data['title']}")
                    break
                except Exception as e:
                    print(f"Hata atlandı: {e}")


if __name__ == "__main__":
    run_update()
