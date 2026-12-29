"""The tactical text of one club, English and Hebrew side by side, and the file its page loads.

Rules write it: each measure in RULES has what to say when it is a strength, when it is a weakness, how to use the weakness and how to mend it.
A club with a file in text/ (written by hand or by an AI from the same facts) has its own sentences instead, slot by slot.
No sentence holds a number: it names a fact ({xgA_pg}, {xgA_pg.rank}, {xgA_pg.avg}) and fill() puts it in. check() refuses a number typed by
hand, a fact that does not exist, and "best / worst in the league" without a rank beside it."""
import re

from cfg import *  # noqa
from cfg import CLUB, HAND, KEY, RS, SEASON, SLUG, WORK

J = jread(os.path.join(WORK, "facts.json"))
O = jread(os.path.join(WORK, "out.json"))
F, SQ, GOALS = J["facts"], J["squad"], J["goals"]
N = F["league_n"]["v"]
TOK = re.compile(r"\{([\w.\-]+?)(?:\.(rank|avg))?\}")
v = lambda k: F[k]["v"] if k in F else 0
rk = lambda k: F[k]["rank"] if k in F and "rank" in F[k] else N / 2
b = lambda name: f"<bdi>{name}</bdi>"
R_EN, R_HE = "{%s.rank} of {league_n}", "מקום {%s.rank} מ־{league_n}"
TOP, LOW = max(3, round(N * .22)), N - max(3, round(N * .28)) + 1

