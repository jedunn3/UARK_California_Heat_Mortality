import xarray as xr
import rioxarray
import geopandas as gpd
import numpy as np
import pandas as pd

from pyproj import CRS
from shapely.geometry import box
from rasterstats import zonal_stats
from rasterio.transform import from_bounds

# ---------------------------------------------------
# SETUP
# ---------------------------------------------------

daymet_crs = CRS.from_proj4(
    "+proj=lcc +lat_1=25 +lat_2=60 +lat_0=42.5 +lon_0=-100 "
    "+x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
)

path_kml = ''
kml = gpd.read_file(path_kml, engine="pyogrio")

zip_path = ""
zip_gdf = gpd.read_file(zip_path)

kml_projected = kml.to_crs(daymet_crs)
zip_proj = zip_gdf.to_crs(daymet_crs)

# ---------------------------------------------------
# PART 1
# CREATE HISTORIC MONTHLY MEAN Tmin
# ---------------------------------------------------

results = []

for year in range(1980, 1990):

    print(f"Processing historic year {year}...")

    path_month = f"/daymet_v4_tmin_monavg_na_{year}.nc"

    ds = xr.open_dataset(path_month)

    ds = ds.drop_vars("time_bnds", errors="ignore")

    ds = ds.rio.set_spatial_dims(x_dim="x", y_dim="y")
    ds = ds.rio.write_crs(daymet_crs)

    bounds = kml_projected.total_bounds

    buffer = 1000

    ds_small = ds.sel(
        x=slice(bounds[0]-buffer, bounds[2]+buffer),
        y=slice(bounds[3]+buffer, bounds[1]-buffer)
    )

    clipped_ds = ds_small.rio.clip(
        kml_projected.geometry,
        kml_projected.crs
    )

    tmin = clipped_ds["tmin"]

    transform = tmin.rio.transform()

    times = pd.to_datetime(tmin.time.values)

    #print(tmax.shape)
    #print(tmax.rio.crs)
    #print(zip_proj.crs)

    # -----------------------------------------
    # LOOP THROUGH MONTHS
    # -----------------------------------------

    for month_idx in range(len(times)):

        month_array = tmin.isel(time=month_idx).values

        month = times[month_idx].month

    
        stats = zonal_stats(
            zip_proj,
            month_array,
            affine=transform,
            stats=["mean"],
            nodata=np.nan
        )

        for i, s in enumerate(stats):

            zip_code = zip_proj.iloc[i]["ZIP_CODE"]

            mean_val = s["mean"]

            if mean_val is not None:

                results.append({
                    "ZIP": str(zip_code).zfill(5),
                    "year": year,
                    "month": month,
                    "historic_mean_tmin": mean_val
                })

    ds.close()

# -----------------------------------------
# HISTORIC DATAFRAME
# -----------------------------------------

historic_df = pd.DataFrame(results)

# Average across all historic years
historic_monthly_min = (
    historic_df
    .groupby(["ZIP", "month"])["historic_mean_tmin"]
    .mean()
    .reset_index()
)

historic_monthly_min.to_csv(
    "monthly_historic_min_means_80_89.csv",
    index=False
)

print("Historic monthly baseline saved.")


# ---------------------------------------------------
# PART 2
# CALCULATE MONTHLY HEAT ANOMALIES
# FOR TMAX, TMIN, TAVE
# ---------------------------------------------------


final_results = []

# -----------------------------------------
# LOAD HISTORIC CLIMATOLOGIES
# -----------------------------------------

historic_monthly_max = pd.read_csv(
    "monthly_historic_means_80_89.csv"
)

historic_monthly_min = pd.read_csv(
    "monthly_historic_min_means_80_89.csv"
)

# Ensure ZIPs are strings with leading zeroes
historic_monthly_max["ZIP"] = (
    historic_monthly_max["ZIP"]
    .astype(str)
    .str.zfill(5)
)

historic_monthly_min["ZIP"] = (
    historic_monthly_min["ZIP"]
    .astype(str)
    .str.zfill(5)
)

# -----------------------------------------
# CREATE HISTORIC TAVE CLIMATOLOGY
# -----------------------------------------

historic_monthly_ave = historic_monthly_max.merge(
    historic_monthly_min,
    on=["ZIP", "month"],
    how="inner"
)

historic_monthly_ave["historic_mean_tave"] = (
    historic_monthly_ave["historic_mean_tmax"]
    + historic_monthly_ave["historic_mean_tmin"]
) / 2

