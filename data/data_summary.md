# Pakistan Census Microdata — Summary

Folder mein koi parquet/data file change nahi ki. Yeh summary usi inspection par based hai jo pehle batayi gayi.

Yeh **Pakistan census microdata** hai, source **IPUMS International** (Minnesota). Har row **ek shakhs** hai, values **numeric codes** mein hain (labels nahi). Teen census/survey years: **1973, 1981, 1998**.

---

## Folder mein kya hai

| File | Rows | Size |
|---|---:|---:|
| `pak_census_1973_part1.parquet` | 1,453,332 | ~9 MB |
| `pak_census_1981_part1/2/3.parquet` | 8,433,058 total | ~49 MB |
| `pak_census_1998_part1/2/3.parquet` | 13,102,024 total | ~59 MB |
| `_README.txt` | notes | |

**Kul: 22,988,414 person records, 39 columns, same schema har file mein.**

Bade saal 3 parts mein split hain taake load asaan ho; columns same hain.

---

## Yeh data kis baare mein hai

Harmonized **population + housing** microdata:

- Demographics: umar, sex, marital status, household relation
- Geography: province + division, urban/rural
- Education: literacy + attainment
- **Sirf 1973:** employment, occupation, industry, hours
- **Sirf 1998:** housing (ownership, electricity, water, cooking fuel, rooms, kitchen, bath, walls, roof) + residential status

**Coverage caveat (IPUMS):** FATA, Gilgit-Baltistan, Kashmir **is extract mein nahi**. Islamabad **Punjab ke saath merge** hai (`GEOLEV1 = 586003`).

---

## Teen saal same nahi hain — dashboard se pehle yeh sab se zaroori baat hai

| | **1973** | **1981** | **1998** |
|---|---|---|---|
| Source | H.E.D. survey (census subset) | Housing & Population Census | Housing & Population Census |
| Sample rows | 1.45M | 8.43M | 13.10M |
| Weighted pop (`sum PERWT`) | ~60.4 million | ~81.4 million | ~131.0 million |
| `PERWT` | 22–75 | 3.8–2219 (bohat skewed) | **hamesha 10** (10% sample) |
| Household structure | Haan (`SERIAL` + `PERNUM`) | **Nahi** — har row alag person, `PERNUM` hamesha 1 | Haan |
| Housing columns | **saari null** | **saari null** | **filled** |
| Work/occupation | **filled** | **saari null** | **saari null** |
| `AGE` | 0–99 | 0–99, plus **14,377 rows AGE=999** (missing) | 0–99 |

Weighted urban: 1973 **27.6%**, 1981 **29.0%**, 1998 **33.5%**.  
Weighted male: ~52–54%.  
Literacy (`LIT=2` among those in universe): 1973 ~24% weighted, 1981 ~19% weighted / ~31% unweighted, 1998 **42%**. 1981 weights extreme hain, is liye weighted vs unweighted farq bada hai.

**Dashboard rule:** population estimate = `sum(PERWT)`, raw row count nahi. 1973 urban rows almost 50/50 dikhengi, lekin weight ke baad urban ~28% hai (urban oversample).

---

## 39 columns — kya hain, kis level par

Grain: **person**. Household wale fields (geography, housing) us household ke har member par repeat hote hain.

### A) IDs / weights / sample

| Column | Matlab | Notes |
|---|---|---|
| `COUNTRY` | 586 = Pakistan | constant |
| `YEAR` | 1973 / 1981 / 1998 | |
| `SAMPLE` | `586197301`, `586198101`, `586199801` | IPUMS sample ID |
| `SERIAL` | household serial | 1981 mein har person ka alag SERIAL |
| `HHWT` | household weight | 1998 mein ~51k rows `HHWT=0` |
| `PERNUM` | person number within household | 1973 max 40; 1998 max 60; 1981 hamesha 1 |
| `PERWT` | **person weight** | population ke liye yeh use karo |

### B) Geography

| Column | Matlab | Codes jo data mein hain |
|---|---|---|
| `URBAN` | urban/rural | **1 = Rural, 2 = Urban** |
| `GEOLEV1` | province (harmonized) | `586001` NWFP/KPK · `586003` Punjab+Islamabad · `586004` Sindh · `586005` Balochistan |
| `GEOLEV2` | division (harmonized, boundaries stable 1973–98) | 12 divisions, neeche list |

**GEOLEV2 labels (IPUMS):**

- `586001001` Bannu, D.I. Khan
- `586001002` Hazara, Kohat, Malakand, Mardan, Peshawar
- `586003001` Bahawalpur
- `586003002` D.G. Khan, Gujranwala, Lahore, Multan
- `586003003` Faisalabad, Sargodha
- `586003004` Rawalpindi, Islamabad
- `586004001` Hyderabad, Mirpur Khas
- `586004002` Karachi
- `586004003` Larkana, Sukkur
- `586005001` Kalat, Mekran
- `586005002` Nasirabad, Sibi
- `586005003` Quetta, Zhob

District-level nahi hai. Maps ke liye IPUMS GIS shapefiles `GEO1_PK` / `GEO2_PK` se match karti hain.

### C) Person demographics (teenon saal)

