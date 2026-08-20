import os
import json
import csv
from typing import List, Dict

from pid.models import CascadeSettings, SimulationState, PIDSettings
from pid.controller import PIDController


class FileService:
    def save_profile(self, settings: CascadeSettings, filename: str) -> None:
        profiles = []
        if os.path.exists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                profiles = json.load(f)

        new_profile = {
            "profile_name": settings.profile_name,
            "outer": {
                "kp": settings.outer.kp,
                "ki": settings.outer.ki,
                "kd": settings.outer.kd,
            },
            "inner": {
                "kp": settings.inner.kp,
                "ki": settings.inner.ki,
                "kd": settings.inner.kd,
            },
            "setpoint": settings.setpoint,
            "pv_outer_init": settings.pv_outer_init,
            "pv_inner_init": settings.pv_inner_init,
        }

        updated = False
        for p in profiles:
            if p.get("profile_name") == settings.profile_name:
                p.update(new_profile)
                updated = True
                break
        if not updated:
            profiles.append(new_profile)

        with open(filename, "w", encoding="utf-8") as f:
            json.dump(profiles, f, ensure_ascii=False, indent=2)

    def load_first_profile(self, filename: str) -> dict:
        with open(filename, "r", encoding="utf-8") as f:
            profiles = json.load(f)
        if not profiles:
            return {}
        return profiles[0]

    def save_log_csv(self, filename: str, log_rows: List[Dict]) -> None:
        fieldnames = [
            "time",
            "pv_outer",
            "pv_inner",
            "setpoint",
            "sp_inner",
            "control_inner",
            "error_outer",
            "error_inner",
            "P_outer",
            "I_outer",
            "D_outer",
            "P_inner",
            "I_inner",
            "D_inner",
        ]
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(log_rows)

    def save_one_step_state(
        self,
        filename: str,
        settings: CascadeSettings,
        state: SimulationState,
        outer_controller: PIDController,
        inner_controller: PIDController,
    ) -> None:
        data = {
            "settings": {
                "profile_name": settings.profile_name,
                "outer": {
                    "kp": settings.outer.kp,
                    "ki": settings.outer.ki,
                    "kd": settings.outer.kd,
                },
                "inner": {
                    "kp": settings.inner.kp,
                    "ki": settings.inner.ki,
                    "kd": settings.inner.kd,
                },
                "setpoint": settings.setpoint,
            },
            "state": {
                "time": state.time,
                "pv_outer": state.pv_outer,
                "pv_inner": state.pv_inner,
                "sp_inner": state.sp_inner,
                "control_inner": state.control_inner,
            },
            "outer_controller": {
                "integral": outer_controller.integral,
                "prev_error": outer_controller.prev_error,
                "last_p": outer_controller.last_p,
                "last_i": outer_controller.last_i,
                "last_d": outer_controller.last_d,
            },
            "inner_controller": {
                "integral": inner_controller.integral,
                "prev_error": inner_controller.prev_error,
                "last_p": inner_controller.last_p,
                "last_i": inner_controller.last_i,
                "last_d": inner_controller.last_d,
            },
        }
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
