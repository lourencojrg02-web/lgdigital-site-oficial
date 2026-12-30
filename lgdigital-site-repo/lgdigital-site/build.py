#!/usr/bin/env python3
"""
LGDigital — gerador do site estático.

    python3 build.py                 gera as páginas do site (para publicar)
    python3 build.py --standalone    gera também preview/*.html num ficheiro só

Fontes:
    src/<pagina>/*.html    secções, por ordem alfabética do nome
    src/_partials/*.html   pedaços partilhados, incluídos com "@include"
    assets/css/styles.css  folha de estilos partilhada
    assets/img/            imagens

Nas secções usa-se {{base}} (raiz do site) e {{home}} (link para a página
inicial). O build substitui conforme a profundidade da página, para o site
funcionar tanto em lgdigital.pt como em qualquer subpasta.
Secções só com comentários são ignoradas.
"""
import pathlib, re, sys, base64, mimetypes, json, hashlib, html

mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("image/svg+xml", ".svg")

ROOT = pathlib.Path(__file__).parent
SITE = "https://lgdigital.pt"
# Píxel da Meta: removido a 16/11/2026 (o Lourenço vai criar um novo).
# Para o pôr de volta, mete aqui o ID do píxel novo: o código base volta a
# sair em todas as páginas. Os eventos (Lead, SubmitApplication) também foram
# tirados e têm de ser postos outra vez.
PIXEL_ID = ""

# ---------------------------------------------------------------- Meta Pixel
# Sai em todas as páginas. Para desativar, põe PIXEL_ID = "".
PIXEL = """<!-- Meta Pixel Code -->
<script>
!function(f,b,e,v,n,t,s)
{if(f.fbq)return;n=f.fbq=function(){n.callMethod?
n.callMethod.apply(n,arguments):n.queue.push(arguments)};
if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
n.queue=[];t=b.createElement(e);t.async=!0;
t.src=v;s=b.getElementsByTagName(e)[0];
s.parentNode.insertBefore(t,s)}(window, document,'script',
'https://connect.facebook.net/en_US/fbevents.js');
fbq('init', '%s');
fbq('track', 'PageView');
</script>
<noscript><img alt="" height="1" width="1" style="display:none"
src="https://www.facebook.com/tr?id=%s&ev=PageView&noscript=1"
/></noscript>
<!-- End Meta Pixel Code -->""" % (PIXEL_ID, PIXEL_ID)

SOCIAIS = [
    "https://www.instagram.com/lgdigital.pt/",
    "https://www.facebook.com/profile.php?id=61586758513095",
    "https://www.linkedin.com/company/lgdigital1",
]

# ----------------------------------------------------------------- Artigos
AUTOR = {"@type": "Person", "name": "Lourenço Gaspar",
         "@id": SITE + "/lourenco-gaspar/#pessoa",
         "url": SITE + "/lourenco-gaspar/",
         "sameAs": ["https://www.youtube.com/@lourencorg",
                    "https://x.com/lourenco_rg",
                    "https://www.linkedin.com/in/louren%C3%A7o-gaspar-785353308/"]}
EDITOR = {"@type": "Organization", "name": "LGDigital", "alternateName": ["LGDigital - Agência de Marketing Digital em Lisboa"], "@id": SITE + "/#organizacao",
          "logo": {"@type": "ImageObject", "url": SITE + "/assets/img/logo.png"}}


def artigo_ld(caminho, titulo, descricao, data, imagem="assets/img/og.png", tipo="Article"):
    """JSON-LD Article (ou BlogPosting) para um artigo ou caso de estudo."""
    return '<script type="application/ld+json">%s</script>' % json.dumps({
        "@context": "https://schema.org", "@type": tipo,
        "headline": titulo, "description": descricao,
        "datePublished": data, "dateModified": data, "inLanguage": "pt-PT",
        "image": SITE + "/" + imagem,
        "mainEntityOfPage": SITE + "/" + caminho,
        "author": AUTOR, "publisher": EDITOR,
    }, ensure_ascii=False, separators=(",", ":"))


# Página pessoal /lourenco-gaspar/ (como a profresults.com/arno-wingen):
# dados Person para o Google ligar o nome às redes e à LGDigital.
# Person schema do Lourenço (quem é, o que faz e onde): vai na página pessoal
# (dentro de ProfilePage), na página "especialista de SEO" e na página inicial.
PESSOA = {
    "@type": "Person", "@id": SITE + "/lourenco-gaspar/#pessoa",
    "name": "Lourenço Gaspar", "url": SITE + "/lourenco-gaspar/",
    "image": SITE + "/assets/img/especialista-de-seo-mais-dedicado-lisboa.jpg",
    "jobTitle": ["Especialista de SEO", "Fundador da LGDigital"],
    "description": "Lourenço Gaspar é especialista de SEO e fundador da LGDigital, uma agência de marketing "
                   "digital em Lisboa que ajuda empresas de serviços e negócios locais a conseguir mais clientes.",
    "address": {"@type": "PostalAddress", "addressLocality": "Lisboa", "addressCountry": "PT"},
    "worksFor": {"@id": SITE + "/#organizacao"},
    "knowsAbout": ["SEO", "SEO Local", "Google Ads", "Meta Ads", "AI SEO", "Geração de leads"],
    "sameAs": AUTOR["sameAs"],
}
PESSOA_LD = '<script type="application/ld+json">%s</script>' % json.dumps(
    {"@context": "https://schema.org", "@type": "ProfilePage", "mainEntity": PESSOA},
    ensure_ascii=False, separators=(",", ":"))
PESSOA_SO_LD = '<script type="application/ld+json">%s</script>' % json.dumps(
    dict({"@context": "https://schema.org"}, **PESSOA), ensure_ascii=False, separators=(",", ":"))



# Links antigos para marcar chamada (lgdigital.pt/#agendar, de emails, bios
# e anúncios) seguem para o calendário do Cal.com.
ANCORAS_ANTIGAS = """<script>(function(){if(location.hash==='#agendar')
location.replace('https://cal.com/lourenco-gaspar-tmrt3u/30min');})();</script>"""

# ------------------------------------------------------------------- Páginas
# Landing de captação (/landing-page): Inter, como a profresults.com
FONTES_INTER = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">"""
# /gbp/: como a profresults.com/gbp, com Poppins e Cormorant Garamond em itálico
FONTES_GBP = FONTES_INTER.replace(
    "family=Inter:wght@400;500;600;700",
    "family=Inter:wght@400;500;600;700&family=Poppins:wght@400;500;600;700"
    "&family=Cormorant+Garamond:ital,wght@1,700&family=Source+Serif+4:ital,wght@1,500")
# /obrigado/: Inter + Source Serif 4 em itálico (a parte em serifa do título)
# AI SEO (como a profresults.com/services/ai-seo): Inter + Source Serif 4 normal e itálico
# AI SEO (/servicos/ai-seo/ e /lisboa/ai-seo/): as fontes da profresults.com/services/ai-seo
FONTES_AI = FONTES_INTER.replace(
    "family=Inter:wght@400;500;600;700", "family=Inter:wght@400;500&family=Source+Serif+4:opsz,wght@8..60,400;8..60,500")
FONTES_INTER_SERIF = FONTES_INTER.replace(
    "family=Inter:wght@400;500;600;700", "family=Inter:wght@400;500;600;700&family=Source+Serif+4:ital,wght@1,500")

