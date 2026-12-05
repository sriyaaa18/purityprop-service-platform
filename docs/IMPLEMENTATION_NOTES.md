# Implementation notes

## 1. What I built

I built a small web app where people can find real estate professionals in Chennai and book a
service with them. It covers 7 types of professionals: property lawyers, land surveyors,
architects, civil engineers, brokers, builders and interior designers.

If you are buying or owning a property, you can search by service and area, then click "View
profile" to open one professional's page and see what services they offer, the areas they serve,
their public contact details, and where I got that information from and when I checked it. Then
you can send a request by picking an open slot or giving your own preferred time. You get a
reference code, and with that you can check the status anytime.

On the other side, the professional can see all the requests sent to them and confirm, reschedule
or cancel them. If they reschedule, the user gets the new time and can accept it or cancel.

I also wanted the app to be useful for the business, not just the users. So there is an Insights
page and a Market gaps page that show what people are searching for, where there is demand but no
professionals, and what PurityProp should do about it.

## 2. Design decisions

**Why Streamlit and SQLite** – The PDF suggested them and they are simple. I could build the whole
thing in Python without setting up a separate server or database, which is enough for a local
prototype.

**Why 5 tables** – Each table keeps one type of thing:
- `professionals` – one row is one business
- `availability_slots` – one row is one open time slot
- `service_requests` – one row is one request from a user
- `status_history` – one row is one status change
- `search_log` – one row is one search

Keeping them separate made it easier to keep history and searches without messing up the directory.

**Request vs appointment** – This was important in the PDF. When someone sends a request, it is saved
as "Requested" and the appointment time stays empty. It becomes an appointment only when the
professional confirms it. The screen also clearly says "Request sent – NOT yet confirmed", so the
user doesn't get confused.

**Booking rules** – The allowed status changes are written as small tables in `core/booking.py`, so
they are easy to read and change. The app stops double booking, frees the slot if a booking is
cancelled or moved, doesn't let a user confirm their own request, and once something is cancelled it
stays cancelled.

**Smart match (50% area, 40% services, 10% freshness)** – The app uses this score only to put the
best match first. I don't show the number to users, because a score like "67/100" doesn't mean much
to them. Like redBus, the results just show the best option first with a "Best match" tag and simple
reasons. Area gets the most weight because most of
these services need a site visit, so the person should be nearby. For services, I compare what the
user types with the services the professional lists using TF-IDF text similarity. Freshness gives a
small extra to records that were checked recently. I didn't use ratings or reviews because the PDF
says not to make them up, and everything in the score comes from real data.

**Market gaps** – I'm applying for a data analyst role, so I wanted one part that actually analyses
data. Bookings only show the demand we already serve, so I also save every search. A request counts
3 times more than a search because it shows the person really wants it. For each category and area I
compare demand with the number of professionals (gap index = demand ÷ (supply + 1)). I also use
TF-IDF to find things people ask for that no professional lists. Since a new app has no real users,
I added simulated searches for the demo. They are clearly marked in the database and on the screen,
and can be switched off with one toggle.

**Real data** – I only kept details that the business itself has put online. For every record I saved
the source link and the date I checked it. If a phone number was hidden on the page, I left it blank
instead of guessing. I didn't copy any ratings, prices or "verified" labels. The test profiles are all
marked DEMO.

**Design** – I looked at PurityProp's own website and liked how calm and simple it is, so I used
similar colours (cream background, dark text, blue) and serif fonts. I kept my own app name and
layout and didn't use their logo or branding, because this is a separate prototype. I also removed
all emojis because I wanted it to look clean and professional.

## 3. Challenges and how I solved them

- **Deciding what to build** – At first I wanted accounts and login, settings, a dark/light mode
  switch and a Tamil/English option, like a real app. Then I checked the PDF again. It says to keep
  the scope small and manageable. So I dropped login, and I also removed dark mode and Tamil later,
  to focus on doing the required parts properly.
- **Copying PurityProp's design or not** – I wasn't sure if using the same UI as PurityProp would look
  smart or boring. I decided to take only their style (colours, fonts, simple look) and keep my own
  layout and name, so it feels like it could fit their product without being a copy.
- **Running the project on my Mac** – I used a Windows-style path with `\` in the terminal and it
  didn't work. I learned that Mac uses `/`, and that I was already in the right folder.
- **Keeping the data honest** – Some pages hid phone numbers, and on IndiaMART the same business showed
  different numbers in different places because they use forwarding numbers. I left hidden numbers
  blank and used the number from the business's own profile page. I re-checked all 11 sources on
  5 December 2026 and updated the dates.
- **Missing the profile page** – When I re-read the PDF, I noticed it says the user "opens one
  profile", but my first version showed all the details directly on the search cards. I changed it so
  the search shows short cards with a "View profile" button that opens a separate profile page.
- **Git problems** – When I pasted a command in the terminal, some hidden characters (`[200~`) got
  added and the command failed, so I typed it again. I also had `.idea/` written twice in
  `.gitignore`. I used `git diff` to see what was different and `git restore` to undo it.

## 4. Testing

There are 36 automated tests. You can run them with `python -m pytest -v`. They check:
- search and filters
- that REAL records can't be saved without a source and date
- creating requests
- the booking and status rules, double booking and slots
- the status history
- Smart match and the Market gaps analysis
- that all the on-screen text exists

Each test uses its own temporary database, so the tests never change the real data. I also went
through the full journey by hand (find, request, confirm, reschedule, accept, cancel). The details
are in `docs/TEST_EVIDENCE.md`.

## 5. What I would do next for production

- Proper login for professionals with hashed passwords, instead of the "acting as" dropdown
- Email or SMS when the status changes
- PostgreSQL instead of SQLite when there are many users
- Search by distance on a map, not only by area name
- An admin check before a new professional shows up in the directory
- Learn the Smart match weights from what users actually book

## 6. References

| Reference | What I used it for |
|---|---|
| [Streamlit – multipage apps](https://docs.streamlit.io/develop/concepts/multipage-apps) | Pages and the sidebar menu |
| [Streamlit – session state](https://docs.streamlit.io/develop/concepts/architecture/session-state) | Remembering values between clicks |
| [Python sqlite3](https://docs.python.org/3/library/sqlite3.html) | The database and safe `?` queries |
| [scikit-learn TfidfVectorizer](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html) | Turning text into numbers for matching |
| [scikit-learn cosine_similarity](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html) | Checking how similar two texts are |
| [pytest fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html) | A fresh database for each test |
| Source pages of the 11 professionals | Listed in `docs/DATA_SOURCES.md` |

## 7. AI tool use

I used **Claude (by Anthropic)** a lot in this project, and I want to be clear about it:

- Claude wrote the code – the database, booking flow, Smart match, Market gaps, the Streamlit pages,
  the styling and the tests.
- Claude found the 11 professional records and their sources. I opened every source myself on
  5 December 2026, checked the details and updated the dates.
- Claude helped me write these notes, based on what I told it and the decisions I made. I read them
  and made sure everything here is true.
- Claude also guided me through running the project, using Git and pushing it to GitHub.
- When I asked for it, Claude added the separate profile page and changed the Smart match results to
  show the best match first without a score, the way redBus shows its results.

What I did myself: I decided what features to keep and what to drop (login, dark mode, Tamil,
emojis), noticed that the profile page was missing from the PDF requirements, chose to show Smart
match results like redBus, chose the design direction after comparing it with PurityProp's website, re-checked all the
data, updated the dates and cleaned up `.gitignore` myself, ran and tested the app, and I am going
through every file so I can explain it and make changes to it.