# measure: (theme, strong en, strong he, weak en, weak he, use it en, use it he, mend it en, mend it he). {R} = "3rd of 20" / "מקום 3 מ־20"
RULES = {
    "xg_pg": ("attack", "**They create a lot.** {xg_pg} xG a game ({R}; league average {xg_pg.avg}).", "**הן מייצרות הרבה.** {xg_pg} xG למשחק ({R}, ממוצע הליגה {xg_pg.avg}).",
              "**They create little.** {xg_pg} xG a game ({R}; league average {xg_pg.avg}).", "**מייצרת מעט.** {xg_pg} xG למשחק ({R}, ממוצע הליגה {xg_pg.avg}).",
              "**Make them come to you.** They create only {xg_pg} xG a game, so a side that keeps its shape gives them little to work with.", "**לתת לה לבוא.** היא מייצרת רק {xg_pg} xG למשחק, אז קבוצה ששומרת על המבנה משאירה לה מעט.",
              "**Get more from the attack.** {xg_pg} xG a game is {R}; {box_entry_pg} passes into the box a game (league average {box_entry_pg.avg}) is where to start.", "**להוציא יותר מההתקפה.** {xg_pg} xG למשחק הם {R}. נקודת ההתחלה: {box_entry_pg} מסירות לרחבה במשחק (ממוצע הליגה {box_entry_pg.avg})."),
    "box_entry_pg": ("attack", "**They reach the box often.** {box_entry_pg} passes into it a game ({R}).", "**מגיעה הרבה לרחבה.** {box_entry_pg} מסירות לתוכה במשחק ({R}).",
                     "**They rarely reach the box.** {box_entry_pg} passes into it a game ({R}; league average {box_entry_pg.avg}).", "**מתקשה להגיע לרחבה.** {box_entry_pg} מסירות לתוכה במשחק ({R}, ממוצע הליגה {box_entry_pg.avg}).",
                     "**Protect the box, not the ball.** They get into it only {box_entry_pg} times a game with a pass.", "**להגן על הרחבה ולא על הכדור.** היא נכנסת אליה במסירה רק {box_entry_pg} פעמים במשחק.",
                     "**More passes into the box.** {box_entry_pg} a game is {R}.", "**יותר מסירות לרחבה.** {box_entry_pg} במשחק הן {R}."),
    "ppda": ("press", "**They press.** Opponents get only {ppda} passes for each defensive action ({R}; league average {ppda.avg}).", "**לוחצת.** היריבה מוסרת רק {ppda} מסירות על כל פעולת הגנה שלה ({R}, ממוצע הליגה {ppda.avg}).",
             "**They let opponents pass.** {ppda} passes for each defensive action ({R}; league average {ppda.avg}).", "**נותנת ליריבה למסור.** {ppda} מסירות על כל פעולת הגנה ({R}, ממוצע הליגה {ppda.avg}).",
             "**Build calmly from the back.** They allow {ppda} passes for each defensive action, so there is time to move the block before the final ball.", "**לבנות בסבלנות מאחור.** היא מאפשרת {ppda} מסירות על כל פעולת הגנה, אז יש זמן להזיז את הבלוק לפני המסירה האחרונה.",
             "**Press at chosen moments.** {ppda} passes for each defensive action is {R}: a bad touch or a pass to the full-back can be the signal.", "**ללחוץ ברגעים נבחרים.** {ppda} מסירות על כל פעולת הגנה הן {R}. נגיעה לא טובה או מסירה למגן יכולות להיות הסימן."),
    "high_regain_shot_pg": ("highwin", "**They turn high wins into shots.** {high_regain_shot_pg} shots a game within 10 seconds of winning the ball near goal ({R}).", "**הופכת חטיפות גבוהות לבעיטות.** {high_regain_shot_pg} בעיטות במשחק תוך 10 שניות מחטיפה ליד השער ({R}).",
                            "**High wins lead to little.** {high_regain_shot_pg} shots a game within 10 seconds of winning the ball near goal ({R}; league average {high_regain_shot_pg.avg}).", "**חטיפות גבוהות נותנות לה מעט.** {high_regain_shot_pg} בעיטות במשחק תוך 10 שניות מחטיפה ליד השער ({R}, ממוצע הליגה {high_regain_shot_pg.avg}).",
                            "**Play out from the back.** The price of a mistake is lower than usual: {high_regain_shot_pg} shots a game after a high win ({R}).", "**לצאת במסירות מאחור.** המחיר של טעות נמוך מהרגיל: {high_regain_shot_pg} בעיטות במשחק אחרי חטיפה גבוהה ({R}).",
                            "**First pass forward after a high win.** They get only {high_regain_shot_pg} shots a game from those moments.", "**מסירה ראשונה קדימה אחרי חטיפה גבוהה.** מהרגעים האלה יוצאות רק {high_regain_shot_pg} בעיטות במשחק."),
    "cp5_pct": ("counterpress", "**They win it straight back.** {cp5_pct} of lost balls return within 5 seconds ({R}).", "**מחזירה את הכדור מיד.** {cp5_pct} מהכדורים שאיבדה חוזרים תוך 5 שניות ({R}).",
                "**Slow to react to a loss.** Only {cp5_pct} of lost balls return within 5 seconds ({R}; league average {cp5_pct.avg}).", "**מגיבה לאט לאיבוד.** רק {cp5_pct} מהכדורים שאיבדה חוזרים תוך 5 שניות ({R}, ממוצע הליגה {cp5_pct.avg}).",
                "**Keep the ball after winning it.** They get it back within 5 seconds only {cp5_pct} of the time ({R}): a couple of safe passes and you are out.", "**לשמור על הכדור אחרי החטיפה.** היא מחזירה אותו תוך 5 שניות רק ב־{cp5_pct} מהמקרים ({R}). מסירות בטוחות ראשונות, ויוצאים.",
                "**Decide what happens after a loss.** {cp5_pct} back within 5 seconds is {R}: either the nearest players press together, or everyone drops.", "**להחליט מה קורה אחרי איבוד.** {cp5_pct} תוך 5 שניות הם {R}. או שהקרובים לוחצים יחד, או שכולם נסוגים."),
    "xgA_pg": ("defence", "**Hard to create against.** {xgA_pg} xG against a game ({R}; league average {xgA_pg.avg}).", "**קשה לייצר נגדה.** {xgA_pg} xG נגדה למשחק ({R}, ממוצע הליגה {xgA_pg.avg}).",
               "**They give up a lot.** {xgA_pg} xG against a game ({R}; league average {xgA_pg.avg}).", "**מאפשרת הרבה.** {xgA_pg} xG נגדה למשחק ({R}, ממוצע הליגה {xgA_pg.avg}).",
               "**Go at them early.** They allow {xgA_pg} xG and {shotsA_pg} shots a game.", "**לתקוף מההתחלה.** היא מאפשרת {xgA_pg} xG ו־{shotsA_pg} בעיטות במשחק.",
               "**Fewer shots from close.** They allow {xg_per_shotA} xG per shot (league average {xg_per_shotA.avg}) and {opp_box_entry_pg} passes into their box a game.", "**פחות בעיטות מקרוב.** היא מאפשרת {xg_per_shotA} xG לבעיטה (ממוצע הליגה {xg_per_shotA.avg}) ו־{opp_box_entry_pg} מסירות לרחבה שלה במשחק."),
    "xg_per_shotA": ("shotquality", "**The shots they allow are poor.** {xg_per_shotA} xG each ({R}).", "**הבעיטות שהיא מאפשרת חלשות.** {xg_per_shotA} xG לבעיטה ({R}).",
                     "**The shots they allow are good ones.** {xg_per_shotA} xG each ({R}; league average {xg_per_shotA.avg}).", "**הבעיטות שהיא מאפשרת טובות.** {xg_per_shotA} xG לבעיטה ({R}, ממוצע הליגה {xg_per_shotA.avg}).",
                     "**Work for one more pass.** The shots they allow are worth {xg_per_shotA} xG each ({R}), so patience in the box pays.", "**לחפש עוד מסירה אחת.** בעיטה נגדה שווה {xg_per_shotA} xG ({R}), אז סבלנות ברחבה משתלמת.",
                     "**Defend the middle of the box first.** {xg_per_shotA} xG per shot against is {R}.", "**קודם להגן על מרכז הרחבה.** {xg_per_shotA} xG לבעיטה נגדה הם {R}."),
    "trans_xg_pg": ("transition", "**Safe when they lose the ball.** {trans_xg_pg} xG against a game within 15 seconds of a loss ({R}).", "**בטוחה גם אחרי איבוד.** {trans_xg_pg} xG נגדה למשחק תוך 15 שניות מאיבוד ({R}).",
                    "**Open after they lose the ball.** {trans_xg_pg} xG against a game within 15 seconds of a loss ({R}; league average {trans_xg_pg.avg}).", "**פתוחה אחרי איבוד כדור.** {trans_xg_pg} xG נגדה למשחק תוך 15 שניות מאיבוד ({R}, ממוצע הליגה {trans_xg_pg.avg}).",
                    "**Break at once.** {trans_xg_pg} xG a game comes within 15 seconds of their losses ({R}). Keep a runner high when they attack.", "**לצאת מיד למתפרצת.** {trans_xg_pg} xG במשחק מגיעים תוך 15 שניות מאיבוד שלה ({R}). להשאיר שחקן גבוה כשהיא תוקפת.",
                    "**Cover behind the attack.** {trans_xg_pg} xG against a game after losses is {R}: one more player should stay behind the ball.", "**כיסוי מאחורי ההתקפה.** {trans_xg_pg} xG נגדה למשחק אחרי איבוד הם {R}. כדאי ששחקן נוסף יישאר מאחורי הכדור."),
    "gk_prevented": ("keeper", "**The goalkeeping saves goals.** {gk_prevented} more than an average keeper would ({R}).", "**השוער מציל שערים.** {gk_prevented} שערים יותר משוער ממוצע ({R}).",
                     "**The goalkeeping costs goals.** {gk_prevented} against an average keeper ({R}).", "**השוער עולה בשערים.** {gk_prevented} מול שוער ממוצע ({R}).",
                     "**Shoot when it is on.** Their keepers are {gk_prevented} goals against the average for the shots faced ({R}).", "**לבעוט כשאפשר.** השוערים שלה עומדים על {gk_prevented} שערים מול הממוצע לבעיטות שספגו ({R}).",
                     "**Look at the goalkeeping.** {gk_prevented} goals against the average is {R}; half a season can still be luck.", "**לבדוק את עמדת השוער.** {gk_prevented} שערים מול הממוצע הם {R}. בחצי עונה זה עדיין יכול להיות מזל."),
    "cha_corner": ("setpiece", "**Strong at defending corners.** {cha_corner} xG against a game from them ({R}).", "**מגינה טוב בקרנות.** {cha_corner} xG נגדה למשחק מהן ({R}).",
                   "**Corners hurt them.** {cha_corner} xG against a game ({R}; league average {cha_corner.avg}).", "**קרנות כואבות לה.** {cha_corner} xG נגדה למשחק ({R}, ממוצע הליגה {cha_corner.avg}).",
                   "**Play for corners.** They allow {cha_corner} xG a game from them ({R}).", "**לשחק על קרנות.** היא מאפשרת מהן {cha_corner} xG למשחק ({R}).",
                   "**Work on defending corners.** {cha_corner} xG against a game is {R}.", "**לעבוד על הגנה בקרנות.** {cha_corner} xG נגדה למשחק הם {R}."),
    "cha_cross": ("crosses", "**Crosses do not hurt them.** {cha_cross} xG against a game ({R}).", "**הרמות לא מזיקות לה.** {cha_cross} xG נגדה למשחק ({R}).",
                  "**Crosses hurt them.** {cha_cross} xG against a game ({R}; league average {cha_cross.avg}).", "**הרמות מזיקות לה.** {cha_cross} xG נגדה למשחק ({R}, ממוצע הליגה {cha_cross.avg}).",
                  "**Get to the line and cross.** They allow {cha_cross} xG a game that way ({R}).", "**להגיע לקו ולהרים.** היא מאפשרת כך {cha_cross} xG למשחק ({R}).",
                  "**Stop the cross earlier.** {cha_cross} xG against a game from crosses is {R}.", "**לעצור את ההרמה מוקדם יותר.** {cha_cross} xG נגדה למשחק מהרמות הם {R}."),
    "cha_through": ("behind", "**Hard to play through.** {cha_through} xG against a game from through balls ({R}).", "**קשה לעבור אותה בעומק.** {cha_through} xG נגדה למשחק ממסירות עומק ({R}).",
                    "**The space behind them is open.** {cha_through} xG against a game from through balls ({R}; league average {cha_through.avg}).", "**השטח מאחוריה פתוח.** {cha_through} xG נגדה למשחק ממסירות עומק ({R}, ממוצע הליגה {cha_through.avg}).",
                    "**Run in behind.** Through balls bring {cha_through} xG a game against them ({R}).", "**לרוץ לעומק.** מסירות עומק נותנות נגדה {cha_through} xG למשחק ({R}).",
                    "**Hold the line together.** {cha_through} xG against a game from through balls is {R}.", "**לשמור על קו אחיד.** {cha_through} xG נגדה למשחק ממסירות עומק הם {R}."),
    "cha_counter": ("transition", "**Counter-attacks rarely hurt them.** {cha_counter} xG against a game ({R}).", "**מתפרצות כמעט לא פוגעות בה.** {cha_counter} xG נגדה למשחק ({R}).",
                    "**Counter-attacks hurt them.** {cha_counter} xG against a game ({R}; league average {cha_counter.avg}).", "**מתפרצות פוגעות בה.** {cha_counter} xG נגדה למשחק ({R}, ממוצע הליגה {cha_counter.avg}).",
                    "**Counter with numbers.** They allow {cha_counter} xG a game that way ({R}).", "**לצאת למתפרצות עם כמה שחקנים.** היא מאפשרת כך {cha_counter} xG למשחק ({R}).",
                    "**Fewer players ahead of the ball.** {cha_counter} xG against a game from counter-attacks is {R}.", "**פחות שחקנים לפני הכדור.** {cha_counter} xG נגדה למשחק ממתפרצות הם {R}."),
    "chf_corner": ("setpiece_for", "**Dangerous from corners.** {chf_corner} xG a game ({R}).", "**מסוכנת בקרנות.** {chf_corner} xG למשחק ({R}).",
                   "**Little from corners.** {chf_corner} xG a game ({R}; league average {chf_corner.avg}).", "**מעט מקרנות.** {chf_corner} xG למשחק ({R}, ממוצע הליגה {chf_corner.avg}).",
                   "**Clear for a corner when in doubt.** They get only {chf_corner} xG a game from them.", "**כשיש ספק, להוציא לקרן.** היא מפיקה מהן רק {chf_corner} xG למשחק.",
                   "**New corner routines.** {chf_corner} xG a game is {R}.", "**תרגילי קרן חדשים.** {chf_corner} xG למשחק הם {R}."),
    "chf_counter": ("counter_for", "**Dangerous on the counter.** {chf_counter} xG a game ({R}).", "**מסוכנת במתפרצות.** {chf_counter} xG למשחק ({R}).",
                    "**Little from counter-attacks.** {chf_counter} xG a game ({R}; league average {chf_counter.avg}).", "**מעט ממתפרצות.** {chf_counter} xG למשחק ({R}, ממוצע הליגה {chf_counter.avg}).",
                    "**Commit players forward.** They punish it less than most: {chf_counter} xG a game from counter-attacks ({R}).", "**אפשר לתקוף עם הרבה שחקנים.** היא מענישה על זה פחות מהרוב: {chf_counter} xG למשחק ממתפרצות ({R}).",
                    "**Break faster.** {chf_counter} xG a game from counter-attacks is {R}.", "**לצאת מהר יותר למתפרצות.** {chf_counter} xG למשחק ממתפרצות הם {R}."),
}
RULES = {k: r for k, r in RULES.items()}
RULES["xg_pg"] = (RULES["xg_pg"][0], RULES["xg_pg"][1], "**מייצרת הרבה.** {xg_pg} xG למשחק ({R}, ממוצע הליגה {xg_pg.avg}).", *RULES["xg_pg"][3:])
# how to live with a strength: one line of the plan
AVOID = {"ppda": ("**Have an answer to the press.** They allow only {ppda} passes for each defensive action ({R}): use the keeper and a long ball as a way out.", "**להכין תשובה ללחץ.** היא מאפשרת רק {ppda} מסירות על כל פעולת הגנה ({R}). השוער וכדור ארוך הם דרך החוצה."),
         "cha_cross": ("**Do not live off crosses.** They allow {cha_cross} xG a game that way ({R}).", "**לא להסתמך על הרמות.** היא מאפשרת כך {cha_cross} xG למשחק ({R})."),
         "cha_through": ("**Do not wait for the through ball.** They allow {cha_through} xG a game that way ({R}).", "**לא לחכות למסירת העומק.** היא מאפשרת כך {cha_through} xG למשחק ({R})."),
         "chf_corner": ("**Give away few corners.** They make {chf_corner} xG a game from them ({R}).", "**לתת מעט קרנות.** היא מפיקה מהן {chf_corner} xG למשחק ({R})."),
         "chf_counter": ("**Keep cover behind the ball.** Their counter-attacks bring {chf_counter} xG a game ({R}).", "**לשמור כיסוי מאחורי הכדור.** המתפרצות שלה שוות {chf_counter} xG למשחק ({R})."),
         "high_regain_shot_pg": ("**No risks in your own third.** They get {high_regain_shot_pg} shots a game right after a high win ({R}).", "**בלי סיכונים בשליש שלך.** יש לה {high_regain_shot_pg} בעיטות במשחק מיד אחרי חטיפה גבוהה ({R}).")}
