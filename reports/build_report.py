"""Builds reports/report.pdf. Run from the project folder: python reports/build_report.py"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Table

DASHBOARD_URL = "PASTE YOUR DASHBOARD LINK HERE"
REPO_URL = "https://github.com/Devputta/Zippto-Night-Owl"

# DejaVu has the rupee sign; it ships with matplotlib, so this works on Windows too
fonts = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("D", str(fonts / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DB", str(fonts / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFontFamily("D", normal="D", bold="DB", italic="D", boldItalic="DB")
S = getSampleStyleSheet()
for name in ["Title", "Heading1", "Heading2", "BodyText"]:
    S[name].fontName = "D" if name == "BodyText" else "DB"
S["BodyText"].fontSize, S["BodyText"].leading, S["BodyText"].spaceAfter = 9.5, 13.5, 5
cell = S["BodyText"].clone("cell", fontSize=8.5, leading=11, spaceAfter=0)
story = []


def h(text, level="Heading2"):
    story.append(Paragraph(text, S[level]))


def p(*texts):
    story.extend(Paragraph(t, S["BodyText"]) for t in texts)


def table(rows, widths):
    body = [[Paragraph(f"<b>{c}</b>" if i == 0 else str(c), cell) for c in r] for i, r in enumerate(rows)]
    t = Table(body, colWidths=widths, repeatRows=1)
    t.setStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDEBFB"))])
    story.extend([t, Paragraph("", S["BodyText"])])


# 1. CFO memo
h("CFO memo: should Zippto keep midnight–4 AM delivery?", "Heading1")
h("Decision")
p("<b>Do not continue nights in their current form.</b> End free night delivery now. In Gurugram and Hyderabad, "
  "cut the number of night stores. Keep Bengaluru and Mumbai for 4 more weeks and close them too if they do not "
  "reach break-even.")
h("Evidence (8 weeks from 28 September)")
p("1. <b>Each night order loses ₹21.52</b>, while a day order earns ₹97.17. The total night loss is about ₹6.3 lakh. "
  "Riders cost ₹58 per night order against ₹34.81 by day, and night stores add ₹70.23 per order.",
  "2. <b>Free delivery costs more than it brings.</b> It raised night orders per user by 14.9%, but lowered night "
  "margin per assigned user by ₹12.48 (95% CI ₹10.80 to ₹14.16), before store cost.",
  "3. <b>The lift faded</b> from 37% in week 1 to 0% in week 8, so it has not shown a lasting habit.")
h("What this does not fix")
p("Charging for delivery is not enough on its own. The control group earned about ₹62 per night order before store "
  "cost, still below the ₹70 store cost. A store needs about 47 night orders to break even and averages about 33. "
  "With 2 night stores instead of 4, Gurugram and Hyderabad would be close to break-even (about −₹1 per order), "
  "but only if they kept every order and rider cost did not change.")
h("Risks")
p("Demand may fall when the fee returns. Fewer stores may mean later deliveries. Eight weeks is too short to judge "
  "long-term habit, and night customers' effect on day orders has not been measured.")
h("Review in 4 weeks")
p("Margin per night order, night orders per store-night, night on-time rate (80.3% now) and repeat rate (85.7% now).")
story.append(PageBreak())

# 2. Data quality
h("Data quality", "Heading1")
table([["Issue", "Rows affected", "Fix"],
       ["Timestamps in UTC (legacy_pos)", "102,224 raw", "Added 5h30m before any night or date filter"],
       ["City spellings", "13 spellings", "Trimmed, lower-cased and mapped to 4 cities"],
       ["Orders logged more than once", "3,702 removed (1,133 are exact copies)", "Kept one row per order_id and status"],
       ["Test orders", "917 raw; 900 after duplicates", "Removed"],
       ["Refunds as negative rows (id ends -R)", "10,128 raw; 10,005 after cleaning", "Removed suffix and matched all to delivered orders"],
       ["Cancelled orders", "8,661", "Excluded from delivered-order measures"]], [170, 130, 215])
table([["Stage", "Rows"], ["Raw", "340,249"], ["After removing duplicates", "336,547"],
       ["After removing test rows", "335,647"], ["of which delivered / refunded / cancelled", "316,981 / 10,005 / 8,661"]],
      [260, 255])
p("No delivered order is missing its delivery time, so the on-time rate uses all delivered orders.")

# 3. Unit economics
h("Unit economics (per order, since launch)", "Heading1")
table([["", "Day", "Night"], ["GMV", "₹575.30", "₹475.08"], ["Discount", "₹11.73", "₹10.84"],
       ["22% of (GMV − discount) + delivery fee", "₹138.99", "₹113.71"], ["Rider", "₹34.81", "₹58.00"],
       ["Packaging", "₹7.00", "₹7.00"], ["Night store", "₹0.00", "₹70.23"],
       ["<b>Contribution margin</b>", "<b>₹97.17</b>", "<b>−₹21.52</b>"]], [260, 125, 130])
p("<b>Margin per order by hour band and city</b> (query: sql/03_unit_economics.sql)")
table([["Hour band", "Bengaluru", "Gurugram", "Hyderabad", "Mumbai"],
       ["00-04", "−₹1.77", "−₹50.65", "−₹52.14", "−₹9.41"], ["04-10", "₹98.01", "₹97.75", "₹97.38", "₹97.37"],
       ["10-16", "₹98.86", "₹98.79", "₹97.53", "₹98.29"], ["16-20", "₹96.97", "₹98.29", "₹97.89", "₹97.32"],
       ["20-24", "₹94.44", "₹95.43", "₹95.72", "₹95.52"]], [103] * 5)
p("Assumptions: the night store cost is ₹2,300 × 16 stores × 56 nights, including any night without orders. "
  "Refunds are not deducted because the cost sheet definition does not include them. Deducting refunded GMV in full "
  "would take the night figure to −₹34.44.")
story.append(PageBreak())

# 4. Experiment
h("Experiment: free delivery against control", "Heading1")
p("<b>Randomisation:</b> 21,098 free delivery and 20,902 control users (p = 0.339). No significant difference in "
  "pre-launch orders per user (3.408 against 3.414, p = 0.826), city (p = 0.492) or signup month (p = 0.089).")
table([["Measure", "Free", "Control", "Difference (95% CI)", "p"],
       ["Users with a night order", "21.5%", "21.2%", "+0.4 points (−0.4 to +1.1)", "0.377"],
       ["Night orders per assigned user", "0.747", "0.650", "+0.097 (0.067 to 0.126)", "&lt;0.001"],
       ["AOV per night buyer", "₹473.89", "₹474.34", "−₹0.45 (−6.45 to 5.56)", "0.884"],
       ["Night margin per user, before store cost", "₹27.82", "₹40.30", "−₹12.48 (−14.16 to −10.80)", "&lt;0.001"]],
      [170, 60, 60, 170, 55])
free = [36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0]
plt.figure(figsize=(7, 2.6))
plt.bar(range(1, 9), free, color="#8B7CF6")
plt.title("Lift in night orders per assigned user, by week")
plt.ylabel("%")
plt.tight_layout()
chart = Path(__file__).parent / "weekly_lift.png"
plt.savefig(chart, dpi=200)
story.append(Image(str(chart), width=480, height=178))
p("<b>Novelty effect:</b> the lift shrinks over time, which fits a novelty effect. Week 8 is a single week, so the "
  "true long-run lift may be above zero. AOV is compared only among buyers, so it is not a fully randomised comparison.")

# 5. Answers
h("The 12 questions", "Heading1")
table([["#", "Question", "Answer"],
       [1, "Delivered orders after cleaning", "316,981"],
       [2, "Net GMV by city since launch", "Bengaluru ₹3,21,23,772; Mumbai ₹2,91,64,027; Gurugram ₹1,70,17,373; Hyderabad ₹1,68,15,853"],
       [3, "Night share of orders", "16.89%"], [4, "AOV, night / day", "₹475.08 / ₹575.30"],
       [5, "On-time, night / day", "80.31% / 66.58%"], [6, "Margin per order, night / day", "−₹21.52 / ₹97.17"],
       [7, "Most negative city per night order", "Hyderabad (−₹52.14)"], [8, "Night repeat rate", "85.72%"],
       [9, "Refund rate, night / day", "2.72% / 1.81%"], [10, "Duplicate rows removed", "3,702"],
       [11, "Raw rows in UTC", "102,224"], [12, "Night orders per user, free / control", "0.747 / 0.650 (+14.85%)"]],
      [25, 190, 300])

# 6. Dashboard and AI judgment
h("Dashboard", "Heading1")
p(f"Live dashboard: {DASHBOARD_URL}", f"Code: {REPO_URL}")
h("AI judgment", "Heading1")
p("<b>Where AI helped:</b> an AI assistant (Claude) wrote the first versions of the cleaning SQL, the queries, the "
  "experiment script, the dashboard and this report.",
  "<b>How it was checked:</b> I ran the code on my own machine and compared the outputs. A second AI reviewed the "
  "project, and its concerns were tested against the data.",
  "<b>Where AI was wrong:</b> the dashboard's first “Reset filters” button passed an automated test but did not "
  "clear the filters in my browser. The assistant's first refund join also matched nothing, giving a 0% refund rate, "
  "and it missed the city and signup balance checks until the second review. The second AI reported 8,769 night "
  "orders; a recount from the raw file gave 29,343.")

story.append(PageBreak())
h("Appendix: queries", "Heading1")
p("The cleaned orders table used below is built by sql/01_clean.sql.")
story.append(Preformatted(Path("sql/02_questions.sql").read_text(), S["Code"].clone("q", fontSize=6.5, leading=8),
                          maxLineLength=125))
SimpleDocTemplate("reports/report.pdf", leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=36,
                  title="Zippto Night Owl").build(story)
print("saved reports/report.pdf")
