from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


class LoopStopped(Exception):
    pass


class FakeDrone:
    def __init__(self, **options):
        self.options = options
        self.calls = []

    def read_cal_data(self):
        return []

    def read_calibrated(self):
        return True

    def control(self, **axes):
        self.calls.append(("control", axes))

    def take_off(self, **options):
        self.calls.append(("take_off", options))

    def landing(self):
        self.calls.append(("landing",))

    def stop(self):
        self.calls.append(("stop",))

    def read_states(self):
        return [0] * 9


class FakePeripheral:
    def __init__(self, ble, name):
        self.callback = None
        self.sent = []

    def on_write(self, callback):
        self.callback = callback

    def send(self, data):
        self.sent.append(data)


def stop_loop(_):
    raise LoopStopped()


def load_controller():
    path = Path(__file__).with_name("06-1.드론제어.py")
    spec = importlib.util.spec_from_file_location("drone_controller", path)
    module = importlib.util.module_from_spec(spec)
    dependencies = {
        "bluetooth": types.SimpleNamespace(BLE=lambda: None),
        "ble_simple_peripheral": types.SimpleNamespace(
            BLESimplePeripheral=FakePeripheral
        ),
        "drone": types.SimpleNamespace(DRONE=FakeDrone),
        "time": types.SimpleNamespace(sleep_ms=stop_loop),
    }
    with patch.dict(sys.modules, dependencies):
        try:
            spec.loader.exec_module(module)
        except LoopStopped:
            pass
        else:
            raise AssertionError("Controller did not reach its main loop")
    return module


def packet(axes=(100, 100, 100, 100), command=0):
    return bytes((0, *axes, command))


class DroneControlTests(unittest.TestCase):
    def setUp(self):
        self.controller = load_controller()
        self.drone = self.controller.d
        self.receive = self.controller.p.callback

    def test_center_deadzone_and_both_directions(self):
        self.receive(packet((95, 96, 104, 105)))
        self.assertEqual(self.drone.calls, [
            ("control", {"rol": -5, "pit": 0, "yaw": 0, "thr": 5})
        ])
        self.receive(packet((100, 120, 155, 80)))
        self.assertEqual(self.drone.calls[-1], (
            "control", {"rol": 0, "pit": 20, "yaw": 55, "thr": -20}
        ))

    def test_direction_and_hover_replace_joystick_once(self):
        self.receive(packet((120, 120, 120, 120), 0x11))
        self.receive(packet((120, 120, 120, 120), 0x15))
        self.assertEqual(self.drone.calls, [
            ("control", {"rol": 0, "pit": 30, "yaw": 0, "thr": 0}),
            ("control", {"rol": 0, "pit": 0, "yaw": 0, "thr": 0}),
        ])

    def test_stop_preempts_control_and_latches(self):
        self.receive(packet((200, 200, 200, 200), 0x88))
        self.receive(packet(command=0x18))
        self.assertEqual(self.drone.calls, [("stop",)])
        self.assertEqual(self.controller.p.sent, [])

    def test_takeoff_deduplicates_until_another_command(self):
        self.assertEqual(self.drone.options, {"flightmode": 1, "debug": 0})
        self.receive(packet(command=0x18))
        self.receive(packet(command=0x18))
        self.receive(packet(command=0x15))
        self.receive(packet(command=0x18))
        self.assertEqual(
            [call for call in self.drone.calls if call[0] == "take_off"],
            [("take_off", {"distance": 120})] * 2,
        )

    def test_short_packet_does_not_control_drone(self):
        self.receive(b"\x00\x64")
        self.assertEqual(self.drone.calls, [])


class ProviderExampleTests(unittest.TestCase):
    def setUp(self):
        class CalibratingDrone(FakeDrone):
            def __init__(self, **options):
                super().__init__(**options)
                self.samples = iter(([7000, 6000, 5000], [300, 200, 100],
                                     [250, 150, 50]))
                self.calibration_checks = iter((False, True))

            def read_cal_data(self):
                return next(self.samples)

            def read_calibrated(self):
                return next(self.calibration_checks)

        path = Path(__file__).with_name("06-2.드론제어.py")
        spec = importlib.util.spec_from_file_location("provider_example", path)
        self.module = importlib.util.module_from_spec(spec)
        dependencies = {
            "bluetooth": types.SimpleNamespace(BLE=lambda: None),
            "ble_simple_peripheral": types.SimpleNamespace(
                BLESimplePeripheral=FakePeripheral
            ),
            "drone": types.SimpleNamespace(DRONE=CalibratingDrone),
            "time": types.SimpleNamespace(sleep_ms=lambda _: None),
        }
        self.output = io.StringIO()
        with patch.dict(sys.modules, dependencies), redirect_stdout(self.output):
            spec.loader.exec_module(self.module)

    def test_calibration_logs_first_and_completed_samples(self):
        output = self.output.getvalue()
        self.assertIn("[보정] 대기 시작 시: [7000, 6000, 5000]", output)
        self.assertIn("[보정] 완료. 대기 시작 시: [7000, 6000, 5000]", output)
        self.assertIn("[보정] 완료 후 데이터: [250, 150, 50]", output)

    def test_axis_and_command_logs_preserve_provider_control(self):
        with redirect_stdout(self.output):
            self.module.p.callback(packet((99, 120, 156, 0), 24))
            self.module.p.callback(packet(command=72))
            self.module.p.callback(packet(command=136))
            self.module.p.callback(packet(command=40))
        output = self.output.getvalue()
        self.assertIn("Roll(좌우 기울기): -1", output)
        self.assertIn("Pitch(앞뒤 기울기): 0", output)
        self.assertIn("Yaw(좌우 회전): 1", output)
        self.assertIn("Throttle(상승·하강 입력): -100", output)
        for message in ("이륙 요청", "착륙 요청", "긴급 정지 요청", "지정된 기능 없음"):
            self.assertIn(message, output)
        self.assertEqual(self.module.d.calls[0], (
            "control", {"rol": -1, "pit": 0, "yaw": 1, "thr": -100}
        ))
        self.assertEqual(
            [call for call in self.module.d.calls if call[0] != "control"],
            [("take_off", {"distance": 120}), ("landing",), ("stop",)],
        )
        self.assertEqual(self.module.p.sent, [b"\x80\x00" * 9] * 4)

    def test_direction_buttons_override_roll_pitch_and_release_to_neutral(self):
        cases = (
            (0x11, 0, 30, "북"),
            (0x12, 30, 0, "동"),
            (0x13, 0, -30, "남"),
            (0x14, -30, 0, "서"),
        )
        for command, roll, pitch, label in cases:
            with self.subTest(command=command), redirect_stdout(self.output):
                self.module.p.callback(packet((80, 90, 156, 99), command))
                self.assertEqual(self.module.d.calls[-1], (
                    "control", {"rol": roll, "pit": pitch, "yaw": 1, "thr": -1}
                ))
                self.assertIn("[명령] " + label, self.output.getvalue())

        with redirect_stdout(self.output):
            self.module.p.callback(packet())
        self.assertEqual(self.module.d.calls[-1], (
            "control", {"rol": 0, "pit": 0, "yaw": 0, "thr": 0}
        ))
        self.assertEqual(len(self.module.d.calls), 5)


if __name__ == "__main__":
    unittest.main()
