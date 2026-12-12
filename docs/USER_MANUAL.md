# CellGuard User Manual

How to use CellGuard, from the first click to a verified proof bundle. No mathematics or
programming background is needed. Screenshots are from the running application, using the sample
data that ships with it.

Related: [Installation](INSTALLATION.md) · [Known limitations](KNOWN_LIMITATIONS.md) ·
[Interview preparation guide](INTERVIEW_PREPARATION_GUIDE.md)

## 1. What CellGuard is

### 1.1 The problem

Organisations publish tables of counts: patients by age and department, students by school and
result. A very small count can point to a real person, so publishers often replace it with `S`
("suppressed") while still printing the row and column totals.

The totals are arithmetic clues. If a row has one hidden cell, anyone can subtract the printed
cells from the printed total and get the hidden number back:

| | North | South | Total |
|---|--:|--:|--:|
| Staff | 6 | 7 | 13 |
| Students | 8 | **S** | 17 |
| Total | 14 | 16 | 30 |

`S` is `17 − 8 = 9`. It was never really hidden.

With several hidden cells the leak is harder to see, but it can still be there. This is why
checking by eye is not enough.

### 1.2 Words used in this manual

| Term | Meaning |
|---|---|
| Hidden or suppressed cell | A cell whose value is not printed (`S`). |
| Primary suppression | Hiding a cell because its own value is sensitive (for example, a count of 1 to 4). |
| Complementary (secondary) suppression | Hiding extra, harmless cells so that the sensitive ones cannot be calculated. |
| Lower and upper bound | The smallest and largest value a hidden cell could have while every printed figure stays true. |
| Disclosure | The bounds are so tight that a reader learns the value, exactly or nearly. |
| Certificate | The arithmetic that proves a bound cannot be beaten. |
| Witness, or example table | A complete filling of the hidden cells that shows the bound really can be reached. |
| Attacker | Anyone who reads the published table and tries to work out the hidden values. |

### 1.3 What an attacker can reconstruct

An attacker who knows only the printed figures, and that counts are whole numbers of zero or more,
can work out for every hidden cell a range `lowest to highest`. When lowest equals highest, the
value is known exactly. CellGuard computes exactly this range for every hidden cell, and proves it.

### 1.4 Who should use it

Anyone about to publish a two-way count table with totals, or checking one that is already public:
data and statistics staff, researchers preparing tables for a report, and students learning about
statistical disclosure control.

### 1.5 What it guarantees, and what it does not

| It does | It does not |
|---|---|
| Give the true range of every hidden cell under the stated assumptions, with a proof checked in exact arithmetic. | Promise anonymity or privacy. |
| Mark a cell **Unverified** rather than guess when a proof is missing. | Know what else the reader knows: other releases, news, personal knowledge. |
| Suggest extra cells to hide and show the effect. | Promise that the suggestion is the smallest possible. |
| Work on two-way tables with every row, column and grand total printed. | Handle three-way or linked tables, or tables with missing totals. |

"No disclosure detected" means *none under this model*. It is not the same as "safe".

## 2. Starting the application

CellGuard runs on your own computer. It is not hosted online at the moment.

With Docker:

```
docker build -t cellguard .
docker run --rm -p 8000:8000 cellguard
```

Without Docker, follow [INSTALLATION.md](INSTALLATION.md), then run `python -m cellguard`.

Open `http://localhost:8000`. The tables you enter are sent to the CellGuard server on your
computer, processed in memory and not written to disk.

## 3. The screens

The top bar is on every screen. **CellGuard** (the name) returns to the home screen. After the home
screen, three steps appear: **1. Table**, **2. Protection**, **3. Results**. You can click an
earlier step to go back. Later steps are greyed out until you reach them with the button at the
bottom of the page.

> **Important.** The application has no page addresses of its own. Refreshing the page or using the
> browser's Back button leaves your work. See [section 3.1](#31-home) for "Recent audits".

A yellow line reading *"Public demo. Use sample or synthetic data only."* appears only when the
server was started in demo mode.

### 3.1 Home

![Home screen with sample projects, the worked example and recent audits](images/manual/01-home.png)