HEAD = {   # theme: (strength en, he, weakness en, he)
    "attack": ("create a lot", "מייצרת הרבה", "create little", "מייצרת מעט"), "press": ("press high", "לוחצת גבוה", "let opponents play", "נותנת ליריבות לשחק"),
    "highwin": ("punish mistakes near goal", "מענישה על טעויות ליד השער", "get little from high wins", "מפיקה מעט מחטיפות גבוהות"), "counterpress": ("win the ball straight back", "מחזירה כדורים מיד", "react slowly to a loss", "מגיבה לאט לאיבוד"),
    "defence": ("are hard to create against", "קשה לייצר נגדה", "give up a lot of chances", "מאפשרת הרבה מצבים"), "shotquality": ("keep shots to poor positions", "מאפשרת רק בעיטות חלשות", "allow shots from good positions", "מאפשרת בעיטות ממקומות טובים"),
    "transition": ("stay safe after a loss", "נשארת מסודרת אחרי איבוד", "are open after losing the ball", "פתוחה אחרי איבוד כדור"), "keeper": ("have a goalkeeper who saves goals", "נהנית משוער שמציל שערים", "lose goals in goal", "מאבדת שערים בעמדת השוער"),
    "setpiece": ("defend corners well", "מגינה טוב בקרנות", "suffer from corners", "סובלת בקרנות"), "crosses": ("deal with crosses", "מתמודדת טוב עם הרמות", "suffer from crosses", "סובלת מהרמות"),
    "behind": ("are hard to play through", "קשה לעבור אותה בעומק", "leave space behind them", "משאירה שטח מאחור"), "setpiece_for": ("threaten from corners", "מסוכנת בקרנות", "get little from corners", "מפיקה מעט מקרנות"),
    "counter_for": ("are dangerous on the counter", "מסוכנת במתפרצות", "get little from counter-attacks", "מפיקה מעט ממתפרצות")}


