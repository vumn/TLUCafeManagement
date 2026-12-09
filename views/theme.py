import customtkinter as ctk
from PIL import Image, ImageDraw

# ==================== COLOR PALETTE (Light, Dark) ====================
ACCENT = ("#1F6FC9", "#3B82F6")
ACCENT_HOVER = ("#1859A3", "#2563EB")

BG_MAIN = ("#F4F8FD", "#0F172A")
BG_SIDEBAR = ("#E6F1FC", "#162032")
BG_SURFACE = ("#FFFFFF", "#1E293B")
BG_SUBTLE = ("#F4F8FD", "#162032")
BG_THUMB = ("#E6F1FC", "#273549")
BG_SELECTED_ROW = ("#E6F1FC", "#253958")
BG_HOVER_LIGHT = ("#DCEBFB", "#273549")

TEXT_PRIMARY = ("#12304F", "#F1F5F9")
TEXT_MUTED = ("#4F6580", "#94A3B8")
TEXT_PRICE = ("#1F6FC9", "#60A5FA")

BORDER_CARD = ("#D3E6FA", "#334155")
BORDER_BUTTON = ("#BBD7F5", "#334155")
BORDER_INPUT = ("#5C93D1", "#475569")
BORDER_ROW = ("#E6F1FC", "#273549")

GREEN_BTN = ("#17803F", "#16A34A")
GREEN_BTN_HOVER = ("#126632", "#15803D")

DANGER_TEXT = ("#C62F2F", "#F87171")
DANGER_BORDER = ("#C62F2F", "#EF4444")
DANGER_HOVER = ("#FBE3E3", "#3B1C1C")

# Badge palettes: (bg_color, text_color, border_color_or_None)
BADGE_STYLES = {
    "success": (("#DDF3E4", "#143D28"), ("#14663A", "#6EE7B7"), None),
    "warning": (("#FFF1CC", "#423006"), ("#6B4A00", "#FCD34D"), None),
    "danger": (("#FBE3E3", "#451A1A"), ("#9B1F1F", "#FCA5A5"), None),
    "out_of_stock": (("#FFFFFF", "#1E293B"), ("#C62F2F", "#F87171"), ("#C62F2F", "#F87171")),
    "admin": (("#DCEBFB", "#1E3A5F"), ("#124A8E", "#93C5FD"), None),
    "staff": (("#F4F8FD", "#162032"), ("#12304F", "#E2E8F0"), ("#BBD7F5", "#475569")),
}

FONT_FAMILY = "Segoe UI"


