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

#set the year
for year in range(1986,1990):

    #open data
    path_min = f"daymet_v4_daily_na_tmin_{year}.nc"
    path_max = f"daymet_v4_daily_na_tmax_{year}.nc"
    path_kml = 'cb_2018_us_state_5m/file_California.kml'

    import xarray as xr
    import geopandas as gpd
    import rioxarray
    import matplotlib.pyplot as plt
    import numpy as np

    # --- Load & Clip (your existing code) ---
    ds_max = xr.open_dataset(path_max, engine="netcdf4")
    ds_min = xr.open_dataset(path_min, engine="netcdf4")

    kml = gpd.read_file(path_kml, engine="pyogrio")

    from pyproj import CRS

    # Daymet's Lambert Conformal Conic projection (standard for all Daymet v4 files)
    daymet_crs = CRS.from_proj4(
        "+proj=lcc +lat_1=25 +lat_2=60 +lat_0=42.5 +lon_0=-100 "
        "+x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs"
    )

    # Drop the non-spatial variable that confuses rioxarray
    ds_max = ds_max.drop_vars("time_bnds")
    ds_min = ds_min.drop_vars("time_bnds")

    # Write it explicitly to both datasets
    ds_max = ds_max.rio.set_spatial_dims(x_dim="x", y_dim="y")
    ds_max = ds_max.rio.write_crs(daymet_crs)

    ds_min = ds_min.rio.set_spatial_dims(x_dim="x", y_dim="y")
    ds_min = ds_min.rio.write_crs(daymet_crs)

    # Now reproject KML to match
    # Get the bounding box of your KML in Daymet CRS
    kml_projected = kml.to_crs(daymet_crs)
    bounds = kml_projected.total_bounds  # (minx, miny, maxx, maxy)

    # Add a small buffer around the bounding box (1 cell = 1000m for Daymet)
    buffer = 1000
    bbox = box(bounds[0]-buffer, bounds[1]-buffer, bounds[2]+buffer, bounds[3]+buffer)

    # Rough clip to bounding box first (very fast, cuts most of the data)
    ds_max_small = ds_max.sel(
        x=slice(bounds[0]-buffer, bounds[2]+buffer),
        y=slice(bounds[3]+buffer, bounds[1]-buffer)  # y is descending in Daymet
    )
    ds_min_small = ds_min.sel(
        x=slice(bounds[0]-buffer, bounds[2]+buffer),
        y=slice(bounds[3]+buffer, bounds[1]-buffer)
    )

    # Now do the precise polygon clip on the much smaller dataset
    clipped_max = ds_max_small.rio.clip(kml_projected.geometry, kml_projected.crs)
    print("Clipped Max")
    clipped_min = ds_min_small.rio.clip(kml_projected.geometry, kml_projected.crs)
    print("Clipped Min")

    # Merge clipped_max and clipped_min into a single dataset
    ds_clipped = xr.merge([clipped_max[["tmax"]], clipped_min[["tmin"]]])

    # Add attributes for each variable
    ds_clipped["tmax"].attrs = {
        "units": "degrees C",
        "long_name": "Daily Maximum Temperature",
        "description": "Tmax from Daymet v4"
    }
    ds_clipped["tmin"].attrs = {
        "units": "degrees C",
        "long_name": "Daily Minimum Temperature",
        "description": "Tmin from Daymet v4"
    }

    # Carry over global attributes
    ds_clipped.attrs = clipped_max.attrs

    # Save
    output_path = F"Daymet_Daily/{year}_tmax_tmin_clipped.nc"
    print("Starting the save...")
    ds_clipped.to_netcdf(output_path)
    print(f"Clipped NetCDF saved to {output_path}")