# ARQUIVO: uma página com arquivo=True não é publicada (o build.py salta-a),
# mas o src/ fica guardado. Para a voltar a pôr no ar: tirar o arquivo=True,
# tirar o endereço de REDIRECIONAR e voltar a pô-lo no sitemap.xml.
# Desde 11/11/2026 está arquivado o site antigo: /landing-page/, /artigos/,
# os dois artigos, /casos-estudo/ e o caso OrtoFirst.
PAGES = [
    # Antiga página inicial (anúncios + chamada). Vive em /landing-page/ desde
    # 06/11/2026 (com uma volta à raiz entre 09/11 e 11/11). A inicial é a
    # página de captação de emails ao estilo da Prof Results.
    # home="" porque as âncoras (#agendar, #calculadora...) são desta página.
    dict(out="landing-page/index.html", src="home", arquivo=True, base="../", home="", body="tema-home",
         nome="Pedidos de orçamento qualificados",
         title="LGDigital | Pedidos de orçamento qualificados para empresas de serviços",
         desc="Montamos e gerimos anúncios para empresas de serviços. Pedidos de orçamento qualificados diretamente no teu telemóvel, sem fidelização."),

    dict(out="casos-estudo/index.html", src="casos-estudo", arquivo=True, nome="Casos de estudo",
         base="../", home="../", body="tema-home",
         title="Casos de estudo | LGDigital",
         desc="Casos de estudo das nossas campanhas de anúncios: 74.100 € em contratos fechados a partir de 2.906 € investidos, 24 leads e 3 clientes. Só números medidos."),

    dict(out="artigos/index.html", src="artigos", arquivo=True, nome="Artigos",
         base="../", home="../", body="tema-home",
         title="Artigos | LGDigital",
         desc="Artigos da LGDigital sobre anúncios e aquisição de clientes para empresas de serviços, com números de campanhas reais."),

    dict(out="artigos/anuncios-online/index.html", src="artigo-anuncios-online", arquivo=True,
         nome="Tudo o que precisas de saber sobre anúncios online",
         pai=("Artigos", "artigos/"),
         base="../../", home="../../", body="tema-home",
         title="Tudo o que precisas de saber sobre anúncios online | LGDigital",
         desc="Como funcionam os anúncios online, quanto investir, o que medir e os erros mais comuns. Um guia sem jargão para empresas de serviços.",
         head=artigo_ld("artigos/anuncios-online/",
                        "Tudo o que precisas de saber sobre anúncios online",
                        "Como funcionam os anúncios online, quanto investir, o que medir e os erros mais comuns.",
                        "2026-10-20")),

    dict(out="artigos/conseguir-mais-clientes-empresa-servicos/index.html", src="artigo-mais-clientes", arquivo=True,
         nome="Como conseguir mais clientes numa empresa de serviços",
         pai=("Artigos", "artigos/"),
         base="../../", home="../../", body="tema-home",
         title="Como conseguir mais clientes numa empresa de serviços | LGDigital",
         desc="Antes de pagar por mais pedidos, vê quantos já perdes. Guia para empresas de serviços: Google, recomendações, anúncios e por onde começar.",
         head=artigo_ld("artigos/conseguir-mais-clientes-empresa-servicos/",
                        "Como conseguir mais clientes numa empresa de serviços (e por onde começar)",
                        "Antes de pagar por mais pedidos, vê quantos já perdes. Guia para empresas de serviços: Google, recomendações, anúncios e por onde começar.",
                        "2026-10-27")),

    # Casos de estudo: uma página por cliente, dentro de /casos-estudo/
    dict(out="casos-estudo/ortofirst/index.html", src="caso-ortofirst", arquivo=True,
         nome="OrtoFirst", pai=("Casos de estudo", "casos-estudo/"),
         base="../../", home="../../", body="tema-home",
         title="Caso de estudo OrtoFirst: 74.100 € em contratos com 2.906 € em anúncios | LGDigital",
         desc="Como a OrtoFirst transformou 2.906,75 € em anúncios em 74.100 € em contratos fechados: 24 leads, 3 clientes e 25,5x de retorno em valor contratual.",
         head=artigo_ld("casos-estudo/ortofirst/",
                        "Como a OrtoFirst transformou 2.906 € em anúncios em 74.100 € em contratos fechados",
                        "2.906,75 € investidos em Meta Ads, 24 leads, 3 clientes e 74.100 € em contratos fechados.",
                        "2026-10-20")),

    # Página inicial (desde 17/12/2026): a antiga inicial ao estilo do
    # leadarc.io (src/home, só as secções lg- que estavam no ar a 09/11/2026)
    # mais a secção dos serviços. Fonte: src/inicio.
    # A inicial de captação de emails (src/landing-page) fica guardada no src.
    dict(out="index.html", src="inicio", base="", home="", body="tema-home",
         nome="Início", head=PESSOA_SO_LD,
         title="LGDigital | Marketing Digital para Empresas de Serviços",
         desc="Agência de marketing digital em Lisboa. Mais clientes para a tua empresa de serviços com SEO, SEO local, AI SEO, Google Ads e Meta Ads, sem depender do passa-palavra."),

    # Versão inglesa da inicial (25/12/2026). Fonte: src/en, secção a secção
    # como src/inicio. Só esta página existe em inglês.
    dict(out="en/index.html", src="en", base="../", home="", body="tema-home", lang="en",
         nome="Home", og_alt="LGDigital, digital marketing agency in Lisbon",
         title="Digital Marketing Agency in Lisbon | LGDigital",
         desc="Digital marketing agency in Lisbon, Portugal. More clients for your service business with SEO, local SEO, AI SEO, Google Ads and Meta Ads, without relying on word of mouth."),

    # Páginas de serviço em inglês (26/12/2026). Fontes: src/en-<serviço>, com as
    # secções comuns de src/en. Fora do Google, como as portuguesas em /servicos/.
    dict(out="en/services/google-ads/index.html", src="en-google-ads", base="../../../", home="../../",
         body="tema-home", noindex=True, lang="en", og_alt="LGDigital, digital marketing agency in Lisbon",
         nome="Google Ads", title="Google Ads Agency in Lisbon | Ads That Bring You Clients | LGDigital",
         desc="Google Ads that bring you clients. LGDigital, a marketing agency in Lisbon, takes care of everything for you. From €297 a month + VAT."),
    dict(out="en/services/meta-ads/index.html", src="en-meta-ads", base="../../../", home="../../",
         body="tema-home", noindex=True, lang="en", og_alt="LGDigital, digital marketing agency in Lisbon",
         nome="Meta Ads", title="Meta Ads Agency in Lisbon | Facebook and Instagram Ads | LGDigital",
         desc="Facebook and Instagram ads that bring you clients. Done for you. No lock-in. From €297 a month + VAT."),
    dict(out="en/services/local-seo/index.html", src="en-seo-local", base="../../../", home="../../",
         body="tema-home", noindex=True, lang="en", og_alt="LGDigital, digital marketing agency in Lisbon",
         nome="Local SEO", title="Local SEO Agency in Lisbon | Get Into the Google Maps Top 3 | LGDigital",
         desc="When someone in your area searches for what you do, they should find you. Local SEO done by LGDigital, in Lisbon. No lock-in."),
    dict(out="en/services/seo/index.html", src="en-seo", base="../../../", home="../../",
         body="tema-home", noindex=True, lang="en", og_alt="LGDigital, digital marketing agency in Lisbon",
         nome="SEO", title="SEO Agency in Lisbon | Show Up on Google Without Paying per Click | LGDigital",
         desc="Show up on Google without paying for every click. SEO done for you. No lock-in."),
    dict(out="en/services/website/index.html", src="en-website", base="../../../", home="../../",
         body="tema-home", noindex=True, lang="en", og_alt="LGDigital, digital marketing agency in Lisbon",
         nome="Websites", title="Websites in Lisbon | A Website That Makes the Phone Ring | LGDigital",
         desc="Fast, clear websites built for one thing: getting people to call you or ask for a quote. Fixed price before we start."),
    dict(out="en/services/ai-seo/index.html", src="en-ai-seo", base="../../../", home="../../",
         css="ai-seo.css", fontes=FONTES_AI, cor="#f7f2ea", noindex=True, lang="en", og_alt="LGDigital, digital marketing agency in Lisbon",
         nome="AI SEO", title="Get Your Business Recommended by ChatGPT | LGDigital",
         desc="When your clients ask ChatGPT, Gemini or Google's AI who to call, we work to make you the answer. €1,000 a month + VAT. Free AI check first."),

    # SEO Local / top 3 no Google Maps (como a profresults.com/gbp). Abre a
    # partir do botão da /obrigado/.
    dict(out="gbp/index.html", src="gbp", base="../", home="../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Top 3 no Google Maps", title="LGDigital | Agência de Marketing Digital em Lisboa",
         desc="A LGDigital é uma agência de marketing digital que se torna o teu departamento de marketing, sempre que precisares."),

    # /gbp-self-book/: igual à /gbp/, mas sem calendário nem candidatura, com 3
    # planos no fim; cada plano tem a sua página, que segue para o Stripe.
    dict(out="gbp-self-book/index.html", src="gbp-self-book", base="../", home="../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Top 3 no Google Maps: planos", title="LGDigital | Planos de SEO Local: Primeira Página e Top 3 no Google",
         desc="Escolhe o teu plano de SEO local: primeira página no Google por 300 € por mês ou top 3 no Google por 399 € por mês. Sem fidelização."),
    # /gbp-leads/: como a /gbp-self-book/, sem a secção do top 3, e cada plano com
    # "Ver plano" e "Marcar chamada".
    dict(out="gbp-leads/index.html", src="gbp-leads", base="../", home="../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Top 3 no Google Maps: planos", title="LGDigital | Planos de SEO Local: Primeira Página e Top 3 no Google",
         desc="Escolhe o teu plano de SEO local ou marca uma chamada: primeira página no Google por 300 € por mês ou top 3 no Google por 399 € por mês. Sem fidelização."),
    dict(out="gbp-leads/primeira-pagina/index.html", src="gbp-leads-primeira-pagina", base="../../", home="../../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Primeira Página no Google", title="Primeira Página no Google | Começa em 2 minutos | LGDigital",
         desc="Começa já o plano Primeira Página no Google da LGDigital: preenche os teus dados e paga online em 2 minutos."),
    dict(out="gbp-leads/top-3/index.html", src="gbp-leads-top-3", base="../../", home="../../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Top 3 no Google", title="Top 3 no Google | Começa em 2 minutos | LGDigital",
         desc="Começa já o plano Top 3 no Google da LGDigital: preenche os teus dados e paga online em 2 minutos."),
    dict(out="gbp-leads/top-3-3-meses/index.html", src="gbp-leads-top-3-3-meses", base="../../", home="../../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Top 3 no Google 3 meses", title="Top 3 no Google 3 meses | Começa em 2 minutos | LGDigital",
         desc="Começa já o plano Top 3 no Google 3 meses da LGDigital: preenche os teus dados e paga online em 2 minutos."),
    dict(out="gbp-self-book/primeira-pagina/index.html", src="gbp-self-book-primeira-pagina", base="../../", home="../../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Primeira Página no Google", title="Primeira Página no Google | 300 € por mês | LGDigital",
         desc="Pomos o teu Perfil da Empresa no Google, o teu site e os diretórios em ordem, para apareceres na primeira página do Google. 300 € por mês, sem fidelização."),
    dict(out="gbp-self-book/top-3/index.html", src="gbp-self-book-top-3", base="../../", home="../../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Top 3 no Google", title="Top 3 no Google | 399 € por mês | LGDigital",
         desc="Tudo o que precisas para chegar ao top 3 do Google na tua zona. 399 € por mês, sem fidelização. Top 3 em 90 dias, ou trabalhamos de graça até lá."),
    dict(out="gbp-self-book/top-3-3-meses/index.html", src="gbp-self-book-top-3-3-meses", base="../../", home="../../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Top 3 no Google (3 meses)", title="Top 3 no Google | 997 € a cada 3 meses | LGDigital",
         desc="O plano Top 3 no Google pago de 3 em 3 meses: 997 €, poupas 200 €. Top 3 em 90 dias, ou trabalhamos de graça até lá."),

    # Vídeo grátis das 3 dicas (como a profresults.com/gbp-three-free). É o
    # link do email que o Make envia a quem se inscreve.
    dict(out="3-dicas/index.html", src="3-dicas", base="../", home="../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_INTER_SERIF, cor="#EFEBE5",
         nome="O Teu Vídeo", title="LGDigital | Agência de Marketing Digital em Lisboa",
         desc="A LGDigital é uma agência de marketing digital que se torna o teu departamento de marketing, sempre que precisares."),

    # Página local de Lisboa (como a profresults.com/amsterdam): é o site do
    # Perfil da Empresa no Google, por isso fica no Google e no sitemap.
    dict(out="lisboa/index.html", src="lisboa", base="../", home="../",
         body="tema-landing", css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
         nome="Lisboa",
         title="Agência de Marketing Digital em Lisboa | LGDigital",
         desc="A LGDigital é uma agência de marketing digital em Lisboa: SEO, SEO local, Google Ads, Meta Ads e AI SEO. Feito por nós, sem fidelização."),

    # Página-prova de SEO (como a profresults.com/hardest-working-seo-expert-amsterdam)
    dict(out="especialista-de-seo-mais-dedicado-lisboa/index.html", src="especialista-seo-lisboa",
         base="../", home="../",
         body="tema-home",   # desenho novo desde 22/12/2026
         nome="O especialista de SEO mais dedicado em Lisboa",
         title="O especialista de SEO mais dedicado em Lisboa | Lourenço Gaspar",
         desc="Lourenço Gaspar foi apelidado de “o especialista de SEO mais dedicado em Lisboa”. Aqui está a prova.",
         head=PESSOA_SO_LD + "\n" + artigo_ld("especialista-de-seo-mais-dedicado-lisboa/",
                        "O especialista de SEO mais dedicado em Lisboa",
                        "Lourenço Gaspar foi apelidado de “o especialista de SEO mais dedicado em Lisboa”. Aqui está a prova.",
                        "2026-11-11")),

    # Melhor agência de marketing digital em Lisboa (30/12/2026). "trocas" muda
    # só nesta página: o título da secção de agendar e, no rodapé, o link para
    # ela própria (o Lourenço pediu para não repetir a expressão).
    dict(out="melhor-agencia-de-marketing-digital-lisboa/index.html", src="melhor-agencia-lisboa", base="../", home="../", body="tema-home",
         nome="Agência de marketing digital em Lisboa",
         title="Melhor Agência de Marketing Digital em Lisboa | LGDigital",
         desc="Agência de marketing digital em Lisboa com gestão desde 297 €/mês + IVA, sem fidelização e contas em teu nome. Google Ads, Meta Ads, SEO e AI SEO.",
         trocas=[('<h2 class="lg-h2">Marca uma chamada</h2>', '<h2 class="lg-h2">Agenda a tua chamada estratégica gratuita.</h2>'),
                 ('        <a href="../melhor-agencia-de-marketing-digital-lisboa/">Melhor agência de marketing digital em Lisboa</a>\n', "")]),

    # Contactos: informações do negócio (NAP), email, chamada, redes e mapa
    # Newsletter: inscrição por email (24/12/2026)
    dict(out="newsletter/index.html", src="newsletter", base="../", home="../",
         body="tema-home", noindex=True, nome="Newsletter",
         title="Newsletter | LGDigital",
         desc="Recebe no teu email o que está a funcionar no Google, nos anúncios e na pesquisa com IA. Para donos de empresas de serviços. É grátis."),

    dict(out="contactos/index.html", src="contactos", base="../", home="../",
         body="tema-home",   # desenho novo desde 18/12/2026
         nome="Contactos",
         title="Contactos | LGDigital - Agência de Marketing Digital em Lisboa",
         desc="Fala com a LGDigital, agência de marketing digital em Lisboa. R. dos Arneiros 133, 1500-057 Lisboa. Telefone 926 289 562. Marca uma chamada estratégica gratuita."),

    # Chamada marcada: título e vídeo de 2 minutos (Wistia). Fora do Google.
    dict(out="gbp-booked/index.html", src="gbp-booked", base="../", home="../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_INTER_SERIF, cor="#EFEBE5",
         nome="Chamada marcada",
         title="A nossa chamada está marcada! | LGDigital",
         desc="A nossa chamada está marcada. Vê este vídeo de 2 minutos e os resultados dos nossos clientes antes de falarmos."),

    # Agradecimento depois de deixar o email (como a profresults.com/main-ty)
    dict(out="obrigado/index.html", src="obrigado", base="../", home="../",
         body="tema-landing", noindex=True, css="landing.css", fontes=FONTES_INTER_SERIF, cor="#EFEBE5",
         nome="Obrigado", title="LGDigital | Agência de Marketing Digital em Lisboa",
         desc="A LGDigital é uma agência de marketing digital que se torna o teu departamento de marketing, sempre que precisares."),

    # Página pessoal (abre a partir do cartão da equipa na /landing-page).
    # Fica no Google: serve para quem pesquisa o nome do Lourenço.
    dict(out="lourenco-gaspar/index.html", src="lourenco-gaspar", base="../", home="../",
         body="tema-home",   # desenho novo desde 22/12/2026
         nome="Lourenço Gaspar", head=PESSOA_LD,
         title="Lourenço Gaspar | Fundador da LGDigital, Agência de Marketing Digital em Lisboa",
         desc="Lourenço Gaspar é o fundador da LGDigital, uma agência de marketing digital em Lisboa. Ajuda empresas de serviços e negócios locais a conseguir mais clientes com Google Ads, Meta Ads e SEO."),

    # Páginas de serviço ligadas a partir da /landing-page (estilo profresults.com)
    # Google Ads: desenho da página inicial desde 18/12/2026 (secções em src/servico-google-ads,
    # algumas incluídas de src/inicio)
    dict(out="servicos/google-ads/index.html", src="servico-google-ads", base="../../", home="../../",
         body="tema-home", noindex=True,
         nome="Google Ads", title="MELHOR Agência de Google Ads em Lisboa - se procuras gestão de Google Ads perto de mim - a LGDigital cria anúncios que te trazem clientes",
         desc="Google Ads que te trazem clientes. A LGDigital, agência de marketing em Lisboa, trata de tudo por ti. A partir de 297 € por mês + IVA."),
    # Meta Ads: desenho da página inicial desde 18/12/2026 (como o Google Ads)
    dict(out="servicos/meta-ads/index.html", src="servico-meta-ads", base="../../", home="../../",
         body="tema-home", noindex=True,
         nome="Meta Ads", title="MELHOR Agência de Meta Ads em Lisboa - se procuras gestão de Meta Ads perto de mim - a LGDigital cria anúncios no Facebook e no Instagram que te trazem clientes",
         desc="Anúncios no Facebook e no Instagram que te trazem clientes. Feito por nós. Sem fidelização. A partir de 297 € por mês + IVA."),
    # SEO: desenho da página inicial desde 18/12/2026 (sem a calculadora, que é de anúncios)
    dict(out="servicos/seo/index.html", src="servico-seo", base="../../", home="../../",
         body="tema-home", noindex=True,
         nome="SEO", title="MELHOR Agência de SEO em Lisboa - se procuras SEO perto de mim - a LGDigital põe a tua empresa no Google sem pagares por cada clique",
         desc="Aparece no Google sem pagar por cada clique. SEO feito por nós. Sem fidelização."),
    # SEO Local: desenho da página inicial desde 18/12/2026 (sem a calculadora, que é de anúncios)
    dict(out="servicos/seo-local/index.html", src="servico-seo-local", base="../../", home="../../",
         body="tema-home", noindex=True,
         nome="SEO Local", title="MELHOR Agência de SEO Local em Lisboa - se procuras SEO local ou subir no Google Maps perto de mim - a LGDigital põe a tua empresa no top 3 do Google Maps",
         desc="Quando alguém na tua zona procura aquilo que tu fazes, deve encontrar-te a ti. SEO local feito pela LGDigital, em Lisboa. Sem fidelização."),
    # AI SEO: desenho próprio (src/_partials/ai-seo-*.html), partilhado com a
    # /lisboa/ai-seo/. Voltou a este desenho em 23/12/2026, a pedido do Lourenço
    dict(out="servicos/ai-seo/index.html", src="servico-ai-seo", base="../../", home="../../",
         noindex=True, css="ai-seo.css", fontes=FONTES_AI, cor="#f7f2ea",
         nome="AI SEO", title="A Tua Empresa Recomendada pelo ChatGPT | LGDigital",
         desc="Quando os teus clientes perguntam ao ChatGPT, ao Gemini ou à IA do Google a quem ligar, trabalhamos para a resposta seres tu. 1.000 € por mês + IVA. Análise de IA grátis primeiro."),

    # Websites: página nova desde 18/12/2026, no desenho da inicial (textos da
    # antiga /websites/, arquivada, e da /lisboa/websites/)
    dict(out="servicos/website/index.html", src="servico-website", base="../../", home="../../",
         body="tema-home", noindex=True,
         nome="Websites", title="Criação de Websites em Lisboa | Um site que faz o telefone tocar | LGDigital",
         desc="Sites rápidos, claros e feitos para uma coisa só: fazer a pessoa ligar ou pedir orçamento. Valor fechado antes de começarmos."),

    # Landings de campanha Meta: tráfego pago, fora do índice do Google.
    # As três estão arquivadas desde 16/11/2026 (reencaminham para a inicial).
    # /meta/ arquivada a 16/11/2026 (pedido do Lourenço): não é publicada e
    # o endereço reencaminha para a página inicial (ver REDIRECIONAR)
    dict(out="meta/index.html", src="meta", base="../", home="../", body="tema-meta", noindex=True, arquivo=True,
         title="Top 3 no Google em 90 dias, garantido | LGDigital",
         desc="Colocamos negócios locais de serviços no top 3 do Google Maps em 90 dias. Se não chegarmos lá, pagamos-te 500€. Vê se a tua empresa se qualifica."),

    dict(out="meta-book-a-call/index.html", src="meta-book-a-call", base="../", home="../",
         body="tema-meta", noindex=True, arquivo=True,
         title="Marca a tua chamada | LGDigital",
         desc="Recebemos o teu pedido. Escolhe uma hora para falarmos.",
         # Única conversão do site. Dispara a seguir ao PageView, já com o fbq definido.
         head="<script>window.fbq && fbq('track', 'Lead');</script>"),

    # Mesma página, para quem vem do Instant Form do Meta. Sem `head`, de
    # propósito: esse tráfego já foi contado como lead pelo próprio Meta,
    # e disparar o evento outra vez duplicava a conversão.
    dict(out="instant-form-book-a-call/index.html", src="instant-form-book-a-call",
         base="../", home="../", body="tema-meta", noindex=True, arquivo=True,
         title="Marca a tua chamada | LGDigital",
         desc="Recebemos o teu pedido. Escolhe uma hora para falarmos."),

    dict(out="404.html", src="404", base="/", home="/", noindex=True,
         body="tema-home",   # desenho novo desde 18/12/2026
         title="Página não encontrada — LGDigital",
         desc="A página que procuras não existe."),

    dict(out="pp/index.html", src="pp", nome="Política de Privacidade", base="../", home="../",
         body="tema-home",   # desenho novo desde 18/12/2026
         title="Política de Privacidade — LGDigital",
         desc="Que dados pessoais a LGDigital recolhe, para que os usa, com quem os partilha e quais são os teus direitos."),

    dict(out="tc/index.html", src="tc", nome="Termos e Condições", base="../", home="../",
         body="tema-home",   # desenho novo desde 18/12/2026
         title="Termos e Condições — LGDigital",
         desc="Condições de utilização do site lgdigital.pt e da prestação dos serviços da LGDigital."),
]

