import rasterio
import numpy as np
import pandas as pd
import time
import os

tif = "India_PD.tif"
output = "India_population_Density_1km.csv"

print("="*60)
print("WorldPop Population Count 1km Aggregation Started")
print("="*60)

start = time.time()

if not os.path.exists(tif):
    print("File not found:", tif)
    exit()


with rasterio.open(tif) as src:

    print("\nOriginal Raster")
    print("----------------")
    print("Shape      :", src.height, "x", src.width)
    print("Resolution :", src.res)
    print("CRS        :", src.crs)


    # 100m to 1km
    factor = 10

    new_height = src.height // factor
    new_width = src.width // factor

    print("\nAggregating:")
    print("100m pixels -> 1km pixels")
    print("New size:", new_height, "x", new_width)


    data = []

    block = 500

    for row in range(0, new_height, block):

        rows = min(block, new_height-row)

        # read corresponding 100m pixels
        window = rasterio.windows.Window(
            0,
            row*factor,
            src.width,
            rows*factor
        )


        arr = src.read(
            1,
            window=window
        )


        # remove incomplete edges
        h = rows * factor
        w = new_width * factor

        arr = arr[:h,:w]


        # reshape 10x10 pixels and sum population
        arr = arr.reshape(
            rows,
            factor,
            new_width,
            factor
        )


        agg = arr.sum(
            axis=(1,3)
        )


        # coordinates
        transform = src.transform

        for r in range(rows):

            for c in range(new_width):

                value = agg[r,c]

                if value <= 0:
                    continue


                x,y = rasterio.transform.xy(
                    transform,
                    row*factor + r*factor,
                    c*factor
                )


                data.append(
                    [
                        y,
                        x,
                        value
                    ]
                )


        progress = ((row+rows)/new_height)*100


        print(
            f"Progress: {progress:.2f}% | "
            f"Records: {len(data)} | "
            f"Time: {(time.time()-start)/60:.2f} min"
        )


print("\nCreating DataFrame")

df = pd.DataFrame(
    data,
    columns=[
        "latitude",
        "longitude",
        "population_density"
    ]
)


print("Saving CSV...")

df.to_csv(
    output,
    index=False
)


print("\nCompleted")
print("Output:", output)
print("Records:", len(df))
print(
    "Time:",
    round((time.time()-start)/60,2),
    "minutes"
)

print(df.head())