def get_font(size: int = 14, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def format_vnd(amount: int | float, with_suffix: bool = True) -> str:
    val = int(round(amount))
    formatted = f"{val:,}".replace(",", ".")
    return f"{formatted}đ" if with_suffix else formatted


def parse_vnd(text: str) -> int | None:
    cleaned = text.strip().replace(".", "").replace(",", "").replace("đ", "").replace(" ", "")
    if not cleaned:
        return None
    if not cleaned.isdigit():
        return None
    return int(cleaned)


def create_badge(parent, text: str, variant: str = "success") -> ctk.CTkFrame:
    bg, fg, border = BADGE_STYLES.get(variant, BADGE_STYLES["success"])
    frame = ctk.CTkFrame(
        parent,
        fg_color=bg,
        corner_radius=12,
        border_width=1 if border else 0,
        border_color=border if border else bg,
    )
    lbl = ctk.CTkLabel(
        frame,
        text=text,
        font=get_font(12, "bold"),
        text_color=fg,
    )
    lbl.pack(padx=10, pady=2)
    return frame


# ==================== VECTOR-LIKE ICON RENDERING ====================
_ICON_CACHE: dict = {}


def _draw_icon_pil(name: str, px_size: int, color_hex: str) -> Image.Image:
    scale = 4
    S = px_size * scale
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    w = max(2, int(round(S * 0.085)))

    def p(x, y):
        return (x * S / 24.0, y * S / 24.0)

    if name == "utensils":
        # Fork (left) + Knife (right) matching the SVG in HTML
        draw.line([p(4, 3), p(4, 8.5)], fill=color_hex, width=w)
        draw.line([p(6.5, 3), p(6.5, 8.5)], fill=color_hex, width=w)
        draw.line([p(9, 3), p(9, 8.5)], fill=color_hex, width=w)
        draw.arc([p(4, 6), p(9, 11)], start=0, end=180, fill=color_hex, width=w)
        draw.line([p(6.5, 11), p(6.5, 21)], fill=color_hex, width=w)
        # Knife
        draw.arc([p(14, 3), p(20, 16)], start=90, end=270, fill=color_hex, width=w)
        draw.line([p(14, 10), p(17.5, 10)], fill=color_hex, width=w)
        draw.line([p(17.5, 3), p(17.5, 21)], fill=color_hex, width=w)

    elif name == "cart":
        draw.line([p(2, 4), p(5, 4), p(7.6, 15.5), p(17.5, 15.5), p(20, 7), p(6, 7)], fill=color_hex, width=w, joint="curve")
        for cx in (9, 17):
            r = 1.6 * S / 24.0
            cxp, cyp = p(cx, 19.5)
            draw.ellipse([cxp - r, cyp - r, cxp + r, cyp + r], outline=color_hex, width=w)

    elif name == "orders":
        draw.rounded_rectangle([p(5, 4), p(19, 21)], radius=2 * S / 24.0, outline=color_hex, width=w)
        draw.line([p(9, 4), p(9, 2.8), p(15, 2.8), p(15, 4)], fill=color_hex, width=w)
        draw.line([p(9, 10), p(15, 10)], fill=color_hex, width=w)
        draw.line([p(9, 14.5), p(15, 14.5)], fill=color_hex, width=w)

    elif name == "users":
        r = 3.3 * S / 24.0
        cx, cy = p(9, 8)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color_hex, width=w)
        draw.arc([p(2.5, 14), p(15.5, 25)], start=180, end=360, fill=color_hex, width=w)
        draw.arc([p(13, 4.7), p(19.5, 11.3)], start=270, end=90, fill=color_hex, width=w)
        draw.arc([p(14, 14.2), p(21.5, 25)], start=250, end=360, fill=color_hex, width=w)

    elif name == "chart":
        draw.line([p(3, 20), p(21, 20)], fill=color_hex, width=w)
        draw.line([p(6, 20), p(6, 11)], fill=color_hex, width=int(w * 1.3))
        draw.line([p(12, 20), p(12, 4.5)], fill=color_hex, width=int(w * 1.3))
        draw.line([p(18, 20), p(18, 13)], fill=color_hex, width=int(w * 1.3))

    elif name == "search":
        r = 6.5 * S / 24.0
        cx, cy = p(10.5, 10.5)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color_hex, width=w)
        draw.line([p(15.5, 15.5), p(20, 20)], fill=color_hex, width=w)

    elif name == "plus":
        draw.line([p(12, 5), p(12, 19)], fill=color_hex, width=int(w * 1.15))
        draw.line([p(5, 12), p(19, 12)], fill=color_hex, width=int(w * 1.15))

    elif name == "refresh":
        draw.arc([p(4, 4), p(20, 20)], start=200, end=340, fill=color_hex, width=w)
        draw.line([p(4, 4), p(4, 9), p(9, 9)], fill=color_hex, width=w)
        draw.arc([p(4, 4), p(20, 20)], start=20, end=160, fill=color_hex, width=w)
        draw.line([p(20, 20), p(20, 15), p(15, 15)], fill=color_hex, width=w)

    elif name == "download":
        draw.line([p(12, 4), p(12, 15)], fill=color_hex, width=w)
        draw.line([p(7.5, 11), p(12, 15.5), p(16.5, 11)], fill=color_hex, width=w)
        draw.line([p(4, 20), p(20, 20)], fill=color_hex, width=w)

    elif name == "moon":
        draw.arc([p(4, 4), p(20, 20)], start=45, end=235, fill=color_hex, width=w)
        draw.arc([p(8.5, 2.5), p(22, 16)], start=110, end=260, fill=color_hex, width=w)

    return img.resize((px_size, px_size), Image.Resampling.LANCZOS)


def get_icon(name: str, size: int = 20, light_color: str = "#12304F", dark_color: str = "#F1F5F9") -> ctk.CTkImage:
    key = (name, size, light_color, dark_color)
    if key not in _ICON_CACHE:
        img_l = _draw_icon_pil(name, size * 2, light_color)
        img_d = _draw_icon_pil(name, size * 2, dark_color)
        _ICON_CACHE[key] = ctk.CTkImage(light_image=img_l, dark_image=img_d, size=(size, size))
    return _ICON_CACHE[key]


