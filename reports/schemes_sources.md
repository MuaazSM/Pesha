# Scheme sources

All pages below were fetched on 2026-12-17 (read-only; no sign-in, no forms). Every quote is verbatim from the page or
PDF named. Mappings use only the family titles in `data/processed/families.csv`; a trade is mapped only when it
plainly is that family. Output: `data/processed/schemes.json` (trades with an empty `family_codes` are the skipped ones).

## 1. PM Vishwakarma (`pm_vishwakarma`)

Fetched (HTTP 200):
- https://pmvishwakarma.gov.in/ (English; "Eligible Trades" and "Eligibility Criteria" panels)
- https://pmvishwakarma.gov.in/ again after the site's own language switch `/Home/ChangeLanguage?lang=Hi` (Hindi panel)
- https://pmvishwakarma.gov.in/cdn/MiscFiles/eng_v30.0_PM_Vishwakarma_Guidelines_final.pdf (Guidelines, Table 1)

For whom (Eligibility Criteria 1; the sentence goes on "shall be eligible for registration under PM Vishwakarma."):
> "An artisan or craftsperson working with hands and tools and engaged in one of the 18 family-based traditional trades mentioned in the scheme, in unorganized sector on self-employment basis"

Trades as listed on the home page (Hindi from the Hindi panel). Notes: the site lists "Sculptor (Moortikar, stone
carver)," and "Stone Breaker" on separate lines, while Guidelines Table 1 counts them as one trade (no. 7), so the
JSON has 19 entries for the 18 trades; the trailing comma after the sculptor line was dropped; the cobbler entry is
split over two lines on the page and was joined with one space. The Hindi panel has no line for "Armourer". Hindi
text is kept as published, including "बाशरमैन" and its zero-width joiners. Guidelines spellings differ slightly
(e.g. "Goldsmith (Sonar)", "Masons (Rajmistri)", "Carpenter (Suthar/ Badhai)"); the JSON uses the home page.

| Trade (verbatim) | Hindi (verbatim) | Family |
|---|---|---|
| Carpenter (Suthar) | कारपेंटर (सुथार) | 7115 Carpenters and Joiners |
| Blacksmith (Lohar) | ब्‍लैकस्मिथ (लोहार) | 7221 Blacksmiths, Hammersmith and Forging Press Workers |
| Sculptor (Moortikar, stone carver) | स्‍कल्‍पटर (मूर्तिकार, पत्‍थर तराशने वाला) | 7113 Stonemasons, Stone Cutters, Splitters and Carvers |
| Goldsmith (Sunar) | गोल्‍डस्मिथ (सुनार) | 7313 Jewellery and Precision Metal Workers |
| Potter (Kumhaar) | पॉटर (कुम्‍हार) | 7314 Potters and Related Workers |
| Cobbler (Charmakar)/ Shoesmith/ Footwear Artisan | मोची (चर्मकार)/ जूता बनाने वाला/फुटवियर कारीगर | 7536 Shoemakers and Related Workers |
| Mason (Raajmistri) | मेसन (राजमिस्‍त्री) | 7112 Bricklayers and Related Workers |
| Basket/ Mat/ Broom Maker/ Coir Weaver | टोकरी/चटाई/झाड़ू बनाने वाला/कॅयर बुनकर | 7317 Handicraft Workers in Wood, Basketry and Related Materials |
| Barber (Naai) | बार्बर (नाई) | 5141 Hairdressers |
| Washerman (Dhobi) | बाशरमैन (धोबी) | 9121 Hand Launderers and Pressers |
| Tailor (Darzi) | टेलर (दर्जी) | 7531 Tailors, Dressmakers, Furriers and Hatters |

Skipped (no family plainly matches, or more than one could):
- Boat Maker: no boat-building family title.
- Armourer: no armourer family title (7222 Tool Makers? unclear).
- Hammer and Tool Kit Maker: 7221 Blacksmiths vs 7222 Tool Makers and Related Workers; Guidelines describe forging.
- Locksmith: no locksmith family title.
- Stone Breaker: 7113 (Stone Cutters, Splitters) vs 9311 Mining and Quarrying Labourers.
- Doll & Toy Maker (Traditional): materials vary (wool, threads, cotton, wood); no single family.
- Garland Maker (Malakaar): no family title.
- Fishing Net Maker: no family title (7318 textiles handicraft is a guess).

## 2. PM SVANidhi (`pm_svanidhi`)

Fetched (HTTP 200):
- https://pmsvanidhi.mohua.gov.in/ (home: "PM Street Vendor’s AtmaNirbhar Nidhi", "A SPECIAL MICRO-CREDIT FACILITY FOR STREET VENDORS")
- https://pmsvanidhi.mohua.gov.in/Home/Schemes
- https://pmsvanidhi.mohua.gov.in/Default/ViewFile/?id=Scheme+Guidelines.pdf&path=MiscFiles (Scheme Guidelines)
- https://pmsvanidhi.mohua.gov.in/Default/ViewFile/?id=FAQEng.pdf&path=MiscFiles (FAQ, English)

For whom (Guidelines, section 4):
> "The target beneficiaries of the scheme are street vendors vending in various city-regions."

Trade words: from the Guidelines' quotation of Section 2(1)(l) of the Street Vendors Act, 2014 ("'Street Vendor'
... includes hawker, peddler, squatter"), and from FAQ Q6 ("the services include barber shops, cobblers, pan shops,
laundry services etc."; goods include "ready-to-eat street food").

