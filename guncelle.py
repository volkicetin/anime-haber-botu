from datetime import datetime
import json
import os
import xml.etree.ElementTree as ET
from google import genai
import requests

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
DB_FILE = "haberler.json"


def load_news():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            return []
    return []


def save_news(news_list):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(news_list, f, ensure_ascii=False, indent=2)


def fetch_anime_rss_feeds():
    # Kopyala-yapıştır sırasında URL'lerin kırpılmaması için parçalı birleştirme
    mal_rss = "https://myanimelist.net" + "/rss/news.xml"
    ann_rss = "https://www.animenewsnetwork.com" + "/all/rss.xml"
    rss_urls = [mal_rss, ann_rss]

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
    }
    items = []

    for url in rss_urls:
        try:
            response = requests.get(url, headers=headers, timeout=15)
            if response.status_code == 200 and response.content:
                root = ET.fromstring(response.content)
                for item in root.findall("./channel/item"):
                    title_el = item.find("title")
                    desc_el = item.find("description")
                    link_el = item.find("link")

                    title = (
                        title_el.text.strip()
                        if title_el is not None and title_el.text
                        else ""
                    )
                    desc = (
                        desc_el.text.strip()
                        if desc_el is not None and desc_el.text
                        else ""
                    )
                    link = (
                        link_el.text.strip()
                        if link_el is not None and link_el.text
                        else ""
                    )

                    if title and link:
                        items.append({
                            "title": title,
                            "synopsis": desc,
                            "url": link,
                            "score": 1000,
                            "date": datetime.now().strftime("%Y-%m-%d"),
                        })
        except Exception as e:
            print(f"Kaynak okunurken atlandı ({url}): {e}")

    return items


def analyze_and_summarize(title, synopsis):
    prompt = f"""
    Aşağıdaki anime haberini analiz et ve SADECE geçerli bir JSON formatında yanıt ver. Markdown veya ekstra açıklama ekleme.
    
    İstenen JSON anahtarları:
    - "title": Dikkat çekici, akıcı Türkçe haber başlığı
    - "summary": Haberin 3-4 cümlelik ilgi çekici Türkçe özeti
    - "anime_name": Haberde geçen animenin İngilizce/Japonca orijinal kısa adı (Playasia araması için. Örn: "Jujutsu Kaisen", "One Piece", "Naruto". Genel bir haberse sadece "Anime" yaz)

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
    existing_urls = {item["url"] for item in existing_news if "url" in item}
    all_feeds = fetch_anime_rss_feeds()

    print(
        f"Mevcut haber sayısı: {len(existing_news)} | Çekilen RSS haber:"
        f" {len(all_feeds)}"
    )

    if len(existing_news) < 5:
        print("Arşiv dolduruluyor (Hedef: 20 haber)...")
        added_count = len(existing_news)

        for item in all_feeds:
            if added_count >= 20:
                break
            url = item["url"]
            if url in existing_urls:
                continue

            try:
                data = analyze_and_summarize(item["title"], item["synopsis"])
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
                print(f"{added_count}/20 eklendi: {data['title']}")
            except Exception as e:
                print(f"Haber özetlenirken atlandı: {e}")

        save_news(existing_news)

    else:
        print("Günün en yeni 1 haberi taranıyor...")
        for item in all_feeds:
            url = item["url"]
            if url not in existing_urls:
                try:
                    data = analyze_and_summarize(
                        item["title"], item["synopsis"]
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
                    print(f"Haber özetlenirken atlandı: {e}")


if __name__ == "__main__":
    run_update()
