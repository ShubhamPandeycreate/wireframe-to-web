"""Turn a detected element tree into Tailwind HTML.

Deterministic: the same sketch always produces the same markup. Copy is taken
from fixed pools rather than generated, so a run is reproducible and the output
can be diffed between pipeline changes.

The detector says what was drawn and where. This module decides how that reads
as a page, from geometry alone: what sits beside what, what is centred, which
box in a stack of fields is the one you press.
"""
from typing import List, Optional

from .detect import Element, detect_elements, group_rows

# -- copy, handed out in order so a layout renders the same way twice --------
HEADINGS = [
    "Build something people want",
    "Ship faster with less effort",
    "Designed for teams that move",
]
BODY = [
    "Everything you need to go from idea to production, without the busywork. "
    "Set it up once and it keeps working while you get on with the rest.",
    "Built for speed, designed for clarity, and ready whenever you are.",
    "A simpler way to plan, build and launch the work that matters.",
]
CARD_TITLES = ["Fast by default", "Secure out of the box", "Insight as you go", "Made to scale"]
CARD_BODY = [
    "Sensible defaults get you running in minutes, not days.",
    "Protection is built in rather than bolted on afterwards.",
    "Understand what is happening the moment it happens.",
    "Grows from a first prototype to production traffic.",
]
PLAN_NAMES = ["Starter", "Team", "Business", "Enterprise"]
PLAN_PRICES = ["$0", "$29", "$79", "$199"]
FEATURES = [
    "Unlimited projects", "Shared workspaces", "Version history", "Priority support",
    "Custom domains", "Usage analytics", "Single sign-on", "Audit log",
]
FIELD_LABELS = ["Email address", "Password", "Confirm password", "Full name"]
FIELD_TYPES = ["email", "password", "password", "text"]
PRIMARY_LABELS = ["Get started", "Start free trial", "Create account"]
SECONDARY_LABELS = ["Watch demo", "Learn more", "Contact sales"]
CARD_LINKS = ["Learn more", "See how it works", "Read the guide"]
NAV_LINKS = ["Product", "Docs", "Pricing"]

# Seeded Picsum URLs always resolve and give the same photo for the same word,
# so the page stays deterministic and never shows a broken image.
IMAGE_SEEDS = ["workspace", "studio", "skyline", "desk", "garden", "harbour"]
AVATAR_SEEDS = ["ada", "grace", "alan", "linus", "margaret", "dennis"]

PRIMARY = (
    "px-5 py-2.5 rounded-lg bg-slate-900 text-white text-sm font-semibold "
    "hover:bg-slate-700 transition"
)
SECONDARY = (
    "px-5 py-2.5 rounded-lg border border-slate-300 bg-white text-slate-900 text-sm "
    "font-semibold hover:bg-slate-100 transition"
)
FIELD = (
    "w-full px-4 py-2.5 rounded-lg border border-slate-300 bg-white "
    "focus:outline-none focus:ring-2 focus:ring-slate-900/20"
)
CHECK = (
    '<svg class="w-4 h-4 mt-0.5 shrink-0 text-emerald-600" viewBox="0 0 20 20" '
    'fill="currentColor"><path fill-rule="evenodd" d="M16.7 5.3a1 1 0 010 1.4l-7.5 7.5a1 1 0 '
    '01-1.4 0L3.3 9.7a1 1 0 111.4-1.4l3.8 3.8 6.8-6.8a1 1 0 011.4 0z" clip-rule="evenodd"/></svg>'
)


def _photo(seed: str, width: int, height: int) -> str:
    return f"https://picsum.photos/seed/{seed}/{width}/{height}"


class _Page:
    """State for one render: copy counters and whether the title has been used."""

    def __init__(self):
        self.counters: dict = {}
        self.has_title = False

    def take(self, items: List[str]) -> str:
        index = self.counters.get(id(items), 0)
        self.counters[id(items)] = index + 1
        return items[index % len(items)]


def _centred(element: Element, left: int, width: int) -> bool:
    """Drawn in the middle of its container, with room either side."""
    offset = abs((element.x + element.w / 2) - (left + width / 2))
    return offset < 0.06 * width and element.w < 0.8 * width


def _width_class(element: Element, width: int) -> str:
    ratio = element.w / max(width, 1)
    if ratio > 0.85:
        return "w-full"
    if ratio > 0.6:
        return "w-4/5"
    if ratio > 0.4:
        return "w-3/5"
    return "w-2/5"


# -- leaves ------------------------------------------------------------------
def _emit_nav() -> str:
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


