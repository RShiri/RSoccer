/* Hebrew for the text the shared pages draw in JS (loaded right after portfolio-content.js on every competition page).
   RS_I18N: exact English text -> Hebrew (brand.js swaps it both ways). A competition's own portfolio-content.js wins
   where it has the same key. RS_I18N_RX: [pattern, replacement] for texts with numbers or names in them, matched on the
   whole trimmed text (rsoccer.js applies them in Hebrew mode and puts the English back on the way out).
   Written in Champions League's terms like the rest of site/: make_pages.py renames the competition per site.
   Keep player and club names, competition names and the usual abbreviations (xG, xA, PPDA, xPts) in English. */
(function () {
  var ADD = {
    // ---- Standouts
    "Average": "ממוצע", "Std dev (σ)": "סטיית תקן (σ)", "Anomalies (2σ+)": "חריגים (2σ ומעלה)", "Highest value": "הערך הגבוה ביותר",
    "Leader vs average": "המוביל מול הממוצע",
    "🧭 Midfield roles": "🧭 תפקידי קשר", "🧭 Winger roles": "🧭 תפקידי כנף", "🧭 Striker roles": "🧭 תפקידי חלוץ", "🧭 Centre-back roles": "🧭 תפקידי בלם",
    "Top scorer": "מלך השערים", "Most assists": "מלך הבישולים", "Highest xG": "ה־xG הגבוה ביותר", "Best avg rating": "הציון הממוצע הגבוה ביותר",
    "Top scorers": "מובילי השערים", "Goals scored.": "שערים שהובקעו.", "Goals per 90'": "שערים ל־90 דקות", "Dribbles per 90'": "דריבלים ל־90 דקות",
    "Best shot conversion": "אחוז ההמרה הטוב ביותר", "Goals per shot %, min. 5 attempts.": "אחוז שערים מבעיטות, מינימום 5 בעיטות.",
    "Assists provided.": "בישולים.", "Goal involvements": "מעורבות בשערים", "Goals + assists combined.": "שערים ובישולים יחד.",
    "Highest average rating": "הציון הממוצע הגבוה ביותר", "Match rating, min. 2 games.": "ציון משחק, מינימום 2 משחקים.",
    "Most clinical finishers": "המסיימים הקטלניים ביותר", "Wasteful in front of goal": "בזבזנים מול השער", "Forward efficiency": "יעילות התקפית",
    "Chances created per 90'": "מצבים שנוצרו ל־90 דקות", "Most shots on target": "הכי הרבה בעיטות למסגרת", "Shots that hit the target.": "בעיטות שפגעו במסגרת.",
    "Most shots taken": "הכי הרבה בעיטות", "Total attempts.": "סך כל הבעיטות.", "Passes per 90'": "מסירות ל־90 דקות", "Tackles per 90'": "תיקולים ל־90 דקות",
    "Interceptions per 90'": "חטיפות ל־90 דקות", "Defending value per 90'": "ערך הגנתי ל־90 דקות",
    "Not enough data yet": "אין עדיין מספיק נתונים", "No player data yet": "אין עדיין נתוני שחקנים", "Loading…": "טוען…",
    "Player stats appear once matches are deep-scraped.": "נתוני השחקנים יופיעו אחרי שהמשחקים ייסרקו לעומק.",
    "No players match these filters": "אין שחקנים שמתאימים לסינון", "Lower the minimum minutes or clear the position filter.": "הורידו את מינימום הדקות או נקו את סינון העמדה.",
    "Expected goals (xG) →": "שערים צפויים (xG) →", "Goals →": "שערים →", "spotlight": "בזרקור",
    // ---- Player Lab
    "All": "הכול", "Apps": "הופעות", "Minutes": "דקות", "Key Passes": "מסירות מפתח", "Pass%": "דיוק מסירות", "Prog Passes": "מסירות מתקדמות",
    "Prog Carries": "הובלות מתקדמות", "Avg Rating": "ציון ממוצע", "Def PV/90": "ערך הגנתי ל־90", "Take-ons": "דריבלים", "Goals vs xG": "שערים מול xG",
    // ---- Team Lab
    "Goals from shots": "שערים מבעיטות", "Total xG": "סך xG", "xG per shot": "xG לבעיטה", "All teams — shot map": "כל הקבוצות — מפת בעיטות",
    "Net positive (makes more than it allows)": "מאזן חיובי (יותר כניסות משהיא מאפשרת)", "Net negative": "מאזן שלילי",
    "Dominant": "שולטת", "Tight · low-event": "צמוד · מעט אירועים", "Tight": "צמוד", "Open · end-to-end": "פתוח · מצד לצד", "Open": "פתוח",
    "Under pressure": "תחת לחץ", "Pressed": "לחוצה", "Entries made per game →": "כניסות לשליש האחרון למשחק →",
    "Entries allowed per game (fewer ↑)": "כניסות שהותרו ליריבה למשחק (פחות ↑)", "vs avg": "מול הממוצע",
    "SoT/g": "למסגרת/מש׳", "Poss%": "החזקה %", "BigCh/g": "הזד׳ גדולות/מש׳", "Km/g": "ק״מ/מש׳",
    // ---- xG analysis
    "Dashed line = got exactly the points the xG says they earned. Above it = lucky, below = unlucky.":
      "הקו המקווקו = קיבלו בדיוק את הנקודות שה־xG אומר שהרוויחו. מעליו = מזל, מתחתיו = חוסר מזל.",
    "xG favoured": "המועדפת לפי xG", "avg": "ממוצע",
    "xG created in the game · below each bar: avg xG → avg goals actually scored": "xG שנוצר במשחק · מתחת לכל עמודה: xG ממוצע ← שערים ממוצעים בפועל",
    // ---- Projection
    "Projected league-phase winner": "המנצחת החזויה בשלב הליגה", "1st": "ראשונה", "Top 8": "8 הראשונות", "Top 24": "24 הראשונות", "Out": "הודחה",
    // ---- Data
    "Match →": "למשחק ←", "Match Centre: maps, lineups and a downloadable image": "מרכז המשחק: מפות, הרכבים ותמונה להורדה",
    // ---- Match Centre
    "Expected goals (xG):": "שערים צפויים (xG):", "No detailed data for this match (it may not have shot/pass events yet).": "אין נתונים מפורטים למשחק הזה (ייתכן שאין לו עדיין אירועי בעיטות ומסירות).",
    "← Back to all matches": "→ חזרה לכל המשחקים", "win": "ניצחון", "Draw —": "תיקו —",
    "Each dot is an on-target shot, placed where it was aimed in the goal. Click one for details.": "כל נקודה היא בעיטה למסגרת, במקום בשער שאליו כוונה. לחצו על אחת לפרטים.",
    "dashed = incomplete · dot = start": "מקווקו = לא הושלמה · נקודה = התחלה",
    "● = where the take-on happened · → carry direction (next touch)": "● = מקום הדריבל · → כיוון ההובלה (הנגיעה הבאה)",
    "Min · G/A · Rating": "דק׳ · ש/ב · ציון", "Sub": "מחליף", "rating coloured by value · min = minutes played": "הציון צבוע לפי ערכו · דק׳ = דקות משחק",
    "▶ Play": "▶ הפעלה", "⤓ Download video": "⤓ הורדת וידאו", "Touch (shirt #)": "נגיעה (מס׳ חולצה)", "Shot (xG)": "בעיטה (xG)", "Carry / dribble": "הובלה / דריבל",
    "Goal!": "שער!", "Expected goals (xG, FotMob)": "שערים צפויים (xG, FotMob)", "More match stats": "עוד נתוני משחק", "Corners": "קרנות",
    "Shots inside box": "בעיטות מתוך הרחבה", "Shots outside box": "בעיטות מחוץ לרחבה",
    "Touches in opposition box": "נגיעות ברחבת היריבה", "Passes into final third": "מסירות לשליש האחרון", "Line-breaking passes": "מסירות ששוברות קווים",
    "Source: FotMob": "מקור: FotMob", "Sprints": "ספרינטים", "Top speed (km/h)": "מהירות שיא (קמ״ש)", "Distance covered (km)": "מרחק ריצה (ק״מ)",
    "unassisted": "ללא בישול", "Hit woodwork": "פגיעות בקורה או בעמוד", "Offsides": "נבדלים", "Yellow cards": "כרטיסים צהובים", "Red cards": "כרטיסים אדומים", "Fouls committed": "עבירות",
    "Throws": "זריקות חוץ", "Goal kicks": "בעיטות שער", "Free kicks": "בעיטות חופשיות", "Accurate long balls": "כדורים ארוכים מדויקים",
    "Accurate crosses": "הגבהות מדויקות", "Tackles won": "תיקולים מוצלחים", "Recoveries": "החזרות כדור", "Expected assists (xA)": "בישולים צפויים (xA)",
    "Expected goals on target (xGOT)": "שערים צפויים מבעיטות למסגרת (xGOT)", "Big chances missed": "הזדמנויות גדולות שהוחמצו", "Keeper saves": "הצלות שוער"
  };
  var D = window.RS_I18N = window.RS_I18N || {};
  for (var k in ADD) if (!Object.prototype.hasOwnProperty.call(D, k)) D[k] = ADD[k];

  var LG = { "Champions League": "ליגת האלופות", "Premier League": "פרמייר ליג", "Champions League": "ליגת האלופות", "Serie A": "סרייה A", "Bundesliga": "בונדסליגה", "Ligue 1": "ליגה 1" };
  var POS = { GK: "שוער", DF: "מגן", MF: "קשר", FW: "חלוץ" };
  function n(x, one, many) { return +x === 1 ? one : x + " " + many; }
  window.RS_I18N_RX = (window.RS_I18N_RX || []).concat([
    // Standouts boards
    [/^(\d+) total$/, "$1 בסך הכול"], [/^average ([\d.,−-]+)$/, "ממוצע $1"], [/^(\d+)G \/ (\d+) shots$/, "$1 שערים מ־$2 בעיטות"], [/^(\d+) gms$/, "$1 משחקים"],
    [/^(\d+) npG, (\d+) BC missed$/, "$1 שערים לא מפנדל, $2 החמצות גדולות"], [/^(\d+) shots$/, "$1 בעיטות"], [/^(\d+)G$/, "$1 שערים"],
    [/^(\d+)G (\d+)A$/, "$1 שערים, $2 בישולים"], [/^(\d+)G vs ([\d.]+) xG$/, "$1 שערים מול $2 xG"], [/^(\d+) actions$/, "$1 פעולות"],
    [/^(.+) per 90, min\. (\d+) mins\.$/, function (m, what, k) {
      var W = { "Goals": "שערים", "Successful dribbles": "דריבלים מוצלחים", "Key passes": "מסירות מפתח", "Passes": "מסירות", "Tackles": "תיקולים", "Interceptions": "חטיפות" };
      return (W[what] || what) + " ל־90 דקות, מינימום " + k + " דקות.";
    }],
    [/^Goals per 90 minutes, min\. (\d+) mins\.$/, "שערים ל־90 דקות, מינימום $1 דקות."],
    [/^Non-penalty goals ÷ \(npxG \+ xG of missed big chances\), min\. (\d+) mins, 1\.0 combined xG\.$/,
      "שערים שלא מפנדל ÷ (npxG + xG של הזדמנויות גדולות שהוחמצו), מינימום $1 דקות ו־1.0 xG משולב."],
    // Player Lab
    [/^(.+) · (GK|DF|MF|FW)( ·)?$/, function (m, t, p, e) { return t + " · " + POS[p] + (e || ""); }],
    [/^(\d+) shots · (\d+) on target · (\d+) goals · (\d+)% conv$/, "$1 בעיטות · $2 למסגרת · $3 שערים · המרה של $4%"],
    [/^(\d+) take-ons · (\d+) won · (\d+) lost · (\d+%)$/, "$1 דריבלים · $2 הצליחו · $3 נכשלו · $4"],
    [/^(\d+) passes · (\d+) complete · (\d+) incomplete · (\d+%)$/, "$1 מסירות · $2 הושלמו · $3 לא הושלמו · $4"],
    [/^(\d+) progressive · (\d+)% of passes$/, "$1 מתקדמות · $2% מהמסירות"],
    // Team Lab
    [/^\+(\d+) own goals? in scores$/, "ועוד $1 שערים עצמיים בתוצאות"], [/^· (\d+) shots · (\d+) goals · ([\d.]+) xG$/, "· $1 בעיטות · $2 שערים · $3 xG"],
    [/^League average: ([\d.]+) made · ([\d.]+) allowed$/, "ממוצע הליגה: $1 כניסות · $2 כניסות של היריבה"],
    // xG tab, data tab, pages' footers
    [/^(.+) v (.+)$/, "$1 נגד $2"], [/^(\d+) rows · (.+) · CSV$/, "$1 שורות · $2 · CSV"],
    [/^Team page · season (\S+) · (\d+) matches with event data · generated (.+)$/, "עמוד קבוצה · עונה $1 · $2 משחקים עם נתוני אירועים · נבנה ב־$3"],
    [/^Club comparison · season (\S+) · generated (.+)$/, "השוואת קבוצות · עונה $1 · נבנה ב־$2"],
    // Match Centre
    [/^· model-estimated from (\d+) shots$/, "· הערכת המודל מתוך $1 בעיטות"], [/^· FotMob xG from (\d+) shots$/, "· xG של FotMob מתוך $1 בעיטות"],
    [/^(.*) · (Champions League|Premier League|Champions League|Serie A|Bundesliga|Ligue 1) (\d{4}\/\d{2})$/, function (m, a, l, s) { return a + " · " + LG[l] + " " + s; }],
    [/^⚽ (.+) \(P\)$/, "⚽ $1 (פנדל)"], [/^⚽ (.+) \(OG\)$/, "⚽ $1 (עצמי)"], [/^(.+) \(pen\)$/, "$1 (פנדל)"], [/^(.+) \(OG\)$/, "$1 (עצמי)"],
    [/^xG \((\d+) goals?\)$/, function (m, g) { return "xG (" + n(g, "שער אחד", "שערים") + ")"; }],
    [/^(\d+) on target · (.+)$/, "$1 למסגרת · $2"], [/^Fastest: (.+)$/, "המהירים ביותר: $1"],
    [/^(\d+) dribbles · (\d+) successful \((\d+%)\) · up to (\d+)'$/, "$1 דריבלים · $2 מוצלחים ($3) · עד הדקה ה־$4"],
    [/^(.+) · (\d+) touches · (\d+) min$/, "$1 · $2 נגיעות · $3 דק׳"],
    [/^(\d+) players? · (\d+) pass(?:es)? · (\d+) dribbles?$/, "$1 שחקנים · $2 מסירות · $3 דריבלים"], [/^(\d+) cross(?:es)?$/, "$1 הגבהות"],
    [/^(.+) attacking (→|▶)$/, "$1 בהתקפה $2"], [/^(◀|←) (.+) attacking$/, "$1 $2 בהתקפה"]
  ]);
})();