# ---------------------------------------------------------------- Lisboa
# Páginas locais à volta da /lisboa/ (como a profresults.com/amsterdam):
# uma por concelho (/lisboa/<zona>/) e uma por serviço (/lisboa/<serviço>/).
# Todas ficam no Google e no sitemap, com "Lisboa" como página-mãe.
# (endereço, nome, "em" e "de" com o artigo certo: na Amadora, no Seixal)
ZONAS_LISBOA = [("oeiras", "Oeiras", "em", "de"), ("cascais", "Cascais", "em", "de"),
                ("sintra", "Sintra", "em", "de"), ("amadora", "Amadora", "na", "da"),
                ("loures", "Loures", "em", "de"), ("odivelas", "Odivelas", "em", "de"),
                ("almada", "Almada", "em", "de"), ("seixal", "Seixal", "no", "do")]
for _slug, _nome, _em, _de in ZONAS_LISBOA:
    PAGES.append(dict(
        out="lisboa/%s/index.html" % _slug, src="lisboa-" + _slug, base="../../", home="../../",
        body="tema-landing", css="landing.css", fontes=FONTES_GBP, cor="#EFEBE5",
        nome=_nome, pai=("Lisboa", "lisboa/"), zona=_nome,
        title="MELHOR Agência de Marketing Digital %s %s - à procura de uma agência de marketing perto de ti para SEO, SEO local, Google Ads ou Meta Ads? A LGDigital põe a tua empresa no topo do Google" % (_em, _nome),
        desc="A LGDigital é uma agência de marketing digital para empresas %s %s: SEO, SEO local, Google Ads, Meta Ads e AI SEO. Feito por nós, sem fidelização." % (_de, _nome)))

