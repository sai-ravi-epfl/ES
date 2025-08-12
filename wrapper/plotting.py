from pathlib import Path

from wrapper.wrapper_ES import *

from geopandas.tools import geocode
from matplotlib import patheffects

# Data Handling and GIS Libraries
import geopandas as gpd
import pandas as pd
import numpy as np
import rasterio
import rasterio.plot
from rasterio.mask import mask
from geopandas import overlay

# Visualization Libraries
import matplotlib.pyplot as plt
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.colors import to_hex

import ssl
import certifi
from shapely.geometry import Point
from geopy.geocoders import Nominatim
from geopy.adapters import RequestsAdapter

def plot_map_CH_CT(swiss_districts, CH_map=None, show_n=False):

    with rasterio.open(path_to_input_map + '/relief_crop.tif') as src:
        img_extent = [src.bounds[0], src.bounds[2], src.bounds[1], src.bounds[3]]

    swiss_districts['cluster'] = swiss_districts['cluster'].astype(str)
    swiss_districts.cluster = swiss_districts.cluster
    swiss_districts.fillna(0, inplace=True)
    swiss_districts.replace([np.inf, -np.inf], 0, inplace=True)

    fig, ax = plt.subplots(figsize=(9, 7))
    bounds = pd.DataFrame([swiss_districts.geometry.loc[i].bounds for i in swiss_districts.geometry.index])
    plt.xlim(bounds[0].min() * 0.999, bounds[2].max() * 1.003)
    plt.ylim(bounds[1].min() * 0.998, bounds[3].max() * 1.002)
    ax.imshow(CH_map, cmap='gray', extent=img_extent)  # Plot the raster data
    swiss_districts.plot(column='cluster', ax=ax, legend=True, alpha=0.7, cmap=EPFL_dark.reversed(),
                         legend_kwds={'fontsize': 12, "frameon": False, "bbox_to_anchor": (0.7, -0.05), "ncol": 3})
    ax.axis('off')
    scalebar = ScaleBar(1, location='lower right')  # Assuming your data is in meters
    ax.add_artist(scalebar)
    if show_n:
        coordinates = swiss_districts.get_coordinates().groupby(level="transformer").min()
        for keys in swiss_districts.index:
            i=int(swiss_districts.loc[keys]["cluster"][-1])
            ax.text(coordinates.loc[keys][0]+1000, coordinates.loc[keys][1]+1000, str(i), color="red", fontsize=20)
    plt.show()
    if show_n:
        fig.savefig(path_to_results_qbuilding + '/figures/map_clusters_typical.pdf')
    else:
        fig.savefig(path_to_results_qbuilding + '/figures/map_clusters.pdf')
    return


def get_EPFL_colors(n_colors=7, color_type=['EPFL', 'EPFL_mid','EPFL_dark']):
    # List of your colors
    colors_dark = ['#00A79F', '#007480', '#413D3A','#B51F1F', '#FF0000' ]
    colors_mid = ['#00A79F', '#007480','#B51F1F', '#FF0000' ]
    colors_light = ['#007480','#00A79F','#CAC7C7', '#FF0000','#B51F1F' ]

    # Create a custom colormap
    EPFL = LinearSegmentedColormap.from_list("custom", colors_light, N=256)
    EPFL_mid = LinearSegmentedColormap.from_list("custom", colors_mid, N=256)
    EPFL_dark = LinearSegmentedColormap.from_list("custom", colors_dark, N=256)

    n_colors = 7  # Number of colors to extract, adjust as needed
    cmap_colors = plt.cm.get_cmap(locals()[str(color_type)], n_colors)

    # Generate color values
    color_values = cmap_colors(np.linspace(0, 1, n_colors))

    # Convert color values to hexadecimal
    hex_colors = [to_hex(color) for color in color_values]

    return cmap_colors, hex_colors