def put(pair, k=None):
    en, he = pair
    return [en.replace("{R}", R_EN % k), he.replace("{R}", R_HE % k)] if k else [en, he]


def before():
    """What the club's last file said. A way of playing does not change every week: the numbers move after each round, but a point that
    was made stays until its own numbers have clearly left it (HOLD places)."""
    try:
        with open(os.path.join(RS, "pv", "tactics", KEY, SEASON, SLUG + ".js"), encoding="utf-8") as fh:
            return json.loads(fh.read().split("=", 1)[1].rstrip().rstrip(";")).get("sel") or {}
    except (OSError, ValueError, IndexError):
        return {}


HOLD = 2
SEL = before()


def picks(good):
    """The measures furthest from the middle, one for each theme; one already chosen counts as HOLD places further out."""
    seen, out, kept = set(), [], SEL.get("good" if good else "bad") or []
    far = lambda k: (rk(k) if good else N + 1 - rk(k)) - HOLD * (k in kept)
    for k in sorted((k for k in RULES if k in F), key=far):
        if far(k) <= (TOP if good else N + 1 - LOW) and RULES[k][0] not in seen:
            if k.startswith("cha_") and F[k].get("sample", 99) < 6 and not good:
                continue
            seen.add(RULES[k][0]); out.append(k)
    return out


