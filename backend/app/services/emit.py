"""Turn a detected element tree into Tailwind HTML.

Deterministic: the same sketch always produces the same markup. Copy is taken
from a fixed pool rather than generated, so a run is reproducible and the
output can be diffed between pipeline changes.
"""
from typing import List

from .detect import Element, detect_elements, group_rows

# Placeholder copy, picked by position so a layout renders the same way twice.
HEADINGS = [
    "Build something people want",
    "Ship faster with less effort",
    "Designed for teams that move",
]
BODY = [
    "Everything you need to go from idea to production, without the busywork.",
    "Built for speed, designed for clarity, and ready whenever you are.",
    "A simpler way to plan, build and launch the work that matters.",
]
CARD_TITLES = ["Fast by default", "Secure out of the box", "Insight as you go"]
CARD_BODY = [
    "Sensible defaults get you running in minutes, not days.",
    "Protection is built in rather than bolted on afterwards.",
    "Understand what is happening the moment it happens.",
]
NAV_LINKS = ["Product", "Docs", "Pricing"]
# Seeded Picsum URLs always resolve and give the same photo for the same word,
# so the page stays deterministic and never shows a broken image.
IMAGE_SEEDS = ["workspace", "studio", "skyline", "desk", "garden", "harbour"]
AVATAR_SEEDS = ["ada", "grace", "alan", "linus", "margaret", "dennis"]
CARD_LINKS = ["Learn more", "See how it works", "Read the guide"]


def _photo(seed: str, width: int, height: int) -> str:
    return f"https://picsum.photos/seed/{seed}/{width}/{height}"

class _Pool:
    """Hands out copy in order, wrapping around, so output stays deterministic."""

    def __init__(self):
        self.counters: dict = {}

    def take(self, items: List[str]) -> str:
        key = id(items)
        index = self.counters.get(key, 0)
        self.counters[key] = index + 1
        return items[index % len(items)]


def _width_class(element: Element, parent_width: int) -> str:
    ratio = element.w / max(parent_width, 1)
    if ratio > 0.85:
        return "w-full"
    if ratio > 0.6:
        return "w-4/5"
    if ratio > 0.4:
        return "w-3/5"
    return "w-2/5"


def _emit_nav(pool: _Pool) -> str:
    links = "".join(
        f'\n        <a href="#" class="text-sm text-slate-600 hover:text-slate-900 transition">{text}</a>'
        for text in NAV_LINKS
    )
    return f"""  <nav class="w-full border-b border-slate-200 bg-white">
    <div class="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
      <div class="flex items-center gap-2">
        <div class="w-8 h-8 rounded-lg bg-slate-900"></div>
        <span class="font-bold tracking-tight text-slate-900">Acme</span>
      </div>
      <div class="hidden md:flex items-center gap-8">{links}
        <button class="px-4 py-2 rounded-lg bg-slate-900 text-white text-sm font-semibold hover:bg-slate-700 transition">Log in</button>
      </div>
    </div>
  </nav>"""