SERVICOS_LISBOA = [
    ("google-ads", "Google Ads em Lisboa",
     "MELHOR Agência de Google Ads em Lisboa - se procuras gestão de Google Ads em Lisboa - a LGDigital cria anúncios que te trazem clientes",
     "Google Ads em Lisboa: anúncios no Google que te trazem clientes. Feito por nós, sem fidelização. A partir de 297 € por mês + IVA."),
    ("meta-ads", "Meta Ads em Lisboa",
     "MELHOR Agência de Meta Ads em Lisboa - se procuras gestão de Meta Ads em Lisboa - a LGDigital cria anúncios no Facebook e no Instagram que te trazem clientes",
     "Meta Ads em Lisboa: anúncios no Facebook e no Instagram que te trazem clientes. Feito por nós, sem fidelização. A partir de 297 € por mês + IVA."),
    ("seo", "SEO em Lisboa",
     "MELHOR Agência de SEO em Lisboa - se procuras uma empresa de SEO em Lisboa - a LGDigital põe a tua empresa no Google sem pagares por cada clique",
     "SEO em Lisboa: aparece no Google sem pagar por cada clique. Feito por nós, sem fidelização."),
    ("seo-local", "SEO Local em Lisboa",
     "MELHOR Agência de SEO Local em Lisboa - se procuras SEO local ou subir no Google Maps em Lisboa - a LGDigital põe a tua empresa no top 3 do Google Maps",
     "SEO local em Lisboa: quando alguém na tua zona procura aquilo que tu fazes, deve encontrar-te a ti. Feito por nós, sem fidelização."),
    ("websites", "Criação de Websites em Lisboa",
     "MELHOR Agência de Criação de Websites em Lisboa - se procuras quem faça o site da tua empresa em Lisboa - a LGDigital cria websites rápidos que transformam visitas em contactos",
     "Criação de websites em Lisboa: sites rápidos e pensados para transformar visitas em contactos, com formulário. Feito por nós, com valor fechado por projeto."),
    ("ai-seo", "AI SEO em Lisboa",
     "MELHOR Agência de AI SEO em Lisboa - se procuras AI SEO em Lisboa - a LGDigital põe a tua empresa nas respostas do ChatGPT",
     "AI SEO em Lisboa: quando os teus clientes perguntam ao ChatGPT, ao Gemini ou à IA do Google a quem ligar, trabalhamos para a resposta seres tu. 1.000 € por mês + IVA. Análise de IA grátis primeiro."),
]
for _slug, _nome, _title, _desc in SERVICOS_LISBOA:
    PAGES.append(dict(
        out="lisboa/%s/index.html" % _slug, src="lisboa-servico-" + _slug, base="../../", home="../../",
        body="tema-landing", css="landing.css", fontes=FONTES_INTER, cor="#EFEBE5",
        nome=_nome, pai=("Lisboa", "lisboa/"), title=_title, desc=_desc))