def _emit_text(element: Element, page: _Page, left: int, width: int, pad: str) -> str:
    centre = " text-center mx-auto" if _centred(element, left, width) else ""
    if element.kind == "heading":
        if not page.has_title:
            # The first heading is the page's title, and gets a line above it.
            page.has_title = True
            badge_wrap = ' class="flex justify-center"' if centre else ""
            return (
                f"{pad}<div{badge_wrap}><span class=\"inline-flex items-center rounded-full "
                f"bg-slate-900/5 px-3 py-1 text-xs font-semibold text-slate-700\">"
                f"New &middot; now in public beta</span></div>\n"
                f'{pad}<h1 class="text-4xl sm:text-5xl font-extrabold tracking-tight '
                f'text-slate-900{centre}">{page.take(HEADINGS)}</h1>'
            )
        return (
            f'{pad}<h2 class="text-2xl sm:text-3xl font-bold tracking-tight '
            f'text-slate-900{centre}">{page.take(HEADINGS)}</h2>'
        )
    return (
        f'{pad}<p class="text-slate-600 leading-relaxed max-w-2xl{centre}">'
        f"{page.take(BODY)}</p>"
    )


def _emit_image(page: _Page, pad: str, classes: str = "w-full") -> str:
    seed = page.take(IMAGE_SEEDS)
    return (
        f'{pad}<img src="{_photo(seed, 1200, 800)}" alt="Photo: {seed}" '
        f'class="{classes} rounded-xl object-cover shadow-sm" />'
    )


def _emit_avatar(page: _Page, pad: str) -> str:
    return (
        f'{pad}<img src="{_photo(page.take(AVATAR_SEEDS), 96, 96)}" alt="Portrait" '
        f'class="w-12 h-12 rounded-full object-cover border border-slate-200" />'
    )


# -- cards -------------------------------------------------------------------
def _stacked(elements: List[Element]) -> bool:
    """One per row, top to bottom: a column of fields rather than a row."""
    return len(group_rows(elements)) == len(elements)


def _emit_form(card: Element, page: _Page, pad: str) -> str:
    """A box holding a stack of fields is a form.

    Shape cannot tell a wide button from a field, but position can: with three
    or more stacked fields the last one is the thing you press. Without that
    rule a sign-in form came out as three text boxes and nothing to submit.
    """
    inputs = sorted((c for c in card.children if c.kind == "input"), key=lambda e: e.y)
    submit: Optional[Element] = inputs.pop() if len(inputs) >= 3 else None
    lines = [c for c in card.children if c.kind in ("text", "heading")]
    buttons = sorted((c for c in card.children if c.kind == "button"), key=lambda e: (e.y, e.x))

    out = [f'{pad}  <h3 class="text-xl font-bold text-slate-900 text-center">Welcome back</h3>']
    if len(lines) > 1:
        out.append(f'{pad}  <p class="text-sm text-slate-500 text-center">Sign in to pick up where you left off.</p>')
    for index, _ in enumerate(inputs):
        label = FIELD_LABELS[index % len(FIELD_LABELS)]
        kind = FIELD_TYPES[index % len(FIELD_TYPES)]
        out.append(
            f'{pad}  <label class="flex flex-col gap-1.5 text-sm font-medium text-slate-700">{label}\n'
            f'{pad}    <input type="{kind}" placeholder="{label}" class="{FIELD}" />\n'
            f"{pad}  </label>"
        )
    if submit is not None or not buttons:
        out.append(f'{pad}  <button class="w-full {PRIMARY}">Sign in</button>')
    if buttons:
        cells = "\n".join(
            f'{pad}    <button class="flex-1 {SECONDARY}">{name}</button>'
            for name in ["Google", "GitHub", "Apple"][: len(buttons)]
        )
        out.append(f'{pad}  <div class="flex gap-3">\n{cells}\n{pad}  </div>')
    return (
        f'{pad}<div class="w-full max-w-md mx-auto rounded-2xl border border-slate-200 bg-white '
        f'p-8 shadow-sm flex flex-col gap-4">\n' + "\n".join(out) + f"\n{pad}</div>"
    )