def plot_map_CH(swiss_districts, plotting_feature='cluster', color_type='EPFL_dark', plot_title='Geographic Clusters Distribution', plot_legend='Typical District', save=True):

    border = gpd.read_file(os.path.join(path_to_input_map,'boundaries_ch.gpkg'))
    border_reprojected = border.to_crs(swiss_districts.crs)

    lake = gpd.read_file(os.path.join(path_to_input_map,'Lake.shp'))
    dam = gpd.read_file(os.path.join(path_to_input_map,'Dam.shp'))
    lake.set_crs(epsg=2056, inplace=True)
    dam.set_crs(epsg=2056, inplace=True)
    lake_within_border = overlay(lake, border_reprojected, how='intersection')
    dam_within_border = overlay(dam, border_reprojected, how='intersection')

    cmap_custom, hex_colors = get_EPFL_colors(n_colors=swiss_districts['cluster'].unique().__len__(), color_type=color_type)

    with rasterio.open(os.path.join(path_to_input_map,'relief_crop.tif')) as src:
        img_extent = [src.bounds[0], src.bounds[2], src.bounds[1], src.bounds[3]]
        img = src.read(1, masked=True) 

    # List of Swiss cities to plot
    #cities = ["Zurich", "Geneva", "Basel", "Lausanne", "Bern", "Lugano", "Lucerne", "Sion", "St. Gallen"]

    # Append 'Switzerland' to each city name
    #city_list = [city + ', Switzerland' for city in cities]

    # Geocode city names
    #cities_gdf = geocode(city_list, provider="nominatim", user_agent="my_request", timeout=10)   # if error due to timeout, increase timeout, original value = 2

    # Custom adapter to fix SSL issues
    ssl_context = ssl.create_default_context(cafile=certifi.where())

    class CustomAdapter(RequestsAdapter):
        def __init__(self, **kwargs):
            kwargs["ssl_context"] = ssl_context
            super().__init__(**kwargs)

    # Initialize Nominatim with custom adapter
    geolocator = Nominatim(user_agent="my_request", adapter_factory=CustomAdapter)

    cities = ["Zurich", "Geneva", "Basel", "Lausanne", "Bern", "Lugano", "Lucerne", "Sion", "St. Gallen"]

    # Append 'Switzerland' to each city name
    city_list = [city + ', Switzerland' for city in cities]

    # Geocode each city
    results = []
    for city in city_list:
        location = geolocator.geocode(city, timeout=10)
        if location:
            results.append({
                "city": city,
                "latitude": location.latitude,
                "longitude": location.longitude
            })

    # Convert to GeoDataFrame
    df = pd.DataFrame(results)
    geometry = [Point(xy) for xy in zip(df["longitude"], df["latitude"])]
    cities_gdf = gpd.GeoDataFrame(df, geometry=geometry, crs="EPSG:4326")
    #cities_gdf.drop(['longitude', 'latitude'])

    # Ensure the coordinate system matches that of your main map (e.g., EPSG:2056)
    cities_gdf = cities_gdf.to_crs(epsg=2056)

    fig, ax = plt.subplots(figsize=(12, 10))
    ax.imshow(img, cmap='gray', extent=img_extent)  # Plot the raster data
    border_reprojected.plot(ax=ax, color='none', edgecolor='black', linewidth=1)

    #TODO: Fix legend handling for categorical and continous data, atm duplicated colorbar for continuous data
    if swiss_districts[plotting_feature].dtype.name in ['category', 'object']:
    # Categorical legend
        swiss_districts.plot(column=plotting_feature, ax=ax, legend=True, alpha=0.6, cmap=cmap_custom,
                            legend_kwds={'title': plot_legend})
    else:
        # Continuous legend (color bar)
        swiss_districts.plot(column=plotting_feature, ax=ax, legend=True, alpha=0.6, cmap=cmap_custom)
        cbar = ax.get_figure().colorbar(ax.collections[0], ax=ax)
        cbar.set_label(plot_legend, fontsize=12)  # Set the title for the color bar

    # swiss_districts.plot(column=plotting_feature, ax=ax, legend=True, alpha=0.6, cmap=cmap_custom, legend_kwds={'title': plot_legend})

    ax.set_title(plot_title)
    text_path_effects = [patheffects.withStroke(linewidth=3, foreground='white')]
    label_offset = 2000  # Adjust as needed for label offset
    for idx, row in cities_gdf.iterrows():
        ax.text(row.geometry.x + label_offset, row.geometry.y + label_offset, 
                cities[idx], fontsize=9, path_effects=text_path_effects)
        
    lake_within_border.plot(ax=ax, color='white', alpha=1, edgecolor='none')
    dam_within_border.plot(ax=ax, color='white', alpha=1, edgecolor='none')

    # Ensure the cities are plotted on top and are clearly visible
    cities_gdf.plot(ax=ax, marker='o', color='black', markersize=20)
    ax.axis('off')
    scalebar = ScaleBar(1, location='lower right')  # Assuming your data is in meters
    ax.add_artist(scalebar)
    plt.show()
    if save:
        fig.savefig(os.path.join(path_to_results_ES,'figures/map_clusters.pdf'),bbox_inches='tight', pad_inches=0.1)