for _pg in PAGES:
    if _pg["out"] == "lisboa/ai-seo/index.html":
        # página de AI SEO (igual à da Prof): folha e fontes próprias
        _pg.update(fontes=FONTES_AI, css="ai-seo.css", cor="#f7f2ea")
        _pg.pop("body", None)

# ------------------------------------------------------------------ Blog
# /blog/ (como a profresults.com/blog): a lista de artigos e um artigo por
# página em /blog/<slug>/. Para publicar um artigo novo:
#   1. criar src/blog-<slug>/01-conteudo.html (copiar o de um artigo existente);
#   2. criar a capa: python3 ferramentas/capa_blog.py <slug> "<título>";
#   3. acrescentar uma linha no TOPO da lista BLOG (o mais recente primeiro);
#   4. acrescentar /blog/<slug>/ ao sitemap.xml e correr o build.
# Os cartões da /blog/ fazem-se sozinhos a partir desta lista.
# (slug, título, resumo para o cartão e a meta description, data AAAA-MM-DD)
BLOG = [
    ("a-unica-coisa", "a única coisa",
     "Há uma coisa que permite prever, com bastante precisão, quem vai ter sucesso e quem vai ter resultados fracos. "
     "É provavelmente o melhor indicador que conheço.",
     "2026-11-15"),
    ("devia-ser-assim", "devia ser assim",
     "Se estás prestes a experimentar algo novo e isso não te intimida nem um bocadinho... "
     "provavelmente não é a coisa certa para fazeres.",
     "2026-11-15"),
    ("isto-nunca-vai-acontecer", "isto nunca vai acontecer",
     "Já reparaste que cada vez mais CEOs estão a criar conteúdo para as próprias empresas? "
     "Podiam gravar anúncios ao nível de Hollywood. Mas, em vez disso, pegam num telemóvel.",
     "2026-11-15"),
    ("simples-e-funciona", "Simples e funciona",
     "Uma das formas mais simples de melhorar o teu posicionamento no Google. "
     "Demora 30 segundos para implementar.",
     "2026-11-15"),
    ("o-melhor-indicador", "o melhor indicador",
     "Se quiseres saber se alguém vai falhar, há uma característica que é um indicador quase perfeito. "
     "E não tem nada a ver com inteligência.",
     "2026-11-15"),
    ("a-estrategia-que-ninguem-usa", "A estratégia que ninguém usa",
     "Se estás a correr anúncios neste momento e não estás a fazer remarketing, estás a desperdiçar dinheiro. "
     "Portanto, vamos corrigir isso.",
     "2026-11-15"),
    ("a-melhor-forma-de-nunca-chegar-a-lado-nenhum", "a melhor forma de nunca chegar a lado nenhum",
     "“Se 100 dos meus concorrentes também seguirem os teus conselhos, como é que eu vou ficar à frente deles?” "
     "Esta forma de pensar não faz sentido nenhum.",
     "2026-11-15"),
    ("estao-todos-a-fazer-batota", "estão todos a fazer batota",
     "Uma empresa de construção perguntou-me se a conseguíamos pôr no top 3 do Google. Fui analisar a concorrência. "
     "E praticamente todos os negócios da primeira página estavam a fazer batota.",
     "2026-11-15"),
    ("3-coisas", "3 coisas",
     "É bastante simples colocar o teu negócio no top 3 do Google. Simples... mas não é fácil. "
     "No fundo, só precisas de otimizar três coisas.",
     "2026-11-15"),
    ("estao-todos-enganados", "estão todos enganados",
     "Toda a gente está completamente enganada em relação à inteligência artificial. "
     "A IA não é humana, nem nunca será. É uma máquina. E faz coisas incríveis.",
     "2026-11-15"),
    ("conseguimos", "conseguimos",
     "Há algo extremamente satisfatório em abrir o Google e ver o teu negócio na posição número 1 "
     "para uma pesquisa que realmente interessa.",
     "2026-11-15"),
    ("nunca-para", "Nunca para",
     "Toda a gente adora a ideia de uma máquina de movimento infinito. O problema é que isso não existe. "
     "Pelo menos no mundo real.",
     "2026-11-15"),
    ("no-topo-da-colina", "No topo da colina",
     "O lobo que está no topo da colina nunca tem tanta fome como o lobo que está a subir. "
     "Mas quando quer comida... é só escolher. O Google funciona da mesma forma.",
     "2026-11-15"),
    ("facam-isto-parar", "Façam isto parar",
     "Estava tudo a correr bem. Até que, de repente, recebo uma mensagem do cliente: "
     "“temos de abrandar, estamos a receber demasiados pedidos!”",
     "2026-11-15"),
    ("isto-vale-mesmo-a-pena", "Isto vale mesmo a pena?",
     "Ver a tua empresa no top 3 do Google soa bem e tudo mais, mas... será que vale mesmo o esforço?",
     "2026-11-15"),
]


