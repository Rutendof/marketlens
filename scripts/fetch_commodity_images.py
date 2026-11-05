"""Fetch one openly licensed photo per commodity from Wikimedia Commons.

Writes resized, metadata-free JPEGs to frontend/public/commodities/ and a credits manifest to
frontend/lib/commodity-images.json. The app serves these files itself; nothing is loaded from Commons
at runtime.

Run from the repository root with the backend virtualenv (it has Pillow):

    backend/.venv/Scripts/python scripts/fetch_commodity_images.py          # fetch missing images
    backend/.venv/Scripts/python scripts/fetch_commodity_images.py --refresh  # re-pick every image

Every chosen photo should be checked by eye. To replace a poor pick, set its entry in TERMS to an exact
"File:..." title from Commons and run again with --only "<commodity name>".
"""
import argparse
import html
import io
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIR = ROOT / "frontend" / "public" / "commodities"
MANIFEST = ROOT / "frontend" / "lib" / "commodity-images.json"
API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia asks automated clients for a descriptive User-Agent.
USER_AGENT = "MarketLens-image-fetch/0.1 (open-data learning project; one-off asset fetch)"
SIZE = (640, 400)  # 16:10, cropped from the centre
ALLOWED_LICENCES = re.compile(r"^(CC0|Public domain|PD|CC BY(-SA)? [0-9.]+)", re.IGNORECASE)

