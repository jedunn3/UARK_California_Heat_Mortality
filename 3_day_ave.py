import climate_methods
import xarray as xr #handles netCDF files and reads in data
import netCDF4
import rioxarray
import fiona
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
import geopandas as gpd
import numpy as np
from pyproj import CRS
from shapely.geometry import box
import pandas as pd
from rasterstats import zonal_stats
from rasterio.transform import from_bounds

#Let's set the stage with our other files
# Daymet's Lambert Conformal Conic projection (standard for all Daymet v4 files)
daymet_crs = CRS.from_proj4(
    "+proj=lcc +lat_1=25 +lat_2=60 +lat_0=42.5 +lon_0=-100 "
    "+x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
)
path_kml = ''
kml = gpd.read_file(path_kml, engine="pyogrio")

zip_path = ""
zip = gpd.read_file(zip_path)

# Get the bounding box of your KML in Daymet CRS
kml_projected = kml.to_crs(daymet_crs)
#Change Zip CRS to Daymet CRS
zip_proj = zip.to_crs(daymet_crs)

# Collect each year's CDD into a list
results = []

for year in range(2015, 2025):
    print(f"Processing {year}...")
    path_max = f""
    ds = xr.open_dataset(path_max)
    #CHANGE WHEN WE NEED TO
    tmax = ds["tmin"]  # shape: (time, y, x) 


    transform = from_bounds(
        tmax.x.values.min(),
        tmax.y.values.min(),
        tmax.x.values.max(),
        tmax.y.values.max(),
        len(tmax.x),
        len(tmax.y)
    )

    #returns a series of datetime objects native to python
    times = pd.to_datetime(tmax.time.values)

    # --- Step 1: Get mean tmax per zip per day across ALL days in the year ---
    print("  Computing daily zonal means...")
    daily_zip_means = {}  # {tract: [daily mean values]}

    for day_idx in range(len(times)):
        day_array = tmax.isel(time=day_idx).values  # shape: (y, x)

        stats = zonal_stats(
            zip_proj,
            day_array,
            affine=transform,
            stats=["mean"],
            nodata=np.nan
        )

        for i, s in enumerate(stats):
            zip = zip_proj.iloc[i]["ZIP_CODE"]  # adjust to your column name
            if zip not in daily_zip_means:
                daily_zip_means[zip] = []
            daily_zip_means[zip].append(s["mean"] if s["mean"] is not None else np.nan)

    # --- Step 2: For each zip, find max 3-day rolling avg per month ---
    print("  Computing max 3-day rolling avg per month for tmin...")
    for zip, daily_vals in daily_zip_means.items():
        # Build a series with a datetime index
        zip_series = pd.Series(daily_vals, index=times)

        # Compute rolling 3-day mean across the full year
        rolling_3day = zip_series.rolling(window=3, min_periods=3).mean()

        # Group by month and find the max 3-day rolling avg in each month
        for month in range(1, 13):
            month_rolling = rolling_3day[rolling_3day.index.month == month]
            max_3day = month_rolling.max()

            results.append({
                "zip": zip,
                "year": year,
                "month": month,
                "max_3day_tmin": max_3day
            })

    ds.close()

# Convert to dataframe
df_tmax = pd.DataFrame(results)
print(df_tmax.head())

# Export
df_tmax.to_csv("", index=False)
print("Saved.")