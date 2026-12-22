"""tools/videos.py: titled uploads matched to matches, and a channel page saved by hand read back.
    py -m pytest tests/test_videos.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import videos  # noqa: E402

HE = {"Hapoel Beer Sheva": ["הפועל באר שבע", "באר שבע"], "Hapoel Ramat Gan": ["הפועל רמת גן גבעתיים", "הפועל רמת גן"],
      "Maccabi Petach Tikva": "מכבי פתח תקווה", "Hapoel Petah Tikva": "הפועל פתח תקווה", "Bnei Sakhnin": "בני סכנין",
      "Beitar Jerusalem": ['בית"ר ירושלים'], "Maccabi Netanya": "מכבי נתניה", "Hapoel Tel Aviv": "הפועל תל אביב",
      "Maccabi Tel Aviv": "מכבי תל אביב", "Hapoel Haifa": "הפועל חיפה"}
UP = {"72laoaJAI_A": 'מחזור 15 | תקציר מורחב: הפועל ב"ש - הפועל ר"ג 3-1',
      "JTPRO9SBRR8": 'מחזור 15 | תקציר: הפועל ב"ש - הפועל ר"ג 3-1',
      "x_2GwsU0zW0": 'מחזור 15 | המשחק המלא: הפועל ב"ש - הפועל ר"ג 3-1',
      "QnWTZiqvitU": 'מחזור 15 | תקציר מורחב: מכבי פ"ת - בני סכנין 2-2',
      "wA6b5618Lgc": 'מחזור 15 | תקציר מורחב: מכבי נתניה - בית"ר ירושלים 1-3',
      "weuL448lsRQ": 'מחזור 1 | תקציר: הפועל ת"א - בית"ר ירושלים 0:3',            # score with a colon
      "uNPqptiuYRw": 'מחזור 8 | תקציר מורחב: מכבי ת"א הפועל חיפה 2-6'}             # no " - " between the clubs


def test_by_title_round_clubs_score_extended_first():
    ms = [{"id": 1, "matchday": 15, "home": "Hapoel Beer Sheva", "away": "Hapoel Ramat Gan", "hs": 1, "as": 3},
          {"id": 2, "matchday": 15, "home": "Maccabi Petach Tikva", "away": "Bnei Sakhnin", "hs": 2, "as": 2},
          {"id": 3, "matchday": 15, "home": "Hapoel Petah Tikva", "away": "Bnei Sakhnin", "hs": 2, "as": 2},   # wrong Petah Tikva
          {"id": 4, "matchday": 14, "home": "Maccabi Netanya", "away": "Beitar Jerusalem", "hs": 0, "as": 0},  # other score, other round
          {"id": 5, "matchday": 15, "home": "Maccabi Netanya", "away": "Beitar Jerusalem", "hs": 0, "as": 3}]  # awarded later: same round
    got = videos.by_title(ms, UP, {}, HE)
    assert got["1"] == "72laoaJAI_A" and got["2"] == "QnWTZiqvitU"
    assert "3" not in got and "4" not in got and got["5"] == "wA6b5618Lgc"


def test_by_title_colon_score_and_no_separator():
    ms = [{"id": 6, "matchday": 1, "home": "Hapoel Tel Aviv", "away": "Beitar Jerusalem", "hs": 3, "as": 0},
          {"id": 7, "matchday": 8, "home": "Maccabi Tel Aviv", "away": "Hapoel Haifa", "hs": 6, "as": 2}]
    got = videos.by_title(ms, UP, {}, HE)
    assert got == {"6": "weuL448lsRQ", "7": "uNPqptiuYRw"}


def test_read_saved_mhtml_and_html():
    page = ('<a id="video-title-link" href="/watch?v=72laoaJAI_A" title="מחזור 15 | תקציר מורחב: הפועל ב&quot;ש - הפועל ר&quot;ג 3-1">x</a>'
            '<a href="/watch?v=zzzzzzzzzzz" title="Something else">y</a>'
            '<h3 class="h" title="מחזור 15 | תקציר מורחב: מכבי נתניה - בית&quot;ר ירושלים 1-3"><a href="https://www.youtube.com/watch?v=wA6b5618Lgc" aria-label="x 3 דקות">t</a></h3>'
            '<script>var ytInitialData={"videoId":"QnWTZiqvitU","x":1,"title":{"runs":[{"text":"מחזור 15 | תקציר מורחב: מכבי פ\\"ת - בני סכנין 2-2"}]}}</script>')
    with tempfile.TemporaryDirectory() as d:
        h = os.path.join(d, "v.html")
        with open(h, "w", encoding="utf-8") as fh:
            fh.write(page)
        m = os.path.join(d, "v.mhtml")
        import quopri
        body = quopri.encodestring(page.encode("utf-8")).decode("ascii")
        with open(m, "w", encoding="ascii", newline="\r\n") as fh:
            fh.write('MIME-Version: 1.0\nContent-Type: multipart/related; type="text/html"; boundary="B"\n\n--B\n'
                     "Content-Type: text/html; charset=utf-8\nContent-Transfer-Encoding: quoted-printable\n\n" + body + "\n--B--\n")
        for p in (h, m):
            got = videos.read_saved(p)
            assert set(got) == {"72laoaJAI_A", "QnWTZiqvitU", "wA6b5618Lgc"}, (p, got)
