"""IPUMS International numeric code-to-label mappings for Pakistan Census."""

PROVINCE_LABELS = {
    586001: "KP (NWFP)",
    586003: "Punjab & Islamabad",
    586004: "Sindh",
    586005: "Balochistan",
}

DIVISION_LABELS = {
    586001001: "Bannu & D.I. Khan",
    586001002: "Hazara, Kohat, Malakand, Mardan, Peshawar",
    586003001: "Bahawalpur",
    586003002: "D.G. Khan, Gujranwala, Lahore, Multan",
    586003003: "Faisalabad & Sargodha",
    586003004: "Rawalpindi & Islamabad",
    586004001: "Hyderabad & Mirpur Khas",
    586004002: "Karachi",
    586004003: "Larkana & Sukkur",
    586005001: "Kalat & Mekran",
    586005002: "Nasirabad & Sibi",
    586005003: "Quetta & Zhob",
}

URBAN_LABELS = {1: "Rural", 2: "Urban"}
SEX_LABELS = {1: "Male", 2: "Female"}

LIT_LABELS = {0: "NIU", 1: "Illiterate", 2: "Literate"}

EDUCPK_LABELS = {
    0: "NIU",
    100: "None",
    210: "< Primary",
    220: "Primary",
    230: "Middle",
    310: "Matric",
    320: "Intermediate",
    410: "Bachelor",
    421: "Postgrad (MA/MSc)",
    422: "Postgrad (MPhil/PhD)",
    423: "Postgrad (Prof.)",
    424: "Postgrad (Other)",
    430: "Diploma",
    500: "Other",
    999: "Unknown",
}

MARST_LABELS = {
    1: "Never Married",
    2: "Married",
    3: "Separated / Divorced",
    4: "Widowed",
}

RELATE_LABELS = {
    1: "Head",
    2: "Spouse",
    3: "Child",
    4: "Other Relative",
    5: "Non-Relative",
    9: "Unknown",
}

RESIDENT_LABELS = {1: "Present", 2: "Absent", 3: "Other"}

OWNERSHIPD_LABELS = {100: "Owned", 210: "Rented", 250: "Rent-free / Other"}
ELECTRIC_LABELS = {1: "Yes", 2: "No"}
WATSUP_LABELS = {11: "Piped Inside", 14: "Piped Outside", 20: "Other (Well / Handpump)"}
FUELCOOK_LABELS = {30: "Gas", 42: "Kerosene", 51: "Wood", 70: "Other"}
KITCHEN_LABELS = {10: "Exclusive", 24: "None / Outdoor", 25: "Shared"}
BATH_LABELS = {1: "Yes", 3: "Shared / Other", 4: "None"}
WALL_LABELS = {340: "Wood", 501: "Pucca (Brick/Cement)", 515: "Kacha (Mud)", 600: "Other"}
ROOF_LABELS = {12: "RCC / Concrete", 13: "Tile", 42: "Kacha / Wood / Sheet", 80: "Other"}

LABFORCE_LABELS = {1: "Not in Labor Force", 2: "In Labor Force", 8: "NIU", 9: "Unknown"}
EMPSTAT_LABELS = {0: "NIU", 1: "Employed", 2: "Unemployed", 3: "Inactive", 9: "Unknown"}
CLASSWK_LABELS = {0: "NIU", 1: "Self-Employed", 2: "Wage / Salaried", 3: "Unpaid Family", 9: "Unknown"}

OCCISCO_LABELS = {
    1: "Managers",
    2: "Professionals",
    3: "Technicians",
    4: "Clerks",
    5: "Service & Sales",
    6: "Skilled Agriculture",
    7: "Craft & Trades",
    8: "Plant & Machine Operators",
    9: "Elementary Occupations",
    98: "Unknown",
    99: "NIU",
}

INDGEN_LABELS = {
    0: "NIU",
    10: "Agriculture & Forestry",
    20: "Mining",
    30: "Manufacturing",
    40: "Electricity, Gas & Water",
    50: "Construction",
    60: "Wholesale & Retail Trade",
    70: "Hotels & Restaurants",
    80: "Transport & Storage",
    90: "Finance & Real Estate",
    100: "Public Administration",
    111: "Health & Social Work",
    112: "Education",
    120: "Other Services",
    999: "Unknown",
}