historic_monthly_ave = historic_monthly_ave[
    ["ZIP", "month", "historic_mean_tave"]
]
# -----------------------------------------
# LOOP THROUGH YEARS
# -----------------------------------------

for year in range(2015, 2025):

    print(f"Processing anomaly year {year}...")

    path_daily = (
        f""
        f"Daymet_Daily/{year}_tmax_tmin_clipped.nc"
    )

    ds = xr.open_dataset(path_daily)

    ds = ds.rio.set_spatial_dims(
        x_dim="x",
        y_dim="y"
    )

    ds = ds.rio.write_crs(daymet_crs)

    # -----------------------------------------
    # EXTRACT VARIABLES
    # -----------------------------------------

    tmax = ds["tmax"]
    tmin = ds["tmin"]

    transform = tmax.rio.transform()



    times = pd.to_datetime(tmax.time.values)

    # -----------------------------------------
    # STORE DAILY VALUES
    # -----------------------------------------

    daily_records = []

    # -----------------------------------------
    # LOOP THROUGH DAYS
    # -----------------------------------------

    for day_idx in range(len(times)):

        current_date = times[day_idx]
        
        print(current_date)

        # Extract daily rasters
        day_array_max = (
            tmax.isel(time=day_idx).values
        )

        day_array_min = (
            tmin.isel(time=day_idx).values
        )

       # -----------------------------------------
        # ZONAL STATS FOR TMAX
        # -----------------------------------------

        stats_max = zonal_stats(
            zip_proj,
            day_array_max,
            affine=transform,
            stats=["mean"],
            nodata=np.nan
        )

        # -----------------------------------------
        # ZONAL STATS FOR TMIN
        # -----------------------------------------

        stats_min = zonal_stats(
            zip_proj,
            day_array_min,
            affine=transform,
            stats=["mean"],
            nodata=np.nan
        )
        # -----------------------------------------
        # LOOP THROUGH ZIPS
        # -----------------------------------------

        for i in range(len(stats_max)):

            max_val = stats_max[i]["mean"]
            min_val = stats_min[i]["mean"]

            if (
                max_val is not None
                and min_val is not None
            ):

                zip_code = str(
                    zip_proj.iloc[i]["ZIP_CODE"]
                ).zfill(5)

                ave_val = (
                    max_val + min_val
                ) / 2

                daily_records.append({

                    "ZIP": zip_code,
                    "date": current_date,
                    "year": current_date.year,
                    "month": current_date.month,
                    "daily_tmax": max_val,
                    "daily_tmin": min_val,
                    "daily_tave": ave_val
                })

    ds.close()

    # -----------------------------------------
    # DAILY DATAFRAME
    # -----------------------------------------

    daily_df = pd.DataFrame(daily_records)

    # Ensure ZIP formatting
    daily_df["ZIP"] = (
        daily_df["ZIP"]
        .astype(str)
        .str.zfill(5)
    )

    # Merge historic monthly baseline
    merged = daily_df.merge(
        historic_monthly_max,
        on=["ZIP", "month"],
        how="left"
    )

    merged = merged.merge(
        historic_monthly_min,
        on=["ZIP", "month"],
        how="left"
    )

    merged = merged.merge(
        historic_monthly_ave,
        on=["ZIP", "month"],
        how="left"
    )


    # -----------------------------------------
    # CALCULATE ANOMALY
    # -----------------------------------------

    merged["tmax_anomaly"] = (
        merged["daily_tmax"]
        - merged["historic_mean_tmax"]
    ).clip(lower=0)

    merged["tmin_anomaly"] = (
        merged["daily_tmin"]
        - merged["historic_mean_tmin"]
    ).clip(lower=0)

    merged["tave_anomaly"] = (
        merged["daily_tave"]
        - merged["historic_mean_tave"]
    ).clip(lower=0)

    # -----------------------------------------
    # AGGREGATE TO MONTHLY SUMS
    # -----------------------------------------

    monthly_anomaly = (
        merged
        .groupby(["ZIP", "year", "month"])
        .agg({
            "tmax_anomaly": "sum",
            "tmin_anomaly": "sum",
            "tave_anomaly": "sum"
        })
        .reset_index()
    )

    final_results.append(monthly_anomaly)

# ---------------------------------------------------
# FINAL EXPORT
# ---------------------------------------------------

final_df = pd.concat(final_results, ignore_index=True)

final_df.to_csv(
    "Monthly_Anomaly_Degrees_Zip_Full.csv",
    index=False
)

print("Monthly anomaly data saved.")