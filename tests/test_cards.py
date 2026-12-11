import unittest
from unittest.mock import patch

from cards import render_image_card


class ImageCardTests(unittest.TestCase):
    def test_callbacks_render_once_and_title_is_escaped(self):
        calls = []
        with patch("cards.st") as streamlit:
            render_image_card(
                key="card", title='<img src=x onerror="bad">', image_url=None,
                action=lambda: calls.append("action"), corner=lambda: calls.append("corner"),
                footer=lambda: calls.append("footer"),
            )
        self.assertEqual(calls, ["action", "corner", "footer"])
        self.assertNotIn("<img", streamlit.html.call_args.args[0])
        self.assertIn("&lt;img", streamlit.html.call_args.args[0])

    def test_rejects_style_and_image_injection_before_rendering(self):
        for options in (
            {"key": "bad key"}, {"blur": -1}, {"fit": "stretch"},
            {"image_url": "javascript:alert(1)"},
            {"image_url": "https://example.test/');}body{display:none}"},
            {"image_url": "https://example.test/</style>"},
        ):
            arguments = {"key": "card", "title": "Card", "image_url": None, "action": lambda: None}
            arguments.update(options)
            with self.subTest(options=options), patch("cards.st") as streamlit:
                with self.assertRaises(ValueError):
                    render_image_card(**arguments)
                streamlit.container.assert_not_called()