# Commodity name (as stored) -> Commons search term, or an exact "File:..." title once reviewed.
# None means "no good single picture" (aggregates and catch-all items keep their category icon).
# "(biological)" variants share their base item's picture.
TERMS: dict[str, str | None] = {
    # Cereals
    "Barley": "barley ears field", "Buckwheat": "buckwheat seeds", "Canary seed": "Phalaris canariensis seeds",
    "Cereals n.e.c.": None, "Fonio": None, "Maize (corn)": "maize cobs", "Millet": "pearl millet grain",
    "Mixed grain": None, "Oats": "oat grains", "Quinoa": "quinoa seeds", "Rice": "rice grains",
    "Rye": "rye field ears", "Sorghum": "sorghum grain", "Triticale": "triticale", "Wheat": "wheat field ears",
    # Eggs
    "Eggs from other birds in shell, fresh, n.e.c.": "quail eggs", "Hen eggs in shell, fresh": "brown hen eggs",
    # Fibres and other crops
    "Abaca, manila hemp, raw": "abaca fiber", "Agave fibres, raw, n.e.c.": "agave fibre",
    "Cotton lint, ginned": "raw cotton fibre", "Flax, processed but not spun": "flax fibre",
    "Jute, raw or retted": "jute fibre", "Kenaf, and other textile bast fibres, raw or retted": "kenaf fibre",
    "Natural rubber in primary forms": "rubber tree tapping latex", "Other fibre crops, raw, n.e.c.": None,
    "Peppermint, spearmint": "peppermint leaves", "Pyrethrum, dried flowers": "pyrethrum flowers",
    "Ramie, raw or retted": "Boehmeria nivea", "Seed cotton, unginned": "cotton bolls field",
    "Sisal, raw": "sisal fibre Agave sisalana", "Tea nes (herbal tea)": "herbal tea dried",
    "True hemp, raw or retted": "hemp fibre", "Unmanufactured tobacco": "tobacco leaves drying",
    # Forest products
    "Balata, gutta-percha, guayule, chicle and similar natural gums in primary forms or in plates, sheets or strip":
        "chicle gum sapodilla tapping",
    # Fruits and nuts
    "Almonds, in shell": "almonds in shell", "Apples": "red apples", "Apricots": "apricots fruit",
    "Areca nuts": "areca nuts", "Avocados": "avocado Persea americana fruit", "Bananas": "bananas bunch",
    "Bananas cavendish": "cavendish bananas", "Blueberries": "blueberries", "Brazil nuts, in shell": "brazil nuts",
    "Cashew nuts, in shell": "raw cashew nuts in shell", "Cashewapple": "cashew apple fruit",
    "Cherries": "sweet cherries", "Chestnuts, in shell": "chestnuts", "Cooking bananas": "cooking bananas",
    "Cranberries": "cranberries", "Currants": "redcurrants", "Dates": "intitle:\"dates\" intitle:fruit",
    "Figs": "fresh figs fruit", "Gooseberries": "gooseberries", "Grapes": "File:A bunch of grapes on a vine.jpg",
    "Hazelnuts, in shell": "hazelnuts", "Kiwi fruit": "kiwifruit halved", "Kola nuts": "kola nuts",
    "Lemons and limes": "lemons and limes", "Locust beans (carobs)": "carob pods Ceratonia siliqua",
    "Mangoes, guavas and mangosteens": "mangoes fruit", "Oranges": "oranges fruit",
    "Other bananas (excluding cavendish and cooking bananas)": None,
    "Other berries and fruits of the genus vaccinium n.e.c.": "bilberries", "Other citrus fruit, n.e.c.": None,
    "Other fruits, n.e.c.": None, "Other nuts (excluding wild edible nuts and groundnuts), in shell, n.e.c.": None,
    "Other pome fruits": None, "Other stone fruits": None, "Other tropical fruits, n.e.c.": None,
    "Papayas": "papaya Carica fruit", "Peaches and nectarines": "peaches fruit", "Pears": "pears fruit",
    "Persimmons": "persimmon fruit", "Pineapples": "pineapple fruit", "Pistachios, in shell": "pistachio nuts",
    "Plantains": "plantain bunch", "Plantains and cooking bananas": "plantain bunch", "Plums and sloes": "plums fruit",
    "Pomelos and grapefruits": "grapefruit", "Quinces": "quince fruit", "Raspberries": "raspberries",
    "Sour cherries": "Prunus cerasus fruit", "Strawberries": "strawberries", "Tangerines, mandarins, clementines":
        "mandarin oranges", "Walnuts, in shell": "walnuts in shell",
    # Meat: the animal, not the cut.
    "Game meat, fresh, chilled or frozen": "red deer stag", "Horse meat, fresh or chilled": "horses grazing",
    "Meat of asses, fresh or chilled": "donkey", "Meat of buffalo, fresh or chilled": "water buffalo",
    "Meat of camels, fresh or chilled": "dromedary camel", "Meat of cattle with the bone, fresh or chilled":
        "cattle Bos taurus herd", "Meat of chickens, fresh or chilled": "chickens free range",
    "Meat of ducks, fresh or chilled": "domestic ducks", "Meat of geese, fresh or chilled": "domestic geese",
    "Meat of goat, fresh or chilled": "domestic goat", "Meat of mules, fresh or chilled": "mule animal",
    "Meat of other domestic camelids, fresh or chilled": "llama", "Meat of pig with the bone, fresh or chilled":
        "domestic pigs farm", "Meat of pigeons and other birds n.e.c., fresh, chilled or frozen": "domestic pigeons",
    "Meat of rabbits and hares, fresh or chilled": "domestic rabbit", "Meat of sheep, fresh or chilled":
        "flock of sheep in field", "Meat of turkeys, fresh or chilled": "domestic turkey", "Other meat of mammals, fresh or chilled": None,
    # Milk
    "Raw milk of buffalo": "water buffalo", "Raw milk of camel": "dromedary camel",
    "Raw milk of cattle": "Holstein cows", "Raw milk of goats": "dairy goats", "Raw milk of sheep": "East Friesian sheep",
    # Oilseeds and oleaginous fruits
    "Castor oil seeds": "castor beans seeds", "Coconuts, in shell": "coconuts", "Cotton seed": "cotton seeds",
    "Groundnuts, excluding shelled": "peanuts in shell", "Hempseed": "hemp seeds", "Kapok fruit": "kapok pods",
    "Karite nuts (sheanuts)": "shea nuts", "Linseed": "Linum usitatissimum seeds", "Melonseed": "egusi melon seeds",
    "Mustard seed": "mustard seeds", "Oil palm fruit": "Elaeis guineensis fruit", "Olives": "olives",
    "Other oil seeds, n.e.c.": None, "Palm kernels": "palm kernels", "Poppy seed": "poppy seeds",
    "Rape or colza seed": "rapeseed field", "Safflower seed": "safflower", "Sesame seed": "sesame seeds",
    "Soya beans": "soybeans close-up", "Sunflower seed": "sunflower seeds", "Tallowtree seeds": None,
    "Tung nuts": "tung tree fruit",
    # Other animal products
    "Beeswax": "beeswax blocks", "Natural honey": "honey dripping honeycomb",
    "Shorn wool, greasy, including fleece-washed shorn wool": "sheep shearing fleece",
    "Silk-worm cocoons suitable for reeling": "Bombyx mori cocoons",
    # Pulses
    "Bambara beans, dry": "Vigna subterranea seeds", "Beans, dry": "dry beans", "Broad beans and horse beans, dry":
        "dried fava beans", "Chick peas, dry": "Cicer arietinum seeds", "Cow peas, dry": "cowpeas black-eyed peas",
    "Lentils, dry": "lentils", "Lupins": "lupin beans", "Other pulses n.e.c.": None, "Peas, dry": "split peas",
    "Pigeon peas, dry": "Cajanus cajan seeds", "Vetches": "Vicia sativa",
    # Roots and tubers
    "Cassava, fresh": "cassava roots", "Edible roots and tubers with high starch or inulin content, n.e.c., fresh":
        None, "Potatoes": "potato tubers", "Sweet potatoes": "sweet potatoes", "Taro": "taro corms", "Yams": "yam tubers",
    "Yautia": "Xanthosoma tubers",
    # Spices and stimulant crops
    "Anise, badian, coriander, cumin, caraway, fennel and juniper berries, raw": "star anise",
    "Chicory roots": None, "Chillies and peppers, dry (Capsicum spp., Pimenta spp.), raw":
        "dried red chillies", "Cinnamon and cinnamon-tree flowers, raw": "cinnamon sticks",
    "Cloves (whole stems), raw": "Syzygium aromaticum dried cloves", "Cocoa beans": "cocoa beans", "Coffee, green": "green coffee beans",
    "Ginger, raw": "ginger rhizome", "Hop cones": "Humulus lupulus cones", "Maté leaves": "yerba mate leaves", "Nutmeg, mace, cardamoms, raw": "nutmeg mace",
    "Other stimulant, spice and aromatic crops, n.e.c.": None, "Pepper (Piper spp.), raw": "black peppercorns",
    "Tea leaves": "tea plantation leaves", "Vanilla, raw": "vanilla pods",
    # Sugar crops
    "Other sugar crops n.e.c.": None, "Sugar beet": "Beta vulgaris sugar beet roots", "Sugar cane": "sugarcane stalks",
    # Vegetable oils and fats
    "Palm oil": "red palm oil", "Vegetable tallow": None,
    # Vegetables
    "Artichokes": "globe artichokes", "Asparagus": "green asparagus", "Broad beans and horse beans, green":
        "Vicia faba pods", "Cabbages": "cabbages", "Cantaloupes and other melons": "File:Cucumis melo var. reticulatus (photo by Scott Bauer).jpg",
    "Carrots and turnips": "carrots", "Cauliflowers and broccoli": "cauliflower", "Chillies and peppers, green "
    "(Capsicum spp. and Pimenta spp.)": "green chili peppers", "Cucumbers and gherkins": "cucumbers",
    "Eggplants (aubergines)": "eggplants aubergines", "Green corn (maize)": "sweet corn cobs",
    "Green garlic": "fresh garlic bulbs", "Leeks and other alliaceous vegetables": "leek vegetable harvested",
    "Lettuce and chicory": "lettuce", "Mushrooms and truffles": "Agaricus bisporus mushrooms", "Okra": "okra Abelmoschus esculentus pods",
    "Onions and shallots, dry (excluding dehydrated)": "onions", "Onions and shallots, green": "spring onions",
    "Other beans, green": "green beans", "Other vegetables, fresh n.e.c.": None, "Peas, green": "green peas pods",
    "Pumpkins, squash and gourds": "pumpkins", "Spinach": "spinach leaves", "String beans": "green beans Phaseolus vulgaris pods",
    "Tomatoes": "tomatoes", "Watermelons": "watermelon sliced",
}