def draft():
    D, good, bad = {}, picks(True), picks(False)
    club_he = NAME_HE
    g, w = (HEAD[RULES[good[0]][0]] if good else None), (HEAD[RULES[bad[0]][0]] if bad else None)
    D["h1"] = [[f"{CLUB} {g[0]}, but {w[2]}." if g and w else (f"{CLUB} {g[0]}, with no clear weak spot in the numbers." if g else (f"{CLUB} {w[2]}, and stand out in no measure." if w else f"{CLUB} are close to the league average in every measure.")),
                f"{club_he} {g[1]}, אבל {w[3]}." if g and w else (f"{club_he} {g[1]}, בלי נקודת תורפה ברורה במספרים." if g else (f"{club_he} {w[3]}, ולא בולטת לטובה באף מדד." if w else f"{club_he} קרובה לממוצע הליגה בכל מדד."))]]
    D["what"] = [put(RULES[k][1:3], k) for k in good[:3]] or [["No measure among the best in the league.", "אין מדד שבו היא בין הטובות בליגה."]]
    q, had = [], SEL.get("how") or []
    ga = v("ga")
    if ga >= 6 and v("ga_quick") / ga >= (.33 if "quick" in had else .4):
        q.append(("quick", ["**Goals come right after their losses.** {ga_quick} of the {ga} goals against: {ga_error} errors in their own third and {ga_fast} fast attacks.", "**סופגת מיד אחרי איבודים.** {ga_quick} מ־{ga} השערים נגדה: {ga_error} טעויות בשליש שלה ו־{ga_fast} התקפות מהירות."],
                  ["**Hurry them near their own goal.** {ga_quick} of the {ga} goals they conceded came within seconds of losing the ball.", "**ללחוץ אותה ליד השער שלה.** {ga_quick} מ־{ga} השערים שספגה הגיעו שניות אחרי איבוד."],
                  ["**Fewer risks in their own third.** {ga_error} goals against came from errors there.", "**פחות סיכונים בשליש שלה.** {ga_error} שערים נספגו מטעויות שם."]))
    if ga >= 6 and v("ga_set") / ga >= (.27 if "set" in had else .33):
        q.append(("set", ["**Set pieces.** {ga_set} of the {ga} goals against, {ga_corner} of them from corners.", "**מצבים נייחים.** {ga_set} מ־{ga} השערים נגדה, {ga_corner} מהם מקרנות."],
                  ["**Play for set pieces.** They have brought {ga_set} of the {ga} goals against them.", "**לשחק על מצבים נייחים.** משם הגיעו {ga_set} מ־{ga} השערים נגדה."],
                  ["**Set-piece defending.** {ga_set} goals against is where the easiest points are.", "**הגנה במצבים נייחים.** {ga_set} שערים נגדה, וכאן קל יחסית להשתפר."]))
    SEL.update(good=good, bad=bad, how=[x[0] for x in q])
    weak = [x[1] for x in q[:2]] + [put(RULES[k][3:5], k) for k in bad if not (q and any(x[0] == "set" for x in q) and k == "cha_corner")]
    D["weak"] = weak[:4] or [["No measure among the weakest in the league.", "אין מדד שבו היא בין החלשות בליגה."]]
    beat = [x[2] for x in q[:2]] + [put(RULES[k][5:7], k) for k in bad][:4]
    for f, nm, hn in (("BR", "right", "ימין"), ("BL", "left", "שמאל")):
        if rk(f"lb_{f}_ok") >= LOW:
            beat.append([f"**Long balls to their {nm}.** {{lb_{f}_ok}} are completed there ({R_EN % f'lb_{f}_ok'}).", f"**כדורים ארוכים לצד {hn} שלה.** {{lb_{f}_ok}} מהם מגיעים ליעד ({R_HE % f'lb_{f}_ok'})."])
            break
    beat += [put(AVOID[k], k) for k in good if k in AVOID][:2]
    D["beat"] = beat[:6] or [["The numbers show no clear way in: look for it on video.", "המספרים לא מראים דרך ברורה פנימה, כדאי לחפש אותה בווידאו."]]
    D["fix"] = ([x[3] for x in q[:2]] + [put(RULES[k][7:9], k) for k in bad])[:4] or [["Nothing in the numbers stands out for the worse.", "שום דבר במספרים לא בולט לרעה."]]
    D["plan"] = [[re.sub(r"\*\*(.+?)\*\*.*", r"\1", x[0]), re.sub(r"\*\*(.+?)\*\*.*", r"\1", x[1])] for x in D["beat"][:3]]
    side = max("LCR", key=lambda l: v("f3_" + l) - F["f3_" + l]["avg"]); sd = {"L": ("the left", "בצד שמאל"), "C": ("the middle", "במרכז"), "R": ("the right", "בצד ימין")}[side]
    lost = sorted(O["own_half_recv"][:7], key=lambda r: r["lost_pct"]); fr = [r for r in lost if not any(p["name"] == r["name"] and p["pos"] == "GK" for p in O["players"])]
    D["buildup"] = [["Goal kicks: {gk_short_pct} are played short (league average {gk_short_pct.avg}), and {long_share} of open-play passes are long (league average {long_share.avg}).", "בעיטות שער: {gk_short_pct} מהן קצרות (ממוצע הליגה {gk_short_pct.avg}), ו־{long_share} מהמסירות במשחק פתוח ארוכות (ממוצע הליגה {long_share.avg})."],
                    [f"**They progress through {sd[0]} more than most.** {{f3_{side}}} of the passes into the final third go there (league average {{f3_{side}.avg}}).", f"**מתקדמת {sd[1]} יותר מהרוב.** {{f3_{side}}} מהמסירות לשליש האחרון הולכות לשם (ממוצע הליגה {{f3_{side}.avg}})."]]
    if len(fr) >= 3:
        a, z = fr[0]["name"], fr[-1]["name"]
        if a in SQ and z in SQ:
            D["buildup"].append([f"**Whom to press.** {b(a)} loses {{p.{SQ[a]}.recv_lost}} of the balls he receives in his own half, {b(z)} {{p.{SQ[z]}.recv_lost}}.", f"**על מי ללחוץ.** {b(a)} מאבד {{p.{SQ[a]}.recv_lost}} מהכדורים שהוא מקבל בחצי שלו, {b(z)} {{p.{SQ[z]}.recv_lost}}."])
    D["press"] = [["Opponents get {ppda} passes for each defensive action ({ppda.rank} of {league_n}). {regain_high_pg} balls a game are won within 40 m of the opponent's goal ({regain_high_pg.rank}).", "היריבה מוסרת {ppda} מסירות על כל פעולת הגנה (מקום {ppda.rank} מ־{league_n}). {regain_high_pg} כדורים במשחק נחטפים עד 40 מטר מהשער של היריבה (מקום {regain_high_pg.rank})."],
                  ["**After a loss.** {cp5_pct} of the balls come back within 5 seconds ({cp5_pct.rank}; league average {cp5_pct.avg}), and {cp_fin} when the loss is in the final third.", "**אחרי איבוד.** {cp5_pct} מהכדורים חוזרים תוך 5 שניות (מקום {cp5_pct.rank}, ממוצע הליגה {cp5_pct.avg}), ו־{cp_fin} כשהאיבוד בשליש האחרון."],
                  ["{hrg} of their {gf} goals began with a ball won within 40 m of goal.", "{hrg} מ־{gf} השערים שלה התחילו בחטיפה עד 40 מטר מהשער."]]
    D["chances"] = [["Open-play shots set up from the left are worth {af_L} xG, from the middle {af_C}, from the right {af_R}.", "בעיטות ממשחק פתוח שהוכנו משמאל שוות {af_L} xG, מהמרכז {af_C} ומימין {af_R}."],
                    ["**Corners.** {co_all_n} corners brought {co_all_shots} shots, {co_all_xg} xG and {co_all_goals} goals.", "**קרנות.** {co_all_n} קרנות הביאו {co_all_shots} בעיטות, {co_all_xg} xG ו־{co_all_goals} שערים."]]
    D["goals"] = [["{ga_quick} of the {ga} goals against came within seconds of losing the ball, {ga_set} from set pieces, {ga_sustained} from longer attacks.", "{ga_quick} מ־{ga} השערים נגדה הגיעו שניות אחרי איבוד כדור, {ga_set} ממצבים נייחים ו־{ga_sustained} מהתקפות ארוכות."]]
    top = sorted(((v(f"p.{s}.to_goal"), n, s) for n, s in SQ.items() if v(f"p.{s}.to_goal") >= 2), reverse=True)
    if top:
        n_, nm, s = top[0]
        D["goals"].append([f"**One name returns.** {{p.{s}.to_goal}} of the goals began with a ball lost by {b(nm)}. Part of it can be workload.", f"**שם אחד חוזר.** {{p.{s}.to_goal}} מהשערים התחילו באיבוד של {b(nm)}. חלק מזה יכול לנבוע מכמות הכדורים שעוברת דרכו."])
    D["long"] = [["Long balls into their right are completed {lb_BR_ok} of the time ({lb_BR_ok.rank} of {league_n}), into their left {lb_BL_ok} ({lb_BL_ok.rank}). 1st = the fewest completed.", "כדורים ארוכים לצד ימין שלה מגיעים ליעד ב־{lb_BR_ok} מהמקרים (מקום {lb_BR_ok.rank} מ־{league_n}), לצד שמאל ב־{lb_BL_ok} (מקום {lb_BL_ok.rank}). מקום 1 = הכי מעט."]] if "lb_BR_ok" in F and "lb_BL_ok" in F else []
    D["loss"] = [["A loss in their own third led to a shot within 15 seconds {loss_own_pct} of the time, in the final third {loss_fin_pct}.", "איבוד בשליש שלה הוביל לבעיטה תוך 15 שניות ב־{loss_own_pct} מהמקרים, ובשליש האחרון ב־{loss_fin_pct}."]]
    D["phases"] = [["**Trend.** First {h_first_n} matches: {h_first_xg} xG for and {h_first_xga} against a game. Last {h_last_n}: {h_last_xg} and {h_last_xga}.", "**מגמה.** ב־{h_first_n} המשחקים הראשונים: {h_first_xg} xG בעד ו־{h_first_xga} נגד למשחק. ב־{h_last_n} האחרונים: {h_last_xg} ו־{h_last_xga}."],
                   ["**Home and away.** {v_H_xg} xG for and {v_H_xga} against at home, {v_A_xg} and {v_A_xga} away.", "**בית וחוץ.** {v_H_xg} xG בעד ו־{v_H_xga} נגד בבית, {v_A_xg} ו־{v_A_xga} בחוץ."]]
    if "t_top_n" in F:
        D["phases"].append(["**Against the top third of the table:** {t_top_pts} of {t_top_max} points.", "**מול השליש העליון של הטבלה:** {t_top_pts} מ־{t_top_max} נקודות."])
    cards, used = [], set()
    def card(name, en, he, en_t, he_t):
        if name in SQ and name not in used:
            used.add(name); cards.append([f"{b(name)}, {en_t} | {en}", f"{b(name)}, {he_t} | {he}"])
    c = O["creators"][0][0] if O["creators"] else None
    if c in SQ:
        s = SQ[c]; card(c, f"{{p.{s}.made}} shots set up, worth {{p.{s}.made_xg}} xG, and {{p.{s}.a}} assists.", f"הכין {{p.{s}.made}} בעיטות ששוות {{p.{s}.made_xg}} xG, עם {{p.{s}.a}} בישולים.", "the creator", "היוצר")
    for x in O["shooters"][:3]:
        if x[0] in SQ and x[0] not in used:
            s = SQ[x[0]]; hot = v(f"p.{s}.np_g") - v(f"p.{s}.np_xg")
            card(x[0], f"{{p.{s}.np_g}} goals without penalties from {{p.{s}.np_xg}} xG" + (", above expectation, so a slower spell would be normal." if hot > 2 else (", below expectation, so more goals would be normal." if hot < -2 else ".")),
                 f"{{p.{s}.np_g}} שערים בלי פנדלים מ־{{p.{s}.np_xg}} xG" + (", יותר מהצפוי, אז האטה תהיה טבעית." if hot > 2 else (", פחות מהצפוי, אז סביר שיבואו עוד." if hot < -2 else ".")), "the main threat", "האיום המרכזי"); break
    for x in O["high_regainers"]:
        if x[0] in SQ and x[0] not in used:
            s = SQ[x[0]]; card(x[0], f"{{p.{s}.high}} balls won within 40 m of the opponent's goal, the most among the rest of the squad.", f"{{p.{s}.high}} כדורים נחטפו על ידו עד 40 מטר מהשער של היריבה, הכי הרבה מבין שאר הסגל.", "the ball winner", "חוטף הכדורים"); break
    D["cards"] = cards
    kp = next(iter(O["keepers"]), None)
    if kp in SQ and f"p.{SQ[kp]}.sot" in F:
        s = SQ[kp]; D["keeper"] = [[f"**Goalkeeper.** {b(kp)} faced {{p.{s}.sot}} shots on target without penalties, worth {{p.{s}.xgot}} xGOT, and conceded {{p.{s}.conc}}: {{p.{s}.prev}} goals prevented.", f"**השוער.** {b(kp)} ספג {{p.{s}.sot}} בעיטות למסגרת בלי פנדלים, ששוות {{p.{s}.xgot}} xGOT, וספג מהן {{p.{s}.conc}} שערים: {{p.{s}.prev}} שערים שנמנעו."]]
    return D