def _emit_card(card: Element, page: _Page, pad: str) -> str:
    children = sorted(card.children, key=lambda e: (e.y, e.x))
    inputs = [c for c in children if c.kind == "input"]
    if len(inputs) >= 2 and _stacked(inputs):
        return _emit_form(card, page, pad)

    lines = [c for c in children if c.kind in ("text", "heading")]
    buttons = [c for c in children if c.kind == "button"]
    # Several short lines above a button is a plan: a name, a price, a list.
    is_plan = len(lines) >= 4 and bool(buttons)

    out = []
    for child in children:
        if child.kind == "image":
            out.append(_emit_image(page, pad + "  ", "w-full h-40"))
        elif child.kind == "avatar":
            out.append(_emit_avatar(page, pad + "  "))

    if is_plan:
        out.append(f'{pad}  <h3 class="font-semibold text-slate-900">{page.take(PLAN_NAMES)}</h3>')
        out.append(
            f'{pad}  <p class="text-4xl font-extrabold tracking-tight text-slate-900">'
            f'{page.take(PLAN_PRICES)}<span class="text-sm font-medium text-slate-500"> / month</span></p>'
        )
        features = "\n".join(
            f'{pad}    <li class="flex items-start gap-2">{CHECK}<span>{page.take(FEATURES)}</span></li>'
            for _ in lines[2:]
        )
        out.append(f'{pad}  <ul class="flex flex-col gap-2 text-sm text-slate-600">\n{features}\n{pad}  </ul>')
    else:
        out.append(f'{pad}  <h3 class="font-bold text-slate-900">{page.take(CARD_TITLES)}</h3>')
        out.append(f'{pad}  <p class="text-sm text-slate-600 leading-relaxed">{page.take(CARD_BODY)}</p>')
        if len(lines) > 3:
            extra = "\n".join(
                f'{pad}    <li class="flex items-start gap-2">{CHECK}<span>{page.take(FEATURES)}</span></li>'
                for _ in lines[3:]
            )
            out.append(f'{pad}  <ul class="flex flex-col gap-2 text-sm text-slate-600">\n{extra}\n{pad}  </ul>')

    for child in children:
        if child.kind == "card":
            out.append(_emit_card(child, page, pad + "  "))
        elif child.kind == "input":
            out.append(f'{pad}  <input type="text" placeholder="Type here" class="{FIELD}" />')

    if buttons:
        label = "Choose plan" if is_plan else page.take(PRIMARY_LABELS)
        out.append(f'{pad}  <button class="mt-auto w-full {PRIMARY}">{label}</button>')
    else:
        # Every card ends on something to click, so it reads as finished.
        out.append(
            f'{pad}  <a href="#" class="mt-auto pt-2 text-sm font-semibold text-slate-900 '
            f'hover:underline">{page.take(CARD_LINKS)} &rarr;</a>'
        )
    return (
        f'{pad}<div class="rounded-2xl border border-slate-200 bg-white p-6 '
        f'shadow-sm flex flex-col gap-3">\n' + "\n".join(out) + f"\n{pad}</div>"
    )


# -- layout ------------------------------------------------------------------
def _find_side_block(children: List[Element]):
    """A tall picture or card with a stack of things beside it.

    Returns (block, stack) or None. Reading row by row cannot express this: the
    tall element shares a "row" with every line next to it, so it would be
    emitted after the first of them and the rest would wrap underneath.
    """
    best = None
    for block in children:
        if block.kind not in ("image", "card"):
            continue
        stack = [
            other for other in children
            if other is not block
            and block.y - 0.25 * block.h <= other.y + other.h / 2 <= block.y + 1.25 * block.h
            and (other.x + other.w <= block.x or other.x >= block.x + block.w)
        ]
        same_side = all(o.x < block.x for o in stack) or all(o.x > block.x for o in stack)
        # Shorter things only: three cards in a row are a grid, not a stack.
        if len(stack) >= 2 and same_side and all(o.h < 0.6 * block.h for o in stack):
            if best is None or block.area > best[0].area:
                best = (block, stack)
    return best


def _emit_row(row: List[Element], page: _Page, left: int, width: int, depth: int) -> str:
    pad = "  " * (depth + 1)
    if len(row) == 1:
        return _emit_one(row[0], page, left, width, depth)

    if all(e.kind == "card" for e in row):
        cells = "\n".join(_emit_card(e, page, pad + "  ") for e in row)
        return (
            f'{pad}<div class="grid grid-cols-1 md:grid-cols-{min(len(row), 4)} '
            f'gap-6 w-full">\n{cells}\n{pad}</div>'
        )

    cells = []
    primary_used = False
    for element in row:
        if element.kind == "button":
            label = page.take(SECONDARY_LABELS if primary_used else PRIMARY_LABELS)
            style = SECONDARY if primary_used else PRIMARY
            if any(e.kind == "input" for e in row):
                label = "Subscribe"
            cells.append(f'{pad}  <button class="{style}">{label}</button>')
            primary_used = True
        elif element.kind == "input":
            cells.append(
                f'{pad}  <input type="email" placeholder="you@example.com" '
                f'class="flex-1 min-w-0 {FIELD}" />'
            )
        else:
            cells.append(_emit_one(element, page, left, width, depth + 1))
    centre = " justify-center" if _centred(_bounds(row), left, width) else ""
    return (
        f'{pad}<div class="flex flex-wrap items-center gap-4{centre}">\n'
        + "\n".join(cells) + f"\n{pad}</div>"
    )


