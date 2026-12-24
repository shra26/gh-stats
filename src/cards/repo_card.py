"""
repo_card.py -- Renders the Repository (pin) SVG card.

Import convention: deployment root is src/; siblings imported without src. prefix.
"""

from __future__ import annotations

from cards.base_card import Card
from common.colors import get_card_colors
from common.icons import ICONS
from common.render_utils import encode_html, k_formatter, wrap_text_multiline, clamp

# ---------------------------------------------------------------------------
# Layout (px). The card wrapper already indents the body by its 25px padding_x.
# Every y below is a text baseline, measured from the top of the card.
# ---------------------------------------------------------------------------

_CARD_WIDTH = 400
_ICON_SIZE = 16
_PAD_TOP = 25            # top edge of the title row
_TITLE_BASELINE = 12.5   # 13px title text level with the 16px icon drawn from 0
_DESC_FIRST = 45         # baseline of the first description line
_DESC_STEP = 18          # distance between description lines
_DESC_CHARS = 52         # 12px text in 350px of usable width
_FOOTER_GAP = 30         # last text baseline to footer baseline
_PAD_BOTTOM = 22         # footer baseline to bottom edge
_BODY_WIDTH = _CARD_WIDTH - 2 * 25  # inside the card's 25px side padding
_TITLE_CHAR_W = 8        # rough width of one 14px bold title character


def _lang_dot(color: str | None) -> str:
    c = color if color else "#858585"
    return f'<circle cx="6" cy="-4" r="6" fill="{c}"/>'


def _icon_text(icon_svg: str, label: str, text_color: str, x: float = 0) -> str:
    """Render an inline icon followed by a text label, both centred on baseline -4."""
    return (
        f'<g transform="translate({x:.1f}, 0)">'
        f'<svg x="0" y="-12" width="{_ICON_SIZE}" height="{_ICON_SIZE}" '
        f'viewBox="0 0 16 16" fill="{text_color}">'
        f'{icon_svg}'
        f'</svg>'
        f'<text x="{_ICON_SIZE + 5}" y="0" fill="{text_color}" '
        f'font-size="12" font-family="Segoe UI,Ubuntu,sans-serif">'
        f'{encode_html(label)}'
        f'</text>'
        f'</g>'
    )


# ---------------------------------------------------------------------------
# Public render function
# ---------------------------------------------------------------------------