def get(url: str, attempts: int = 5) -> bytes:
    """GET with the polite User-Agent, backing off when Wikimedia rate-limits (HTTP 429)."""
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == attempts - 1:
                raise
            wait = int(exc.headers.get("Retry-After") or 0) or 10 * 2 ** attempt
            print(f"  .. rate limited, waiting {wait}s")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def api(params: dict) -> dict:
    return json.loads(get(f"{API}?{urllib.parse.urlencode({**params, 'format': 'json', 'formatversion': 2})}"))


def plain(value: str | None) -> str:
    """Commons metadata is HTML; credits need plain text."""
    return html.unescape(re.sub(r"<[^>]+>", "", value or "")).strip()


def candidates(term: str) -> list[dict]:
    common = {"prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 960}
    if term.startswith("File:"):
        pages = api({"action": "query", "titles": term, **common})["query"]["pages"]
    else:
        pages = api({"action": "query", "generator": "search", "gsrsearch": f"{term} filetype:bitmap",
                     "gsrnamespace": 6, "gsrlimit": 15, **common}).get("query", {}).get("pages", [])
        pages.sort(key=lambda p: p.get("index", 0))
    return [p for p in pages if p.get("imageinfo")]


def acceptable(page: dict) -> bool:
    info = page["imageinfo"][0]
    licence = plain(info.get("extmetadata", {}).get("LicenseShortName", {}).get("value"))
    landscape_enough = info["width"] >= 800 and 0.9 <= info["width"] / info["height"] <= 2.2
    return info["mime"] in ("image/jpeg", "image/png") and landscape_enough and bool(ALLOWED_LICENCES.match(licence))


def download(url: str) -> Image.Image:
    data = get(url)
    image = Image.open(io.BytesIO(data))
    image.verify()  # rejects anything that isn't a well-formed image
    return Image.open(io.BytesIO(data))


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60]


