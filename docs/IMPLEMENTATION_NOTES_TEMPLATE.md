# Implementation notes — TEMPLATE

> The brief says this must be in **your own words**. These are only headings and prompts.
> Delete the prompts and write your answers. Rename to `IMPLEMENTATION_NOTES.md`.

## 1. What I built (3–5 sentences)
_Prompt: explain the platform to someone non-technical._

## 2. Design decisions
- Tech stack — why?
- Database tables — why four tables? Why a separate history table?
- Why is a request stored separately from an appointment time?
- Matching score — why these three factors and weights? Why no ratings?

## 3. Challenges and how I solved them
_Prompt: real problems you hit while running/changing the code (errors, confusing parts,
data you couldn't find, a test that failed). At least 3._

## 4. My own improvement
_What you added on day 9, why, and how you tested it._

## 5. Testing
_Summary of automated tests + manual test results (link TEST_EVIDENCE.md)._

## 6. What I would do next for production
_Login, notifications, geo-search, admin review of new records…_

## 7. References
For each: name, link, what I used it for, what I understood from it (1–2 lines, your words).

| Reference | Link | Used for | What I understood |
|---|---|---|---|
| Streamlit docs – multipage apps | https://docs.streamlit.io/develop/concepts/multipage-apps | | |
| Streamlit docs – session state | https://docs.streamlit.io/develop/concepts/architecture/session-state | | |
| Python `sqlite3` | https://docs.python.org/3/library/sqlite3.html | | |
| scikit-learn TfidfVectorizer | https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html | | |
| scikit-learn cosine_similarity | https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html | | |
| pytest – fixtures | https://docs.pytest.org/en/stable/how-to/fixtures.html | | |
| (each website you took real records from) | | | |

## 8. AI tool use (required by the brief — be honest and specific)
_Example wording — edit it so every sentence is true:_

> I used Claude (Anthropic) to build this project: it wrote the code (database, booking workflow,
> Smart match, Market gap analytics, Streamlit pages, styling and
> tests) and found the 11 public professional records with their sources. I re-checked every
> record's source myself on ____ and updated the dates. I studied each file, can explain how it
> works, and practised making changes myself, for example: ____. I wrote these notes myself.
