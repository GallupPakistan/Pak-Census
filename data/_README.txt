Pakistan Census microdata (IPUMS International) - 1973, 1981, 1998
Total rows: 22,988,414 (har row = ek shakhs), 39 columns - original CSV ka poora data.

Format: Parquet (zstd compressed). Bade saal 3 hisson (part1-3) mein hain.

Python (Anaconda) mein poora data ek saath:
    import pandas as pd
    df = pd.read_parquet(r"C:\Users\DEV\Desktop\pak_census")      # sab saal
    df98 = pd.concat([pd.read_parquet(f) for f in
           __import__("glob").glob(r"C:\Users\DEV\Desktop\pak_census\*1998*.parquet")])

Sirf kuch columns:
    pd.read_parquet(r"C:\Users\DEV\Desktop\pak_census", columns=["YEAR","AGE","SEX","LIT","PERWT"])

R:
    library(arrow); df <- open_dataset("C:/Users/DEV/Desktop/pak_census") |> dplyr::collect()

Notes:
- Values codes mein hain (e.g. URBAN 1=rural, 2=urban; SEX 1=male, 2=female). IPUMS codebook dekhein.
- Khali (missing) values = woh variable us saal ke census mein nahi tha.
- Aabadi ke estimates ke liye PERWT (person weight) / HHWT use karein.