def _bounds(elements: List[Element]) -> Element:
    x0 = min(e.x for e in elements)
    y0 = min(e.y for e in elements)
    x1 = max(e.x + e.w for e in elements)
    y1 = max(e.y + e.h for e in elements)
    return Element("group", x0, y0, x1 - x0, y1 - y0)


def _emit_one(element: Element, page: _Page, left: int, width: int, depth: int) -> str:
    pad = "  " * (depth + 1)
    if element.kind in ("text", "heading"):
        return _emit_text(element, page, left, width, pad)
    if element.kind == "image":
        centre = " mx-auto" if _centred(element, left, width) else ""
        return _emit_image(page, pad, _width_class(element, width) + centre)
    if element.kind == "avatar":
        return _emit_avatar(page, pad)
    if element.kind == "button":
        # self-start: in a column a button would otherwise stretch full width.
        align = " mx-auto" if _centred(element, left, width) else " self-start"
        return f'{pad}<button class="{PRIMARY}{align}">{page.take(PRIMARY_LABELS)}</button>'
    if element.kind == "input":
        return (
            f'{pad}<input type="email" placeholder="you@example.com" '
            f'class="{FIELD} max-w-xl" />'
        )
    if element.kind == "nav":
        return _emit_nav()

    card = _emit_card(element, page, pad)
    if _centred(element, left, width) and "max-w-md" not in card:
        return f'{pad}<div class="{_width_class(element, width)} mx-auto">\n{card}\n{pad}</div>'
    return card


def _emit_block(children: List[Element], page: _Page, left: int, width: int, depth: int) -> str:
    """Emit siblings top to bottom, pulling out side-by-side arrangements first."""
    if not children:
        return ""
    pad = "  " * (depth + 1)

    found = _find_side_block(children)
    if found:
        block, stack = found
        top = min(e.y for e in stack + [block])
        bottom = max(e.y + e.h for e in stack + [block])
        used = {id(e) for e in stack + [block]}
        above = [e for e in children if id(e) not in used and e.y + e.h / 2 < top]
        below = [e for e in children if id(e) not in used and e.y + e.h / 2 >= top]
        stack_bounds = _bounds(stack)
        stack_html = _emit_block(stack, page, stack_bounds.x, stack_bounds.w, depth + 2)
        block_html = _emit_one(block, page, block.x, block.w, depth + 1)
        columns = [
            f'{pad}  <div class="flex flex-col gap-5">\n{stack_html}\n{pad}  </div>',
            block_html,
        ]
        if block.x < stack_bounds.x:
            columns.reverse()
        split = (
            f'{pad}<div class="grid grid-cols-1 md:grid-cols-2 gap-10 items-center">\n'
            + "\n".join(columns) + f"\n{pad}</div>"
        )
        parts = [_emit_block(above, page, left, width, depth), split,
                 _emit_block(below, page, left, width, depth)]
        return "\n".join(p for p in parts if p.strip())

    return "\n".join(
        _emit_row(row, page, left, width, depth) for row in group_rows(children)
    )