OK_NUM = [r"\b(?:5|10|15) seconds\b", r"\b40 m\b", r"\bminutes \d\d? to \d\d\b", r"\bper 90\b", r"\b1st = ", r"\b(?:5|10|15) שניות", r"\b40 מטר", r"דקות \d\d? עד \d\d", r"\bל־90\b", r"מקום 1 = "]
WORDS = r"\b(two|three|four|five|six|seven|eight|nine|ten|half|a third|a quarter|twice)\b(?=[\w\s\-]{0,24}\b(goals?|shots?|matches|games|points|passes|corners|assists|xG|losses|chances))"
SUPER = r"\b(best|worst|most|fewest|lowest|highest)\b(?=[^.;:]{0,60}\b(?:league|division)\b)"


def check(D):
    err = []
    for k, rows in D.items():
        for pair in rows:
            if len(pair) != 2 or not all(pair):
                err.append((k, "English and Hebrew are both needed", str(pair)[:80])); continue
            a, h = [sorted(TOK.findall(t)) for t in pair]
            if a != h:
                err.append((k, "the two languages use different facts", str(set(a) ^ set(h))[:120]))
            for t in pair:
                for m in TOK.finditer(t):
                    f = F.get(m.group(1))
                    if f is None or (m.group(2) == "rank" and "rank_s" not in f) or (m.group(2) == "avg" and "avg_s" not in f):
                        err.append((k, "no such fact", m.group(0)))
                q = TOK.sub("\u00a7", t.replace(CLUB, "\u00a7"))          # "Schalke 04" is a name, not a number
                for p in OK_NUM:
                    q = re.sub(p, "", q)
                err += [(k, "a number typed by hand", m.group(0)) for m in re.finditer(r"\d[\d.,:%\-\u2013]*", q)] + [(k, "a number in words", m.group(0)) for m in re.finditer(WORDS, q, re.I)]
                for s in re.split(r"(?<=[.;:!?])\s+", t):
                    if re.search(SUPER, TOK.sub("\u00a7", s), re.I) and k not in ("what", "weak", "h1") and not any("rank" in F.get(m.group(1), {}) and (F[m.group(1)]["rank"] <= 3 or F[m.group(1)]["rank"] >= N - 2) for m in TOK.finditer(s)):
                        err.append((k, "a league superlative without a rank", s[:80]))
    return err


