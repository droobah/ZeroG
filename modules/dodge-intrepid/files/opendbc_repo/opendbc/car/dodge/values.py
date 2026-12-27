from opendbc.car import CarSpecs, PlatformConfig, Platforms
from opendbc.car.docs_definitions import CarDocs


class CAR(Platforms):
  # Placeholder specs for a manual, passive demo. No CAN or firmware fingerprints.
  DODGE_INTREPID_2003 = PlatformConfig(
    [CarDocs("Dodge Intrepid 2003", package="Dashcam Mode only")],
    CarSpecs(mass=1700, wheelbase=2.7, steerRatio=13), {})
