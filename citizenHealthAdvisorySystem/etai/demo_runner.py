from pathlib import Path
from pprint import pprint

from citizen_advisory import CityDataRepository, build_advisory_response


def run_demo() -> None:
    repository = CityDataRepository(Path("data/sample_city_data.json"))
    ward = repository.get_ward(city="Bengaluru", ward_id="BLR-W02")

    response = build_advisory_response(
        ward=ward,
        hours_ahead=24,
        language="kn",
        profile={"age": 65, "occupation": "retired", "has_respiratory_issue": True},
    )
    response["city"] = "Bengaluru"

    print("Citizen advisory demo output:")
    pprint(response)


if __name__ == "__main__":
    run_demo()

