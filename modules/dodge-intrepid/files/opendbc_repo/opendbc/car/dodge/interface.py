from opendbc.car.mock.interface import CarInterface as PassiveInterface


class CarInterface(PassiveInterface):
  @staticmethod
  def _get_params(ret, candidate, fingerprint, car_fw, alpha_long, is_release, docs):
    ret = PassiveInterface._get_params(ret, candidate, fingerprint, car_fw, alpha_long, is_release, docs)
    ret.brand = "dodge"
    ret.dashcamOnly = True
    return ret
