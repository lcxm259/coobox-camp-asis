PRODUCTS = (
    "BCT", "BMC", "EFP", "ETC", "EMS", "EWT", "ETT", "FFB", "FVP", "FTE",
    "MBC", "MDC", "MGM", "MMS", "MOQ", "MKM", "MWT", "SST", "SCV", "SUM",
    "SOT", "SCB", "SJT", "SNT", "TPP", "TPO", "TSG",
)
ALWAYS_SKIP = {"TOJ", "EJM", "PGB", "WSS"}
TH_SKIP = {"SNT", "TPP"}
COUNTRIES = ("ID", "TH")
COUNTRY_LABELS = {
    "ID": "Indonesia (ID)",
    "TH": "Thailand (TH)",
}
COUNTRY_LANGUAGES = {
    "ID": ("English", "Indonesian"),
    "TH": ("Thai", "English"),
}
HTML_OVERRIDES = {
    "TSG": "snaky_go_applovin.html",
}
MAX_VIDEOS = 10
REVIEW_TIMEOUT_SEC = 300
REVIEW_REFRESH_SEC = 30
NAME_SUFFIX = "LYM"


def normalize_country(country):
    value = (country or "").strip().upper()
    if value not in COUNTRIES:
        raise ValueError("国家只支持 ID 或 TH")
    return value


def should_skip_product(product, country):
    code = (product or "").strip().upper()
    if code in ALWAYS_SKIP:
        return True
    if country == "TH" and code in TH_SKIP:
        return True
    return False


def target_products(country):
    return [item for item in PRODUCTS if not should_skip_product(item, country)]


def html_query(product):
    return HTML_OVERRIDES.get(product, product)


def html_exact_name(product):
    return HTML_OVERRIDES.get(product)
