"""Builds reports/report.pdf. Run from the project folder after run.py:  python reports/build_report.py"""
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate,
                                Paragraph, Preformatted, Spacer, Table)
from reportlab.platypus.tableofcontents import TableOfContents

# ---- EDIT THESE ----
AUTHOR = "MAHADEVU M P (BE)"
EMAIL = "mahadevump657@gmail.com"
ABOUT = "Education: BE. Applying for: Data Analyst (Gen AI), Build."
# --------------------
REPO = "https://github.com/Devputta/Zippto-Night-Owl"
DASH = "https://zippto-night-owl-mp.streamlit.app"
PURPLE, GOLD = "#7C6CE0", "#E5A800"

fonts = Path(matplotlib.get_data_path()) / "fonts" / "ttf"


def times(windows_name, linux_name):  # Times New Roman on Windows, its look-alike elsewhere
    win = Path("C:/Windows/Fonts") / windows_name
    return str(win if win.exists() else Path("/usr/share/fonts/truetype/liberation") / linux_name)


pdfmetrics.registerFont(TTFont("T", times("times.ttf", "LiberationSerif-Regular.ttf")))
pdfmetrics.registerFont(TTFont("TB", times("timesbd.ttf", "LiberationSerif-Bold.ttf")))
pdfmetrics.registerFont(TTFont("TI", times("timesi.ttf", "LiberationSerif-Italic.ttf")))
pdfmetrics.registerFont(TTFont("Sym", str(fonts / "DejaVuSerif.ttf")))  # only if a font lacks the rupee sign
pdfmetrics.registerFontFamily("T", normal="T", bold="TB", italic="TI", boldItalic="TB")
HAS_RUPEE = ord("₹") in pdfmetrics.getFont("T").face.charToGlyph
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "Liberation Serif", "DejaVu Serif"]
_Paragraph = Paragraph


def Paragraph(text, style, **kw):
    if not HAS_RUPEE:
        text = text.replace("₹", '<font name="Sym">₹</font>')
    return _Paragraph(text, style, **kw)


H1 = ParagraphStyle("H1", fontName="TB", fontSize=16, leading=21, spaceAfter=10)
H2 = ParagraphStyle("H2", fontName="TB", fontSize=14, leading=19, spaceBefore=8, spaceAfter=6)
P = ParagraphStyle("P", fontName="T", fontSize=12, leading=17, spaceAfter=7, alignment=4)
CELL = ParagraphStyle("C", parent=P, fontSize=10, leading=13, spaceAfter=0, alignment=0)
CAP = ParagraphStyle("Cap", parent=CELL, alignment=1, spaceBefore=4, spaceAfter=12)
CENTER = ParagraphStyle("Ce", parent=P, alignment=1)

story, counts = [], {"Figure": 0, "Table": 0}


class Report(BaseDocTemplate):
    def afterFlowable(self, f):  # fills the contents, figure and table indexes
        if hasattr(f, "index_as"):
            kind, level, text = f.index_as
            key = f"entry{id(f)}"
            self.canv.bookmarkPage(key)
            self.notify(kind, (level, text, self.page, key))


def border(canvas, doc):
    canvas.setLineWidth(1)
    canvas.rect(28, 28, A4[0] - 56, A4[1] - 56)
    canvas.setFont("T", 11)
    canvas.drawRightString(A4[0] - 40, 38, f"Page {doc.page}")  # footer, bottom right
    canvas.drawCentredString(A4[0] / 2, A4[1] - 45, "Zippto Night Owl: Project Report")  # header
    canvas.setLineWidth(0.5)
    canvas.line(40, A4[1] - 52, A4[0] - 40, A4[1] - 52)


def heading(text, style, level):
    para = Paragraph(text, style)
    para.index_as = ("TOCEntry", level, text)
    story.append(para)


def chapter(text):
    story.append(PageBreak())
    heading(text, H1, 0)


def sub(text):
    heading(text, H2, 1)


def p(*texts):
    story.extend(Paragraph(t, P) for t in texts)


