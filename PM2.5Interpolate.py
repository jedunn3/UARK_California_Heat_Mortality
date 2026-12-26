import numpy as np
import geopandas as gpd
import pandas as pd
from scipy.spatial import cKDTree

#Read in all the data 
pollution = pd.read_csv("Total_PM2.5.csv")
county = gpd.read_file("California_County_Boundaries_and_Identifiers.shp")
zip = gpd.read_file("zip_poly.shp")

# -------------------------------------------------------
# PARAMETERS
# -------------------------------------------------------

counties = [
    "Los Angeles",
    "Orange",
    "Ventura",
    "San Bernardino",
    "Riverside"
]

months = [5, 6, 7, 8, 9]

# -------------------------------------------------------
# KEEP ONLY STUDY AREA
# -------------------------------------------------------

study_counties = county[county["CDT_NAME_S"].isin(counties)]

zip = zip.to_crs(study_counties.crs)

zip_gdf = gpd.sjoin(
    zip,
    study_counties,
    predicate="intersects"
).drop(columns="index_right")

# -------------------------------------------------------
# PROJECTIONS
# -------------------------------------------------------

pollution_gdf = gpd.GeoDataFrame(
    pollution,
    geometry=gpd.points_from_xy(
        pollution.Longitude,
        pollution.Latitude
    ),
    crs="EPSG:4326"
)

zip_gdf = zip_gdf.to_crs("EPSG:3310")
county = county.to_crs("EPSG:3310")
pollution_gdf = pollution_gdf.to_crs("EPSG:3310")

# -------------------------------------------------------
# ZIP CENTROIDS
# -------------------------------------------------------

zip_centroids = zip_gdf.copy()

zip_centroids.geometry = zip_centroids.centroid

zip_centroids["x"] = zip_centroids.geometry.x
zip_centroids["y"] = zip_centroids.geometry.y

# -------------------------------------------------------
# IDW FUNCTION
# -------------------------------------------------------

def idw_predict(
    station_xy,
    station_values,
    target_xy,
    power=2,
    neighbors=8
):

    tree = cKDTree(station_xy)

    k = min(neighbors, len(station_xy))

    dist, idx = tree.query(target_xy, k=k)

    if k == 1:
        dist = dist[:, None]
        idx = idx[:, None]

    dist = np.maximum(dist, 1)

    weights = 1 / (dist ** power)

    weights /= weights.sum(axis=1)[:, None]

    predictions = np.sum(
        station_values[idx] * weights,
        axis=1
    )

    return predictions

# -------------------------------------------------------
# LOOP OVER MONTHS
# -------------------------------------------------------

results = []

for year in sorted(pollution["Year"].unique()):

    print(year)

    for month in months:

        subset = pollution_gdf[
            (pollution_gdf.Year == year) &
            (pollution_gdf.Month == month)
        ].copy()

        if len(subset) < 3:
            continue

        station_xy = np.column_stack([
            subset.geometry.x,
            subset.geometry.y
        ])

        station_values = subset["Monthly_Average"].values

        target_xy = zip_centroids[["x", "y"]].values

        predictions = idw_predict(
            station_xy,
            station_values,
            target_xy,
            power=2,
            neighbors=8
        )

        output = pd.DataFrame({

            "ZIP":
                zip_centroids["ZIP_CODE"].astype(str),

            "Year":
                year,

            "Month":
                month,

            "PM25":
                predictions

        })

        results.append(output)

# -------------------------------------------------------
# SAVE
# -------------------------------------------------------

final = pd.concat(
    results,
    ignore_index=True
)

final.to_csv(
    "PM2.5/PM25_Zip_IDW.csv",
    index=False
)

print(final.head())

