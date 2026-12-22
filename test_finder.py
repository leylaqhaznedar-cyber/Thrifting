import unittest
import finder as f
RSS = b'''<rss><channel><item><title>Suede</title><link>https://www.pinterest.com/pin/1/</link>
<description>&lt;a href="/pin/1/"&gt;&lt;img src="https://i.pinimg.com/a.jpg"&gt;&lt;/a&gt;70s fringe</description></item></channel></rss>'''
P = [{"name": "70s", "queries": ["suede & fringe"]}]
def c(url, **k): return {"url": url, "title": "x", "profile": "70s", "available": True, "price": 50, **k}
class T(unittest.TestCase):
    def test_feed(self):
        self.assertEqual(f.feed_url("https://pinterest.com/me/fall/?x=1"), "https://www.pinterest.com/me/fall.rss")
        for bad in ("https://pin.it/abc", "https://evilpinterest.com/a/b", "https://pinterest.com/me"):
            with self.assertRaises(SystemExit): f.feed_url(bad)
        self.assertEqual(f.parse_feed(RSS)[0]["image"], "https://i.pinimg.com/a.jpg")
        self.assertEqual(f.parse_feed(RSS)[0]["text"], "70s fringe")
    def test_page(self):
        page = b'<script type="application/json">{"BoardFeedResource":{"x":{"data":[{"type":"pin","id":"1","images":{"236x":{"url":"u"}}}]}},"pins":{"2":{"type":"pin","id":"2","images":{"236x":{"url":"v"}}}}}</script>'
        self.assertEqual([p["image"] for p in f.parse_page(page)], ["u"])
    def test_pick(self):
        got = f.pick([c("https://www.depop.com/products/a/?pla_feed=US", price=90), c("https://depop.com/products/a"),
            c("https://poshmark.com/listing/b", sold=True), c("https://poshmark.com/listing/c", price=201),
            c("https://notdepop.com/z"), c("https://depop.com/products/n", price=None), c("https://depop.com/products/u", available=False), c("https://www.therealreal.com/products/old"), c("https://poshmark.com/listing/d")],
            ["therealreal.com/products/old"], 200)
        self.assertEqual([x["url"][-1] for x in got], ["S", "d"])
        self.assertEqual(len(f.pick([c("https://poshmark.com/listing/e", price=200)], [], 200)), 1)
    def test_escape(self):
        out = f.render(P, [c("https://poshmark.com/listing/d", why="<script>")])
        self.assertNotIn("<script>", out); self.assertIn("suede+%26+fringe", out)
unittest.main()
