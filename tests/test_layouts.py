import unittest
from unittest.mock import patch

from layouts import CompactLayout, Layout, LayoutStyle, render_layout


class LayoutTests(unittest.TestCase):
    def test_edge_to_edge_style_is_scoped_and_optional(self):
        layout = Layout((("main",),), (1,), (1,))
        with patch("layouts.st") as streamlit:
            render_layout(
                key="custom", horizontal=layout, vertical=layout,
                regions={"main": lambda: None},
                style=LayoutStyle(gap=0, padding=0, border_width=0, radius=0,
                                  viewport_offset=0, min_height=300, edge_to_edge=True),
            )
        css = streamlit.html.call_args.args[0]
        self.assertIn('stApp"]:has(.st-key-custom-shell)', css)
        self.assertIn("height: calc(100dvh - 0rem)", css)
        self.assertIn("padding: 0px; border: 0px", css)
        for options in ({"gap": -1}, {"padding": True}, {"viewport_offset": float("nan")}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                LayoutStyle(**options)

    def test_preserves_top_spacing_for_streamlit_header(self):
        layout = Layout((("main",),), (1,), (1,))
        with patch("layouts.st") as streamlit:
            render_layout(
                key="example", horizontal=layout, vertical=layout,
                regions={"main": lambda: None},
            )

        css = streamlit.html.call_args.args[0]
        self.assertIn("padding-bottom: 1rem;", css)
        self.assertNotIn("padding-top", css)

    def test_rejects_non_rectangular_areas_and_invalid_weights(self):
        with self.assertRaisesRegex(ValueError, "rectangulo"):
            Layout((("main", "main"), ("main", "details")), (1, 1), (1, 1))
        for weight in (0, -1, float("inf"), float("nan")):
            with self.subTest(weight=weight), self.assertRaises(ValueError):
                Layout((("main",),), (weight,), (1,))

    def test_rejects_different_regions_before_rendering(self):
        horizontal = Layout((("main",),), (1,), (1,))
        vertical = Layout((("details",),), (1,), (1,))
        with patch("layouts.st") as streamlit:
            with self.assertRaisesRegex(ValueError, "mismas zonas"):
                render_layout(key="example", horizontal=horizontal, vertical=vertical, regions={})
            streamlit.container.assert_not_called()

    def test_renders_content_once_despite_two_distributions(self):
        horizontal = Layout((("main", "details"),), (70, 30), (1,))
        vertical = Layout((("details",), ("main",)), (1,), (25, 75))
        calls = []
        with patch("layouts.st"):
            render_layout(
                key="example", horizontal=horizontal, vertical=vertical,
                regions={"main": lambda: calls.append("main"), "details": lambda: calls.append("details")},
            )
        self.assertEqual(calls, ["main", "details"])

    def test_auto_layout_switches_to_vertical_for_portrait_or_small_viewports(self):
        horizontal = Layout((("main", "details"),), (1, 1), (1,))
        vertical = Layout((("main",), ("details",)), (1,), (1, 1), min_height=400)
        with patch("layouts.st") as streamlit:
            render_layout(
                key="example", horizontal=horizontal, vertical=vertical,
                regions={"main": lambda: None, "details": lambda: None},
                breakpoint=720,
            )

        css = streamlit.html.call_args.args[0]
        self.assertIn("@media (orientation: portrait), (max-width: 720px)", css)
        self.assertIn('grid-template-areas: "main" "details"', css)

    def test_forced_orientation_overrides_screen_size(self):
        horizontal = Layout((("main", "details"),), (1, 1), (1,))
        vertical = Layout((("main",), ("details",)), (1,), (1, 1))
        for orientation, screen_size, expected in (
            ("horizontal", "small", 'grid-template-areas: "main details"'),
            ("vertical", "large", 'grid-template-areas: "main" "details"'),
        ):
            with self.subTest(orientation=orientation), patch("layouts.st") as streamlit:
                render_layout(
                    key="example", horizontal=horizontal, vertical=vertical,
                    regions={"main": lambda: None, "details": lambda: None},
                    orientation=orientation, screen_size=screen_size,
                )
            css = streamlit.html.call_args.args[0]
            self.assertIn(expected, css)
            self.assertNotIn("@media", css)

    def test_screen_size_can_preview_either_layout(self):
        horizontal = Layout((("main", "details"),), (1, 1), (1,))
        vertical = Layout((("main",), ("details",)), (1,), (1, 1))
        for screen_size, expected in (
            ("large", 'grid-template-areas: "main details"'),
            ("small", 'grid-template-areas: "main" "details"'),
        ):
            with self.subTest(screen_size=screen_size), patch("layouts.st") as streamlit:
                render_layout(
                    key="example", horizontal=horizontal, vertical=vertical,
                    regions={"main": lambda: None, "details": lambda: None},
                    screen_size=screen_size,
                )
            css = streamlit.html.call_args.args[0]
            self.assertIn(expected, css)
            self.assertNotIn("@media", css)

    def test_rejects_invalid_screen_size_and_breakpoint(self):
        layout = Layout((("main",),), (1,), (1,))
        for options in ({"screen_size": "medium"}, {"breakpoint": 0}, {"breakpoint": True}):
            with self.subTest(options=options), patch("layouts.st"):
                with self.assertRaisesRegex(ValueError, "tamano de pantalla"):
                    render_layout(
                        key="example", horizontal=layout, vertical=layout,
                        regions={"main": lambda: None}, **options,
                    )

    def test_compact_layout_adds_scoped_visibility_and_independent_breakpoints(self):
        horizontal = Layout((("main", "details"),), (1, 1), (1,))
        vertical = Layout((("main",), ("details",)), (1,), (1, 1))
        compact = Layout((("details",), ("main",)), (1,), (1, 1))

        with patch("layouts.st") as streamlit:
            render_layout(
                key="example", horizontal=horizontal, vertical=vertical,
                regions={"main": lambda: None, "details": lambda: None},
                compact=CompactLayout(
                    compact, max_width=599, max_height=599,
                    compact_only=("example-compact",),
                    wide_only=("example-wide",),
                ),
            )

        css = streamlit.html.call_args.args[0]
        self.assertIn("@media (max-width: 599px), (max-height: 599px)", css)
        self.assertIn(".st-key-example-shell .st-key-example-grid", css)
        self.assertIn('grid-template-areas: "details" "main"', css)
        self.assertIn(".st-key-example-compact", css)
        self.assertIn(".st-key-example-wide", css)
        self.assertIn("{ display: flex; }", css)
        self.assertIn("{ display: none; }", css)

    def test_compact_layout_is_optional_and_validates_its_regions(self):
        layout = Layout((("main",),), (1,), (1,))
        with patch("layouts.st") as streamlit:
            render_layout(
                key="example", horizontal=layout, vertical=layout,
                regions={"main": lambda: None},
            )
        self.assertNotIn(".st-key-example-compact", streamlit.html.call_args.args[0])

        with self.assertRaisesRegex(ValueError, "limite"):
            CompactLayout(layout, max_width=None, max_height=None)
        with self.assertRaisesRegex(ValueError, "enteros positivos"):
            CompactLayout(layout, max_width=True)
        with self.assertRaisesRegex(ValueError, "ambos grupos"):
            CompactLayout(layout, compact_only=("example",), wide_only=("example",))
        with self.assertRaisesRegex(ValueError, "mismas zonas"):
            render_layout(
                key="example", horizontal=layout, vertical=layout,
                regions={"main": lambda: None},
                compact=CompactLayout(Layout((("other",),), (1,), (1,))),
            )