def emit_html(roots: List[Element], width: int) -> str:
    """Element tree in, a bare Tailwind component out."""
    page = _Page()
    body = [e for e in roots if e.kind != "nav"]

    # A page's first line is its title, whatever weight it was drawn in.
    if not any(e.kind == "heading" for e in body):
        first_line = next((e for e in sorted(body, key=lambda e: (e.y, e.x)) if e.kind == "text"), None)
        if first_line is not None:
            first_line.kind = "heading"

    parts = [_emit_nav()] if len(body) != len(roots) else []
    inner = _emit_block(body, page, 0, width, 1)
    if "/1200/800" not in inner:
        # No image box was drawn (avatars do not count). A page always carries
        # a picture, so it leads with a banner rather than text and boxes only.
        banner = (
            f'    <img src="{_photo(page.take(IMAGE_SEEDS), 1600, 600)}" alt="Banner photo" '
            'class="w-full h-64 rounded-2xl object-cover shadow-sm" />'
        )
        inner = f"{banner}\n{inner}" if inner.strip() else banner
    parts.append(
        '  <main class="max-w-6xl mx-auto px-6 py-14 flex flex-col gap-10">\n'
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


# -- the same reading of the layout, as words --------------------------------
def _name(element: Element) -> str:
    """One element as a phrase a language model can act on."""
    if element.kind != "card":
        return {
            "nav": "navigation bar", "heading": "heading", "text": "line of text",
            "button": "button", "input": "input field", "image": "image", "avatar": "avatar",
        }[element.kind]

    children = element.children
    count = lambda kind: sum(1 for c in children if c.kind == kind)  # noqa: E731
    lines = count("text") + count("heading")
    inputs = [c for c in children if c.kind == "input"]
    if len(inputs) >= 2 and _stacked(inputs):
        fields = len(inputs) - 1 if len(inputs) >= 3 else len(inputs)
        extra = f", then a row of {count('button')} smaller buttons" if count("button") else ""
        return (
            f"a form in a centred card: a title, {fields} labelled input fields, "
            f"a full-width submit button{extra}"
        )
    if lines >= 4 and count("button"):
        return f"a pricing plan card: plan name, price, {lines - 2} feature lines, a button"
    parts = []
    for kind, label in (("image", "image"), ("avatar", "avatar"), ("button", "button"),
                        ("input", "input field")):
        if count(kind):
            parts.append(label if count(kind) == 1 else f"{count(kind)} {label}s")
    if lines:
        rest = lines - 1
        parts.append(
            "a title" if rest == 0
            else f"a title and {rest} line{'s' if rest > 1 else ''} of text"
        )
    return "a card containing " + ", ".join(parts) if parts else "an empty card"


def _summarise(names: List[str]) -> str:
    """Collapse runs: three 'line of text' in a row become '3 lines of text'."""
    out, index = [], 0
    while index < len(names):
        run = 1
        while index + run < len(names) and names[index + run] == names[index]:
            run += 1
        name = names[index]
        if run == 1:
            out.append(name)
        elif name == "line of text":
            out.append(f"{run} lines of text")
        else:
            out.append(f"{run} {name}s")
        index += run
    return ", ".join(out)


def _outline_block(children: List[Element]) -> List[str]:
    if not children:
        return []
    found = _find_side_block(children)
    if found:
        block, stack = found
        top = min(e.y for e in stack + [block])
        used = {id(e) for e in stack + [block]}
        above = [e for e in children if id(e) not in used and e.y + e.h / 2 < top]
        below = [e for e in children if id(e) not in used and e.y + e.h / 2 >= top]
        stack_text = _summarise([_name(e) for e in sorted(stack, key=lambda e: (e.y, e.x))])
        sides = [f"left: {stack_text}", f"right: {_name(block)}"]
        if block.x < _bounds(stack).x:
            sides = [f"left: {_name(block)}", f"right: {stack_text}"]
        return (
            _outline_block(above)
            + [f"two equal columns side by side (grid md:grid-cols-2 gap-10 items-center) - "
               f"{sides[0]}; {sides[1]}"]
            + _outline_block(below)
        )

    lines = []
    for row in group_rows(children):
        if len(row) == 1:
            lines.append(_name(row[0]))
        elif all(e.kind == "card" for e in row):
            names = {_name(e) for e in row}
            each = f", each {names.pop()}" if len(names) == 1 else ""
            lines.append(f"a row of {len(row)} cards in a grid{each}")
        else:
            lines.append("one row: " + _summarise([_name(e) for e in row]))
    # consecutive single lines of text read better merged
    merged = []
    for line in lines:
        if merged and merged[-1][0] in ("line of text", "heading") and merged[-1][0] == line:
            merged[-1][1] += 1
        else:
            merged.append([line, 1])
    return [
        name if count == 1 else (f"{count} lines of text" if name == "line of text" else f"{count} {name}s")
        for name, count in merged
    ]


def describe_layout(roots: List[Element]) -> str:
    """The detected layout as a numbered outline, top to bottom.

    Given to the local vision model alongside the image. It reads small
    structure poorly, and the detector has already measured it.
    """
    body = [e for e in roots if e.kind != "nav"]
    lines = (["navigation bar"] if len(body) != len(roots) else []) + _outline_block(body)
    return "\n".join(f"{i}. {line}" for i, line in enumerate(lines, 1))