| Trade (verbatim) | Source | Family |
|---|---|---|
| Street Vendor | Guidelines | 5212 Street Food Salespersons; 9520 Street Vendors (Excluding Food) |
| hawker | Guidelines | 5212; 9520 |
| peddler | Guidelines | 5212; 9520 |
| ready-to-eat street food | FAQ | 5212 Street Food Salespersons |
| barber shops | FAQ | 5141 Hairdressers |
| cobblers | FAQ | 7536 Shoemakers and Related Workers |
| laundry services | FAQ | 9121 Hand Launderers and Pressers |

The FAQ services apply only to those who provide them as street vendors; the mapping says which family the work
belongs to, not that every barber or cobbler is eligible.

Skipped: squatter (not an occupation in itself); pan shops (no family title). Goods named in the FAQ (vegetables,
fruits, tea, pakodas, breads, eggs, textile, apparel, artisan products, books/ stationary) are goods, not trades,
and were not recorded.

## 3. Building and Other Construction Workers (BOCW): not captured

- https://labour.gov.in/bocw redirected to https://www.labour.gov.in/bocw (HTTP 200) but the page body is empty
  (client-rendered; in a browser it shows only the site frame).
- https://www.labour.gov.in/offerings (Schemes and Services) lists no BOCW entry.
- Site search https://www.labour.gov.in/search?keyword=BOCW and ...?keyword=building and other construction workers: "No Data Available."
No official labour.gov.in text was found, so nothing was recorded. No other source was substituted.

## 4. Pradhan Mantri Matsya Sampada Yojana (`pmmsy`)

- https://pmmsy.dof.gov.in/ could not be fetched (connection failed with curl and in a browser).
- https://www.dof.gov.in/pmmsy: HTTP 200 but empty page.
- Fetched instead, on the Department of Fisheries site: https://www.dof.gov.in/offerings/schemes-and-services/details/pmmsy-whats-new-ADO4ATMtQWa
  (scheme page, linked from https://www.dof.gov.in/offerings) and its "PMMSY operational guidelines, June 2020" PDF:
  https://dof.gov.in/static/uploads/2025/08/89f0158000ddb527f339428aef82a676.pdf (HTTP 200).

For whom (Guidelines, 8.1, followed by the list):
> "The intended beneficiaries under the Pradhan Mantri Matsya Sampada Yojana are:"

| Trade (verbatim) | Family |
|---|---|
| Fishers | 6222 Inland and Coastal Waters Fishery Workers; 6223 Deep Sea Fishery Workers |
| Fish farmers | 6221 Aquaculture Workers |

Skipped: "Fish workers and Fish vendors" (vendors could be 5211, 9520 or 7511; "fish workers" is unspecific).
The rest of list 8.1 is organisations and groups (corporations, SHGs/JLGs, cooperatives, federations, entrepreneurs
and private firms, FFPOs/Cs, SCs/STs/Women/Differently abled persons, governments), not trades.

## 5. Pradhan Mantri Shram Yogi Maan-dhan (`pm_sym`)

Fetched (HTTP 200):
- https://maandhan.in/ (home)
- https://maandhan.in/show_content.php?lang=1&level=1&ls_id=28&lid=28&page=6 (PM-SYM page, "Last Updated On February 13, 2023")
- https://maandhan.in/show_content.php?lang=1&level=1&ls_id=79&lid=63&page=74 (FAQs of PM-SYM)
- https://www.labour.gov.in/offerings (lists "PM Shram Yogi Maan-dhan" with the same first sentence)

Note: maandhan.in is not a *.gov.in / *.nic.in domain. It was named in the task; its footer reads "Ministry of
Labour & Employment" and "Powered By CSC". The for_whom sentence also appears on labour.gov.in/offerings.

For whom (PM-SYM page):
> "Pradhan Mantri Shram Yogi Maandhan is a government scheme meant for old age protection and social security of Unorganized Workers (UW)."

Occupations: from the PM-SYM page sentence "Unorganized Workers (UW) are mostly engaged as ... or workers in similar
other occupations." The scheme is for any unorganised worker meeting the age and income rules; these are examples.

| Trade (verbatim) | Family |
|---|---|
| street vendors | 5212 Street Food Salespersons; 9520 Street Vendors (Excluding Food) |
| cobblers | 7536 Shoemakers and Related Workers |
| rag pickers | 9611 Garbage and Recycling Collectors |
| domestic workers | 9111 Domestic Cleaners and Helpers |
| washer men | 9121 Hand Launderers and Pressers |
| rickshaw pullers | 9331 Hand and Pedal Vehicle Drivers |
| construction workers | 9313 Building Construction Labourers |
| beedi workers | 7516 Tobacco Preparers and Tobacco Products Makers |

Skipped: home based workers, mid-day meal workers (5120 Cooks or 9412 Kitchen Helpers), head loaders (9333 Freight
Handlers or 9621 porters), brick kiln workers, landless laborers, own account workers, agricultural workers (9211 or
other 92xx), handloom workers (7318 or 8152), leather workers (7318, 7536 or 8155), audio- visual workers.

## 6. Ayushman Bharat PM-JAY: not captured

- https://nha.gov.in/PM-JAY: HTTP 200, but a client-rendered shell; in a browser the page stayed blank.
- https://pmjay.gov.in/ and https://pmjay.gov.in/about/pmjay: connection failed (curl and browser).
No official text listing the urban occupational criteria was read, so nothing was recorded.

## Summary

Schemes captured: 4 (PM Vishwakarma, PM SVANidhi, PMMSY, PM-SYM). Not captured: BOCW, PM-JAY.
Trade entries: 49; mapped: 28; skipped: 21. Families covered (21): 5141, 5212, 6221, 6222, 6223, 7112, 7113, 7115,
7221, 7313, 7314, 7317, 7516, 7531, 7536, 9111, 9121, 9313, 9331, 9520, 9611.
