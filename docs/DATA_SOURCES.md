# Data sources — real professional records

11 public business records across all 7 categories, Chennai. Each was taken only from a
page the business publishes itself or a public business directory listing.

**Rules followed**
- Only details shown publicly on the source page. Nothing invented.
- No ratings, reviews, years of experience, qualifications or "verified" claims were copied,
  even where the source page shows them.
- Masked or missing phone numbers were left **blank** (e.g. Karvy Realty), not guessed.
- `areas_served` = the office locality on the source page, plus any "areas of operation" the
  listing names. Most businesses don't publish a full service area.
- Services were copied from the listing's own service names, lightly shortened.

**Known limitations**
- IndiaMART phone numbers (`+91-80…`, `+91-79…`) are IndiaMART call-forwarding numbers that
  route to the business. They can change over time (A P S Surveys showed two different numbers
  in two places; the one on its own profile page was used). Re-check before relying on them.
- Some IndiaMART pages only give "Chennai" or the locality, not a street address.
- One lawyer only: most property-lawyer listings found were individual advocates on
  marketplace sites with ratings attached, so a firm with its own website was preferred.

## Collection log

| # | Name | Category | Source | Date checked | Copied | Notes |
|---|---|---|---|---|---|---|
| 1 | LawyerChennai.Com | Property Lawyer | https://www.lawyerchennai.com/?p=27996 | 2026-12-03 | Name, 2 office addresses, phone, email, website, property services | Firm's own website |
| 2 | JVR Land Surveys | Land Surveyor | https://m.indiamart.com/jvrlandsurveys/profile.html | 2026-12-03 | Name, Chetpet address, phone, survey services | IndiaMART listing |
| 3 | A P S Surveys | Land Surveyor | https://m.indiamart.com/aps-surveys/aboutus.html | 2026-12-03 | Name, locality, phone, survey services | Locality only (Vandalur) |
| 4 | Invent Architects | Architect | https://m.indiamart.com/invent-architects | 2026-12-03 | Name, Adyar address, phone, services | IndiaMART listing |
| 5 | Lords Engineering (Structural) | Civil Engineer | https://m.indiamart.com/lords-engineering-structural/stability-certification.html | 2026-12-03 | Name, locality, phone, structural services | Prices on page not copied |
| 6 | Karvy Realty | Broker | https://www.realestateindia.com/profile/karvy-realty-in-t-nagar-chennai-182694/ | 2026-12-03 | Name, T Nagar address, areas of operation, services | Phone masked on page → left blank |
| 7 | Shubham Estates | Broker | https://m.indiamart.com/shubham-estates | 2026-12-03 | Name, locality, phone, services | IndiaMART listing |
| 8 | Alayam Constructions | Builder / Contractor | https://m.indiamart.com/aalayam-constructions/other-services.html | 2026-12-03 | Name, Tambaram West address, phone, services | IndiaMART listing |
| 9 | Dhashwin Builders | Builder / Contractor | https://m.indiamart.com/dhashwin-builders/house-construction-service.html | 2026-12-03 | Name, Mangadu address, phone, services | Price per sq ft not copied |
| 10 | Ashpra Interiors | Interior Designer | https://www.houzz.in/ideabooks/users/ahprainteriors | 2026-12-03 | Name, Perungudi address, landline, services | Houzz profile |
| 11 | Iconic Home Interior | Interior Designer | https://m.indiamart.com/iconichomeinterior/services.html | 2026-12-03 | Name, Paruthippattu address, phone, services | IndiaMART listing |
