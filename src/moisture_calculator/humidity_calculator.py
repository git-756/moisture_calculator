import math

class HumidityCalculator:
    """
    湿度関連の計算を行うためのユーティリティクラス。
    状態を持たず、計算機能のみを提供する。
    """
    def calculate_absolute_humidity(self, temp_c: float, humidity_rh: float) -> float:
        """絶対湿度 (g/m³) を計算する"""
        if not (0 <= humidity_rh <= 100):
            humidity_rh = max(0, min(100, humidity_rh)) # 0-100の範囲に収める

        E = 6.112 * math.exp((17.62 * temp_c) / (243.12 + temp_c))
        temp_k = temp_c + 273.15
        saturation_vapor_density = (E * 100) / (461.5 * temp_k) * 1000
        return saturation_vapor_density * (humidity_rh / 100.0)

    def calculate_rh_from_absolute(self, temp_c: float, abs_humidity_g_m3: float) -> float:
        """絶対湿度から相対湿度 (%) を計算する"""
        # 温度から飽和水蒸気量 (g/m³) を計算
        E = 6.112 * math.exp((17.62 * temp_c) / (243.12 + temp_c))
        temp_k = temp_c + 273.15
        saturation_vapor_density = (E * 100) / (461.5 * temp_k) * 1000

        if saturation_vapor_density == 0:
            return 0.0
        
        rh = (abs_humidity_g_m3 / saturation_vapor_density) * 100.0
        return max(0, min(100, rh)) # 0-100の範囲に収める

    def calculate_ac_dehumidification(self, ac_capacity_kw: float, room_temp: float, room_humidity: float) -> float:
        """エアコンの除湿量 (g/h) を温湿度を考慮して計算"""
        OUTLET_AIR_TEMP_C, OUTLET_AIR_HUMIDITY_RH, AIR_VOLUME_PER_KW_PER_HOUR = 12.0, 95.0, 220.0
        abs_humidity_in = self.calculate_absolute_humidity(room_temp, room_humidity)
        abs_humidity_out = self.calculate_absolute_humidity(OUTLET_AIR_TEMP_C, OUTLET_AIR_HUMIDITY_RH)
        humidity_diff_per_m3 = abs_humidity_in - abs_humidity_out
        
        if humidity_diff_per_m3 <= 0:
            return 0.0

        total_air_volume_per_hour = ac_capacity_kw * AIR_VOLUME_PER_KW_PER_HOUR
        return humidity_diff_per_m3 * total_air_volume_per_hour

    def calculate_rated_dehumidifier(self, capacity_per_day_l: float) -> float:
        """除湿機の定格能力 (L/日) から除湿量 (g/h) を計算"""
        return (capacity_per_day_l * 1000) / 24.0

    def calculate_pet_bottle_dehumidification(self, num_bottles: int, room_temp: float, room_humidity: float) -> float:
        """ペットボトルの除湿量 (g/h) を計算"""
        abs_room = self.calculate_absolute_humidity(room_temp, room_humidity)
        abs_bottle = self.calculate_absolute_humidity(0, 100)
        diff = abs_room - abs_bottle
        
        if diff <= 0:
            return 0.0
            
        return diff * 0.7 * num_bottles # 0.7は経験則係数