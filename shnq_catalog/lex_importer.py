import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


# ============================================================
# ARCHHELP — LEX.UZ SHNQ TEXT IMPORTER
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DOCUMENTS_DIR = BASE_DIR / "documents"
CATALOG_FILE = BASE_DIR / "catalog.json"

DOCUMENTS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ============================================================
# LEX.UZ
# ============================================================

LEX_BASE = "https://lex.uz"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/153.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,"
        "application/xml;q=0.9,*/*;q=0.8"
    ),
    "Accept-Language": (
        "uz-UZ,uz;q=0.9,ru;q=0.8,en;q=0.7"
    ),
}

TIMEOUT = 40


session = requests.Session()
session.headers.update(HEADERS)


# ============================================================
# KATEGORIYALAR
# ============================================================

CATEGORIES = {
    "residential": "🏠 Turar joy binolari",
    "public": "🏢 Jamoat binolari",
    "industrial": "🏭 Sanoat binolari",
    "agricultural": "🌾 Qishloq xo‘jaligi binolari",
    "warehouse": "📦 Ombor binolari",
    "special": "🏗 Maxsus binolar va inshootlar",
}


CATEGORY_QUERIES = {
    "residential": [
        "SHNQ turar joy",
        "Turar joy obyektlarini loyihalash",
        "Turar joy binolari",
    ],

    "public": [
        "SHNQ jamoat binolari",
        "Jamoat binolari va inshootlari",
        "Jamoat binolari",
        "Jamoat inshootlari",
    ],

    "industrial": [
        "SHNQ sanoat",
        "SHNQ ishlab chiqarish",
        "Korxonalarning ishlab chiqarish bino va inshootlari",
        "Sanoat binolari",
    ],

    "agricultural": [
        "SHNQ qishloq xo'jaligi",
        "SHNQ qishloq xo‘jaligi",
        "Qishloq xo'jaligi binolari",
        "Qishloq xo‘jaligi binolari",
    ],

    "warehouse": [
        "SHNQ ombor",
        "Omborxonalar loyihalash me'yorlari",
        "Omborxonalar loyihalash me’yorlari",
        "Ombor binolari",
    ],

    "special": [
        "SHNQ avtoturargoh",
        "SHNQ tibbiyot",
        "SHNQ ta'lim",
        "SHNQ ta’lim",
        "SHNQ yong'in xavfsizligi",
        "SHNQ yong‘in xavfsizligi",
        "SHNQ",
    ],
}


# ============================================================
# NORMALIZE
# ============================================================

