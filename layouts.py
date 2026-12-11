"""Two explicit CSS grids around native Streamlit containers."""

import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Literal

import streamlit as st


def _name(value: str) -> bool:
    return bool(re.fullmatch(r"[a-z][a-z0-9-]*", value)) and value != "none"


@dataclass(frozen=True)
class Layout:
    areas: tuple[tuple[str, ...], ...]
    columns: tuple[float, ...]
    rows: tuple[float, ...]
    min_height: int = 180

    def __post_init__(self) -> None:
        if not self.areas or not self.columns or len(self.areas) != len(self.rows):
            raise ValueError("Define una matriz y un peso por fila y columna.")
        if any(len(row) != len(self.columns) for row in self.areas):
            raise ValueError("Todas las filas deben tener el mismo numero de columnas.")
        if any(not math.isfinite(weight) or weight <= 0 for weight in (*self.columns, *self.rows)):
            raise ValueError("Los pesos deben ser positivos y finitos.")
        if type(self.min_height) is not int or self.min_height < 0:
            raise ValueError("La altura minima debe ser un entero no negativo.")
        for name in self.names:
            if not _name(name):
                raise ValueError("Las zonas deben usar letras minusculas, numeros y guiones.")
            cells = [(r, c) for r, row in enumerate(self.areas) for c, area in enumerate(row) if area == name]
            row_ids, col_ids = zip(*cells)
            if len(cells) != (max(row_ids) - min(row_ids) + 1) * (max(col_ids) - min(col_ids) + 1):
                raise ValueError(f"La zona {name} debe formar un rectangulo.")

    @property
    def names(self) -> set[str]:
        return {name for row in self.areas for name in row}

    def css(self, screen: bool) -> str:
        columns = " ".join(f"minmax(0, {weight:g}fr)" for weight in self.columns)
        rows = " ".join(f"minmax(0, {weight:g}fr)" if screen else "auto" for weight in self.rows)
        areas = " ".join(f'"{" ".join(row)}"' for row in self.areas)
        return (
            f"grid-template-columns: {columns}; grid-template-rows: {rows}; "
            f"grid-template-areas: {areas}; min-height: {self.min_height}px;"
        )


@dataclass(frozen=True)
class LayoutStyle:
    gap: int = 12
    padding: int = 16
    radius: int = 12
    border_width: int = 1
    viewport_offset: float = 5.75
    min_height: int = 600
    edge_to_edge: bool = False

    def __post_init__(self) -> None:
        if any(type(value) is not int or value < 0 for value in (
            self.gap, self.padding, self.radius, self.border_width, self.min_height,
        )):
            raise ValueError("Las medidas del estilo deben ser enteros no negativos.")
        if (
            type(self.viewport_offset) not in (int, float)
            or not math.isfinite(self.viewport_offset) or self.viewport_offset < 0
            or type(self.edge_to_edge) is not bool
        ):
            raise ValueError("El ajuste de pantalla no es valido.")


@dataclass(frozen=True)
class CompactLayout:
    layout: Layout
    max_width: int | None = 599
    max_height: int | None = None
    compact_only: tuple[str, ...] = ()
    wide_only: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.layout, Layout):
            raise ValueError("El layout compacto debe ser una instancia de Layout.")
        if self.max_width is None and self.max_height is None:
            raise ValueError("Define un limite de ancho o de alto.")
        if any(
            value is not None and (type(value) is not int or value <= 0)
            for value in (self.max_width, self.max_height)
        ):
            raise ValueError("Los limites compactos deben ser enteros positivos.")
        if not isinstance(self.compact_only, tuple) or not isinstance(self.wide_only, tuple):
            raise ValueError("Los grupos de contenedores deben ser tuplas de claves.")
        keys = (*self.compact_only, *self.wide_only)
        if any(not isinstance(key, str) or not _name(key) for key in keys):
            raise ValueError("Las claves deben usar letras minusculas, numeros y guiones.")
        if len(set(keys)) != len(keys):
            raise ValueError("Una clave no puede aparecer en ambos grupos.")