**What you see:** a headline, the **New audit** button, three sample projects, a small worked
example (the red `3` can be recovered from the totals), a **Recent audits** section and two short
notes on how the tool works and what it does not guarantee.

| Control | What happens |
|---|---|
| **New audit** | Opens an empty audit. Anything you were editing is discarded. |
| **4×4 reference table** | Loads a published table with 9 hidden cells that looks safe and is not. |
| **Clinic visits (full counts)** | Loads complete counts so you can practise choosing what to hide. |
| **One hidden cell** | Loads the smallest possible leak: a single blank. |
| **Remember audits in this browser** (off by default) | After each completed audit, stores its name and date in this browser, at most 10. Unticking deletes the list. |
| **Keep the table too, so it can be reopened** (shown only when the first box is ticked) | Also stores the whole table, **including full counts**, in this browser. Do not tick it on a shared computer. |
| **Open _name_** (only for entries saved with the table) | Reopens that audit on the Table screen. |
| **Delete _name_** | Removes that entry. |

Two audits with the same name share one entry; the newer replaces the older.

![Home screen after audits have been remembered](images/manual/20-home-recent.png)

**Possible errors:** *"The CellGuard server could not be reached."* The page loaded but the server
is not answering. See [troubleshooting](#9-troubleshooting).

### 3.2 New audit

![New audit form](images/manual/02-new-audit.png)

| Field | Notes |
|---|---|
| **Audit name** | Required, up to 100 characters. Used in the report and the proof bundle. |
| **Description (optional)** | Up to 2,000 characters. Appears in the HTML report. |
| **Prepare to publish** | You have every real count and want to decide what to hide. |
| **Check an already-published table** (selected by default) | Some cells are already `S` and you do not know their values. |
| **Continue** | Goes to the Table screen. Pressing Enter in the name field does the same. |

The choice changes two later things: what you can click on the Protection screen, and whether the
**Fill totals from cells** button appears.

If **Continue** is pressed with an empty name, your browser shows its own "fill out this field"
message.

### 3.3 Table

![Empty 3 by 3 table editor](images/manual/03-table-empty.png)

Type a whole number of 0 or more for a printed count, or `S` (either case) for a hidden one. Blank
cells are never treated as zero. Every label, cell and total is editable.

| Control | What happens | Notes |
|---|---|---|
| **Upload CSV** | Replaces the whole table with the file's contents. | Format in [Workflow B](#workflow-b-upload-a-csv-file). Clears sensitive marks. |
| **Download CSV template** | Saves `cellguard_template.csv`, a small valid example. | |
| **Add row** / **Add column** | Appends an empty line named `Row n` or `Column n`. | Stops silently at the server's limit (50 by default). |
| **Remove last row** / **Remove last column** | Deletes the last one **and its values**. | Stops silently at 1. There is no undo. |
| **Fill totals from cells** (Prepare mode only) | Computes all totals and the grand total. | Does nothing unless every cell is a number: a blank or an `S` stops it. |
| Label, cell and total boxes | Type to edit. Use Tab and Shift+Tab to move. | Arrow keys move inside the text, not between cells. |
| **Validate** | Checks the figures. Shows *"The figures are consistent."* or a list of problems. | |
| **Continue** | Validates, and moves on only if there are no problems. | |

Editing any figure clears repair suggestions you had accepted or rejected.

Problems are listed under the table (the first 12), and the affected boxes are outlined:

![Upload errors with the row and column of each problem](images/manual/04-csv-errors.png)

![Totals that do not add up](images/manual/05-total-errors.png)

### 3.4 Protection

In **Prepare** mode every cell is a button. In **Check** mode only the `S` cells are.

![Protection screen in prepare mode after applying the rule](images/manual/21-protection-prepare.png)

![Protection screen in check mode](images/manual/07-protection-check.png)

| Control | Meaning |
|---|---|
| Click a cell | Marks it **sensitive** (primary suppression). Click again to unmark. Tab, then Enter or Space, works too. |
| **Hide counts from 1 to** (Prepare mode, default 4) | The threshold used by the rule below. |
| **Also hide zeros** (Prepare mode) | Includes zero counts in the rule. |
| **Apply rule** (Prepare mode) | Marks every cell from 1 (or 0) to the threshold. It **replaces** your current marks. |
| **Smallest acceptable uncertainty** (default 5) | A sensitive cell is safe enough only if *highest − lowest* is at least this. |
| **Suppression threshold** (Check mode, default 4) | The small-count limit the publisher used. |
| **They are at most k** | Assume the attacker knows each cell **you marked** is at most the threshold. |
| **They are at least 1** | Assume the attacker knows zeros are never hidden, for cells you marked. |
| **Run audit** | Validates the assumptions and starts the audit. Greyed out until at least one cell is hidden. |

Notes:

- In Check mode, if you mark no cell, **every hidden cell counts as sensitive**.
- The two "attacker knows" boxes only affect cells you marked. With no marks they have no effect.
- The number boxes accept 1 or more. They cannot be left empty: select the number and type over it.
- Ticking an attacker assumption makes bounds tighter, so more cells may be reported as disclosed.

**Possible errors:** *"Row 1, column 1 is above the threshold, so 'primary cells are small' would be
false."*; *"… is zero, so 'primary cells are at least 1' would be false."*; *"No table of whole
numbers matches these totals and assumptions."*

### 3.5 Results

The audit starts as soon as this screen opens.

![Results with one exactly disclosed cell](images/manual/08-results.png)

**While running:** *"Checking N of M hidden cells"*, a progress bar and a **Cancel** button. Cells
appear as they are finished.

**When finished:** *"All M hidden cells checked."* and a summary of how many cells are exact,
narrow, with no disclosure detected, or unverified.

**If stopped:** *"The audit … did not finish. Cells without a result are unverified; nothing here
is a pass for them."* with **Run again**. A server error is shown with the same button.

| Control | What happens |
|---|---|
| **Cancel** | Stops the calculation on the server. |
| **Run again** | Restarts the audit. |
| **Table** / **Graph** / **Repair** / **Export** | Switch views. Table is selected first. |
| **Highlight exposed cells only** (Table view) | Fades every cell that is not an exposed sensitive cell. |
| Click a hidden cell or a graph line | Opens its detail panel. |

#### The detail panel

![Detail panel for the disclosed cell](images/manual/09-cell-detail.png)

It shows the cell's name, its status, **Possible values**, whether the certificate was verified,
notes (*"A reader can tell this count is at most 4"*, or that the cell is a bridge) and the
arithmetic that fixes each bound.

| Button | Shows |
|---|---|
| **Show equations** | One equation per row and column that has hidden cells. |
| **Show certificate** | The number each equation is multiplied by to prove the bounds. |
| **Show example tables** (only when verified) | Two complete tables, one with the cell at its lowest and one at its highest. |
| **Download proof** (only when verified) | Saves `proof_bundle.json` for the **whole audit**, not just this cell. |

Each "Show" button becomes "Hide" once open.

![Equations, certificate and example tables opened](images/manual/10-proof-expanded.png)

## 4. Button reference

| Button or control | Location | Purpose | What you do | Expected result |
|---|---|---|---|---|
| CellGuard | Top bar | Go home | Click | Home screen |
| 1. Table / 2. Protection / 3. Results | Top bar | Go back to a step | Click an earlier step | That screen opens |
| New audit | Home | Start fresh | Click | New audit form |
| 4×4 reference table | Home | Load sample | Click | Table screen, check mode |
| Clinic visits (full counts) | Home | Load sample | Click | Table screen, prepare mode |
| One hidden cell | Home | Load sample | Click | Table screen, check mode |
| Remember audits in this browser | Home | Keep a list | Tick | Names and dates stored locally |
| Keep the table too | Home | Allow reopening | Tick | Full table stored locally |
| Open / Delete | Home, Recent audits | Reopen or remove | Click | Table screen, or entry removed |
| Continue | New audit | Next step | Click or Enter | Table screen |
| Upload CSV | Table | Load a file | Pick a `.csv` | Table filled, or errors listed |
| Download CSV template | Table | Get an example | Click | `cellguard_template.csv` saved |
| Add row / Add column | Table | Grow | Click | New empty line |
| Remove last row / column | Table | Shrink | Click | Last line removed |
| Fill totals from cells | Table (prepare) | Compute totals | Click | Totals filled |
| Validate | Table | Check figures | Click | Confirmation or errors |
| Continue | Table | Next step | Click | Protection screen if valid |
| Hidden or count cell | Protection | Mark sensitive | Click | "sensitive" badge toggles |
| Apply rule | Protection (prepare) | Mark small counts | Click | Matching cells marked |
| Run audit | Protection | Audit | Click | Results screen |
| Cancel | Results, while running | Stop | Click | Audit cancelled |
| Run again | Results, after a stop or error | Retry | Click | Audit restarts |
| Table / Graph / Repair / Export | Results | Change view | Click | View changes |
| Highlight exposed cells only | Results, Table | Focus | Tick | Other cells fade |
| Result cell or graph line | Results | Inspect | Click, or Tab + Enter | Detail panel |
| Show/Hide equations, certificate, example tables | Detail panel | Read the proof | Click | Section opens or closes |
| Download proof | Detail panel | Save the proof | Click | `proof_bundle.json` |
| Suggest cells to hide | Repair | Find a fix | Click | A suggestion, or why there is none |
| Accept | Repair | Apply it | Click | Cells marked "added"; re-audit needed |
| Reject and suggest another | Repair | Refuse it | Click | Those cells stay published; new search |
| Clear rejections | Repair | Forget refusals | Click | They may be suggested again |
| Undo | Repair | Reverse last accept | Click | Previous set restored |
| Re-audit | Repair | Check the change | Click | New results |
| Protected table (CSV) | Export | Publishable file | Click | `protected_table.csv` |
| Findings (CSV) | Export | Internal list | Click | `findings.csv` |
| Audit report (HTML) | Export | Internal report | Click | `audit_report.html` |
| Proof bundle (JSON) | Export | Re-checkable proof | Click | `proof_bundle.json` |
| Choose a bundle file | Export | Re-verify | Pick a `.json` | "Valid" or a list of problems |

There are no custom keyboard shortcuts. Standard Tab, Shift+Tab, Enter and Space work.

## 5. Workflows

### Workflow A: your first audit

1. Open `http://localhost:8000`.
2. Click **4×4 reference table**. The Table screen opens with the figures filled in.
3. Click **Continue**.
4. Leave the settings as they are and click **Run audit**.
5. Read the summary: *1 exact disclosure*.
6. Click the red cell **R1, C3** and read *"(17 + 14) − (13 + 15) = 3"*.

You have found a value the publisher thought was hidden.

### Workflow B: upload a CSV file

Copy this into a file called `my_table.csv`:

```
Row,Morning,Afternoon,Evening,Total
Ward A,S,12,S,25
Ward B,S,9,S,24
Ward C,7,14,10,31
Total,19,35,26,80
```

Format rules:

| Rule | Detail |
|---|---|
| First line | A heading for the row labels (any text), one name per column, then `Total`. |
| Middle lines | A row label, the cells, then the row total. |
| Last line | `Total`, the column totals, then the grand total. |
| Cell values | Whole numbers from 0 to 1,000,000,000, or `S`. |
| Totals | Must be numbers. A total cannot be `S`. |
| Missing values | Empty cells and `NA` are rejected. Nothing is filled in for you. |
| Labels | Unique, not empty, at most 100 characters. |
| Size | At most 50 rows and 50 columns, and 256 KB. |
| Encoding | UTF-8 (in Excel choose "CSV UTF-8"). |

Then: **New audit** → name it → **Continue** → **Upload CSV** → **Validate** → **Continue**.

Figures are also checked for consistency: printed cells must not exceed their total, a fully
printed line must add up exactly, and both sets of totals must add to the grand total.

### Workflow C: use the sample data

| Sample | Contents | What to notice |
|---|---|---|
| 4×4 reference table | 4 rows, 4 columns, 9 hidden cells, grand total 147 | Every line has two or three blanks, yet `R1, C3` is exactly 3. |
| Clinic visits (full counts) | Age group by department, 257 visits | Three counts are 4 or less. Hiding only those leaves all three recoverable. |
| One hidden cell | 2×2 with one `S` | The blank is `17 − 8 = 9`. |

### Workflow D: create an audit of your own

1. **Choose the mode.** Prepare if you hold the real counts; check if you only see the published table.
2. **Enter the table** by typing or uploading.
3. **Mark the sensitive cells**, or use **Apply rule**.
4. **Set the required uncertainty.** A larger number is stricter: more cells will be reported
   narrow, and repair will hide more.
5. **Decide what the attacker knows.** Tick *at most k* if your publication says which counts are
   suppressed (for example "counts under 5 are hidden"). Tick *at least 1* if you never hide zeros.
   These are realistic for most publications and can turn a wide range into a narrow one.
6. **Run audit.**

### Workflow E: what happens when you run an audit

1. The browser asks the server to check the figures and assumptions.
2. The server starts a separate calculation process.
3. For each hidden cell it finds the lowest and highest possible value.
4. Each answer is checked in exact arithmetic with a certificate and an example table. An answer
   that fails the check is shown as **Unverified**.
5. Results arrive one cell at a time, so you can watch the progress or cancel.

The whole audit has a time limit (60 seconds by default). Cells not finished by then are
unverified.

### Workflow F: read the results

| Status | Shown as | Meaning | What to do |
|---|---|---|---|
| Exactly disclosed | `!!`, red | Lowest equals highest. The value is known. | Repair before publishing. |
| Narrow interval | `!` | The range is smaller than your required uncertainty. | Usually repair. |
| No disclosure detected | `✓` | The range is at least your required uncertainty. | Fine under this model. |
| Unverified | `?` | A proof could not be completed. | Do not rely on it. Run again. |

Only **sensitive** cells are highlighted red as exposed. A cell you did not mark can still be shown
as exactly disclosed.

Each detail panel gives:

- **Possible values:** the lower and upper bound.
- **Certificate verified:** the proof was checked. It is a yes or no, not a probability.
- **Why it cannot be lower / higher:** which row and column remainders to add and subtract. A
  "left over" cell is one that does not cancel, so its own limit is used.
- **Example tables (witnesses):** both extremes actually happen in tables that match every figure.

Example for `R1, C1`: its column says `R1,C1 + R2,C1 = 38 − 25 = 13`. So `R1,C1` can be at most 13
(when `R2,C1` is 0) and at least 0 (when `R2,C1` is 13).

![A cell with a range rather than a fixed value](images/manual/11-cell-range.png)

CellGuard does not report probabilities or confidence levels. A wide range does not mean every
value in it is equally likely.

### Workflow G: read the graph

Each row is a circle on the left, each column a square on the right, and each hidden cell is a line
joining its row and column. A value can only change if other values change to keep all totals the
same, and that needs a closed loop of lines.

![Selecting a cell on a loop shows how its value can move](images/manual/12-graph-loop.png)

- **Teal lines with + and −:** the loop for the selected cell. Adding 1 on the `+` lines and
  taking 1 from the `−` lines keeps every total unchanged.
- **Thick red line marked "bridge":** a cell on no loop. It is fixed.
- **Dashed line:** the cell you selected.
- **Faded circle or square:** a row or column with no hidden cell.

![The disclosed cell is a bridge](images/manual/13-graph-bridge.png)

A cell that is *on* a loop can still be fixed, when the other values are already at their limits.
The status, not the picture, is the verdict. When lines cross, the `+`, `−` and "bridge" labels can
overlap.

### Workflow H: repair a disclosure

1. Open **Repair**. It lists the exposed sensitive cells and their ranges.

   ![Repair view before asking for a suggestion](images/manual/14-repair.png)

2. Click **Suggest cells to hide**.
3. Read the suggestion: the extra cells and their values, the loop that each step opens, and the
   ranges the exposed cells would then have.

   ![Suggestion to also hide R4, C1](images/manual/15-suggestion.png)

4. Choose:
   - **Accept** adds the cells. A message says to re-audit.
   - **Reject and suggest another** keeps those cells published and searches again.

   ![Accepted but not yet re-audited](images/manual/16-accepted-not-reaudited.png)

5. Click **Re-audit**. Until you do, the results shown are the old ones and export is disabled.
6. Compare in **Before and after**. For the sample, `R1, C3` goes from `3` to `0 to 16`, and the
   summary shows no exact disclosure.

   ![Before and after table](images/manual/17-before-after.png)

7. **Undo** restores the previous set of added cells; re-audit again afterwards.

**Why a cell was suggested:** it lies on the cheapest loop through the exposed cell. Cells already
hidden cost nothing; hiding a printed cell costs its value plus one, so small counts are preferred.
The result is a good guess, not the smallest possible set.

**For a table that is already published,** hiding more cannot take back printed figures. The
suggestion only helps a later release whose figures differ.

**If no repair is found:** *"Even hiding every other cell would not be enough. Consider merging
categories."*, or, after rejections, that hiding everything you still allow is not enough.

### Workflow I: export

Exports become available after a completed audit of the current set of hidden cells. The server
recalculates the audit before writing each file.

![Export view](images/manual/18-export.png)

| File | Contents | Who may see it |
|---|---|---|
| `protected_table.csv` | The table with every hidden cell as `S`, including accepted additions, in the same format as upload. | Publishable, **only after the audit shows no exposed cell**. |
| `findings.csv` | `Row, Column, Status, Lower, Upper, Sensitive`, one line per hidden cell. | Internal. |
| `audit_report.html` | The table with ranges, the attacker assumptions, repair decisions, each finding's arithmetic and the limits. Open in a browser; print to make a PDF. | Internal. |
| `proof_bundle.json` | The published table, settings, every certificate multiplier and example table. | Internal. |

Findings, report and bundle reveal derived values. An exact finding **is** the sensitive value.

Labels that begin with `=`, `+`, `-` or `@` are written with a leading apostrophe in CSV files so a
spreadsheet will not run them as formulas.

### Workflow J: verify a proof bundle

**In the application:** Export → **Choose a bundle file** → pick the `.json`. You see
*"Valid: all N cells re-verified."* or *"Not valid."* with the reasons.

![A bundle verified](images/manual/19-bundle-verified.png)

**Without the web page**, in a terminal where the backend is installed (see
[Installation](INSTALLATION.md)), from the folder that holds the bundle:

```
python -c "import json,sys; from cellguard.verify.bundle import verify_bundle; print(verify_bundle(json.load(open(sys.argv[1]))))" proof_bundle.json
```

The check uses only exact fraction arithmetic; no solver is involved.

> A valid bundle proves that its bounds are correct **for the table inside it**. Also compare that
> table with the one you actually published.

## 6. Where your data goes

| Data | Where |
|---|---|
| Tables you audit | Sent to your CellGuard server, held in memory, not written to disk or logged. |
| Recent audits | Only if you opt in, in this browser's local storage. |
| Downloads | Wherever your browser saves files. |
| Third parties | None. The page loads no outside resources. |

The server has no login. Do not expose it to a network you do not trust.

## 7. Practical example: the 4×4 reference table

This is the table used by the project's tests (`samples/reference_4x4.csv`).

| | C1 | C2 | C3 | C4 | Total |
|---|--:|--:|--:|--:|--:|
| R1 | S | S | S | 12 | 29 |
| R2 | S | S | 11 | 14 | 39 |
| R3 | 15 | 13 | S | S | 39 |
| R4 | 10 | 16 | S | S | 40 |
| Total | 38 | 44 | 27 | 38 | 147 |

Every row and column with a blank has at least two, so it looks safe.

![The reference table loaded and validated](images/manual/06-reference-table.png)

**Step 1.** Subtract the printed cells from each total.

| Equation | Value |
|---|--:|
| R1,C1 + R1,C2 + R1,C3 (row R1) | 29 − 12 = 17 |
| R2,C1 + R2,C2 (row R2) | 39 − 25 = 14 |
| R1,C1 + R2,C1 (column C1) | 38 − 25 = 13 |
| R1,C2 + R2,C2 (column C2) | 44 − 29 = 15 |

**Step 2.** Add the two rows and take away the two columns. The four cells in the top-left block
cancel, leaving only `R1,C3`:

`(17 + 14) − (13 + 15) = 3`

**Step 3.** Run the audit. CellGuard reports:

| Cell | Range | Status |
|---|---|---|
| R1, C1 | 0 to 13 | No disclosure detected |
| R1, C2 | 1 to 14 | No disclosure detected |
| **R1, C3** | **3** | **Exactly disclosed** |
| R2, C1 | 0 to 13 | No disclosure detected |
| R2, C2 | 1 to 14 | No disclosure detected |
| R3, C3 | 0 to 11 | No disclosure detected |
| R3, C4 | 0 to 11 | No disclosure detected |
| R4, C3 | 2 to 13 | No disclosure detected |
| R4, C4 | 1 to 12 | No disclosure detected |

These ranges are asserted by the automated tests and agree with trying every possible whole-number
filling.

**Step 4.** Repair suggests also hiding `R4, C1` (value 10). After accepting and re-auditing,
`R1, C3` ranges from 0 to 16 and no cell is exactly disclosed.

## 8. The clinic example: preparing a publication

Load **Clinic visits**, continue, click **Apply rule** (counts 1 to 4) and **Run audit**.

![Each sensitive count can be recovered when only primary cells are hidden](images/manual/22-clinic-results.png)

All three hidden counts are exactly disclosed, because each is alone in its row. **Repair** suggests
three more cells to hide, after which each sensitive count has a range at least 5 wide.

## 9. Troubleshooting

"Limitation" marks behaviour that is a known limit of the tool rather than a fault.

| Problem | Likely cause | How to tell | What to do | Limitation? |
|---|---|---|---|---|
| Invalid CSV | Wrong layout, `NA`, blanks, decimals, negative numbers, not UTF-8 | Message names the line, row or column | Fix the named cell; keep `Total` as last column and last line; save as CSV UTF-8 | No |
| "The upload is too large." | CSV over 256 KB | Appears on upload | Reduce the table | Yes |
| Incorrect totals | A typing error or rounded totals | "cells add to X, but the total says Y", or "published cells exceed the total" | Correct the figure; CellGuard needs exact totals | Yes: rounded tables are not supported |
| Missing values | Empty box | "is empty; type a number, 0, or S" | Type `0` or `S` | No |
| Infeasible constraints | Figures that no table can satisfy, or false attacker assumptions | "No table of whole numbers matches…" or "The assumptions cannot all be true…" | Recheck totals; untick *at most k* or *at least 1* | No |
| Time limit | A very large or complex table | "The time limit was reached", unverified cells | Audit a smaller table, or raise `CELLGUARD_TIME_BUDGET` | Yes |
| "The server is busy." | Two calculations already running | Appears at once | Wait and press Run again | Yes |
| Unexpected disclosure | Totals combine across several lines | Open the cell and read the arithmetic | Follow it by hand; then use Repair | No: this is the point of the tool |
| No repair suggestion button | No exposed sensitive cell, audit unfinished, or changes not re-audited | Button greyed out | Re-audit, or check which cells you marked | No |
| No repair found | Even hiding everything cannot widen the range, or your rejections block it | Message under the suggestion area | Clear rejections, merge categories, or lower the required uncertainty only if policy allows | Yes |
| Export buttons greyed out | Audit unfinished, or cells changed since | Note above the buttons | Re-audit | No |
| Export failed | Server stopped, busy or out of time | Message below the buttons | Check the server and retry | No |
| Invalid proof bundle | File edited, truncated or from something else | "Not valid" with cell-by-cell reasons, or "not a readable CellGuard proof bundle" | Export a fresh bundle | No |
| Backend unavailable | Server not running or wrong address | "The CellGuard server could not be reached." | Start `python -m cellguard`; open `http://localhost:8000` | No |
| Blank or odd page | Frontend not built, or an old cached copy | Only JSON errors, or a white page | Run `npm run build` in `frontend/`, restart, reload | No |
| Work disappeared | Page refreshed or Back pressed | Home screen appears | Use Remember and Keep the table, or keep your CSV file | Yes |
| Browser problems | Only Chromium-based browsers are covered by the automated tests | Layout or control misbehaves | Use a current Chrome or Edge | Yes: Firefox, Safari and screen readers are untested |
| Large tables | 50×50 is the default maximum (20×20 in demo configuration) | "This server accepts at most N rows and columns." | Split the table, or raise `CELLGUARD_MAX_SIDE` up to 50 | Yes |

On narrow phones the result cells show only the status symbol; the detail panel has the words.

See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) for the maintained list.
