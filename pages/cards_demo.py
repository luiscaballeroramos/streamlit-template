import streamlit as st

from cards import render_image_card
from layouts import Layout, LayoutStyle, render_layout


def action() -> None:
    if st.button("Abrir", key="card-demo-open"):
        st.session_state["card-demo-clicks"] = st.session_state.get("card-demo-clicks", 0) + 1


def favorite() -> None:
    st.toggle("Guardar", key="card-demo-saved")


def footer() -> None:
    st.caption(f"Acciones: {st.session_state.get('card-demo-clicks', 0)}")


st.title("Tarjetas con acciones")
st.caption("Sin servicios externos. La imagen es opcional; las acciones conservan su estado.")
orientation = st.selectbox("Orientacion", ("auto", "horizontal", "vertical"))
layout = Layout((("card",),), (1,), (1,), min_height=360)
render_layout(
    key="card-demo", horizontal=layout, vertical=layout,
    regions={"card": lambda: render_image_card(
        key="example-card", title="Contenido de ejemplo", image_url=None,
        action=action, corner=favorite, footer=footer,
    )},
    orientation=orientation,
    style=LayoutStyle(padding=0, border_width=0, radius=0),
)