MESES_CURTOS = ["jan.", "fev.", "mar.", "abr.", "mai.", "jun.", "jul.", "ago.", "set.", "out.", "nov.", "dez."]


def blog_cartoes(base, sem=None, quantos=None):
    """Cartões da /blog/ (como a leadarc.io/articles): capa, data, título,
    resumo e botão, pela ordem da lista BLOG. sem/quantos servem o "Mais
    artigos" no fim de cada artigo (tira o próprio e mostra só alguns)."""
    seta = ('<svg viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M3 8h9M8.5 4l4 4-4 4"/></svg>')
    cartoes = []
    lista = [x for x in BLOG if x[0] != sem][:quantos]
    for slug, titulo, resumo, data in lista:
        t, r = html.escape(titulo), html.escape(resumo)
        a, m, d = data.split("-")
        quando = "%d %s %s" % (int(d), MESES_CURTOS[int(m) - 1], a)
        url = "%sblog/%s/" % (base, slug)
        cartoes.append(
            '      <article class="lg-bl-cartao">\n'
            '        <a class="lg-bl-capa" href="%s" tabindex="-1" aria-hidden="true">'
            '<img src="%sassets/img/blog/%s.jpg" width="1440" height="1044" alt="" loading="lazy"></a>\n'
            '        <div class="lg-bl-corpo">\n'
            '          <time datetime="%s">%s</time>\n'
            '          <h2><a href="%s">%s</a></h2>\n'
            '          <p>%s</p>\n'
            '          <a class="lg-bl-ler" href="%s" aria-label="Ler o artigo: %s">Ler artigo %s</a>\n'
            '        </div>\n'
            '      </article>' % (url, base, slug, data, quando, url, t, r, url, t, seta))
    return "\n".join(cartoes)


PAGES.append(dict(
    # desenho da página inicial desde 18/12/2026, como a leadarc.io/articles
    # (os artigos continuam com o desenho anterior)
    out="blog/index.html", src="blog", base="../", home="../",
    body="tema-home", nome="Blog",
    title="Blog de Marketing Para Donos de Empresas Locais | LGDigital, Agência de Marketing Digital em Lisboa",
    desc="Lições de marketing para donos de empresas locais, do Lourenço Gaspar da LGDigital: "
         "Google Ads, Meta Ads, SEO e como conseguir mais clientes com eles.",
    head='<script type="application/ld+json">%s</script>' % json.dumps({
        "@context": "https://schema.org", "@type": "Blog", "@id": SITE + "/blog/#blog",
        "name": "Blog da LGDigital", "url": SITE + "/blog/", "inLanguage": "pt-PT",
        "author": AUTOR, "publisher": EDITOR,
        "blogPost": [{"@type": "BlogPosting", "headline": _t, "url": SITE + "/blog/%s/" % _s,
                      "datePublished": _d, "image": SITE + "/assets/img/blog/%s.jpg" % _s}
                     for _s, _t, _r, _d in BLOG]}, ensure_ascii=False, separators=(",", ":"))))
for _slug, _titulo, _resumo, _data in BLOG:
    PAGES.append(dict(
        out="blog/%s/index.html" % _slug, src="blog-" + _slug, base="../../", home="../../",
        body="tema-home",   # desenho da leadarc.io/articles desde 18/12/2026
        nome=_titulo, pai=("Blog", "blog/"),
        title="LGDigital | %s" % _titulo, desc=_resumo,
        og="assets/img/blog/%s.jpg" % _slug, og_tam=(1440, 1044), og_alt=_titulo,
        head=artigo_ld("blog/%s/" % _slug, _titulo, _resumo, _data,
                       imagem="assets/img/blog/%s.jpg" % _slug, tipo="BlogPosting")))

HEAD = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{canonical}">
{hreflang}<meta property="og:type" content="website">
<meta property="og:site_name" content="LGDigital">
<meta property="og:locale" content="{locale}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_img}">
<meta property="og:image:width" content="{og_w}">
<meta property="og:image:height" content="{og_h}">
<meta property="og:image:alt" content="{og_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{og_img}">
<meta name="theme-color" content="{tema_cor}">
<link rel="icon" href="{base}favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="{base}assets/img/favicon-32.png">
<link rel="apple-touch-icon" href="{base}assets/img/apple-touch-icon.png">
<link rel="manifest" href="{base}site.webmanifest">
{fontes}
{styles}
{pixel}
{jsonld}{extra}</head>
<body{bodyclass}>
"""
# ---------------------------------------------------------- Redirecionamentos
# Páginas que existiram e foram apagadas. Cada caminho fica com uma página
# mínima que reencaminha para o destino: assim anúncios antigos, favoritos e
# resultados do Google não dão erro 404. O GitHub Pages não faz
# redirecionamentos de servidor, por isso usa-se meta refresh + canonical
# (o Google trata um refresh imediato como um redirecionamento).
REDIRECIONAR = {
    "seo/": "",
    "websites/": "",
    "melhor-web-designer-lisboa/": "",
    "hvac/": "",
    "hvac-obrigado/": "",
    # o caso da OrtoFirst esteve uns dias publicado como artigo
    "artigos/anuncios-74100-euros-faturados/": "",
    # site antigo arquivado em 11/11/2026 (arquivo=True no PAGES)
    "landing-page/": "",
    "artigos/": "",
    "artigos/anuncios-online/": "",
    "artigos/conseguir-mais-clientes-empresa-servicos/": "",
    "casos-estudo/": "",
    "casos-estudo/ortofirst/": "",
    # campanha Meta (landing e páginas de marcação), arquivada a 16/11/2026
    "meta/": "",
    "meta-book-a-call/": "",
    "instant-form-book-a-call/": "",
}

REDIRECT = """<!DOCTYPE html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<title>LGDigital</title>
<meta name="robots" content="noindex, follow">
<link rel="canonical" href="{absoluto}">
<meta http-equiv="refresh" content="0; url={relativo}">
<script>var d={relativo_js};if(d.indexOf("#")<0)d+=location.search+location.hash;location.replace(d);</script>
</head>
<body>
<p>Esta página mudou. <a href="{relativo}">Continua para a LGDigital</a>.</p>
</body>
</html>
"""


# ------------------------------------------------------------------- Fontes
# Site principal (tema-home): Cal Sans + Cal Sans UI, alojadas em assets/fonts
# (licença OFL, ver os .txt na mesma pasta). Não passam pelo Google: nenhum
# IP de visitante vai para terceiros só por carregar a página.
# Landings antigas (hvac, gbp, meta…): continuam com Roboto do Google Fonts.
FONTES_SITE = """<link rel="preload" href="{base}assets/fonts/cal-sans-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{base}assets/fonts/cal-sans-ui-var.woff2" as="font" type="font/woff2" crossorigin>"""
FONTES_GOOGLE = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;800;900&display=swap" rel="stylesheet">"""