def fill(t, he):
    def sub(m):
        f = F[m.group(1)]; q = m.group(2)
        return str(f["rank"] if he else f["rank_s"]) if q == "rank" else str(f["avg_s"] if q else f["s"])
    t = re.sub(r"&(?!\w+;)", "&amp;", TOK.sub(sub, t))
    if he:                                                                   # "1 שערים" -> "שער אחד"
        for many, one in (("שערים", "שער אחד"), ("ניצחונות", "ניצחון אחד"), ("הפסדים", "הפסד אחד"), ("נקודות", "נקודה אחת"), ("בעיטות", "בעיטה אחת"), ("בישולים", "בישול אחד"), ("קרנות", "קרן אחת"), ("כדורים", "כדור אחד")):
            t = re.sub(rf"(?<![\d.,])1 {many}", one, t).replace("־" + one, one)              # "ו־1 הפסדים" -> "והפסד אחד"
    else:
        t = re.sub(r"(?<![\d.,])1 (goal|point|shot|assist|corner|error|ball|match|attack|win|defeat)(?:e?s)\b", r"1 \1", t)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)


NAME_HE = CLUB
_he = (jread(os.path.join(RS, "leagues", "teams_he.json"), {}) or {})
for _k, _v in _he.items():
    if isinstance(_v, dict):
        _v = _v.get(CLUB) or _v.get(ascii_name(CLUB))
        if _v:
            NAME_HE = _v[0] if isinstance(_v, list) else _v
    elif ascii_name(_k) == ascii_name(CLUB):
        NAME_HE = _v[0] if isinstance(_v, list) else _v
