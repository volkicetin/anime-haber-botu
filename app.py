import json
import os
import urllib.parse
import gradio as gr

DB_FILE = "haberler.json"
AFFILIATE_ID = "6934375"


def create_playasia_link(query=""):
    base_url = "https://play-asia.com"
    if query and query.lower() != "anime":
        encoded_query = urllib.parse.quote_plus(query)
        return f"{base_url}search/{encoded_query}?affiliate_id={AFFILIATE_ID}"
    return f"{base_url}?affiliate_id={AFFILIATE_ID}"


def display_news():
    if not os.path.exists(DB_FILE):
        return (
            "Henüz haber eklenmedi. Lütfen ilk veri çekme işlemini başlatın."
        )

    with open(DB_FILE, "r", encoding="utf-8") as f:
        news_list = json.load(f)

    markdown_output = ""
    for index, item in enumerate(news_list):
        badge = "🔥 GÜNÜN HABERİ" if index == 0 else f"📅 {item['date']}"
        anime_name = item.get("anime_name", "Anime")
        affiliate_url = create_playasia_link(anime_name)

        markdown_output += f"### {badge} — {item['title']}\n"
        markdown_output += f"{item['summary']}\n\n"
        markdown_output += (
            f"🔗 [Orijinal Kaynak]({item['url']}) | 👍 Popülerlik:"
            f" {item['score']} | 🛒 **[{anime_name} Figür ve Oyunlarını"
            f" Playasia'da İncele]({affiliate_url})**\n\n---\n\n"
        )

    return markdown_output


with gr.Blocks(theme=gr.themes.Soft(), title="Anime Haber Bülteni") as demo:
    gr.Markdown("# 🎌 Günlük Popüler Anime Haberleri (Türkçe Özet)")

    # Üst Vitrin Reklam Alanı
    top_banner_link = create_playasia_link()
    gr.HTML(f"""
    <div style="background: linear-gradient(90deg, #0f2027 0%, #203a43 50%, #2c5364 100%); padding: 16px; border-radius: 10px; text-align: center; margin-bottom: 20px; border: 1px solid #3a6073;">
        <a href="{top_banner_link}" target="_blank" style="color: #ffffff; text-decoration: none; font-size: 16px; font-weight: bold;">
            🎮 Orijinal Japonya İthal Anime Figürleri, Koleksiyon Ürünleri ve Anında Dijital Oyun Kodları Playasia'da! 👉 Mağazayı Keşfet
        </a>
    </div>
    """)

    news_feed = gr.Markdown(value=display_news)

    gr.Markdown(
        "*Not: Bu sayfada yer alan Playasia ürün bağlantıları satış ortaklığı"
        " (affiliate) kapsamındadır.*"
    )

demo.launch()