def e_site(pg):
    """Páginas do site principal: carregam só o site.css (as landings, só o styles.css)."""
    return pg.get("body") == "tema-home"


FOOT = "\n</body>\n</html>\n"

INCLUDE = re.compile(r"^[ \t]*@include[ \t]+(\S+)[ \t]*$", re.M)


def read(p):
    """Lê uma secção, resolvendo linhas '@include _partials/ficheiro.html'."""
    t = p.read_text(encoding="utf-8")
    return INCLUDE.sub(lambda m: (ROOT / "src" / m.group(1)).read_text(encoding="utf-8").strip(), t)


def has_content(t):
    return bool(re.sub(r"<!--.*?-->", "", t, flags=re.S).strip())


def sections(folder):
    return [p for p in sorted((ROOT / "src" / folder).glob("*.html")) if has_content(read(p))]


def render(folder, base, home):
    body = "\n\n".join(read(p).strip() for p in sections(folder))
    if "{{blog_cartoes}}" in body:
        body = body.replace("{{blog_cartoes}}", blog_cartoes(base))
    if "{{blog_meta}}" in body:
        # artigo do blog: data e tempo de leitura (200 palavras por minuto),
        # e "Mais artigos" com os dois primeiros da lista que não são este
        slug = folder[len("blog-"):]
        data = next(x[3] for x in BLOG if x[0] == slug)
        a, m, d = data.split("-")
        txt = re.search(r'<div class="lg-ar-txt">(.*?)</div>\s*</div>\s*</div>', body, re.S).group(1)
        palavras = len(re.sub(r"<[^>]+>", " ", txt).split())
        meta = ('<p class="lg-ar-meta"><time datetime="%s">%d %s %s</time> &middot; %d min de leitura</p>'
                % (data, int(d), MESES_CURTOS[int(m) - 1], a, max(1, round(palavras / 200))))
        mais = ('<section class="lg-ar-mais" aria-label="Mais artigos">\n  <div class="lg-bl-shell">\n'
                '    <h2 class="lg-h2">Mais artigos</h2>\n    <div class="lg-bl-grelha">\n%s\n    </div>\n'
                '  </div>\n</section>' % blog_cartoes(base, sem=slug, quantos=2))
        body = body.replace("{{blog_meta}}", meta).replace("{{blog_mais}}", mais)
    return body.replace("{{base}}", base).replace("{{home}}", home or "./")




def _texto(html):
    """Tira tags e devolve texto limpo, para os dados estruturados."""
    # tags de linha (negrito, links) saem sem deixar espaço; as de bloco
    # deixam um espaço, para as frases não colarem umas às outras
    t = re.sub(r"</?(?:strong|b|em|i|a|span)(?:\s[^>]*)?>", "", html)
    t = re.sub(r"<[^>]+>", " ", t)
    t = (t.replace("&mdash;", "—").replace("&ldquo;", "“").replace("&rdquo;", "”")
          .replace("&euro;", "€").replace("&middot;", "·").replace("&hellip;", "…")
          .replace("&amp;", "&").replace("&nbsp;", " ").replace("&rarr;", "→")
          .replace("&darr;", "↓").replace("&larr;", "←").replace("&ndash;", "–"))
    return re.sub(r"\s+", " ", t).strip()


# Descrição curta da empresa nos dados (schema), igual em todas as páginas
DESCRICAO_EMPRESA = ("A LGDigital é uma agência de marketing digital em Lisboa que ajuda empresas locais "
                     "a alcançar mais clientes, colocando a sua mensagem à frente das pessoas certas, "
                     "no momento certo. Fazemos SEO, SEO local, AI SEO, Google Ads e Meta Ads.")


def organizacao(descricao, zona=None):
    """Dados da empresa (ProfessionalService) com o NAP do Perfil da Empresa no Google.
    zona: cidade ou concelho que a página serve (sem zona = Portugal)."""
    return {
        "@context": "https://schema.org", "@type": "ProfessionalService",
        "@id": SITE + "/#organizacao", "name": "LGDigital",
        "alternateName": ["LGDigital - Agência de Marketing Digital em Lisboa"],
        "url": SITE + "/", "logo": SITE + "/assets/img/logo.png",
        "image": SITE + "/assets/img/og.png",
        "description": DESCRICAO_EMPRESA,
        "priceRange": "€€",
        "areaServed": ({"@type": "City", "name": zona} if zona
                       else {"@type": "Country", "name": "Portugal"}),
        "address": {"@type": "PostalAddress", "streetAddress": "R. dos Arneiros 133",
                    "postalCode": "1500-057", "addressLocality": "Lisboa",
                    "addressCountry": "PT"},
        "telephone": "+351926289562",
        "hasMap": "https://www.google.com/maps/place//data=!4m2!3m1!1s0x6c31721fe402361b:0x7cd0a64535a7b664",
        "sameAs": SOCIAIS,
        "knowsAbout": ["SEO", "SEO Local", "Google Ads", "Meta Ads", "AI SEO",
                       "Geração de leads", "Empresas de serviços"],
    }


def jsonld_para(pg, body):
    """Organização na homepage, migalhas nas outras, FAQ onde houver <details>."""
    if pg.get("noindex"):
        return ""
    canonical = SITE + "/" + pg["out"].replace("index.html", "")
    blocos = []

    if pg["out"] == "index.html":
        blocos.append(organizacao(pg["desc"]))
        blocos.append({"@context": "https://schema.org", "@type": "WebSite",
                       "@id": SITE + "/#site", "url": SITE + "/", "name": "LGDigital",
                       "inLanguage": "pt-PT",
                       "publisher": {"@id": SITE + "/#organizacao"}})
    elif pg.get("lang") != "en":   # a versão inglesa só leva o FAQ (os outros dados são em português)
        # páginas locais (/lisboa/ e /lisboa/<zona ou serviço>/): a mesma empresa,
        # com a zona que a página serve em areaServed
        if pg["out"].startswith(("lisboa/", "contactos/", "melhor-agencia-de-")):
            blocos.append(organizacao(pg["desc"], pg.get("zona", "Lisboa" if pg["out"].startswith("lisboa/") else None)))
        trilho = [{"@type": "ListItem", "position": 1, "name": "Início", "item": SITE + "/"}]
        if pg.get("pai"):                       # ex.: ("Artigos", "artigos/")
            trilho.append({"@type": "ListItem", "position": 2, "name": pg["pai"][0],
                           "item": SITE + "/" + pg["pai"][1]})
        trilho.append({"@type": "ListItem", "position": len(trilho) + 1,
                       "name": pg.get("nome", pg["title"]), "item": canonical})
        blocos.append({"@context": "https://schema.org", "@type": "BreadcrumbList",
                       "itemListElement": trilho})

    # só os <details> dentro de um bloco de FAQ; os menus do cabeçalho também
    # são <details> e não podem entrar aqui
    perguntas = []
    for m in re.finditer(r'<div class="(?:hm-faq|gbp-faq|faq|lg-faq)(?: [^"]*)?"[^>]*>', body):
        fim = body.find("</section>", m.end())
        zona = body[m.end(): fim if fim != -1 else len(body)]
        perguntas += re.findall(r"<details[^>]*>\s*<summary[^>]*>(.*?)</summary>(.*?)</details>",
                                zona, re.S)
    # páginas de serviço: "Perguntas frequentes" em pares título/resposta (sem <details>)
    m = re.search(r'<h2 class="lp-srv-h2">Perguntas frequentes</h2>(.*?)</section>', body, re.S)
    if m:
        perguntas += re.findall(r'<p class="lp-srv-item-t">(.*?)</p>\s*<p class="lp-srv-item-p">(.*?)</p>', m.group(1), re.S)
    if perguntas:
        blocos.append({
            "@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [
                {"@type": "Question", "name": _texto(p),
                 "acceptedAnswer": {"@type": "Answer", "text": _texto(r)}}
                for p, r in perguntas]})

    if not blocos:
        return ""
    return "\n".join('<script type="application/ld+json">%s</script>'
                     % json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in blocos) + "\n"


