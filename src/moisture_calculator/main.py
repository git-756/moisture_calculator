import sys
import tomllib
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QComboBox, QCheckBox, QGroupBox, QFormLayout, QMessageBox, QProgressBar
)
from PySide6.QtCore import Qt, QThread, Signal
from .humidity_calculator import HumidityCalculator

class SimulationThread(QThread):
    """シミュレーションをバックグラウンドで実行するためのスレッド"""
    progress = Signal(int, str)  # 進捗(%)とメッセージ(str)を送信するシグナル
    finished = Signal(str)       # 最終結果(str)を送信するシグナル

    def __init__(self, params, config):
        super().__init__()
        self.params = params
        self.config = config
        self.calculator = HumidityCalculator()

    def run(self):
        try:
            # --- 1. 初期状態の設定 ---
            cfg_sim = self.config['simulation']
            cfg_laundry = self.config['laundry']
            
            time_step_min = cfg_sim['time_step_minutes']
            
            # 洗濯物
            dry_mass_g = self.params['capacity_kg'] * self.params['load_factor'] * 1000
            water_g = dry_mass_g * cfg_laundry['initial_moisture_ratio']
            target_water_g = dry_mass_g * cfg_sim['dryness_threshold']
            initial_water_g = water_g if water_g > 0 else 1.0

            # 部屋
            room_volume_m3 = self.params['room_area'] * self.params['room_height']
            room_temp_c = self.params['room_temp']
            room_abs_humidity = self.calculator.calculate_absolute_humidity(room_temp_c, self.params['room_humidity'])
            room_total_water_g = room_abs_humidity * room_volume_m3
            
            # 外気
            outside_abs_humidity = self.calculator.calculate_absolute_humidity(
                self.params['outside_temp'], self.params['outside_humidity']
            )

            time_elapsed_min = 0

            # --- 2. シミュレーションループ ---
            while water_g > target_water_g:
                if time_elapsed_min >= cfg_sim['max_iterations']:
                    self.finished.emit("24時間以上かかりました。")
                    return

                # --- ① 蒸発 ---
                laundry_surface_abs_humidity = self.calculator.calculate_absolute_humidity(room_temp_c, 100)
                humidity_diff = laundry_surface_abs_humidity - room_abs_humidity
                
                evaporation_g = 0
                if humidity_diff > 0:
                    evaporation_g = (
                        humidity_diff 
                        * cfg_laundry['base_evaporation_factor']
                        * self.params['circulation_factor']
                        * self.params['fabric_factor']
                        * (water_g / initial_water_g) 
                    )
                
                evaporation_g = min(evaporation_g, water_g)
                water_g -= evaporation_g
                room_total_water_g += evaporation_g

                # --- ② 除湿 ---
                dehumidification_g_per_hour = 0
                if self.params['use_dehumidifier']:
                    dehumidification_g_per_hour += self.calculator.calculate_rated_dehumidifier(self.params['dehumidifier_lday'])
                if self.params['use_ac']:
                    dehumidification_g_per_hour += self.calculator.calculate_ac_dehumidification(self.params['ac_kw'], room_temp_c, self.params['room_humidity'])
                if self.params['use_pet_bottle']:
                    dehumidification_g_per_hour += self.calculator.calculate_pet_bottle_dehumidification(self.params['pet_bottle_num'], room_temp_c, self.params['room_humidity'])

                room_total_water_g -= (dehumidification_g_per_hour / 60.0) * time_step_min
                room_total_water_g = max(room_total_water_g, 0)

                # --- ③ 換気 ---
                ventilation_rate_m3_per_min = self.params['ventilation_rate'] / 60.0
                exchange_ratio = min(ventilation_rate_m3_per_min / room_volume_m3, 1.0) if room_volume_m3 > 0 else 0
                
                room_total_water_g = room_total_water_g * (1 - exchange_ratio) + (outside_abs_humidity * room_volume_m3) * exchange_ratio
                
                # 部屋の絶対湿度と相対湿度を更新
                room_abs_humidity = room_total_water_g / room_volume_m3 if room_volume_m3 > 0 else 0
                self.params['room_humidity'] = self.calculator.calculate_rh_from_absolute(room_temp_c, room_abs_humidity)

                # --- ④ 時間経過と進捗報告 ---
                time_elapsed_min += time_step_min
                progress_percent = int(((initial_water_g - water_g) / (initial_water_g - target_water_g)) * 100)
                status_msg = f"{time_elapsed_min // 60}時間{time_elapsed_min % 60}分経過 | 残水分: {water_g:.0f}g | 室内湿度: {self.params['room_humidity']:.1f}%"
                self.progress.emit(progress_percent, status_msg)

            hours = time_elapsed_min // 60
            minutes = time_elapsed_min % 60
            self.finished.emit(f"乾燥完了！ 推定時間: {hours}時間 {minutes}分")

        except Exception as e:
            self.finished.emit(f"エラーが発生しました: {e}")