def fetch(term: str) -> dict | None:
    for page in candidates(term):
        if not acceptable(page):
            continue
        info = page["imageinfo"][0]
        meta = info.get("extmetadata", {})
        image = download(info.get("thumburl") or info["url"])
        # Fit and crop to the card shape; re-encoding drops EXIF and any other embedded metadata.
        image = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGB"), SIZE, Image.Resampling.LANCZOS)
        name = f"{slug(term.removeprefix('File:'))}.jpg"
        image.save(IMAGE_DIR / name, "JPEG", quality=78, optimize=True, progressive=True)
        return {
            "file": f"/commodities/{name}",
            "title": page["title"],
            "author": plain(meta.get("Artist", {}).get("value")) or "Unknown author",
            "licence": plain(meta.get("LicenseShortName", {}).get("value")),
            "licence_url": plain(meta.get("LicenseUrl", {}).get("value")) or None,
            "source": info["descriptionurl"],
        }
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="re-pick images that already exist")
    parser.add_argument("--only", action="append", default=[], help="commodity name to (re)fetch; repeatable")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Commons titles aren't all ASCII

    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict] = json.loads(MANIFEST.read_text("utf-8")) if MANIFEST.exists() else {}
    by_term: dict[str, dict | None] = {}
    missing = []
    for name, term in TERMS.items():
        if term is None:
            manifest.pop(name, None)
            continue
        if name in manifest and not args.refresh and name not in args.only:
            continue
        if args.only and name not in args.only:
            continue
        if term not in by_term:
            try:
                by_term[term] = fetch(term)
            except Exception as exc:  # one bad file shouldn't stop the run
                print(f"  ! {name}: {type(exc).__name__}: {exc}", file=sys.stderr)
                by_term[term] = None
            time.sleep(2)  # be gentle with Commons; it rate-limits bursts
        if by_term[term]:
            manifest[name] = by_term[term]
            print(f"  ok {name} <- {by_term[term]['title']}")
        else:
            manifest.pop(name, None)  # never keep a stale pick for a term that was changed
            missing.append(name)

    # Drop files no entry points at any more (e.g. after re-picking).
    used = {entry["file"].rsplit("/", 1)[1] for entry in manifest.values()}
    for path in IMAGE_DIR.glob("*.jpg"):
        if path.name not in used:
            path.unlink()

    MANIFEST.write_text(json.dumps(dict(sorted(manifest.items())), indent=2, ensure_ascii=False) + "\n", "utf-8")
    print(f"{len(manifest)} commodities have a picture; no acceptable picture for {len(missing)}: {missing}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