def render_repo_card(repo: dict, options: dict | None = None) -> str:
    """
    Render a Repository card SVG.

    Parameters
    ----------
    repo:
        Dict with keys: name, nameWithOwner, description,
        primaryLanguage ({color, name} or None), starCount, forkCount,
        isArchived, isTemplate.
    options:
        Raw query-param dict.

    Returns
    -------
    str
        Complete SVG markup.
    """
    opts: dict = options or {}

    hide_border: bool = str(opts.get("hide_border", "false")).lower() == "true"
    show_owner: bool = str(opts.get("show_owner", "false")).lower() == "true"
    try:
        border_radius = float(opts.get("border_radius", 4.5))
    except (TypeError, ValueError):
        border_radius = 4.5
    try:
        desc_lines = clamp(int(opts.get("description_lines_count", 2)), 1, 3)
    except (TypeError, ValueError):
        desc_lines = 2

    colors = get_card_colors(
        title_color=opts.get("title_color"),
        icon_color=opts.get("icon_color"),
        text_color=opts.get("text_color"),
        bg_color=opts.get("bg_color"),
        border_color=opts.get("border_color"),
        theme=opts.get("theme"),
    )
    text_color = colors["textColor"]
    icon_color = colors["iconColor"]
    title_color = colors["titleColor"]

    # Title
    repo_name: str = repo.get("name", "")
    name_with_owner: str = repo.get("nameWithOwner", "")
    if show_owner and name_with_owner:
        title = name_with_owner
    else:
        title = repo_name

    # Badges
    badges: list[str] = []
    if repo.get("isArchived"):
        badges.append("Archived")
    if repo.get("isTemplate"):
        badges.append("Template")

    # Fit the title and badges inside the card: badge widths are known, so
    # shorten the title (with an ellipsis) to the room that is left.
    badge_widths = [len(b) * 6 + 12 for b in badges]
    badges_room = sum(w + 6 for w in badge_widths) + (8 if badges else 0)
    title_room = _BODY_WIDTH - (_ICON_SIZE + 8) - badges_room
    max_title_chars = max(title_room // _TITLE_CHAR_W, 4)
    if len(title) > max_title_chars:
        title = title[: max_title_chars - 1].rstrip() + "\u2026"

    # Description
    raw_desc: str = repo.get("description") or ""
    desc_lines_list = wrap_text_multiline(raw_desc, width=_DESC_CHARS, max_lines=desc_lines) if raw_desc else []

    # Primary language
    primary_lang: dict | None = repo.get("primaryLanguage")
    lang_name: str = primary_lang.get("name", "") if primary_lang else ""
    lang_color: str | None = primary_lang.get("color") if primary_lang else None

    star_count: int = repo.get("starCount", 0)
    fork_count: int = repo.get("forkCount", 0)

    # ---------- Build body SVG ----------
    parts: list[str] = []

    # Title row: repo icon + name
    repo_icon_svg = ICONS.get("repos", "")
    parts.append(
        f'<svg x="0" y="0" width="{_ICON_SIZE}" height="{_ICON_SIZE}" '
        f'viewBox="0 0 16 16" fill="{icon_color}">'
        f'{repo_icon_svg}'
        f'</svg>'
        f'<text x="{_ICON_SIZE + 8}" y="{_TITLE_BASELINE}" fill="{title_color}" '
        f'font-size="14" font-weight="600" font-family="Segoe UI,Ubuntu,sans-serif">'
        f'{encode_html(title)}'
        f'</text>'
    )

    # Badges (Archived / Template), after the name
    badge_x = _ICON_SIZE + 8 + len(title) * _TITLE_CHAR_W + 8
    for badge, badge_w in zip(badges, badge_widths):
        parts.append(
            f'<g transform="translate({badge_x:.0f}, 0)">'
            f'<rect x="0" y="0" rx="8" ry="8" width="{badge_w}" height="16" '
            f'fill="none" stroke="{text_color}" stroke-opacity="0.5" stroke-width="1"/>'
            f'<text x="{badge_w / 2:.1f}" y="11.5" text-anchor="middle" fill="{text_color}" '
            f'font-size="10" font-family="Segoe UI,Ubuntu,sans-serif">{encode_html(badge)}</text>'
            f'</g>'
        )
        badge_x += badge_w + 6

    # Description lines
    last_baseline = None
    for i, line in enumerate(desc_lines_list):
        last_baseline = _DESC_FIRST + i * _DESC_STEP
        parts.append(
            f'<text x="0" y="{last_baseline}" fill="{text_color}" font-size="12" '
            f'font-family="Segoe UI,Ubuntu,sans-serif">{encode_html(line)}</text>'
        )

    # Footer: language, stars, forks
    # Without a description the footer takes the first description line's place.
    footer_y = _DESC_FIRST if last_baseline is None else last_baseline + _FOOTER_GAP
    footer_parts: list[str] = []
    footer_x = 0.0

    if lang_name:
        footer_parts.append(
            f'<g transform="translate({footer_x:.1f}, 0)">'
            f'{_lang_dot(lang_color)}'
            f'<text x="18" y="0" fill="{text_color}" font-size="12" '
            f'font-family="Segoe UI,Ubuntu,sans-serif">{encode_html(lang_name)}</text>'
            f'</g>'
        )
        footer_x += 18 + len(lang_name) * 7 + 20

    star_label = k_formatter(star_count)
    footer_parts.append(_icon_text(ICONS.get("star", ""), star_label, text_color, x=footer_x))
    footer_x += _ICON_SIZE + 5 + len(star_label) * 7 + 20

    fork_label = k_formatter(fork_count)
    footer_parts.append(_icon_text(ICONS.get("fork", ""), fork_label, text_color, x=footer_x))

    parts.append(
        f'<g transform="translate(0, {footer_y})">'
        + "".join(footer_parts)
        + "</g>"
    )

    card = Card(
        width=_CARD_WIDTH,
        height=0,
        border_radius=border_radius,
        colors=colors,
        custom_title=None,
        default_title=title,
    )
    # The repo card draws its own title inside the body, so hide the card title.
    # Set the height afterwards: hiding the title would otherwise trim 30px off it.
    card.set_hide_title(True)
    card.height = _PAD_TOP + footer_y + _PAD_BOTTOM
    if hide_border:
        card.set_hide_border(True)

    body = f'<g transform="translate(0, {_PAD_TOP})">{"".join(parts)}</g>'
    return card.render(body)
