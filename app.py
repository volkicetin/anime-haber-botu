import json
import os
import urllib.parse
import gradio as gr

DB_FILE = "haberler.json"
AFFILIATE_ID = "6934375"

# Mobil ve masaüstü ekranlar için tam uyumlu tasarım ayarları
custom_css = """
.gradio-container {
    max-width: 850px !important;
    margin: 0 auto !important;
    padding: 10px !important;
}
@media (max-width: 600px) {
    h1 { font-size: 1.4rem !important; }
    h3 { font-size: 1.1rem !important; }
}
"""


def create_playasia_link(query=""):
    base_url = "https://www.play-asia.com" + "/en/"
    if query and query.lower() != "anime":
        encoded_query = urllib.parse.quote_plus(query)
        return f"{base_url}search/{encoded_query}?affiliate_id={AFFILIATE_ID}"
    return f"{base_url}?affiliate_id={AFFILIATE_ID}"


def load_news_data():
    if not os.path.exists(DB_FILE):
        return []
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def display_news():
    news_list = load_news_data()
    if not news_list:
        return (
            "⏳ **Haberler şu an hazırlanıyor...** Lütfen birkaç dakika sonra"
            " sayfayı yenileyin."
        )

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


def display_footer():
    news_count = len(load_news_data())
    badge_url = (
        "https://laobi.icu"
        + "/badge?page_id=volkancetin.anime-haberleri&left_color=grey&right_color=blue&left_text=Ziyaret%C3%A7i%20Say%C4%B1s%C4%B1"
    )
    return f"""
    <div style="margin-top: 30px; padding: 15px; border-top: 1px solid #e0e0e0; text-align: center; color: #666; font-size: 14px;">
        <p>📰 Arşivdeki Toplam Haber: <strong>{news_count}</strong></p>
        <p>
            <img src="{badge_url}" alt="Ziyaretçi Sayacı"/>
        </p>
        <p style="font-size: 12px; color: #888;">*Bu sayfada yer alan Playasia ürün bağlantıları satış ortaklığı (affiliate) kapsamındadır.</p>
    </div>
    """


with gr.Blocks(title="Anime Haber Bülteni") as demo:
    gr.Markdown("# 🎌 Günlük Popüler Anime Haberleri (Türkçe Özet)")

    top_banner_link = create_playasia_link()
    gr.HTML(f"""
    <div style="background: linear-gradient(90deg, #0f2027 0%, #203a43 50%, #2c5364 100%); padding: 16px; border-radius: 10px; text-align: center; margin-bottom: 20px; border: 1px solid #3a6073;">
        <a href="{top_banner_link}" target="_blank" style="color: #ffffff; text-decoration: none; font-size: 16px; font-weight: bold;">
            🎮 Orijinal Japonya İthal Anime Figürleri, Koleksiyon Ürünleri ve Anında Dijital Oyun Kodları Playasia'da! 👉 Mağazayı Keşfet
        </a>
    </div>
    """)

    news_feed = gr.Markdown(value=display_news)
    footer_area = gr.HTML(value=display_footer)

demo.launch(theme=gr.themes.Soft(), css=custom_css)
