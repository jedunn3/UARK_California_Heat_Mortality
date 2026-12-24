import xarray as xr
import netCDF4
import rioxarray
import geopandas as gpd
import matplotlib.pyplot as plt
from pyproj import CRS
import matplotlib.colors as mcolors
import jenkspy
import numpy as np
from rasterstats import zonal_stats  # pip install rasterstats
import rasterio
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
annual_cdd_list = []

#let's set the loop to create the combined CDD map
for year in range(2015, 2025):
    
    #open data
    print(f"Opening {year}")
    path = f""
    ds_tcombine = xr.open_dataset(path)
    tmax = ds_tcombine["tmax"]  # extract the DataArray
    tmin = ds_tcombine["tmin"]  # extract the DataArray
    tavg = (tmax+tmin)/2

    # Calculate CDD
    daily_cdd = (tavg - 18).clip(min=0)
    annual_cdd = daily_cdd.sum(dim="time")
    annual_cdd_list.append(annual_cdd)
    print("Processed!")

# Stack all years and average across them
all_years_cdd = xr.concat(annual_cdd_list, dim="year")
all_years_cdd["year"] = list(range(2015, 2025))
mean_cdd = all_years_cdd.mean(dim="year")

# Flatten and drop NaN for Jenks
cdd_values = mean_cdd.values.flatten()
cdd_values = cdd_values[~np.isnan(cdd_values)]


# Loop over n_classes 3–11
###
print("Ready to enter the Jenks Algorithm")
for n in range(2, 8):
    print(f"\nProcessing n={n} classes...")
    breaks = jenkspy.jenks_breaks(cdd_values, n_classes=n)

    # Classify each grid cell (1 to n)
    print("     Classifying Jenks back into data")
    classified = np.digitize(annual_cdd.values, bins=breaks)  # bins are the interior breaks
    classified = np.nan_to_num(classified, nan=-1).astype(int)
    
    # For each zip code, find the modal (most common) class
    
    # We need to save classified as a temporary raster for rasterstats
    transform = from_bounds(
        annual_cdd.x.values.min(),
        annual_cdd.y.values.min(),
        annual_cdd.x.values.max(),
        annual_cdd.y.values.max(),
        len(annual_cdd.x),
        len(annual_cdd.y)
    )
    
    # Calculate mode (most common class) for each zip code
    print("     Classifying Zip Codes")
    stats = zonal_stats(
        zip_proj,
        classified,
        affine=transform,
        stats=['majority'],  # most common value
        nodata= -1
    )

      # Add class to zip codes
    zip_proj[f'cdd_class_{n}'] = [s['majority'] if s['majority'] is not None else np.nan for s in stats]
    
    # Plot
    print("     Plotting")
    cmap = plt.get_cmap("YlOrRd", n)
    norm = mcolors.BoundaryNorm(boundaries=breaks, ncolors=n)
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
    # Plot the classified raster
    im = ax.pcolormesh(
        annual_cdd.x.values,
        annual_cdd.y.values,
        classified,
        cmap=cmap,
        vmin=1,
        vmax=n
    )

    # Overlay zip code boundaries
    zip_proj.boundary.plot(ax=ax, color="black", linewidth=0.3, alpha=0.5)
    
    # Colorbar
    cbar = plt.colorbar(im, ax=ax, label="CDD Class")
    cbar.set_ticks(range(1, n+1))
    
    # State boundary
    kml_projected.boundary.plot(ax=ax, color="red", linewidth=2)
    
    ax.set_title(f"Annual CDD Classes — {year} | Jenks n={n}")
    ax.set_xlabel("X (m)")
    ax.set_ylabel("Y (m)")
    
    plt.tight_layout()
    filename = f"/Combined_CDD_jenks_zip_{n}.png"
    plt.savefig(filename, dpi=150)
    plt.close()
    print(f"Saved {filename}")

print("\nAll plots saved.")

# Save the zip code shapefile with all class assignments
output_path = f"/Combined_zip_codes_with_cdd_classes.shp"
zip_proj.to_file(output_path)
print(f"\nSaved classified zip codes to {output_path}")