def render_layout(
    *,
    key: str,
    horizontal: Layout,
    vertical: Layout,
    regions: Mapping[str, Callable[[], None]],
    header: Callable[[], None] | None = None,
    orientation: Literal["auto", "horizontal", "vertical"] = "auto",
    screen_size: Literal["auto", "large", "small"] = "auto",
    breakpoint: int = 600,
    compact: CompactLayout | None = None,
    height: Literal["screen", "fluid"] = "screen",
    style: LayoutStyle | None = None,
) -> None:
    """Render each region once; CSS alone switches between both layouts."""
    if not _name(key):
        raise ValueError("La clave del layout no es valida.")
    if horizontal.names != vertical.names or set(regions) != horizontal.names:
        raise ValueError("Ambos layouts y el contenido deben definir las mismas zonas.")
    if (
        orientation not in ("auto", "horizontal", "vertical")
        or screen_size not in ("auto", "large", "small")
        or type(breakpoint) is not int or breakpoint <= 0
        or height not in ("screen", "fluid")
    ):
        raise ValueError("Orientacion, tamano de pantalla o modo de altura no valido.")
    if any(not callable(render) for render in regions.values()):
        raise ValueError("Cada zona necesita una funcion de renderizado.")
    if compact is not None and not isinstance(compact, CompactLayout):
        raise ValueError("La configuracion compacta debe ser una instancia de CompactLayout.")
    if compact is not None and compact.layout.names != horizontal.names:
        raise ValueError("El layout compacto debe definir las mismas zonas.")
    if style is not None and not isinstance(style, LayoutStyle):
        raise ValueError("El estilo debe ser una instancia de LayoutStyle.")
    shell_gap = ".75rem" if style is None else f"{style.gap}px"
    style = style or LayoutStyle()
    screen = height == "screen"
    selected = (
        vertical
        if orientation == "vertical" or (orientation == "auto" and screen_size == "small")
        else horizontal
    )
    shell = f".st-key-{key}-shell"
    grid = f".st-key-{key}-grid"
    wrapper = f'{shell} > [data-testid="stLayoutWrapper"]:has(> {grid})'
    region_selector = ", ".join(f".st-key-{key}-{name}" for name in sorted(regions))
    placements = "".join(
        f"{grid} > div:has(> .st-key-{key}-{name}) {{ grid-area: {name}; }}"
        for name in sorted(regions)
    )
    automatic = ""
    if orientation == "auto" and screen_size == "auto":
        automatic = (
            f"@media (orientation: portrait), (max-width: {breakpoint}px) "
            f"{{ {grid} {{ {vertical.css(screen)} }} "
            f"{wrapper} {{ min-height: {vertical.min_height}px; }} }}"
        )
    compact_styles = ""
    if compact is not None:
        conditions = []
        if compact.max_width is not None:
            conditions.append(f"(max-width: {compact.max_width}px)")
        if compact.max_height is not None:
            conditions.append(f"(max-height: {compact.max_height}px)")
        compact_default = "".join(
            f'{shell} [data-testid="stLayoutWrapper"]:has(> .st-key-{name}) '
            "{ display: none; }"
            for name in compact.compact_only
        )
        compact_visible = "".join(
            f'{shell} [data-testid="stLayoutWrapper"]:has(> .st-key-{name}) '
            "{ display: flex; }"
            for name in compact.compact_only
        )
        wide_hidden = "".join(
            f'{shell} [data-testid="stLayoutWrapper"]:has(> .st-key-{name}) '
            "{ display: none; }"
            for name in compact.wide_only
        )
        compact_styles = (
            f"{compact_default}"
            f"@media {', '.join(conditions)} {{ "
            f"{shell} {grid} {{ {compact.layout.css(screen)} }} "
            f"{compact_visible}{wide_hidden} }}"
        )
    page_styles = ""
    if style.edge_to_edge:
        page_styles = f"""
        {shell} {{ flex: 0 0 auto; }}
        [data-testid="stApp"]:has({shell}) [data-testid="stHeader"] {{ display: none; }}
        [data-testid="stMainBlockContainer"]:has({shell}) {{
            padding: 0; max-width: none;
        }}
        """
    st.html(f"""
    <style>
    {page_styles}
    [data-testid="stMainBlockContainer"]:has({shell}) {{
        padding-bottom: {"0" if style.edge_to_edge else "1rem"};
    }}
    {shell} {{
        height: {f"calc(100dvh - {style.viewport_offset:g}rem)" if screen else "auto"};
        min-height: {f"{style.min_height}px" if screen else "0"}; gap: {shell_gap};
    }}
    {wrapper} {{
        flex: {"1 1 0" if screen else "0 0 auto"};
        min-height: {selected.min_height}px;
    }}
    {grid} {{
        display: grid; height: {"100%" if screen else "auto"};
        gap: {style.gap}px; {selected.css(screen)}
    }}
    {grid} > [data-testid="stLayoutWrapper"] {{
        min-width: 0; min-height: 0; height: {"100%" if screen else "auto"};
    }}
    {placements}
    {region_selector} {{
        height: {"100%" if screen else "auto"}; min-width: 0; min-height: 0;
        padding: {style.padding}px; border: {style.border_width}px solid #94a3b8; border-radius: {style.radius}px;
        box-sizing: border-box; overflow: {"auto" if screen else "visible"};
        overflow-wrap: anywhere;
    }}
    {automatic}
    {compact_styles}
    </style>
    """)
    with st.container(key=f"{key}-shell"):
        if header is not None:
            header()
        with st.container(key=f"{key}-grid"):
            for name, render in regions.items():
                with st.container(key=f"{key}-{name}"):
                    render()