def get_swiss_districts(id_Qbui, id_ES=None):
    # Get Qbuildings results
    # swiss_districts = pd.read_pickle(path_to_results_qbuilding + "/results/"+id_Qbui+"_light.pickle")
    swiss_districts = pd.read_pickle(path_to_results_qbuilding + "/results/"+id_Qbui+".pickle")
    swiss_districts = swiss_districts['Data']
    swiss_districts.reset_index(inplace=True)
    swiss_districts['area_era_m2'] = swiss_districts['ERA'].astype(float)
    swiss_districts['area'] = swiss_districts.area
    district_data = pd.read_csv(path_to_results_qbuilding + '/results/'+id_Qbui+'.csv')
    
    if id_ES!=None:
        #Get EnergyScope results
        results_es = pd.read_pickle(path_to_results_ES + "/results/"+id_ES+".pickle")
        df_unit_dis = pd.DataFrame(results_es[list(results_es.keys())[-1]]['F_mult_dis'].to_dict())
        df_unit_dis.reset_index(inplace=True)
        df_unit_dis=df_unit_dis.rename(columns={"level_0": "transformer"})
        df_unit_dis = df_unit_dis.pivot(index="transformer", columns="level_1", values="F_mult_dis").reset_index()
        df_unit_dis = df_unit_dis.merge(district_data[['transformer','cluster']], left_on='transformer',right_on='transformer', how='right')
        df_unit_dis.fillna(0,inplace=True)
        df_unit_dis.replace([np.inf, -np.inf], 0, inplace=True)

        # Merge results
        swiss_districts_merged = swiss_districts.merge(district_data, on='cluster', how='inner')
        swiss_districts_merged = swiss_districts_merged.merge(df_unit_dis.drop(columns='transformer'), on='cluster', how='inner')
        swiss_districts = swiss_districts_merged

    swiss_districts['cluster'] = swiss_districts['cluster'].astype(str)

    swiss_districts.fillna(0, inplace=True)

    swiss_districts.rename(columns={"rho_LV_x":"rho_LV"},inplace=True,errors='ignore')
    swiss_districts_sorted = swiss_districts.sort_values(by='rho_LV') # TODO fix the merge of the col so that there isnt any duplcation
    
    swiss_districts_sorted.replace([np.inf, -np.inf], 0, inplace=True)

    swiss_districts_sorted.rename(columns={"geometry_x":"geometry"},inplace=True,errors='ignore')

    swiss_districts_sorted = gpd.GeoDataFrame(swiss_districts_sorted, geometry=swiss_districts_sorted["geometry"])

    return swiss_districts_sorted