D = draft()
HW = jread(HAND, {}) or {}
SHIFT = 5                    # a rank that moved this many places since the text was written: the sentence goes back to the rules


def snapshot(text):
    """The ranks each written slot leans on: tactics.py --stamp keeps them in the club's text file."""
    return {k: {m.group(1): F[m.group(1)]["rank"] for p in rows for m in TOK.finditer(p[0]) if "rank" in F.get(m.group(1), {})} for k, rows in text.items()}


def current(text, seen):
    """The written slots that still hold: the tactics stay from round to round, only the numbers in them change. One whose facts are gone, or whose rank moved, gives its place to the rule's sentence."""
    out = {}
    for k, rows in text.items():
        toks = {m.group(1) for p in rows for t in p for m in TOK.finditer(t)}
        if all(t in F for t in toks) and all(abs(F[t]["rank"] - n) < SHIFT for t, n in (seen.get(k) or {}).items() if "rank" in F.get(t, {})):
            out[k] = rows
    return out


OWN = current(HW.get("text") or {}, HW.get("ranks") or {})
D.update(OWN)
ERR = check(D)
RANKS = ("goals_pg", "xg_pg", "shots_pg", "box_entry_pg", "poss", "long_share", "gk_short_pct", "ppda", "passes_per_regain", "regain_high_pg", "high_regain_shot_pg", "cp5_pct", "def_height",
         "goalsA_pg", "xgA_pg", "shotsA_pg", "opp_box_entry_pg", "xg_per_shotA", "bigA_pg", "trans_xg_pg", "gk_prevented")
r1 = lambda x: None if x is None else round(x, 1)
core = sorted(O["shape"]["nodes"], key=lambda n: (-n["starts"], -n["n"]))[:11]
cn = [n["name"] for n in core]
gs = O["gameState_tp"]
OUT = {} if ERR else {
    "n": len(O["results"]), "last": F["last_date"]["v"], "own": bool(OWN), "sel": SEL, "ucl": len(O.get("ucl") or []), "N": N,
    "t": {k: [[fill(e, False), fill(h, True)] for e, h in rows] for k, rows in D.items() if rows},
    "rk": [[k, F[k]["s"], F[k]["avg_s"], F[k]["rank"]] for k in RANKS],
    "recv": [[r["name"], r["n"], r["lost_pct"], r["fwd_pct"]] for r in O["own_half_recv"][:9]],
    "shape": [[n["name"], n["n"], n["x"], n["y"]] for n in core], "links": [[cn.index(l["a"]), cn.index(l["b"]), l["n"]] for l in O["shape"]["links"] if l["a"] in cn and l["b"] in cn and l["n"] >= max(12, 3.3 * len(O["results"]))],
    "form": O["formations"],
    "goals": [[g["date"][:10], g["opp"], g["min"], g["who"], g["type"], g["side"], g["xg"], g["note"], g.get("note_he") or g["note"], g["mid"]] for g in GOALS],
    "longs": [[r1(r["x"]), r1(r["y"]), r1(r["ex"]), r1(r["ey"]), int(r["shot"])] for r in O["opp_long_rows"] if r["ok"] == 1],
    "lb": [[k[1], F[f"lb_{k}_n"]["v"], F[f"lb_{k}_ok"]["s"], F[f"lb_{k}_ok"]["rank"], F[f"lb_{k}_shots"]["v"], F[f"lb_{k}_g"]["v"]] for k in ("BR", "BC", "BL") if f"lb_{k}_n" in F],
    "loss": [[r1(r["x"]), r1(r["y"]), round(r["xg"], 2), int(bool(r["goal"])), r["who"]] for r in O["losses_to_shots"]],
    "crea": [[c[0], c[1], c[2], c[3]] for c in O["creators"][:7]], "assist": [[k, x["n"], x["xg"], x["g"]] for k, x in sorted(O["for_by_assist"].items(), key=lambda q: -q[1]["xg"])],
    "state": [[k, *gs[k][:3]] for k in ("lead", "level", "trail") if k in gs],
    "tiers": [[k, t["n"], t["pts"], t["gf"], t["ga"], round(t["xg"] / t["n"], 2), round(t["xga"] / t["n"], 2)] for k, t in O["tiers"].items()],
    "res": [[r["opp"], r["ha"], r["gf"], r["ga"], round(r["xg"], 2), round(r["xga"], 2), r["id"]] for r in O["results"]],
    "pl": [[p["name"], p["pos"], p["mins"], p["g"], p["a"], p["xg"], p["xa"], round(p["pv"]["pv"] * 90 / p["pv"]["mins"], 2) if p["pv"] else None, p["role"]["best"] if p["role"] else None, p["role"]["best_score"] if p["role"] else None,
            *([round(p["onoff"]["on_f"] - p["onoff"]["off_f"], 2), round(p["onoff"]["on_a"] - p["onoff"]["off_a"], 2)] if p["onoff"]["off_m"] >= 270 and p["onoff"]["off_f"] is not None and p["onoff"]["on_f"] is not None else [None, None])] for p in O["players"][:16]]}