class LaundrySimulatorApp(QWidget):
    def __init__(self):
        super().__init__()
        self.load_config()
        self.init_ui()

    def load_config(self):
        try:
            config_path = Path(__file__).parent.parent / 'config.toml'
            with open(config_path, "rb") as f:
                self.config = tomllib.load(f)
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"設定ファイルの読み込みに失敗しました: {e}")
            sys.exit(1)
            
    def init_ui(self):
        self.setWindowTitle('洗濯物乾燥シミュレーター')
        main_layout = QVBoxLayout(self)

        room_group = QGroupBox("部屋の環境")
        room_layout = QFormLayout(room_group)
        self.room_area = QLineEdit(str(self.config['room']['default_area_m2']))
        self.room_height = QLineEdit(str(self.config['room']['default_height_m']))
        self.room_temp = QLineEdit(str(self.config['room']['default_temperature_c']))
        self.room_humidity = QLineEdit(str(self.config['room']['default_humidity_rh']))
        room_layout.addRow("広さ (m²):", self.room_area)
        room_layout.addRow("天井の高さ (m):", self.room_height)
        room_layout.addRow("初期気温 (°C):", self.room_temp)
        room_layout.addRow("初期湿度 (%):", self.room_humidity)
        main_layout.addWidget(room_group)
        
        # --- ▼▼▼ UIバグ修正と日本語化 ▼▼▼ ---
        laundry_group = QGroupBox("洗濯物")
        laundry_layout = QFormLayout(laundry_group)
        self.laundry_capacity = QLineEdit(str(self.config['laundry']['default_machine_capacity_kg']))
        self.laundry_load = QComboBox()
        self.laundry_load.addItems([f"{i}割" for i in range(10, 0, -1)])
        
        self.laundry_fabric = QComboBox()
        # 日本語名と英語キーをマッピングする辞書を作成
        self.fabric_map = {v: k for k, v in self.config['display_names'].items() if k.startswith('fabric')}
        self.laundry_fabric.addItems(self.fabric_map.keys())

        laundry_layout.addRow("洗濯機の容量 (kg):", self.laundry_capacity)
        laundry_layout.addRow("洗濯量:", self.laundry_load)
        laundry_layout.addRow("主な種類:", self.laundry_fabric)
        main_layout.addWidget(laundry_group)
        
        ventilation_group = QGroupBox("換気と外気")
        ventilation_layout = QFormLayout(ventilation_group)
        self.ventilation_rate = QLineEdit(str(self.config['ventilation']['default_rate_m3_per_hour']))
        self.outside_temp = QLineEdit(str(self.config['ventilation']['default_outside_temperature_c']))
        self.outside_humidity = QLineEdit(str(self.config['ventilation']['default_outside_humidity_rh']))
        ventilation_layout.addRow("換気量 (m³/h):", self.ventilation_rate)
        ventilation_layout.addRow("外気温 (°C):", self.outside_temp)
        ventilation_layout.addRow("外気湿度 (%):", self.outside_humidity)
        main_layout.addWidget(ventilation_group)

        circulation_group = QGroupBox("送風")
        circulation_layout = QHBoxLayout(circulation_group)
        self.circulation_mode = QComboBox()
        # 日本語名と英語キーをマッピングする辞書を作成
        self.circulation_map = {v: k for k, v in self.config['display_names'].items() if k.startswith('circulation')}
        self.circulation_mode.addItems(self.circulation_map.keys())
        circulation_layout.addWidget(self.circulation_mode)
        main_layout.addWidget(circulation_group)
        # --- ▲▲▲ UIバグ修正と日本語化 ▲▲▲ ---

        dehumidify_group = QGroupBox("除湿方式")
        dehumidify_layout = QVBoxLayout(dehumidify_group)
        
        self.cb_dehumidifier = QCheckBox("除湿機を使う")
        self.dehumidifier_details = QWidget()
        dehumidifier_form = QFormLayout(self.dehumidifier_details)
        self.dehumidifier_lday = QLineEdit("5.0")
        dehumidifier_form.addRow("能力 (L/日):", self.dehumidifier_lday)
        self.dehumidifier_details.setVisible(False)
        self.cb_dehumidifier.toggled.connect(self.dehumidifier_details.setVisible)
        dehumidify_layout.addWidget(self.cb_dehumidifier)
        dehumidify_layout.addWidget(self.dehumidifier_details)

        self.cb_ac = QCheckBox("エアコンの除湿を使う")
        self.ac_details = QWidget()
        ac_form = QFormLayout(self.ac_details)
        self.ac_kw = QLineEdit("0.8")
        ac_form.addRow("冷房能力 (kW):", self.ac_kw)
        self.ac_details.setVisible(False)
        self.cb_ac.toggled.connect(self.ac_details.setVisible)
        dehumidify_layout.addWidget(self.cb_ac)
        dehumidify_layout.addWidget(self.ac_details)
        
        self.cb_pet = QCheckBox("凍ったペットボトル(500ml)を使う")
        self.pet_details = QWidget()
        pet_form = QFormLayout(self.pet_details)
        self.pet_num = QLineEdit("2")
        pet_form.addRow("本数:", self.pet_num)
        self.pet_details.setVisible(False)
        self.cb_pet.toggled.connect(self.pet_details.setVisible)
        dehumidify_layout.addWidget(self.cb_pet)
        dehumidify_layout.addWidget(self.pet_details)
        main_layout.addWidget(dehumidify_group)

        self.start_button = QPushButton("シミュレーション開始")
        self.start_button.clicked.connect(self.run_simulation)
        main_layout.addWidget(self.start_button)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        main_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("ここに経過が表示されます。")
        self.status_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_label)
        
        self.result_label = QLabel("ここに結果が表示されます。")
        self.result_label.setAlignment(Qt.AlignCenter)
        self.result_label.setStyleSheet("font-size: 18px; font-weight: bold; color: #007AFF;")
        main_layout.addWidget(self.result_label)
        
    def run_simulation(self):
        try:
            # --- ▼▼▼ UIからの値取得部分を修正 ▼▼▼ ---
            # 選択された日本語名から、対応する英語キーを取得
            fabric_key = self.fabric_map[self.laundry_fabric.currentText()]
            circulation_key = self.circulation_map[self.circulation_mode.currentText()]
            
            params = {
                "room_area": float(self.room_area.text()),
                "room_height": float(self.room_height.text()),
                "room_temp": float(self.room_temp.text()),
                "room_humidity": float(self.room_humidity.text()),
                "capacity_kg": float(self.laundry_capacity.text()),
                "load_factor": (10 - self.laundry_load.currentIndex()) / 10.0,
                # 英語キーを使ってconfigから係数を取得
                "fabric_factor": self.config['fabric_factors'][fabric_key],
                "circulation_factor": self.config['circulation_factors'][circulation_key],
                "ventilation_rate": float(self.ventilation_rate.text()),
                "outside_temp": float(self.outside_temp.text()),
                "outside_humidity": float(self.outside_humidity.text()),
                "use_dehumidifier": self.cb_dehumidifier.isChecked(),
                "dehumidifier_lday": float(self.dehumidifier_lday.text()) if self.cb_dehumidifier.isChecked() else 0,
                "use_ac": self.cb_ac.isChecked(),
                "ac_kw": float(self.ac_kw.text()) if self.cb_ac.isChecked() else 0,
                "use_pet_bottle": self.cb_pet.isChecked(),
                "pet_bottle_num": int(self.pet_num.text()) if self.cb_pet.isChecked() else 0,
            }
            # --- ▲▲▲ UIからの値取得部分を修正 ▲▲▲ ---
        except ValueError:
            QMessageBox.warning(self, "入力エラー", "すべてのパラメータを半角数字で正しく入力してください。")
            return
            
        self.start_button.setEnabled(False)
        self.result_label.setText("計算中...")
        self.thread = SimulationThread(params, self.config)
        self.thread.progress.connect(self.update_progress)
        self.thread.finished.connect(self.on_finished)
        self.thread.start()

    def update_progress(self, percent, message):
        self.progress_bar.setValue(percent)
        self.status_label.setText(message)
    
    def on_finished(self, result):
        self.result_label.setText(result)
        self.progress_bar.setValue(0)
        self.status_label.setText("シミュレーション完了")
        self.start_button.setEnabled(True)

def main():
    app = QApplication(sys.argv)
    window = LaundrySimulatorApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()