def normalize_text(text: str) -> str:
    if not text:
        return ""

    replacements = {
        "\xa0": " ",
        "’": "'",
        "‘": "'",
        "ʻ": "'",
        "ʼ": "'",
        "`": "'",
        "\r": "\n",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(
        r"[ \t]+",
        " ",
        text,
    )

    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    return text.strip()


# ============================================================
# CODE
# ============================================================

def extract_shnq_code(text: str):
    if not text:
        return None

    pattern = re.compile(
        r"\b(?:SHNQ|ShNQ|shnq|QMQ|KMK|SNiP)"
        r"\s+"
        r"\d{1,2}\.\d{2}\.\d{2}"
        r"(?:-\d{2,4})?\b",
        re.IGNORECASE,
    )

    match = pattern.search(text)

    if match:
        return match.group(0).strip()

    return None


# ============================================================
# DOCUMENT ID
# ============================================================

def extract_document_id(url: str):
    if not url:
        return None

    parsed = urlparse(url)

    match = re.search(
        r"/docs/(-?\d+)",
        parsed.path,
        re.IGNORECASE,
    )

    if match:
        return match.group(1)

    return None


# ============================================================
# CATEGORY
# ============================================================

def detect_category(
    title: str,
    query: str = "",
):
    text = normalize_text(
        f"{title} {query}"
    ).lower()

    if any(x in text for x in [
        "turar joy",
        "turarjoy",
        "uy-joy",
    ]):
        return "residential"

    if any(x in text for x in [
        "jamoat binolari",
        "jamoat binolari va inshootlari",
        "jamoat inshootlari",
        "jamoat",
    ]):
        return "public"

    if any(x in text for x in [
        "sanoat",
        "ishlab chiqarish",
        "ishlab chiqarish binolari",
        "ishlab chiqarish korxonalari",
        "korxonalarning ishlab chiqarish",
    ]):
        return "industrial"

    if any(x in text for x in [
        "qishloq xo'jaligi",
        "qishloq xo jaligi",
        "qishloq xoʻjaligi",
        "qishloq xo‘jaligi",
    ]):
        return "agricultural"

    if any(x in text for x in [
        "ombor",
        "omborxona",
        "omborxonalar",
    ]):
        return "warehouse"

    return "special"


# ============================================================
# SEARCH
# ============================================================

def search_lex(query: str):
    url = f"{LEX_BASE}/uz/search/all"

    params = {
        "query": query,
    }

    print(
        f"🔎 Lex.uz qidiruvi: {query}"
    )

    response = session.get(
        url,
        params=params,
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    return response.text


# ============================================================
# PARSE SEARCH RESULTS
# ============================================================

def parse_lex_results(
    html: str,
    query: str = "",
):
    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    results = []
    seen = set()

    for link in soup.find_all(
        "a",
        href=True,
    ):

        title = link.get_text(
            " ",
            strip=True,
        )

        href = link.get(
            "href",
            "",
        )

        if not title or not href:
            continue

        full_url = urljoin(
            LEX_BASE,
            href,
        )

        if "/docs/" not in full_url:
            continue

        code = extract_shnq_code(
            f"{title} {full_url}"
        )

        if not code:
            continue

        document_id = extract_document_id(
            full_url
        )

        if not document_id:
            continue

        clean_url = (
            f"{LEX_BASE}/uz/docs/{document_id}"
        )

        if clean_url in seen:
            continue

        seen.add(clean_url)

        results.append({
            "code": code,
            "title": title,
            "url": clean_url,
            "document_id": document_id,
            "category": detect_category(
                title,
                query,
            ),
        })

    return results


# ============================================================
# DOCUMENT PAGE
# ============================================================

def get_document_page(
    url: str,
):
    print(
        f"📖 Hujjat ochilmoqda: {url}"
    )

    response = session.get(
        url,
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    return response.text


# ============================================================
# EXTRACT DOCUMENT TITLE
# ============================================================

def extract_document_title(
    soup: BeautifulSoup,
    fallback: str,
):
    """
    Hujjatning haqiqiy nomini topishga harakat qiladi.
    """

    # title
    if soup.title:
        title = soup.title.get_text(
            " ",
            strip=True,
        )

        if title:
            return title

    # h1
    h1 = soup.find("h1")

    if h1:
        text = h1.get_text(
            " ",
            strip=True,
        )

        if text:
            return text

    return fallback


# ============================================================
# CLEAN HTML
# ============================================================

def clean_document_soup(
    soup: BeautifulSoup,
):
    """
    Keraksiz interfeys elementlarini olib tashlaydi.
    """

    remove_tags = [
        "script",
        "style",
        "noscript",
        "svg",
        "iframe",
        "form",
        "button",
        "nav",
        "header",
        "footer",
    ]

    for tag_name in remove_tags:

        for tag in soup.find_all(
            tag_name
        ):
            tag.decompose()

    return soup


# ============================================================
# TABLE TO TEXT
# ============================================================

def table_to_text(
    table,
):
    """
    HTML jadvalni oddiy matnga aylantiradi.
    """

    rows = []

    for tr in table.find_all(
        "tr"
    ):

        cells = tr.find_all(
            ["th", "td"]
        )

        values = []

        for cell in cells:

            value = cell.get_text(
                " ",
                strip=True,
            )

            value = re.sub(
                r"\s+",
                " ",
                value,
            )

            values.append(
                value
            )

        if values:
            rows.append(
                " | ".join(values)
            )

    if not rows:
        return ""

    return "\n".join(rows)


# ============================================================
# EXTRACT FULL TEXT
# ============================================================

def extract_document_text(
    html: str,
    fallback_title: str,
):
    """
    Lex.uz hujjat sahifasidan normativ matnni
    maksimal darajada to'liq olish.
    """

    soup = BeautifulSoup(
        html,
        "html.parser",
    )

    title = extract_document_title(
        soup,
        fallback_title,
    )

    # --------------------------------------------------------
    # TABLES
    # --------------------------------------------------------

    tables = []

    for table in soup.find_all(
        "table"
    ):

        text = table_to_text(
            table
        )

        if text:
            tables.append(
                text
            )

        # Jadvalning o'zini keyin
        # ikki marta olishni oldini olish
        table.replace_with(
            soup.new_string(
                "\n"
                + text
                + "\n"
            )
        )

    # --------------------------------------------------------
    # CLEAN
    # --------------------------------------------------------

    soup = clean_document_soup(
        soup
    )

    # --------------------------------------------------------
    # DOCUMENT CONTAINER
    # --------------------------------------------------------

    # Lex.uz turli versiyalarida
    # container nomlari o'zgarishi mumkin.
    # Shuning uchun bir nechta variantni tekshiramiz.

    candidates = []

    selectors = [
        "div.doc-content",
        "div.document-content",
        "div.doc-body",
        "div.document",
        "article",
        "main",
        "body",
    ]

    for selector in selectors:

        found = soup.select(
            selector
        )

        if found:
            candidates.extend(
                found
            )

    # Eng katta mazmunli blokni tanlash
    if candidates:

        container = max(
            candidates,
            key=lambda x: len(
                x.get_text(
                    " ",
                    strip=True
                )
            ),
        )

    else:
        container = soup

    # --------------------------------------------------------
    # TEXT
    # --------------------------------------------------------

    text = container.get_text(
        "\n",
        strip=True,
    )

    text = normalize_text(
        text
    )

    # Juda ko'p takrorlangan bo'sh qatorlar
    text = re.sub(
        r"\n{3,}",
        "\n\n",
        text,
    )

    # Bir qatorda juda ko'p bo'sh joy
    text = re.sub(
        r"[ \t]{2,}",
        " ",
        text,
    )

    # --------------------------------------------------------
    # FALLBACK
    # --------------------------------------------------------

    if len(text) < 500:

        print(
            "   ⚠️ Asosiy text qisqa."
        )

        # body'dan qayta olamiz
        body = soup.find(
            "body"
        )

        if body:

            fallback_text = body.get_text(
                "\n",
                strip=True,
            )

            fallback_text = normalize_text(
                fallback_text
            )

            if len(
                fallback_text
            ) > len(text):

                text = fallback_text

    return {
        "title": title,
        "text": text,
        "tables": tables,
    }


# ============================================================
# SAVE TEXT
# ============================================================

def safe_filename(
    text: str,
):
    """
    Windows uchun xavfsiz filename.
    """

    text = re.sub(
        r'[<>:"/\\|?*]',
        "_",
        text,
    )

    text = re.sub(
        r"\s+",
        "_",
        text,
    )

    text = text.strip(
        " ._"
    )

    return text[:180]


def save_document_text(
    item: dict,
    text: str,
):
    code = item.get(
        "code",
        "SHNQ",
    )

    document_id = item.get(
        "document_id",
        "unknown",
    )

    filename = (
        f"{safe_filename(code)}"
        f"__{document_id}.txt"
    )

    filepath = (
        DOCUMENTS_DIR
        / filename
    )

    with open(
        filepath,
        "w",
        encoding="utf-8",
    ) as f:

        f.write(text)

    return filepath


# ============================================================
# CREATE DOCUMENT HEADER
# ============================================================

def build_document_text(
    item: dict,
    extracted: dict,
):
    """
    TXT fayl boshiga ARCHHELP metadata qo'shadi.
    """

    code = item.get(
        "code",
        "",
    )

    title = item.get(
        "title",
        "",
    )

    url = item.get(
        "url",
        "",
    )

    category = item.get(
        "category",
        "",
    )

    text = extracted.get(
        "text",
        "",
    )

    header = (
        "============================================================\n"
        "ARCHHELP — SHNQ DOCUMENT\n"
        "============================================================\n"
        f"CODE: {code}\n"
        f"CATEGORY: {category}\n"
        f"LEX.UZ: {url}\n"
        f"TITLE: {title}\n"
        "============================================================\n\n"
    )

    return (
        header
        + text
    )


# ============================================================
# GET DOCUMENTS
# ============================================================

def get_shnq_documents(
    category: str,
    limit: int = 20,
):
    queries = CATEGORY_QUERIES.get(
        category,
        ["SHNQ"],
    )

    documents = {}

    for query in queries:

        try:

            html = search_lex(
                query
            )

            items = parse_lex_results(
                html,
                query,
            )

            for item in items:

                detected = detect_category(
                    item["title"],
                    query,
                )

                # special — qolgan maxsus
                if category != "special":

                    if detected != category:
                        continue

                item["category"] = category

                key = (
                    item.get(
                        "document_id"
                    )
                    or item["url"]
                )

                documents[key] = item

                if len(
                    documents
                ) >= limit:

                    break

            if len(
                documents
            ) >= limit:

                break

        except Exception as e:

            print(
                f"   ❌ Qidiruv xatosi: "
                f"{query}"
            )

            print(
                f"      {e}"
            )

        time.sleep(
            0.5
        )

    return list(
        documents.values()
    )


# ============================================================
# SAVE CATALOG
# ============================================================

def save_catalog(
    documents: list,
):
    data = {
        "project": "ARCHHELP",
        "source": "Lex.uz",
        "type": "SHNQ text catalog",
        "generated_at": time.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "total_documents": len(
            documents
        ),
        "documents": documents,
    }

    with open(
        CATALOG_FILE,
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            data,
            f,
            ensure_ascii=False,
            indent=2,
        )


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 70)
    print(
        "ARCHHELP — LEX.UZ SHNQ TEXT IMPORTER"
    )
    print("=" * 70)
    print()

    all_documents = []

    global_seen = set()

    # --------------------------------------------------------
    # KATEGORIYALAR
    # --------------------------------------------------------

    for category, category_name in CATEGORIES.items():

        print()
        print("=" * 70)
        print(category_name)
        print("=" * 70)

        documents = get_shnq_documents(
            category,
            limit=20,
        )

        if not documents:

            print(
                "❌ Hujjat topilmadi."
            )

            continue

        print(
            f"📚 {len(documents)} ta "
            f"hujjat topildi."
        )

        # ----------------------------------------------------
        # HUJJATLAR
        # ----------------------------------------------------

        for item in documents:

            document_id = item.get(
                "document_id"
            )

            if document_id in global_seen:

                print(
                    f"♻️ O'tkazib yuborildi: "
                    f"{item['code']}"
                )

                continue

            global_seen.add(
                document_id
            )

            print()
            print("-" * 70)

            print(
                f"📚 {item['code']}"
            )

            print(
                item['title']
            )

            print(
                f"🔗 {item['url']}"
            )

            # ------------------------------------------------
            # PAGE
            # ------------------------------------------------

            try:

                html = get_document_page(
                    item["url"]
                )

            except Exception as e:

                print(
                    f"   ❌ Hujjatni olishda "
                    f"xato: {e}"
                )

                item["status"] = "page_error"
                item["text_file"] = None
                item["text_length"] = 0

                all_documents.append(
                    item
                )

                continue

            # ------------------------------------------------
            # TEXT
            # ------------------------------------------------

            try:

                extracted = extract_document_text(
                    html,
                    item["title"],
                )

                full_text = build_document_text(
                    item,
                    extracted,
                )

                text_file = save_document_text(
                    item,
                    full_text,
                )

                item["text_file"] = (
                    str(
                        text_file.relative_to(
                            BASE_DIR
                        )
                    )
                    .replace(
                        "\\",
                        "/",
                    )
                )

                item["text_length"] = len(
                    extracted["text"]
                )

                item["tables_count"] = len(
                    extracted["tables"]
                )

                item["status"] = (
                    "success"
                )

                print(
                    "   ✅ Matn saqlandi:"
                )

                print(
                    f"      {text_file.name}"
                )

                print(
                    f"   📄 Matn uzunligi: "
                    f"{item['text_length']:,} "
                    f"belgi"
                )

                print(
                    f"   📊 Jadvallar: "
                    f"{item['tables_count']}"
                )

            except Exception as e:

                print(
                    f"   ❌ Matnni ajratishda "
                    f"xato: {e}"
                )

                item["status"] = (
                    "extract_error"
                )

                item["text_file"] = None
                item["text_length"] = 0

            all_documents.append(
                item
            )

            time.sleep(
                0.7
            )

    # --------------------------------------------------------
    # CATALOG
    # --------------------------------------------------------

    save_catalog(
        all_documents
    )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    success = sum(
        1
        for x in all_documents
        if x.get("status")
        == "success"
    )

    failed = (
        len(all_documents)
        - success
    )

    total_chars = sum(
        x.get(
            "text_length",
            0,
        )
        for x in all_documents
    )

    print()
    print("=" * 70)
    print(
        "✅ SHNQ KATALOG TAYYOR"
    )
    print("=" * 70)

    print(
        f"📚 Jami hujjatlar: "
        f"{len(all_documents)}"
    )

    print(
        f"✅ Matni olingan: "
        f"{success}"
    )

    print(
        f"❌ Xatolik: "
        f"{failed}"
    )

    print(
        f"📝 Jami matn: "
        f"{total_chars:,} belgi"
    )

    print()
    print(
        f"📄 Catalog: "
        f"{CATALOG_FILE}"
    )

    print(
        f"📁 Documents: "
        f"{DOCUMENTS_DIR}"
    )

    print()
    print(
        "ARCHHELP endi SHNQ hujjatlarini "
        "lokal matn bazasidan qidirishi mumkin."
    )

    print()


# ============================================================
# START
# ============================================================

if __name__ == "__main__":
    main()