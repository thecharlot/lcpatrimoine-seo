#!/usr/bin/env python3
"""Generate a weekly blog article for lcpatrimoine.net using Claude API."""

import os
import re
import json
import glob
import xml.etree.ElementTree as ET
from datetime import date

import anthropic
import requests

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BLOG_DIR = "blog"
BLOG_HTML = "blog.html"
SITEMAP = "sitemap.xml"
SITE_URL = "https://www.lcpatrimoine.net"
STYLE_VERSION = "42"

ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]

# Flux RSS : patrimoine, finance, économie, immobilier, fiscalité
RSS_FEEDS = [
    # Patrimoine & finances perso
    "https://www.lefigaro.fr/rss/figaro_placement.xml",
    "https://feed.prismamediadigital.com/v1/cap/rss?sources=capital&categories=votre-argent",
    "https://www.moneyvox.fr/actu/rss.php",
    # Économie générale
    "https://www.lefigaro.fr/rss/figaro_conjoncture.xml",
    "https://www.bfmtv.com/rss/economie/",
    "https://news.google.com/rss/search?q=patrimoine+OR+fiscalit%C3%A9+OR+%C3%A9pargne+OR+immobilier&hl=fr&gl=FR&ceid=FR:fr",
    # Immobilier
    "https://www.lefigaro.fr/rss/figaro_immobilier.xml",
    "https://edito.seloger.com/feed",
    # Fiscalité & droit
    "https://www.legifiscal.fr/rss.xml",
    "https://www.vie-publique.fr/actualites-feeds.xml",
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def fetch_recent_headlines():
    """Fetch recent headlines + links from French financial RSS feeds."""
    headlines = []
    for feed_url in RSS_FEEDS:
        try:
            resp = requests.get(feed_url, timeout=10, headers={"User-Agent": "Mozilla/5.0 LCPatrimoine-Bot"})
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
            # RSS 2.0 format
            for item in root.findall(".//item")[:3]:
                title_el = item.find("title")
                link_el = item.find("link")
                if title_el is not None and title_el.text:
                    title = title_el.text.strip()
                    link = link_el.text.strip() if link_el is not None and link_el.text else ""
                    headlines.append((title, link))
        except Exception as e:
            print(f"Warning: could not fetch {feed_url}: {e}")
    # Deduplicate by title and limit
    seen = set()
    unique = []
    for title, link in headlines:
        if title not in seen:
            seen.add(title)
            unique.append((title, link))
    return unique[:40]

def get_existing_articles():
    """Return list of (slug, title) for all existing blog articles."""
    articles = []
    for path in sorted(glob.glob(f"{BLOG_DIR}/*.html")):
        slug = os.path.basename(path).replace(".html", "")
        title = slug  # fallback
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
            m = re.search(r"<h1>(.*?)</h1>", content)
            if m:
                title = m.group(1)
        articles.append((slug, title))
    return articles



def generate_article_html(title, slug, meta_description, breadcrumb_short, body_html, pub_date):
    """Generate the full HTML page for a blog article."""
    return f'''<!DOCTYPE html>
<html lang="fr">
<head>
    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=AW-18220726621"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){{dataLayer.push(arguments);}}
      // Mode Consentement Google : aucun cookie publicitaire sans accord du visiteur (choix géré par /consent.js)
      (function () {{
        var v = 'denied';
        try {{ var c = JSON.parse(localStorage.getItem('lc-consent')); if (c && c.v === 'granted' && Date.now() - c.t < 15724800000) v = 'granted'; }} catch (e) {{}}
        gtag('consent', 'default', {{ ad_storage: v, ad_user_data: v, ad_personalization: v, analytics_storage: 'denied' }});
      }})();
      gtag('set', 'ads_data_redaction', true);
      gtag('set', 'url_passthrough', true);
      gtag('js', new Date());
      gtag('config', 'AW-18220726621');
      gtag('event', 'conversion', {{'send_to': 'AW-18220726621/9zk1CPiVubwcEN3yqPBD'}});
    </script>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} | LC Patrimoine</title>
    <meta name="description" content="{meta_description}">
    <link rel="canonical" href="{SITE_URL}/blog/{slug}">
    <link rel="icon" href="../favicon.ico" type="image/x-icon">
    <link rel="icon" href="../favicon-192.png" type="image/png" sizes="192x192">
    <link rel="stylesheet" href="../style.css?v={STYLE_VERSION}">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{meta_description}">
    <meta property="og:type" content="article">
    <meta property="og:url" content="{SITE_URL}/blog/{slug}">
    <meta property="og:locale" content="fr_FR">
    <meta property="og:image" content="{SITE_URL}/og-image.png">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta property="og:image:alt" content="LC Patrimoine — gestion de patrimoine indépendante en Île-de-France">
    <script type="application/ld+json">
    {{
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": "{title}",
        "author": {{
            "@type": "Person",
            "name": "Carine Savajols",
            "jobTitle": "Conseillère en gestion de patrimoine",
            "url": "https://www.lcpatrimoine.net/#apropos",
            "sameAs": ["https://www.linkedin.com/in/carinesavajols/"],
            "worksFor": {{
                "@type": "Organization",
                "name": "LC Patrimoine",
                "url": "https://www.lcpatrimoine.net",
                "identifier": {{"@type": "PropertyValue", "propertyID": "ORIAS", "value": "23008103"}},
                "memberOf": {{"@type": "Organization", "name": "CNCGP"}}
            }}
        }},
        "publisher": {{
            "@type": "Organization",
            "name": "LC Patrimoine"
        }},
        "datePublished": "{pub_date}",
        "description": "{meta_description}"
    }}
    </script>
</head>
<body>
    <nav>
        <div class="container">
            <a href="/" class="logo"><img src="../logo.png" alt="LC Patrimoine - Gestion de patrimoine en Île-de-France"></a>
            <a href="https://www.linkedin.com/in/carinesavajols/" target="_blank" rel="noopener" class="nav-linkedin" aria-label="LinkedIn"><svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.064 2.064 0 112.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg></a>
            <ul class="nav-links" id="navLinks">
                <li><a href="/#objectifs">Vos objectifs</a></li>
                <li><a href="/#methode">Comment ça marche</a></li>
                <li><a href="/#apropos">À propos</a></li>
                <li><a href="/#simulateur">Simulateur</a></li>
                <li><a href="/#faq">FAQ</a></li>
                <li><a href="/#contact">Contact</a></li>
                <li><a href="/blog">Blog</a></li>
                <li><a href="/#contact" class="nav-cta">Bilan gratuit</a></li>
            </ul>
            <a href="tel:+33622187828" onclick="gtag('event','conversion',{{'send_to':'AW-18220726621/Dy7pCLi-6LscEN3yqPBD','event_callback':function(){{window.location=this.getAttribute('href');}}.bind(this)}}); return false;" class="nav-call" aria-label="Appeler LC Patrimoine"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg><span>06&nbsp;22&nbsp;18&nbsp;78&nbsp;28</span></a><button class="menu-toggle" id="menuToggle" aria-label="Menu"><span></span><span></span><span></span></button>
        </div>
    </nav>

    <header class="page-hero">
        <div class="container">
            <div class="breadcrumb"><a href="/">Accueil</a> <span>›</span> <a href="/blog">Blog</a> <span>›</span> {breadcrumb_short}</div>
            <h1>{title}</h1>
            <p>Publié le {format_date_fr(pub_date)} par Carine Savajols</p>
        </div>
    </header>

    <section class="page-content">
        <div class="container">
{body_html}

            <div class="author-box">
                <img src="../photo-carine.jpg" alt="Carine Savajols, fondatrice de LC Patrimoine" width="88" height="88" loading="lazy">
                <div>
                    <div class="author-name">Carine Savajols</div>
                    <div class="author-role">Fondatrice de LC Patrimoine, conseillère en gestion de patrimoine indépendante à Saint-Maur-des-Fossés</div>
                    <p>Après plus de 25 ans en gestion des risques au sein d'une grande société américaine, Carine accompagne ses clients en toute indépendance, en choisissant librement les partenaires et les solutions les mieux adaptés à chaque situation.</p>
                    <p class="author-reg">Courtier en opérations d'assurance · <a href="https://www.orias.fr" target="_blank" rel="noopener">ORIAS n°&nbsp;23008103</a> · Membre de la&nbsp;CNCGP</p>
                    <p class="author-links"><a href="/#apropos">En savoir plus sur Carine</a><a href="https://www.linkedin.com/in/carinesavajols/" target="_blank" rel="noopener">LinkedIn</a></p>
                </div>
            </div>

            <div class="cta-box">
                <h3>Besoin d'un accompagnement personnalisé ?</h3>
                <p>Chaque situation est unique. Faisons le point ensemble sur vos objectifs — c'est gratuit et sans engagement.</p>
                <a href="/#contact" class="btn-primary">Prendre rendez-vous</a>
            </div>
        </div>
    </section>

    <footer>
        <div class="container">
            <div class="footer-grid">
                <div class="footer-about">
                    <a href="/" class="logo"><img src="../logo.png" alt="LC Patrimoine" style="height:36px;"></a>
                    <p>Cabinet indépendant de gestion de patrimoine en Île-de-France. Bilan patrimonial gratuit.</p>
                    <p class="footer-reg">Courtier en opérations d'assurance<br><a href="https://www.orias.fr" target="_blank" rel="noopener">ORIAS n°&nbsp;23008103</a> · Membre de la CNCGP</p>
                </div>
                <div>
                    <h3>Services</h3>
                    <ul class="footer-links">
                        <li><a href="/conseil-gestion-patrimoine">Conseil en gestion de patrimoine</a></li>
                        <li><a href="/defiscalisation">Défiscalisation</a></li>
                        <li><a href="/investissement">Investissement</a></li>
                        <li><a href="/immobilier">Immobilier</a></li>
                        <li><a href="/retraite">Retraite</a></li>
                        <li><a href="/transmission">Transmission</a></li>
                        <li><a href="/assurance-emprunteur">Assurance emprunteur</a></li>
                    </ul>
                </div>
                <div>
                    <h3>Navigation</h3>
                    <ul class="footer-links">
                        <li><a href="/#objectifs">Vos objectifs</a></li>
                        <li><a href="/#apropos">À propos</a></li>
                        <li><a href="/#simulateur">Simulateur</a></li>
                        <li><a href="/#contact">Contact</a></li>
                    </ul>
                </div>
                <div>
                    <h3>Contact</h3>
                    <ul class="footer-links">
                        <li><a href="tel:+33622187828" onclick="gtag('event','conversion',{{'send_to':'AW-18220726621/Dy7pCLi-6LscEN3yqPBD','event_callback':function(){{window.location=this.getAttribute('href');}}.bind(this)}}); return false;" style="color:inherit;text-decoration:none;">06 22 18 78 28</a></li>
                        <li>75 Rue Marignan</li>
                        <li>94210 Saint-Maur-des-Fossés</li>
                    </ul>
                </div>
            </div>
            <div class="footer-bottom">
                <span>&copy; 2026 LC Patrimoine</span>
                <span class="footer-legal"><a href="/mentions-legales">Mentions légales</a> · <a href="#" class="lc-consent-open">Cookies</a></span>
            </div>
        </div>
    </footer>
    <script>document.getElementById('menuToggle').addEventListener('click', function() {{ document.getElementById('navLinks').classList.toggle('open'); }});</script>
    <script src="/consent.js" defer></script>
</body>
</html>'''


def format_date_fr(iso_date):
    """Convert YYYY-MM-DD to French date string."""
    months = [
        "", "janvier", "février", "mars", "avril", "mai", "juin",
        "juillet", "août", "septembre", "octobre", "novembre", "décembre",
    ]
    y, m, d = iso_date.split("-")
    return f"{int(d)} {months[int(m)]} {y}"


THEME_LABELS = {
    "impots": "Impôts",
    "epargne": "Épargne et placements",
    "immobilier": "Immobilier",
    "retraite": "Retraite",
    "transmission": "Transmission",
}


def add_blog_card(slug, title, summary, pub_date, themes):
    """Insert a new blog card at the top of blog.html (themes = keys of THEME_LABELS, used by the blog filters)."""
    with open(BLOG_HTML, "r", encoding="utf-8") as f:
        html = f.read()

    img_tag = ""

    card = f'''
                <!-- {format_date_fr(pub_date)} -->
                <a href="/blog/{slug}" class="blog-card" data-themes="{' '.join(themes)}" style="text-decoration:none;">{img_tag}
                    <div class="blog-card-body">
                        <div class="blog-card-date">{format_date_fr(pub_date)}<span class="blog-card-tag">{' · '.join(THEME_LABELS[t] for t in themes)}</span></div>
                        <h2>{title}</h2>
                        <p>{summary}</p>
                        <span class="service-link">Lire l'article →</span>
                    </div>
                </a>
'''

    # Insert after <div class="blog-grid">
    marker = '<div class="blog-grid">'
    html = html.replace(marker, marker + "\n" + card, 1)

    with open(BLOG_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Blog card added to {BLOG_HTML}")


def update_sitemap(slug, pub_date):
    """Add a new URL entry to sitemap.xml."""
    with open(SITEMAP, "r", encoding="utf-8") as f:
        content = f.read()

    new_entry = f"""    <url>
        <loc>{SITE_URL}/blog/{slug}</loc>
        <lastmod>{pub_date}</lastmod>
        <priority>0.6</priority>
    </url>"""

    # Insert before </urlset>
    content = content.replace("</urlset>", new_entry + "\n</urlset>")

    # Also update blog lastmod
    content = re.sub(
        r"(<loc>https://www\.lcpatrimoine\.net/blog</loc>\s*<lastmod>)\d{4}-\d{2}-\d{2}(</lastmod>)",
        rf"\g<1>{pub_date}\2",
        content,
    )

    with open(SITEMAP, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Sitemap updated with {slug}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    today = date.today().isoformat()

    # 1. Collect existing articles
    existing = get_existing_articles()
    existing_info = "\n".join(f"- {slug}: {title}" for slug, title in existing)
    print(f"Found {len(existing)} existing articles.")

    # 2. Fetch recent news headlines
    print("Fetching recent financial headlines...")
    headlines = fetch_recent_headlines()
    if headlines:
        headlines_text = "\n".join(f"- {title} ({link})" if link else f"- {title}" for title, link in headlines)
        print(f"Found {len(headlines)} headlines.")
    else:
        headlines_text = "(aucun titre récupéré)"
        print("Warning: no headlines fetched.")

    # 3. Call Claude to generate article content
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    topic_hint = os.environ.get("TOPIC_HINT", "").strip()

    topic_instruction = (
        f'**Thème demandé** : {topic_hint}\nÉcris l\'article sur ce thème en faisant le lien avec les solutions patrimoniales de Carine.'
        if topic_hint
        else '**Mission** : Choisis UNE actualité parmi les titres récents ci-dessous et rédige un article de blog (800-1200 mots) qui fait le lien avec les solutions patrimoniales que Carine propose.'
    )

    prompt = f"""Tu es le rédacteur du blog de LC Patrimoine (lcpatrimoine.net), cabinet indépendant de gestion de patrimoine en Île-de-France dirigé par Carine Savajols.

{topic_instruction}

**Actualités récentes (titres réels du jour)** :
{headlines_text}

**Domaines** : défiscalisation, investissement, retraite, transmission, assurance emprunteur.
**Outils à mettre en avant** : PER, Girardin, GFI, Denormandie, assurance-vie, SCPI, contrat de capitalisation, LMNP, démembrement, SCI, assurance emprunteur.
**Ton** : accessible, concret, professionnel mais pas jargonneux. Tu tutoies pas le lecteur, tu le vouvoies.
**Voix** : c'est Carine qui parle, à la première personne du singulier (« je », « mon accompagnement »). N'utilise jamais « nous », « notre », « nos » ni « on » pour désigner le cabinet : LC Patrimoine est un cabinet indépendant tenu par une seule personne. Un « on » impersonnel (« on conserve souvent… ») reste possible.
**Sources** : quand tu cites un chiffre, une loi, une étude ou une info factuelle importante, ajoute un lien source dans le HTML (balise <a href="..." target="_blank">). Utilise les liens des actualités ci-dessus ou des sources officielles (INSEE, service-public.fr, legifrance.gouv.fr, Banque de France, etc.).
**IMPORTANT** : Nous sommes en {today[:4]}. Ne fais JAMAIS référence à des événements d'années passées comme s'ils étaient actuels.
**IMPORTANT** : Ne parle JAMAIS de "premier rendez-vous". L'offre est "bilan et rendez-vous gratuits" (pas de notion de "premier").

**Articles existants (à ne pas répéter ni trop chevaucher)** :
{existing_info}

**Date de publication** : {today}

Réponds UNIQUEMENT avec un JSON valide (sans blocs markdown) contenant ces clés :
- "title": titre de l'article (accrocheur, max 80 caractères)
- "slug": slug URL (minuscules, tirets, pas d'accents, max 60 caractères)
- "meta_description": description SEO (max 160 caractères)
- "breadcrumb_short": mot-clé court pour le fil d'Ariane (ex: "PER", "SCPI", "Retraite")
- "summary": résumé pour la carte blog (1-2 phrases, max 200 caractères)
- "themes": liste de 1 ou 2 thèmes parmi "impots", "epargne", "immobilier", "retraite", "transmission" (le premier est le thème principal)
- "body_html": le contenu HTML de l'article (utilise h2, p, ul/li, strong, div class="highlight-box" pour les astuces). Indente avec 12 espaces.
- "linkedin_post": post LinkedIn de teasing (1-2 phrases, ton personnel comme si Carine écrivait, avec un lien vers l'article sous la forme {SITE_URL}/blog/[slug]). Max 300 caractères. Ajoute 2-3 hashtags pertinents."""

    print("Calling Claude API...")
    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    # Remove potential markdown code block wrapping
    if raw.startswith("```"):
        raw = re.sub(r"^```\w*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)

    data = json.loads(raw)

    title = data["title"]
    slug = data["slug"]
    meta_description = data["meta_description"]
    breadcrumb_short = data["breadcrumb_short"]
    summary = data["summary"]
    themes = [t for t in data.get("themes", []) if t in THEME_LABELS][:2] or ["epargne"]
    body_html = data["body_html"]
    linkedin_post = data["linkedin_post"]

    print(f"Article generated: {title} ({slug})")

    # 3. Write article HTML
    article_html = generate_article_html(
        title, slug, meta_description, breadcrumb_short, body_html, today,
    )
    article_path = f"{BLOG_DIR}/{slug}.html"
    with open(article_path, "w", encoding="utf-8") as f:
        f.write(article_html)
    print(f"Article written: {article_path}")

    # 4. Update blog.html with new card
    add_blog_card(slug, title, summary, today, themes)

    # 6. Update sitemap.xml
    update_sitemap(slug, today)

    # 7. Write slug for the workflow (used to build preview link)
    with open("article-slug.txt", "w", encoding="utf-8") as f:
        f.write(slug)

    # 8. Write PR description for the workflow
    pr_body = f"""## Nouvel article de blog

**Titre** : {title}
**Slug** : `{slug}`
**Date** : {format_date_fr(today)}

### Aperçu
{summary}

### Post LinkedIn (à copier-coller)
```
{linkedin_post}
```

### Ajouter une image
Glissez-déposez une image dans un commentaire ci-dessous. Le bot l'intégrera automatiquement à l'article.

---
*Relisez l'article et le teasing LinkedIn. Mergez la PR pour publier sur le site, puis postez le teasing sur LinkedIn.*
*Vous pouvez aussi commenter cette PR pour demander des modifications texte.*
"""
    with open("pr-description.md", "w", encoding="utf-8") as f:
        f.write(pr_body)

    # 9. Write title for PR
    with open("article-title.txt", "w", encoding="utf-8") as f:
        f.write(title)

    print("Done!")


if __name__ == "__main__":
    main()