| Column | Matlab | Main codes |
|---|---|---|
| `AGE` | completed years | 1981: `999` = missing |
| `SEX` | sex | **1 = Male, 2 = Female** |
| `RELATE` | relation to head (general) | 1 Head · 2 Spouse · 3 Child · 4 Other relative · 5 Non-relative · 9 Unknown |
| `RELATED` | same, detailed | 1973 mein extra detail (in-laws, siblings, etc.); 1981/1998 mostly 1000/2000/3000/4000/5000 |
| `MARST` | marital (general) | 1 Never married · 2 Married · 3 Separated/divorced · 4 Widowed |
| `MARSTD` | marital (detailed) | 100 / 200 / 350 / 400 — isi extract mein general ke barabar |
| `RESIDENT` | residential status | **sirf 1998:** 1 present · 2 absent · 3 other; 1973/81 null |

### D) Education (teenon saal; universe typically age 5+)

| Column | Matlab | Codes |
|---|---|---|
| `LIT` | literacy (read **and** write) | **0 = NIU (bachay / not asked)** · **1 = Illiterate** · **2 = Literate** |
| `EDATTAIN` | international recode, general | 0 NIU · 1 &lt; primary · 2 primary complete · 3 secondary complete · 4 university · 9 unknown |
| `EDATTAIND` | international, detailed | e.g. 110 none/&lt;primary · 120 some primary · 212 primary · 221 secondary · 311 more secondary · 322 some univ · 400 univ · 999 unknown |
| `EDUCPK` | **Pakistan education system** (dashboard ke liye behtar) | 0 NIU · 100 none · 210 &lt; primary · 220 primary · 230 middle · 310 matric · 320 intermediate · 410 bachelor · 421–424 postgrad types (1981) · 430 diploma · 500 other · 999 unknown |

1981 mein “less than primary” alag nahi; woh `100 None` mein mil jata hai.

### E) Housing — **sirf 1998** (1973/1981 poori column null)

Yeh IPUMS **international recodes** hain; labels official codebook se confirm karna:

| Column | Observed codes | Typical IPUMS meaning |
|---|---|---|
| `OWNERSHIP` | 1, 2 | 1 owned · 2 not owned |
| `OWNERSHIPD` | 100, 210, 250 | 100 owned · 210 rented · 250 rent-free/other |
| `ELECTRIC` | 1, 2 | 1 yes · 2 no |
| `WATSUP` | 11, 14, 20 | piped inside / piped outside / other (well/handpump etc.) |
| `FUELCOOK` | 30, 42, 51, 70 | gas · kerosene · wood · other |
| `ROOMS` | 1–6 | rooms; **6 = 6+** (top-coded) |
| `KITCHEN` | 10, 24, 25 | exclusive / none-or-outdoor / shared (confirm codebook) |
| `BATH` | 1, 3, 4 | yes / other-or-shared / none |
| `WALL` | 340, 501, 515, 600 | wood · pucca brick/cement · mud/kacha · other |
| `ROOF` | 12, 13, 42, 80 | RCC/concrete · tile · kacha/wood/sheet · other |

### F) Work — **sirf 1973** (1981/1998 null)

| Column | Matlab | Codes |
|---|---|---|
| `EMPSTAT` | employment status | 0 NIU · 1 employed · 2 unemployed · 3 inactive · 9 unknown |
| `EMPSTATD` | detailed | 110 at work · 120 unemployed-looking-ish · 200 unemployed · 300 inactive · 999 unknown |
| `LABFORCE` | in labor force? | 1 no · 2 yes · 8/9 NIU-unknown |
| `CLASSWK` | class of worker | 0 NIU · 1 self-employed · 2 wage · 3 unpaid · 9 unknown |
| `CLASSWKD` | detailed | 110 employer · 120 own-account · 200 employee · 310 unpaid family |
| `HRSWORK1` | hours last week | 1–98 typical; **999 = NIU** (~1.05M rows) |
| `OCCISCO` | ISCO occupation | 1 managers … 9 elementary · 98 unknown · **99 NIU** |
| `INDGEN` | industry group | 10 agri · 30 manufacturing · 50 construction · 60 trade · 80 transport · 100 public admin · 112 education · 120 other services · 0 NIU · 999 unknown |

---

## Dashboard banate waqt practical map

**Teenon years compare kar sakte ho:** population, age-sex pyramid, urban/rural, province/division, literacy, education, marital status.

**Sirf 1998:** housing quality, amenities, household size (`count persons per SERIAL`, phir `HHWT`/`PERWT` soch ke).

**Sirf 1973:** labour force, occupation, industry, hours.

**1981 household size / housing / employment mat banana** — structure aur fields missing hain.

**Filters jo hamesha dhyan rahein:**

1. `PERWT` se weight.
2. `LIT==0` / `EDATTAIN==0` / `EDUCPK==0` = **NIU**, illiterate nahi. Literacy rate = literate / (literate+illiterate), NIU hata ke.
3. `AGE==999` (1981) drop or flag.
4. Geography 4 provinces only.
5. Codes ko dashboard mein labels se map karo; raw 1/2 user ko mat dikhana.

Official codebook: https://international.ipums.org/international-action/variables/samples?id=pk1998a  
README bhi yahi kehta hai.