def _emit_element(element: Element, pool: _Pool, parent_width: int, depth: int) -> str:
    pad = "  " * (depth + 1)
    width = _width_class(element, parent_width)

    if element.kind == "nav":
        return _emit_nav(pool)

    if element.kind == "image":
        seed = pool.take(IMAGE_SEEDS)
        return (
            f'{pad}<img src="{_photo(seed, 1200, 800)}" alt="Photo: {seed}" '
            f'class="{width} rounded-xl object-cover shadow-sm" />'
        )

    if element.kind == "heading":
        return (
            f'{pad}<h2 class="text-3xl sm:text-4xl font-extrabold tracking-tight '
            f'text-slate-900 {width}">{pool.take(HEADINGS)}</h2>'
        )

    if element.kind == "text":
        return f'{pad}<p class="text-slate-600 leading-relaxed {width}">{pool.take(BODY)}</p>'

    if element.kind == "button":
        return (
            f'{pad}<button class="px-5 py-2.5 rounded-lg bg-slate-900 text-white '
            f'text-sm font-semibold hover:bg-slate-700 transition">Get started</button>'
        )

    if element.kind == "input":
        return (
            f'{pad}<input type="email" placeholder="you@example.com" '
            f'class="{width} px-4 py-2.5 rounded-lg border border-slate-300 '
            f'focus:outline-none focus:ring-2 focus:ring-slate-900/20" />'
        )

    if element.kind == "avatar":
        seed = pool.take(AVATAR_SEEDS)
        return (
            f'{pad}<img src="{_photo(seed, 96, 96)}" alt="Portrait" '
            f'class="w-12 h-12 rounded-full object-cover border border-slate-200" />'
        )

    # A card: a container. Its own children decide what goes inside, except
    # that the first line of copy in one reads as its title.
    children = list(element.children)
    card_title = ""
    for i, child in enumerate(children):
        if child.kind in ("text", "heading"):
            card_title = (
                f'{pad}  <h3 class="font-bold text-slate-900">{pool.take(CARD_TITLES)}</h3>'
            )
            children.pop(i)
            break
    inner = _emit_children(children, pool, element.w, depth + 1)
    if card_title:
        inner = (card_title + "\n" + inner) if inner.strip() else card_title
    if not inner.strip():
        inner = (
            f'{pad}  <h3 class="font-bold text-slate-900">{pool.take(CARD_TITLES)}</h3>\n'
            f'{pad}  <p class="text-sm text-slate-600 mt-2">{pool.take(CARD_BODY)}</p>'
        )
    # Every card ends on something to click, so it reads as a finished card.
    inner += (
        f'\n{pad}  <a href="#" class="mt-auto pt-2 text-sm font-semibold text-slate-900 '
        f'hover:underline">{pool.take(CARD_LINKS)} &rarr;</a>'
    )
    return (
        f'{pad}<div class="rounded-2xl border border-slate-200 bg-white p-6 '
        f'shadow-sm flex flex-col gap-3">\n{inner}\n{pad}</div>'
    )


def _emit_children(children: List[Element], pool: _Pool, parent_width: int, depth: int) -> str:
    """Emit siblings, wrapping rows of two or more in a responsive grid."""
    if not children:
        return ""

    blocks = []
    pad = "  " * (depth + 1)
    for row in group_rows(children):
        if len(row) >= 2 and all(e.kind == row[0].kind == "card" for e in row):
            cells = "\n".join(
                _emit_element(e, pool, e.w, depth + 1) for e in row
            )
            blocks.append(
                f'{pad}<div class="grid grid-cols-1 md:grid-cols-{min(len(row), 4)} '
                f'gap-6 w-full">\n{cells}\n{pad}</div>'
            )
        elif len(row) >= 2:
            cells = "\n".join(_emit_element(e, pool, parent_width, depth + 1) for e in row)
            blocks.append(
                f'{pad}<div class="flex flex-wrap items-center gap-4">\n{cells}\n{pad}</div>'
            )
        else:
            blocks.append(_emit_element(row[0], pool, parent_width, depth))
    return "\n".join(blocks)


def _emit_footer() -> str:
    links = "".join(
        f'\n        <a href="#" class="hover:text-slate-900 transition">{text}</a>'
        for text in NAV_LINKS + ["Contact"]
    )
    return f"""  <footer class="border-t border-slate-200 bg-white">
    <div class="max-w-6xl mx-auto px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-slate-500">
      <span class="font-bold text-slate-900">Acme</span>
      <div class="flex items-center gap-6">{links}
      </div>
      <span>&copy; 2026 Acme, Inc.</span>
    </div>
  </footer>"""


def emit_html(roots: List[Element], width: int) -> str:
    """Element tree in, a bare Tailwind component out."""
    pool = _Pool()
    nav = [e for e in roots if e.kind == "nav"]
    body = [e for e in roots if e.kind != "nav"]

    parts = [_emit_nav(pool)] if nav else []
    inner = _emit_children(body, pool, width, 1)
    if "/1200/800" not in inner:
        # No image box was drawn (avatars do not count). A page always carries
        # a picture, so it leads with a banner rather than text and boxes only.
        banner = (
            f'    <img src="{_photo(pool.take(IMAGE_SEEDS), 1600, 600)}" alt="Banner photo" '
            'class="w-full h-64 rounded-2xl object-cover shadow-sm" />'
        )
        inner = f"{banner}\n{inner}" if inner.strip() else banner
    parts.append(
        '  <main class="max-w-6xl mx-auto px-6 py-14 flex flex-col gap-8">\n'
        f"{inner}\n  </main>"
    )
    parts.append(_emit_footer())

    return (
        '<div class="min-h-screen bg-slate-50 text-slate-900 font-sans">\n'
        + "\n".join(parts)
        + "\n</div>"
    )


def render(binary) -> str:
    """Cleaned sketch straight to HTML."""
    roots = detect_elements(binary)
    return emit_html(roots, binary.shape[1])
