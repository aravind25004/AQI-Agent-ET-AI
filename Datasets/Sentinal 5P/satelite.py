import ee


# =====================================================
# CONNECT EARTH ENGINE
# =====================================================

ee.Authenticate()

ee.Initialize(
    project="proud-limiter-416806"
)

print("Earth Engine Connected")


# =====================================================
# SETTINGS
# =====================================================

START_DATE = "2025-01-01"
END_DATE   = "2025-04-01"


EXPORT_NAME = "India_S5P_2025_Jan_Mar_10km"


# =====================================================
# INDIA AREA
# =====================================================

india = ee.Geometry.Rectangle(
    [
        68,
        6,
        98,
        38
    ]
)



# =====================================================
# CREATE 10 KM GRID
# =====================================================


grid = india.coveringGrid(
    ee.Projection("EPSG:4326")
    .atScale(10000)
)


print(
    "Grid cells:",
    grid.size().getInfo()
)



# =====================================================
# LOAD SENTINEL 5P
# =====================================================


def load_product(collection, band):

    return (
        ee.ImageCollection(collection)
        .filterDate(
            START_DATE,
            END_DATE
        )
        .filterBounds(
            india
        )
        .select(
            band
        )
    )



NO2 = load_product(
    "COPERNICUS/S5P/OFFL/L3_NO2",
    "tropospheric_NO2_column_number_density"
)


SO2 = load_product(
    "COPERNICUS/S5P/OFFL/L3_SO2",
    "SO2_column_number_density"
)


CO = load_product(
    "COPERNICUS/S5P/OFFL/L3_CO",
    "CO_column_number_density"
)


O3 = load_product(
    "COPERNICUS/S5P/OFFL/L3_O3",
    "O3_column_number_density"
)


AER = load_product(
    "COPERNICUS/S5P/OFFL/L3_AER_AI",
    "absorbing_aerosol_index"
)



# =====================================================
# CREATE DAILY MOSAIC
# =====================================================


dates = ee.List.sequence(
    0,
    ee.Date(END_DATE)
    .difference(
        ee.Date(START_DATE),
        "day"
    )
    .subtract(1)
)



def daily_image(day):


    date = ee.Date(START_DATE).advance(
        day,
        "day"
    )


    no2 = NO2.filterDate(
        date,
        date.advance(1,"day")
    ).mean()


    so2 = SO2.filterDate(
        date,
        date.advance(1,"day")
    ).mean()


    co = CO.filterDate(
        date,
        date.advance(1,"day")
    ).mean()


    o3 = O3.filterDate(
        date,
        date.advance(1,"day")
    ).mean()


    aer = AER.filterDate(
        date,
        date.advance(1,"day")
    ).mean()



    image = (
        no2
        .addBands(so2)
        .addBands(co)
        .addBands(o3)
        .addBands(aer)
    )


    return (
        image
        .set(
            "date",
            date.format("YYYY-MM-dd")
        )
    )



daily_collection = ee.ImageCollection(
    dates.map(
        daily_image
    )
)



print(
    "Days:",
    daily_collection.size().getInfo()
)



# =====================================================
# CONVERT IMAGE COLLECTION TO TABLE
# =====================================================


def extract(image):


    date = image.get(
        "date"
    )


    result = image.reduceRegions(

        collection=grid,

        reducer=ee.Reducer.mean(),

        scale=10000

    )


    return result.map(

        lambda f:
        f.set(
            "date",
            date
        )

    )



table = daily_collection.map(
    extract
).flatten()



# =====================================================
# EXPORT CSV
# =====================================================


task = ee.batch.Export.table.toDrive(

    collection=table,

    description=EXPORT_NAME,

    folder="EarthEngine_AQI",

    fileNamePrefix=EXPORT_NAME,

    fileFormat="CSV"

)


task.start()


print("==========================")
print("EXPORT STARTED")
print(EXPORT_NAME)
print("==========================")
