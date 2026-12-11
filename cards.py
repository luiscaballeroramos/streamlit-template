"""Image surfaces with native, independently focusable Streamlit controls."""

import html
import re
from collections.abc import Callable
from typing import Literal
from urllib.parse import urlsplit

import streamlit as st

def render_image_card(
    *,
    key: str,
    title: str,
    image_url: str | None,
    action: Callable[[], None],
    corner: Callable[[], None] | None = None,
    footer: Callable[[], None] | None = None,
    fit: Literal["cover", "contain"] = "cover",
    blur: int = 0,
) -> None:
    if not re.fullmatch(r"[a-z][a-z0-9-]*", key) or fit not in ("cover", "contain"):
        raise ValueError("Clave de tarjeta o ajuste de imagen no valido.")
    if type(blur) is not int or not 0 <= blur <= 20:
        raise ValueError("El desenfoque debe estar entre 0 y 20 pixeles.")
    if not callable(action) or any(
        callback is not None and not callable(callback) for callback in (corner, footer)
    ):
        raise ValueError("Las zonas de la tarjeta necesitan funciones de renderizado.")
    if image_url is not None:
        parts = urlsplit(image_url)
        if (
            parts.scheme not in ("http", "https") or not parts.hostname
            or parts.username is not None or parts.password is not None
            or re.search(r"""[\s"'\\<>()]""", image_url)
        ):
            raise ValueError("La imagen debe ser una URL HTTP(S) sin caracteres especiales.")
    root = f".st-key-{key}"
    st.html(f"""
    <style>
    [data-testid="stLayoutWrapper"]:has(> {root}) {{
        flex: 1 1 0; height: 100%; min-height: 100px;
    }}
    {root} {{
        position: relative; height: 100%; min-height: 100px; overflow: hidden;
        isolation: isolate; background: #18212b; color: white; gap: 0;
        border: 1px solid #d5d9de; border-radius: 0;
    }}
    {root}::before {{
        content: ""; position: absolute; inset: 0; z-index: -1;
        background: {"url('" + image_url + "')" if image_url else "none"} center / {fit} no-repeat;
        filter: blur({blur}px); pointer-events: none;
    }}
    {root} .image-card-title {{
        position: absolute; inset: 0 0 auto; height: 48px; margin: 0;
        padding: 12px 8px 12px {"60px" if corner else "8px"};
        background: #0008; text-align: center; color: white;
        font-size: 16px; font-weight: 800; white-space: nowrap;
        overflow: hidden; text-overflow: ellipsis;
    }}
    {root} > [data-testid="stLayoutWrapper"]:has(> .st-key-{key}-action) {{
        position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
        width: auto; z-index: 1;
    }}
    {root} > [data-testid="stLayoutWrapper"]:has(> .st-key-{key}-corner) {{
        position: absolute; top: 0; left: 0; width: 56px; z-index: 2;
    }}
    {root} > [data-testid="stLayoutWrapper"]:has(> .st-key-{key}-footer) {{
        position: absolute; bottom: 0; left: 0; right: 0; width: 100%;
        background: #000b; padding: 0 4px; z-index: 1;
    }}
    {root} button {{
        color: white; background: linear-gradient(155deg, #303030, #080808);
        border: 1px solid #ddd; box-shadow: 0 3px 8px #0008;
    }}
    .st-key-{key}-action button {{ width: 86px; height: 86px; border-radius: 50%; }}
    .st-key-{key}-action button p {{ font-size: 34px; font-weight: 900; }}
    .st-key-{key}-corner button {{ width: 54px; height: 48px; border-radius: 8px; }}
    .st-key-{key}-corner button p {{ font-size: 26px; }}
    .st-key-{key}-corner button[kind="primary"] {{
        color: #111; background: white;
    }}
    {root} button:focus-visible {{ outline: 3px solid #fff; outline-offset: -5px; }}
    </style>
    """)
    with st.container(key=key):
        st.html(f'<div class="image-card-title" title="{html.escape(title, quote=True)}">'
                f'{html.escape(title)}</div>')
        with st.container(key=f"{key}-action"):
            action()
        if corner is not None:
            with st.container(key=f"{key}-corner"):
                corner()
        if footer is not None:
            with st.container(key=f"{key}-footer"):
                footer()