# --------------------------------------------------------------- Idiomas
# Página portuguesa -> a mesma em inglês. O switch PT/EN do cabeçalho
# ({{outra}} nas secções) leva à equivalente; sem par, vai para a inicial.
IDIOMAS = {
    "": "en/",
    "servicos/google-ads/": "en/services/google-ads/",
    "servicos/meta-ads/": "en/services/meta-ads/",
    "servicos/seo-local/": "en/services/local-seo/",
    "servicos/seo/": "en/services/seo/",
    "servicos/ai-seo/": "en/services/ai-seo/",
    "servicos/website/": "en/services/website/",
}


def outra_lingua(pg):
    """Caminho, desde a raiz, da página equivalente na outra língua."""
    aqui = pg["out"].replace("index.html", "")
    if pg.get("lang") == "en":
        return next((pt for pt, en in IDIOMAS.items() if en == aqui), "")
    if aqui == "lisboa/ai-seo/":      # usa o mesmo cabeçalho que a /servicos/ai-seo/
        aqui = "servicos/ai-seo/"
    return IDIOMAS.get(aqui, "en/")


def hreflang(pg, canonical):
    """As páginas com par em IDIOMAS apontam uma para a outra; o resto só tem português."""
    linhas = [("pt-PT", canonical), ("x-default", canonical)]
    aqui = pg["out"].replace("index.html", "")
    pt = outra_lingua(pg) if pg.get("lang") == "en" else aqui
    if pt in IDIOMAS:
        linhas = [("pt-PT", SITE + "/" + pt), ("en", SITE + "/" + IDIOMAS[pt]), ("x-default", SITE + "/" + pt)]
    return "".join('<link rel="alternate" hreflang="%s" href="%s">\n' % x for x in linhas)


def head_for(pg, styles, base, jsonld=""):
    canonical = SITE + "/" + pg["out"].replace("index.html", "")
    extra = pg.get("head", "")
    return HEAD.format(
        title=pg["title"], desc=pg["desc"], canonical=canonical, site=SITE, base=base,
        og_img=SITE + "/" + pg.get("og", "assets/img/og.png"),
        og_w=pg.get("og_tam", (1200, 630))[0], og_h=pg.get("og_tam", (1200, 630))[1],
        og_alt=html.escape(pg.get("og_alt", "LGDigital — anúncios que trazem clientes")),
        lang=pg.get("lang", "pt-PT"), locale="en_GB" if pg.get("lang") == "en" else "pt_PT",
        hreflang=hreflang(pg, canonical),
        robots=('<meta name="robots" content="noindex, nofollow">\n' if pg.get("noindex")
                else '<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">\n'),
        styles=styles, pixel=PIXEL if PIXEL_ID else "",
        fontes=(pg.get("fontes") or (FONTES_SITE if e_site(pg) else FONTES_GOOGLE)).replace("{base}", base),
        tema_cor=(pg.get("cor") or ("#FCFCFC" if e_site(pg) else "#F5A623")),
        jsonld=jsonld,
        extra=(extra + "\n") if extra else "",
        bodyclass=(' class="%s"' % pg["body"]) if pg.get("body") else "")


LINK_MELHOR = ('      <a href="%smelhor-agencia-de-marketing-digital-lisboa/">'
               'Melhor agência de marketing digital em Lisboa</a>\n')


def build_site():
    for pg in PAGES:
        if pg.get("arquivo"):           # fora do ar (o src fica guardado)
            continue
        # site principal: só o site.css; landings: só o styles.css
        folha = pg.get("css") or ("site.css" if e_site(pg) else "styles.css")
        # ?v= muda sempre que a folha muda: o Cloudflare guarda o CSS 4 horas,
        # e sem isto o HTML novo aparecia com o CSS antigo
        versao = hashlib.md5((ROOT / "assets/css" / folha).read_bytes()).hexdigest()[:8]
        styles = '<link rel="stylesheet" href="%sassets/css/%s?v=%s">' % (pg["base"], folha, versao)
        corpo = render(pg["src"], pg["base"], pg["home"])
        corpo = corpo.replace("{{outra}}", (pg["base"] + outra_lingua(pg)) or "./")
        # rodapé das landing pages: o link para a página "melhor agência" só sai em /lisboa/
        corpo = corpo.replace("<!-- link-melhor-agencia -->\n", LINK_MELHOR % pg["base"] if pg["out"].startswith("lisboa/") else "")
        for de, para in pg.get("trocas", ()):
            assert corpo.count(de) == 1, (pg["out"], de)
            corpo = corpo.replace(de, para)

        p = ROOT / pg["out"]
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(head_for(pg, styles, pg["base"], jsonld_para(pg, corpo)) + corpo + FOOT,
                     encoding="utf-8")
        print("  %-24s %2d secções  %5.0f KB" % (pg["out"], len(sections(pg["src"])), p.stat().st_size / 1024))


def build_redirects():
    for caminho, ancora in REDIRECIONAR.items():
        profundidade = caminho.strip("/").count("/") + 1
        relativo = "../" * profundidade + ancora
        destino = ROOT / caminho / "index.html"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(REDIRECT.format(
            absoluto=SITE + "/" + ancora.split("#")[0], relativo=relativo,
            relativo_js=json.dumps(relativo)), encoding="utf-8")
        print("  %-30s -> /%s" % (caminho, ancora))


def inline_data(path):
    f = ROOT / path
    mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    return "data:%s;base64,%s" % (mime, base64.b64encode(f.read_bytes()).decode())


def build_standalone():
    """Um ficheiro só, com CSS e imagens embutidos. Para enviar ou pré-visualizar."""
    def embute(texto):
        # imagens e fontes referidas a partir de assets/css/
        return re.sub(r'url\("\.\./(img|fonts)/([^"]+)"\)',
                      lambda m: 'url("%s")' % inline_data("assets/%s/%s" % (m.group(1), m.group(2))),
                      texto)
    css_base = embute((ROOT / "assets/css/styles.css").read_text(encoding="utf-8"))
    css_site = embute((ROOT / "assets/css/site.css").read_text(encoding="utf-8"))
    outdir = ROOT / "preview"; outdir.mkdir(exist_ok=True)
    for pg in PAGES:
        if pg.get("arquivo"):
            continue
        pagina = render(pg["src"], "", "#").replace("{{outra}}", "#")
        pagina = re.sub(r'src="assets/img/([^"]+)"',
                      lambda m: 'src="%s"' % inline_data("assets/img/" + m.group(1)), pagina)
        pagina = re.sub(r'href="(hvac|pp|tc|hvac-obrigado)/"', 'href="#"', pagina)
        css = (embute((ROOT / "assets/css" / pg["css"]).read_text(encoding="utf-8")) if pg.get("css")
               else css_site if e_site(pg) else css_base)
        head = head_for(pg, "<style>\n%s\n</style>" % css, "")
        # no ficheiro único as fontes já vão embutidas: o preload ficava a apontar para nada
        head = re.sub(r'<link rel="preload"[^>]*as="font"[^>]*>\n?', "", head)
        name = pg["src"] + ".html"
        (outdir / name).write_text(head + pagina + FOOT, encoding="utf-8")
        print("  preview/%-20s %5.0f KB" % (name, (outdir / name).stat().st_size / 1024))


if __name__ == "__main__":
    print("A gerar o site:")
    build_site()
    print("Redirecionamentos:")
    build_redirects()
    if "--standalone" in sys.argv:
        print("A gerar as versões num ficheiro só:")
        build_standalone()