def bullets(*items):
    story.extend(Paragraph(t, ParagraphStyle("b", parent=P, leftIndent=16, alignment=0), bulletText="•") for t in items)


def caption(kind, text):
    counts[kind] += 1
    label = f"{kind} {counts[kind]}: {text}"
    para = Paragraph(label, CAP)
    para.index_as = (kind, 0, label)
    return para


def table(title, rows, widths):
    body = [[Paragraph(f"<b>{c}</b>" if i == 0 else str(c), CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(body, colWidths=widths, repeatRows=1)
    t.setStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDEBFB"))])
    story.append(KeepTogether([t, caption("Table", title)]))


EXPLAIN = {
 "Solution workflow": "The project starts with the raw CSV files supplied with the brief. DuckDB SQL cleans them once into a single orders table. That table feeds the 12 questions, the margin calculation and the experiment analysis. The same results then appear in the dashboard and in this report, so the figures stay consistent.",
 "Data cleaning flow": "The diagram shows how the row count changes at each cleaning step. Timestamps are first converted to IST, so that each order falls in the correct day or night band. Removing 3,702 repeated rows and 900 test rows leaves 335,647 rows. Of these, 316,981 are delivered orders, which are used to answer the business questions.",
 "Weekly orders, day and night": "The upper panel shows day orders and the lower panel shows night orders for each calendar week. Night orders appear only from the launch on 28 September 2026. The two panels use separate scales because night volume is much smaller. After launch, night orders form 16.89% of all delivered orders, so the fixed store cost is shared by relatively few orders.",
 "Orders by hour since launch": "Each bar counts delivered orders placed in that hour since launch. Purple bars are the night hours from 00:00 up to 04:00 IST, and gold bars are the day hours. The night hours together carry 16.89% of orders. Night stores must stay open for all four hours, so volume in every hour matters for the store cost.",
 "Rider cost by hour": "The bars come from the cost sheet and show the rider cost of one order in each hour. Night hours, shown in purple, cost more than day hours. The average rider cost per order is ₹58.00 at night against ₹34.81 by day. This difference reduces the margin of every night order, before any store cost is added.",
 "Night margin per order by city": "Each bar is the night contribution margin per order, including the night store cost. All four cities are below zero. Hyderabad (−₹52.14) and Gurugram (−₹50.65) lose the most, while Mumbai (−₹9.41) and Bengaluru (−₹1.77) are much closer to break-even. This is why the recommendation treats the two pairs of cities differently.",
 "Weekly lift in night orders per user": "Lift is how much higher night orders per assigned user were with free delivery than in the control group. It was 36.6% in week 1 and 27.2% in week 2, then lower, and about zero in week 8. This pattern fits a novelty effect. Week 8 is a single week, so a small lasting effect cannot be ruled out.",
 "Night margin per assigned user": "The bars show total night margin over 8 weeks divided by all users assigned to each group, before store cost. Free delivery users brought ₹27.82 each, while control users brought ₹40.30. The difference of ₹12.48 is statistically significant. The additional order frequency did not compensate for the contribution margin reduction associated with waived delivery fees.",
 "Dashboard overview": "The cards summarise all delivered orders since launch: orders, GMV, average order value, margin per order, repeat rate and on-time rate. These totals mix day and night, so the margin shown is positive. Selecting the 00-04 night band shows the loss of ₹21.52 per order. The filters and drill-down let a reader check each city, week and store.",
}


def figure(title, path, explanation="", width=460):
    explanation = EXPLAIN[title]
    img = Image(str(path))
    img.drawHeight, img.drawWidth = width * img.imageHeight / img.imageWidth, width
    story.append(KeepTogether([img, caption("Figure", title)]))
    p(explanation)


# ---- data and charts ----
con = duckdb.connect("night_owl.duckdb", read_only=True)
q = lambda sql: con.execute(sql).df()
out = Path("reports/figures")
out.mkdir(parents=True, exist_ok=True)


def save(name):
    plt.tight_layout()
    plt.savefig(out / name, dpi=180)
    plt.close()
    return out / name


def bar(name, x, y, color, ylabel):
    plt.figure(figsize=(7, 3))
    plt.bar(x, y, color=color)
    plt.axhline(0, color="black", linewidth=0.8)
    plt.ylabel(ylabel)
    return save(name)


daily = q("""SELECT date_trunc('week', ts_ist)::DATE AS week, count(*) FILTER (WHERE band='day') AS day,
  count(*) FILTER (WHERE band='night') AS night FROM orders GROUP BY 1 ORDER BY 1""")
fig, axes = plt.subplots(2, 1, figsize=(7, 4), sharex=True)
for ax, col, colr in zip(axes, ["day", "night"], [GOLD, PURPLE]):
    ax.plot(daily.week, daily[col], color=colr, marker="o")
    ax.set_title(f"{col.title()} orders per week")
    ax.set_ylim(0)
plt.xticks(rotation=30)
f_trend = save("trend.png")

hourly = q("SELECT hour(ts_ist) AS hr, count(*) AS n FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1")
f_hours = bar("hours.png", hourly.hr, hourly.n, [PURPLE if h < 4 else GOLD for h in hourly.hr], "Orders")
rider = q("SELECT hour, rider_cost_per_order AS c FROM read_csv('data/raw/cost_rider_by_hour.csv') ORDER BY hour")
f_rider = bar("rider.png", rider.hour, rider.c, [PURPLE if h < 4 else GOLD for h in rider.hour], "Rupees per order")
f_city = bar("city.png", ["Hyderabad", "Gurugram", "Mumbai", "Bengaluru"], [-52.14, -50.65, -9.41, -1.77],
             PURPLE, "Rupees per night order")
f_lift = bar("lift.png", [f"W{i}" for i in range(1, 9)], [36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0],
             PURPLE, "Lift %")
f_money = bar("money.png", ["Free delivery", "Control"], [27.82, 40.30], [PURPLE, GOLD], "Rupees per assigned user")

plt.figure(figsize=(7, 2.6))
ax = plt.gca()
ax.axis("off")
boxes = [(0.1, .75, "Raw CSV files"), (0.5, .75, "Cleaning\n(DuckDB SQL)"), (0.9, .75, "Clean orders"),
         (0.9, .2, "Questions, margin,\nexperiment"), (0.5, .2, "Dashboard\n(Streamlit)"), (0.1, .2, "Report and\nCFO memo")]
for i, (x, y, text) in enumerate(boxes):
    ax.text(x, y, text, ha="center", va="center", bbox=dict(boxstyle="round,pad=0.6", fc="#EDEBFB"))
    if i < 5:
        nx, ny, _ = boxes[i + 1]
        start = (x + .11, y) if nx > x else (x - .12, y) if nx < x else (x, y - .14)
        end = (nx - .11, ny) if nx > x else (nx + .12, ny) if nx < x else (nx, ny + .16)
        ax.annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="->"))
f_flow = save("flow.png")

plt.figure(figsize=(7, 4))
ax = plt.gca()
ax.axis("off")
steps = ["Raw rows: 340,249", "Convert UTC to IST and standardise cities", "Remove 3,702 repeated rows: 336,547",
         "Remove 900 test rows: 335,647", "Delivered orders: 316,981"]
for i, text in enumerate(steps):
    y = 0.95 - i * 0.22
    ax.text(0.5, y, text, ha="center", va="center", bbox=dict(boxstyle="round,pad=0.6", fc="#EDEBFB"))
    if i < 4:
        ax.annotate("", xy=(0.5, y - 0.16), xytext=(0.5, y - 0.06), arrowprops=dict(arrowstyle="->"))
f_clean = save("cleaning_flow.png")

# ---- title page and indexes ----
story += [Spacer(1, 90), Image("assets/dashboard.png", width=360, height=360 * 440 / 912), Spacer(1, 30),
          Paragraph("Zippto Night Owl", ParagraphStyle("T", parent=H1, alignment=1)),
          Paragraph("Are late-night orders making or losing money?", CENTER), Spacer(1, 20),
          Paragraph("Project report · Data Analyst (Gen AI) Build assessment", CENTER),
          Paragraph(f"Submitted by <b>{AUTHOR}</b><br/>{EMAIL}<br/>December 2026", CENTER), PageBreak()]
style = [ParagraphStyle("t0", fontName="TB", fontSize=12, leading=17),
         ParagraphStyle("t1", fontName="T", fontSize=11, leading=15, leftIndent=18)]
for kind, title in [("TOCEntry", "Table of Contents"), ("Figure", "List of Figures"), ("Table", "List of Tables")]:
    toc = TableOfContents(levelStyles=style if kind == "TOCEntry" else style[1:], dotsMinLevel=0)
    toc._notifyKind = kind
    story += [Paragraph(title, H1), toc, Spacer(1, 18)]
    if kind == "TOCEntry":
        story.append(PageBreak())

# ---- body ----
chapter("1. CFO Memo")
p("<b>Question:</b> should Zippto keep midnight to 4 AM delivery?",
  "<b>Decision:</b> not in its current form. End free night delivery, reduce night stores in Gurugram and "
  "Hyderabad, and give Bengaluru and Mumbai 4 weeks to reach break-even.", "<b>Evidence</b>")
bullets("Each night order loses <b>₹21.52</b>; a day order earns ₹97.17.",
        "Free delivery raised night orders per user by 14.9% but lowered night margin per assigned user by ₹12.48 "
        "(before store cost).", "The order lift fell from 37% in week 1 to 0% in week 8.")
p("<b>Risks:</b> demand may fall when the fee returns, fewer stores may slow delivery, and 8 weeks cannot show "
  "long-term habit.", "<b>Limit of this plan:</b> charging the fee alone does not make nights profitable. Margin excludes refunds; "
  "deducting them would give −₹34.44 per night order.",
  "<b>Success after 4 weeks:</b> night margin of at least ₹0 per order, refund rate no higher than 2.72%, on-time "
  "no lower than 80.3%, with repeat rate tracked after the fee returns.")

chapter("2. About the Author and Repository")
p(f"<b>Name:</b> {AUTHOR}<br/><b>Email:</b> {EMAIL}", ABOUT)
table("Project links", [["Item", "Link"], ["GitHub repository", REPO], ["Live dashboard", DASH]], [120, 340])
p("The repository holds the cleaning SQL (sql/), analysis scripts (src/), the dashboard (dashboard/) and this "
  "report (reports/).")

chapter("3. Problem Statement and Objectives")
p("Zippto, a 10-minute grocery app, launched midnight to 4 AM delivery in 4 cities and waived the delivery fee for "
  "a random half of users. The CFO believes nights lose money; the Growth team believes they build a habit. "
  "The task is to settle this with data.")
sub("3.1 Objectives")
bullets("Clean the order data and record every correction.", "Measure contribution margin by hour band and city.",
        "Answer the 12 business questions.", "Test the effect of free delivery, including novelty.",
        "Publish a dashboard and give the CFO a decision.")

chapter("4. Requirements")
table("Project requirements", [["ID", "Requirement", "Covered in"], ["M1", "Data quality", "Section 6"],
      ["M2", "Unit economics", "Section 7"], ["M3", "12 business questions", "Section 8"],
      ["M4", "Experiment readout", "Section 9"], ["M5", "Live dashboard", "Section 10"],
      ["M6", "One-page CFO memo", "Section 1"], ["M7", "AI judgment", "Section 13"]], [50, 260, 150])
table("Software requirements", [["Tool", "Purpose"], ["Python 3", "Scripts and statistics"],
      ["DuckDB", "SQL on CSV files"], ["pandas, SciPy", "Data handling and tests"],
      ["Streamlit, Plotly", "Dashboard"], ["Matplotlib, ReportLab", "Report"], ["Git, GitHub", "Version control"]],
      [180, 280])

chapter("5. Solution Approach")
p("Night means an order placed from 00:00 up to 04:00 IST. Since launch means on or after 28 September 2026. "
  "Figure 1 shows the flow of work.")
figure("Solution workflow", f_flow, "Raw files are cleaned once. Every result is then calculated from the same clean "
       "orders table, so the report and dashboard stay consistent.")

chapter("6. Data Quality")
table("Issues found and fixes", [["Issue", "Rows affected", "Fix"],
      ["UTC timestamps mixed with IST", "102,224", "Added 5 hours 30 minutes"],
      ["City spellings", "13 spellings", "Mapped to 4 cities"],
      ["Repeated orders", "3,702 (1,133 exact copies)", "One row per order ID and status"],
      ["Test orders", "917 raw; 900 after deduplication", "Removed"],
      ["Refunds stored as negative rows", "10,005 after cleaning", "Matched to original orders"]], [170, 140, 150])
table("Row counts before and after", [["Stage", "Rows"], ["Raw", "340,249"], ["After deduplication", "336,547"],
      ["After removing test orders", "335,647"], ["Delivered / refunded / cancelled", "316,981 / 10,005 / 8,661"]],
      [260, 200])
p("Delivery time is recorded for all 316,981 delivered orders (0 missing), so on-time uses all of them. The blank "
  "values belong to the 10,005 refund rows and 8,661 cancelled rows.",
  "<b>Refund example:</b> order O0000008 has GMV ₹270.16. Its refund row O0000008-R has GMV −₹213.43. The sign is "
  "reversed to give a positive refund of ₹213.43, so net GMV is ₹56.73. Refund rate is total refund / total GMV.")
figure("Data cleaning flow", f_clean, width=290)

chapter("7. Unit Economics and Analysis")
p("Margin per order = 22% of (GMV − discount) + delivery fee − rider cost − ₹7 packaging − night store cost. "
  "The store cost is ₹2,300 × 16 stores × 56 nights.")
table("Margin build-up per order", [["Component", "Day", "Night"], ["GMV", "₹575.30", "₹475.08"],
      ["Net revenue", "₹138.99", "₹113.71"], ["Rider", "₹34.81", "₹58.00"], ["Packaging", "₹7.00", "₹7.00"],
      ["Store", "₹0.00", "₹70.23"], ["<b>Margin</b>", "<b>₹97.17</b>", "<b>−₹21.52</b>"]], [220, 120, 120])
sub("7.1 Demand")
figure("Weekly orders, day and night", f_trend, "Night delivery starts at launch. The two panels use separate scales "
       "because night volume is much smaller than day volume.")
figure("Orders by hour since launch", f_hours, "The purple night hours carry 16.89% of orders since launch.")
sub("7.2 Cost and margin")
figure("Rider cost by hour", f_rider, "Riders cost more at night, which reduces the margin of every night order.")
figure("Night margin per order by city", f_city, "All four cities lose money at night. Hyderabad and Gurugram lose "
       "far more per order than Mumbai and Bengaluru.", width=340)
table("Margin per order by hour band and city", [["Hours", "Bengaluru", "Gurugram", "Hyderabad", "Mumbai"],
      ["00-04", "−₹1.77", "−₹50.65", "−₹52.14", "−₹9.41"], ["04-10", "₹98.01", "₹97.75", "₹97.38", "₹97.37"],
      ["10-16", "₹98.86", "₹98.79", "₹97.53", "₹98.29"], ["16-20", "₹96.97", "₹98.29", "₹97.89", "₹97.32"],
      ["20-24", "₹94.44", "₹95.43", "₹95.72", "₹95.52"]], [60, 100, 100, 100, 100])
sub("7.3 Break-even")
p("Before store cost a night order earns ₹48.71, so a store needs about 47 orders a night. It averages about 33. "
  "Refunds are not deducted, following the cost sheet; deducting them in full gives −₹34.44.")
sub("7.4 Store cost allocation")
p("The report calculates fixed night store cost across the full 56-night period, charging every night-enabled store "
  "₹2,300 per night, whether or not it receives orders.",
  "The dashboard uses a weekly city-level allocation: the cost of a city's night-enabled stores for the actual "
  "number of calendar nights in each week is spread across that week's night orders.",
  "Both methods give the same total over the eight complete weeks. A partial week is charged only for its own "
  "nights. A week with stores open but no night orders at all would need to be shown separately, as there would be "
  "no orders to carry its cost; this did not occur.",
  "Store costs are fixed operating costs. Spreading them across orders is an allocation method, not a reduction in "
  "the underlying cost.")

chapter("8. The 12 Business Questions")
table("Answers", [["#", "Question", "Answer"], [1, "Delivered orders", "316,981"],
      [2, "Net GMV by city", "Bengaluru ₹3,21,23,772; Mumbai ₹2,91,64,027; Gurugram ₹1,70,17,373; Hyderabad ₹1,68,15,853"],
      [3, "Night share of orders", "16.89%"], [4, "AOV, night / day", "₹475.08 / ₹575.30"],
      [5, "On-time, night / day", "80.31% / 66.58%"], [6, "Margin, night / day", "−₹21.52 / ₹97.17"],
      [7, "Worst city at night", "Hyderabad, −₹52.14"], [8, "Night repeat rate", "85.72%"],
      [9, "Refund rate, night / day", "2.72% / 1.81%"], [10, "Duplicates removed", "3,702"],
      [11, "UTC rows", "102,224"], [12, "Orders per user, free / control", "0.747 / 0.650, lift 14.85%"]],
      [30, 180, 250])
p("The query for each answer is listed in the Appendix.")

chapter("9. Experiment Readout")
p("The groups had 21,098 (free delivery) and 20,902 (control) users. No significant imbalance was found in group "
  "size (p = 0.339), pre-launch orders (p = 0.826), city (p = 0.492) or signup month (p = 0.089).")
table("Experiment readout: free delivery vs control", [["Measure", "Free", "Control", "Difference (95% CI)", "p"],
      ["Night conversion", "21.5%", "21.2%", "+0.4 points (−0.4 to 1.1)", "0.377"],
      ["Night orders per user", "0.747", "0.650", "0.097 (0.067 to 0.126)", "&lt;0.001"],
      ["AOV per night buyer (descriptive)", "₹473.89", "₹474.34", "−₹0.45", "not tested"],
      ["Night margin per user, before store cost", "₹27.82", "₹40.30", "−₹12.48 (−14.16 to −10.80)", "&lt;0.001"]],
      [130, 60, 60, 160, 50])
p("In plain terms, free delivery did not clearly bring more users to order at night (21.5% against 21.2%). "
  "Assigned users in the free delivery group generated more night orders per user on average. This difference was statistically significant, although the night conversion difference was not. AOV covers only users who ordered at night, so it is descriptive and not "
  "a clean causal effect.")
figure("Weekly lift in night orders per user", f_lift, "The lift shrinks towards zero, which fits a novelty effect. "
       "Week 8 is one week only, so a small lasting effect cannot be ruled out.", width=255)
figure("Night margin per assigned user", f_money, "Extra orders did not pay for the waived fee.", width=235)

chapter("10. Dashboard")
p(f"Live link: {DASH}. It shows orders, GMV, AOV, margin, repeat rate and on-time rate, with filters for city, hour "
  "band, week and experiment group, and a city to store to hour drill-down.")
figure("Dashboard overview", "assets/dashboard.png", "The cards show all orders since launch.")

chapter("11. Testing")
p("Automated tests in tests/test_project.py rebuild the clean tables from the raw files and check the results. Run "
  "them with: python -m pytest")
table("Automated tests", [["Test", "What it checks", "Result"],
      ["Cleaning counts", "316,981 delivered orders, 3,702 repeated rows, 102,224 UTC rows", "Pass"],
      ["Unique orders", "One row per delivered order, 4 city names, no test orders", "Pass"],
      ["Refunds", "10,005 refunds attached, none larger than its order", "Pass"],
      ["Calendar nights", "56 nights and 896 store-nights, all with orders", "Pass"],
      ["Margin queries", "Q6 and the hour-by-city query give −₹21.52 at night", "Pass"],
      ["Dashboard data", "Its night margin matches the SQL", "Pass"],
      ["Experiment", "Group sizes and night orders per user", "Pass"],
      ["Dashboard app", "Loads, filters to night and resets", "Pass"]], [110, 290, 60])
p("<b>What the tests do not cover:</b> they do not check how the page looks in a browser. Two faults, a reset button "
  "and hour labels shown as dates, were found by looking at the live page.")

chapter("12. Conclusion")
p("Midnight delivery loses money at present: ₹21.52 per order. The main causes are higher rider cost and a fixed "
  "store cost spread over too few orders. Free delivery raised frequency for a while but reduced margin, and the lift "
  "faded. The recommendation is to end the free offer, reduce night stores where losses are largest and review after "
  "4 weeks.")
sub("12.1 Future work")
bullets("Check whether night users also order more during the day.", "Forecast night demand for 4 weeks.")

chapter("13. AI Judgment")
p("Claude, an AI assistant, wrote first versions of the cleaning SQL, queries, analysis scripts, tests, dashboard "
  "and this report. I ran the code on my own computer, compared outputs and checked the live dashboard. Other AI "
  "tools reviewed the work, and their claims were tested against the data before any change.")
sub("13.1 Where AI was wrong")
table("Errors in AI output", [["Error", "How it was found", "Fix"],
      ["First refund join matched nothing, giving a 0% refund rate", "A 0% rate was implausible", "Removed the -R suffix before joining"],
      ["Reset button passed an automated test but did not work", "I clicked it in the browser", "New filter keys on each reset"],
      ["Hour bands such as 04-10 were drawn as dates", "Reading the charts on screen", "Set the axis type to category"],
      ["City and signup balance were not checked", "Second AI review", "Added both chi-square tests"],
      ["AOV of night buyers was tested as a treatment effect", "Later review", "Reported as descriptive only"],
      ["Store nights were counted from order dates or hard-coded", "Later review", "Counted calendar nights"]], [200, 115, 145])
sub("13.2 Review claims that were not correct")
table("Claims checked and rejected", [["Claim", "Check", "Result"],
      ["8,769 night orders since launch", "Recounted from the raw file", "29,343"],
      ["18,921 delivered rows lack delivery time", "Counted blanks by status", "0 delivered; blanks are refunds and cancellations"]], [180, 130, 150])
p("<b>What I learned:</b> a passing test or a confident review is not proof. Each number should be traced to the data, "
  "and each screen should be looked at.")

chapter("14. References")
for i, ref in enumerate([
        "Zippto Night Owl assessment brief and dataset, version 1.1.",
        "DuckDB documentation, https://duckdb.org/docs",
        "Streamlit documentation, https://docs.streamlit.io",
        "SciPy documentation, https://docs.scipy.org",
        "ReportLab documentation, https://docs.reportlab.com",
        "B. L. Welch, “The generalization of ‘Student’s’ problem when several different population variances are "
        "involved”, Biometrika 34, 1947, pp. 28–35.",
        "R. Kohavi, D. Tang and Y. Xu, <i>Trustworthy Online Controlled Experiments</i>, Cambridge University "
        "Press, 2020."], 1):
    p(f"[{i}] {ref}")

chapter("Appendix: SQL Queries")
p("The orders table is built by sql/01_clean.sql. It holds <b>delivered orders only</b> (status = DELIVERED), with "
  "each refund attached as a positive amount, so the queries need no status filter.")
sql = Path("sql/02_questions.sql").read_text(encoding="utf-8")
import re
sql = "\n\n\n".join(block.strip() for block in re.split(r"(?m)^(?=-- Q)", sql) if block.strip())
first, second = sql.split("-- Q7")
code = ParagraphStyle("code", fontName="T", fontSize=10, leading=11.5)
sub("Queries for questions 1 to 6")
story.append(Preformatted(first.strip(), code, maxLineLength=95))
story.append(PageBreak())
sub("Queries for questions 7 to 12")
story.append(Preformatted("-- Q7" + second.rstrip(), code, maxLineLength=95))

doc = Report("reports/report.pdf", pagesize=A4, title="Zippto Night Owl", author=AUTHOR)
doc.addPageTemplates(PageTemplate(frames=Frame(50, 56, A4[0] - 100, A4[1] - 120), onPage=border))
doc.multiBuild(story)
print("saved reports/report.pdf")
